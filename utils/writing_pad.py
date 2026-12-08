"""Local-only tablet receiver. The native bridge owns session creation and reads."""
from __future__ import annotations

from datetime import datetime, timezone
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import math
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / 'mobile_pad'
MAX_EVENTS = 200000


def lan_addresses():
    addresses = set()
    try:
        addresses.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    if sys.platform == 'win32':
        try:
            result = subprocess.run(
                ['powershell', '-NoProfile', '-Command',
                 'Get-NetIPAddress -AddressFamily IPv4 | Select-Object -ExpandProperty IPAddress'],
                capture_output=True, text=True, timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW)
            addresses.update(result.stdout.split())
        except (OSError, subprocess.TimeoutExpired):
            pass
    valid = []
    for address in addresses:
        try:
            ip = ipaddress.ip_address(address)
            if ip.version == 4 and ip.is_private and not ip.is_loopback and not ip.is_link_local:
                valid.append(address)
        except ValueError:
            pass
    return sorted(valid)


class PadSession:
    def __init__(self, user_id, root):
        if not isinstance(user_id, str) or not user_id.strip() or len(user_id) > 120:
            raise ValueError('Enter a User ID (up to 120 characters) first.')
        self.id = datetime.now().strftime('%Y%m%d_%H%M%S_') + secrets.token_hex(4)
        self.token = secrets.token_urlsafe(24)
        self.directory = Path(root) / 'writing_pad' / self.id
        self.directory.mkdir(parents=True, exist_ok=False)
        self.lock = threading.RLock()
        self.events = []
        self.device = None
        self.last_seen = 0
        self.finished = False
        self.game_started = False
        self.closed = False
        self.metadata = {'schema_version': 1, 'session_id': self.id, 'user_id': user_id.strip(),
                         'started_at': datetime.now(timezone.utc).isoformat(),
                         'activity': 'tablet_pairing', 'coordinate_space': 'normalized_0_to_1_per_word',
                         'client_time_unit': 'milliseconds since browser time origin',
                         'sensor_note': 'Pressure and tilt are raw browser values, not calibrated measurements.',
                         'status': 'receiving'}
        self._save_metadata()
        self.file = (self.directory / 'events.jsonl').open('a', encoding='utf-8')

    def game_info(self):
        return {'gameStarted': self.game_started, 'words': self.metadata.get('words', []),
                'finished': self.finished}

    def start_game(self):
        from utils.handwriting_sheet import WORDS
        with self.lock:
            if self.closed or not self.device or time.monotonic()-self.last_seen >= 8:
                raise ValueError('Connect your tablet and keep its page open before launching Game 6.')
            if not self.game_started:
                # Check image support before allowing a recording that cannot be rendered.
                self.metadata.update(activity='handwriting_quest', words=list(WORDS),
                                     review_note='For professional review; no automated diagnosis.',
                                     game_started_at=datetime.now(timezone.utc).isoformat())
                self._save_metadata()
                self.game_started = True
            return {'ok': True, **self.game_info()}

    def result(self):
        with self.lock:
            if not self.finished:
                raise ValueError('Finish and sync the tablet page first.')
            path = self.directory / 'handwriting-sheet.png'
            return {'ok': True, 'path': str(path), 'filename': f'handwriting-{self.id}.png',
                    'image': 'data:image/png;base64,' + base64.b64encode(path.read_bytes()).decode('ascii')}

    def _save_metadata(self):
        target = self.directory / 'session.json'
        temporary = target.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.metadata, indent=2), encoding='utf-8')
        temporary.replace(target)

    def connect(self, payload):
        device = payload.get('deviceId')
        if not isinstance(device, str) or not 8 <= len(device) <= 100:
            raise ValueError('Invalid device ID.')
        with self.lock:
            if self.closed:
                raise ValueError('This session is closed.')
            if self.device and self.device != device:
                raise ValueError('Another device is paired. Start a new session on the laptop to switch devices.')
            self.device = device
            self.metadata['device'] = {'id': device, 'browser': str(payload.get('browser', ''))[:512]}
            self._save_metadata()
            self.last_seen = time.monotonic()
            return {'ok': True, 'lastSeq': len(self.events), 'sessionId': self.id, **self.game_info()}

    def receive(self, payload, finish=False):
        with self.lock:
            if self.closed or not self.device or payload.get('deviceId') != self.device:
                raise ValueError('Device is not paired with this session.')
            items = payload.get('events', [])
            if not isinstance(items, list) or len(items) > 256:
                raise ValueError('Send at most 256 events per batch.')
            if (items or finish) and not self.game_started:
                raise ValueError('Launch Game 6 on the laptop before writing.')
            pending = []
            expected = len(self.events) + 1
            for item in items:
                if not isinstance(item, dict) or type(item.get('seq')) is not int:
                    raise ValueError('Invalid event sequence.')
                seq = item['seq']
                if 1 <= seq < expected:
                    # Retransmission after a lost acknowledgement is harmless.
                    continue
                if seq != expected or self.finished:
                    raise ValueError('Out-of-order events or session already finished.')
                kind = item.get('kind')
                if kind not in ('down', 'move', 'up', 'cancel', 'clear'):
                    raise ValueError('Invalid event type.')
                cleaned = {'seq': seq, 'kind': kind, 'received_at': time.time()}
                index = item.get('wordIndex')
                if type(index) is not int or not 0 <= index < len(self.metadata['words']):
                    raise ValueError('Invalid word index.')
                cleaned['wordIndex'] = index
                for key, low, high in (('t', 0, 1e16), ('x', 0, 1), ('y', 0, 1),
                                       ('pressure', 0, 1), ('tiltX', -90, 90), ('tiltY', -90, 90)):
                    value = item.get(key)
                    if key in ('pressure', 'tiltX', 'tiltY') and value is None:
                        cleaned[key] = None
                        continue
                    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
                        raise ValueError('Invalid point values.')
                    cleaned[key] = value
                cleaned['input'] = item.get('input')
                if cleaned['input'] not in ('pen', 'touch', 'mouse', 'unknown'):
                    raise ValueError('Invalid input type.')
                cleaned['stroke'] = str(item.get('stroke', ''))[:100]
                pending.append(cleaned)
                expected += 1
            if len(self.events) + len(pending) > MAX_EVENTS:
                raise ValueError('Session limit reached. Finish this session and start another.')
            if finish and payload.get('lastSeq') != len(self.events) + len(pending):
                raise ValueError('Sync all pending strokes before finishing.')
            if pending:
                # Roll back a partial write on an I/O error; never acknowledge it.
                position = self.file.tell()
                try:
                    self.file.write(''.join(json.dumps(event) + '\n' for event in pending))
                    self.file.flush()
                    os.fsync(self.file.fileno())
                except OSError:
                    self.file.seek(position)
                    self.file.truncate()
                    raise
                self.events.extend(pending)
            if finish:
                from utils.handwriting_sheet import render_sheet
                render_sheet(self.metadata, self.events, self.directory / 'handwriting-sheet.png')
                self.metadata.update(status='finished', finished_at=datetime.now(timezone.utc).isoformat(),
                                     event_count=len(self.events), result_image='handwriting-sheet.png')
                self._save_metadata()
                self.finished = True
            self.last_seen = time.monotonic()
            return {'ok': True, 'lastSeq': len(self.events), **self.game_info()}

    def snapshot(self, after=0):
        with self.lock:
            chunk = self.events[max(0, after):max(0, after)+1000]
            return {'ok': True, 'sessionId': self.id, 'userId': self.metadata['user_id'],
                    'connected': bool(self.device) and time.monotonic()-self.last_seen < 8,
                    'paired': bool(self.device), 'finished': self.finished,
                    'events': chunk, 'cursor': chunk[-1]['seq'] if chunk else max(0, after),
                    'eventCount': len(self.events), 'savedTo': str(self.directory), **self.game_info()}

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.metadata.update(status='finished' if self.finished else 'interrupted',
                                 closed_at=datetime.now(timezone.utc).isoformat(), event_count=len(self.events))
            try:
                self._save_metadata()
            finally:
                self.closed = True
                self.file.close()


class PadServer:
    def __init__(self, user_id, root, host='0.0.0.0', port=0):
        self.session = PadSession(user_id, root)
        session = self.session

        class Handler(BaseHTTPRequestHandler):
            def setup(self):
                super().setup()
                self.connection.settimeout(10)

            def log_message(self, *args):
                pass  # Do not write pairing URLs or child data to access logs.

            def reply(self, status, data, content_type='application/json'):
                content = json.dumps(data).encode() if content_type == 'application/json' else data
                self.send_response(status)
                self.send_header('Content-Type', content_type)
                self.send_header('Content-Length', str(len(content)))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Referrer-Policy', 'no-referrer')
                self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
                self.end_headers()
                self.wfile.write(content)

            def do_GET(self):
                files = {'/': ('index.html', 'text/html; charset=utf-8'),
                         '/pad.js': ('pad.js', 'text/javascript; charset=utf-8'),
                         '/pad.css': ('pad.css', 'text/css; charset=utf-8')}
                asset = files.get(urlsplit(self.path).path)
                if not asset:
                    self.reply(404, {'ok': False, 'message': 'Not found'})
                    return
                self.reply(200, (ASSETS / asset[0]).read_bytes(), asset[1])

            def do_POST(self):
                if not secrets.compare_digest(self.headers.get('X-Pad-Token', ''), session.token):
                    self.reply(403, {'ok': False, 'message': 'Pairing link is invalid. Scan the laptop QR code again.'})
                    return
                try:
                    size = int(self.headers.get('Content-Length', '0'))
                    if not 0 < size <= 200000:
                        raise ValueError('Invalid request size.')
                    payload = json.loads(self.rfile.read(size))
                    if not isinstance(payload, dict):
                        raise ValueError('Invalid request.')
                    if self.path == '/connect':
                        result = session.connect(payload)
                    elif self.path in ('/result', '/replay'):
                        if payload.get('deviceId') != session.device:
                            raise ValueError('Device is not paired.')
                        result = session.result() if self.path == '/result' else session.snapshot(int(payload.get('after', 0)))
                    elif self.path in ('/events', '/finish'):
                        result = session.receive(payload, finish=self.path == '/finish')
                    else:
                        self.reply(404, {'ok': False, 'message': 'Not found'})
                        return
                    self.reply(200, result)
                except (ValueError, TypeError) as error:
                    self.reply(400, {'ok': False, 'message': str(error)})
                except OSError:
                    self.reply(503, {'ok': False, 'message': 'Laptop could not save data. Keep this page open and retry.'})

        try:
            self.http = ThreadingHTTPServer((host, port), Handler)
        except Exception:
            self.session.close()
            raise
        self.port = self.http.server_address[1]
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()

    def connection_info(self, address=None):
        addresses = lan_addresses()
        if address:
            if address not in addresses:
                raise ValueError('Select one of this laptop\'s network addresses.')
        else:
            address = addresses[0] if addresses else '127.0.0.1'
        url = f'http://{address}:{self.port}/#{self.session.token}'
        # The bundled dashboard generates the QR locally, without Python extras.
        return {'ok': True, 'url': url, 'addresses': addresses, 'address': address,
                'sessionId': self.session.id, 'message': 'Ready to pair' if addresses else 'No Wi-Fi address found. Connect the laptop to Wi-Fi or enable its hotspot, then refresh the address list.'}

    def stop(self):
        self.http.shutdown()
        self.http.server_close()
        self.thread.join(timeout=2)
        self.session.close()
