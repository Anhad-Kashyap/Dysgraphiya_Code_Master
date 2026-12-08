import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from utils.writing_pad import PadSession, PadServer


def point(seq, kind='move', **changes):
    return dict(seq=seq, kind=kind, x=.25, y=.5, t=1000+seq,
                pressure=None, tiltX=None, tiltY=None, stroke='stroke-1', input='touch', wordIndex=0, **changes)


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.session = PadSession('../../child', self.temp.name)
        self.session.connect({'deviceId': 'device-123'})
        self.session.start_game()

    def tearDown(self):
        self.session.close()
        self.temp.cleanup()

    def send(self, events):
        return self.session.receive({'deviceId': 'device-123', 'events': events})

    def test_retries_saved_exactly_once_and_original_user_is_metadata(self):
        batch = [point(1, 'down'), point(2), point(3, 'up')]
        self.send(batch)
        self.assertEqual(self.send(batch)['lastSeq'], 3)
        records = (self.session.directory/'events.jsonl').read_text().splitlines()
        self.assertEqual(len(records), 3)
        self.assertTrue(self.session.directory.is_relative_to(self.temp.name))
        self.assertEqual(self.session.metadata['user_id'], '../../child')

    def test_out_of_order_and_invalid_batch_are_atomic(self):
        with self.assertRaises(ValueError):
            self.send([point(1), point(3)])
        bad = point(2); bad['x'] = float('nan')
        with self.assertRaises(ValueError):
            self.send([point(1), bad])
        self.assertEqual(self.session.events, [])
        self.assertEqual((self.session.directory/'events.jsonl').read_text(), '')

    def test_finish_requires_complete_sync_and_rejects_new_strokes(self):
        self.send([point(1)])
        with self.assertRaises(ValueError):
            self.session.receive({'deviceId':'device-123','lastSeq':2},finish=True)
        self.session.receive({'deviceId':'device-123','lastSeq':1},finish=True)
        with self.assertRaises(ValueError):
            self.send([point(2)])
        self.session.receive({'deviceId':'device-123','lastSeq':1},finish=True)
        self.assertEqual(self.session.metadata['status'],'finished')

    def test_one_device_and_reconnection(self):
        with self.assertRaises(ValueError):
            self.session.connect({'deviceId':'other-device'})
        self.send([point(1)])
        self.assertEqual(self.session.connect({'deviceId':'device-123'})['lastSeq'],1)

    def test_clear_preserves_recording_and_cursor(self):
        self.send([point(1,'down'),point(2,'up'),point(3,'clear')])
        snap=self.session.snapshot(2)
        self.assertEqual([e['kind'] for e in snap['events']],['clear'])
        self.assertEqual(snap['cursor'],3)
        self.assertEqual(snap['eventCount'],3)

    def test_disk_failure_is_not_acknowledged(self):
        with patch('utils.writing_pad.os.fsync',side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.send([point(1)])
        self.assertEqual(self.session.events,[])
        self.assertEqual((self.session.directory/'events.jsonl').read_text(),'')
        self.assertEqual(self.send([point(1)])['lastSeq'],1)

    def test_review_image_contains_all_words_and_survives_clear(self):
        from PIL import Image
        first=point(1,'down');first['x']=.1
        second=point(2,'up');second['x']=.8
        third=point(3,'down');third['wordIndex']=1
        self.send([first,second,third])
        self.session.receive({'deviceId':'device-123','lastSeq':3},finish=True)
        result=self.session.result()
        with Image.open(result['path']) as image:
            self.assertEqual(image.size,(1600,2640))
            self.assertNotEqual(image.getpixel((800,610)),(255,255,255))
        saved=json.loads((self.session.directory/'session.json').read_text())
        self.assertEqual(saved['words'],['cat','sun','tree','fish'])
        self.assertEqual(saved['result_image'],'handwriting-sheet.png')

    def test_invalid_word_is_not_recorded(self):
        bad=point(1);bad['wordIndex']=4
        with self.assertRaises(ValueError):self.send([bad])
        self.assertEqual(len(self.session.events),0)


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.server=PadServer('test-user',self.temp.name,host='127.0.0.1')
        self.base=f'http://127.0.0.1:{self.server.port}'

    def tearDown(self):
        self.server.stop();self.temp.cleanup()

    def post(self,path,payload,token=None):
        request=Request(self.base+path,data=json.dumps(payload).encode(),headers={
            'Content-Type':'application/json','X-Pad-Token':token or self.server.session.token})
        with urlopen(request,timeout=3) as result:
            return json.load(result)

    def test_static_page_auth_and_stream(self):
        with urlopen(self.base) as result:
            self.assertIn(b'Handwriting Quest',result.read())
        with self.assertRaises(HTTPError) as raised:
            self.post('/connect',{'deviceId':'device-123'},'bad-token')
        self.assertEqual(raised.exception.code,403)
        self.post('/connect',{'deviceId':'device-123'})
        self.server.session.start_game()
        self.post('/events',{'deviceId':'device-123','events':[point(1,'down'),point(2,'up')]})
        self.assertEqual(self.server.session.snapshot()['eventCount'],2)
        self.assertTrue(self.post('/finish',{'deviceId':'device-123','lastSeq':2})['finished'])

    def test_no_file_browsing(self):
        with self.assertRaises(HTTPError) as raised:
            urlopen(self.base+'/../desktop_bridge.py')
        self.assertEqual(raised.exception.code,404)

    def test_pairing_does_not_allow_writing_before_game_launch(self):
        info=self.post('/connect',{'deviceId':'device-123'})
        self.assertFalse(info['gameStarted'])
        with self.assertRaises(HTTPError):
            self.post('/events',{'deviceId':'device-123','events':[point(1)]})
        self.assertEqual(self.server.session.snapshot()['eventCount'],0)

    def test_result_requires_token_and_paired_device(self):
        self.post('/connect',{'deviceId':'device-123'})
        self.server.session.start_game()
        self.post('/finish',{'deviceId':'device-123','lastSeq':0})
        with self.assertRaises(HTTPError):self.post('/result',{'deviceId':'wrong-device'})
        with self.assertRaises(HTTPError):self.post('/result',{'deviceId':'device-123'},'bad')
        self.assertTrue(self.post('/result',{'deviceId':'device-123'})['image'].startswith('data:image/png;base64,'))

    def test_connection_url_contains_current_pairing_token(self):
        with patch('utils.writing_pad.lan_addresses',return_value=['192.168.1.20']):
            info=self.server.connection_info()
        self.assertEqual(info['url'],f'http://192.168.1.20:{self.server.port}/#{self.server.session.token}')
        self.assertEqual(info['message'],'Ready to pair')


if __name__ == '__main__':
    unittest.main()
