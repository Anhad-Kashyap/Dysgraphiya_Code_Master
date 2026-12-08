"""Audio lifecycle checks without a speaker or camera."""
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from utils.session_style import GameMusic, with_music


class MusicTests(unittest.TestCase):
    def audio(self):
        channel = Mock()
        sound = Mock()
        sound.play.return_value = channel
        backend = SimpleNamespace(
            mixer=SimpleNamespace(get_init=Mock(return_value=(22050, -16, 2))),
            sndarray=SimpleNamespace(make_sound=Mock(return_value=sound)))
        return backend, channel

    def test_distinct_quiet_tracks_and_mute(self):
        backend, channel = self.audio()
        tracks = []
        with patch.dict(sys.modules, {'pygame': backend}):
            for game in range(1, 5):
                music = GameMusic(game)
                samples = backend.sndarray.make_sound.call_args.args[0]
                self.assertEqual(samples.shape[1], 2)
                self.assertEqual(samples.dtype, np.int16)
                self.assertLess(np.abs(samples).max(), 5000)
                tracks.append(samples.tobytes())
                music.toggle()
                self.assertFalse(music.enabled)
                channel.pause.assert_called()
                music.toggle()
                channel.unpause.assert_called()
                music.stop()
                channel.stop.assert_called()
        self.assertEqual(len(set(tracks)), 4)

    def test_unavailable_audio_does_not_block_game(self):
        backend, _ = self.audio()
        backend.sndarray.make_sound.side_effect = RuntimeError('No audio device')
        with patch.dict(sys.modules, {'pygame': backend}):
            music = GameMusic(1)
            self.assertIn('Unavailable', music.label)
            music.toggle()
            music.stop()

    def test_game_error_stops_audio(self):
        class Game:
            @with_music(1)
            def run(self):
                raise ValueError('Camera failed')
        backend, channel = self.audio()
        with patch.dict(sys.modules, {'pygame': backend}):
            with self.assertRaises(ValueError):
                Game().run()
        channel.stop.assert_called_once()


if __name__ == '__main__':
    unittest.main()
