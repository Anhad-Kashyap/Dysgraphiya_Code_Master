"""Stable session shades and original, quiet category music."""
from functools import wraps
import random

# RGB: accent, dark panel, writing paper. Choose once per launched process.
SHADES = (
    ('Sunset', (242, 107, 56), (59, 40, 36), (255, 244, 220)),
    ('Lagoon', (85, 194, 218), (22, 53, 62), (231, 247, 249)),
    ('Meadow', (103, 197, 135), (26, 57, 43), (237, 248, 228)),
    ('Lavender', (184, 155, 232), (47, 38, 66), (246, 239, 253)),
    ('Honey', (246, 183, 60), (61, 49, 27), (255, 247, 225)),
)
SHADE = random.SystemRandom().choice(SHADES)


def session_color(index, bgr=False):
    value = SHADE[index]
    return value[::-1] if bgr else value


# MIDI notes and beat duration: gentle bells, steady pulse, floating chords,
# and playful arpeggios. Synthesized locally, with no downloads or network.
TRACKS = {
    1: ('Drawing bells', (60, 64, 67, 72, 67, 64, 62, 67), .48),
    2: ('Mirror rhythm', (57, 64, 69, 64, 60, 67, 72, 67), .36),
    3: ('Posture drift', (60, 67, 71, 74, 62, 69, 72, 76), .60),
    4: ('Blaster bounce', (72, 76, 79, 84, 79, 76, 74, 79), .24),
}


class GameMusic:
    def __init__(self, game):
        self.name, notes, beat = TRACKS[game]
        self.channel = None
        self.enabled = False
        try:
            import numpy as np
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2)
            rate, sample_format, channels = pygame.mixer.get_init()
            if sample_format != -16:
                return
            t = np.arange(int(rate * beat), dtype=np.float64) / rate
            envelope = np.minimum(t / .025, 1) * np.maximum(0, 1-t/beat)**2
            pieces = []
            for note in notes:
                frequency = 440 * 2**((note-69)/12)
                wave = (np.sin(2*np.pi*frequency*t) + .2*np.sin(4*np.pi*frequency*t))
                pieces.append(wave * envelope * .10)
            samples = (np.concatenate(pieces) * 32767).astype(np.int16)
            if channels > 1:
                samples = np.repeat(samples[:, None], channels, axis=1)
            self.sound = pygame.sndarray.make_sound(np.ascontiguousarray(samples))
            self.channel = self.sound.play(loops=-1, fade_ms=400)
            self.enabled = self.channel is not None
        except (ImportError, RuntimeError, ValueError) as exc:
            print(f'Music unavailable: {exc}')
        except Exception as exc:
            # Audio-device failures must not prevent an assessment from running.
            print(f'Music unavailable: {exc}')

    @property
    def label(self):
        state = ('On' if self.enabled else 'Off') if self.channel else 'Unavailable'
        return f'M  Music: {state}'

    def toggle(self):
        if self.channel:
            self.enabled = not self.enabled
            self.channel.unpause() if self.enabled else self.channel.pause()

    def stop(self):
        if self.channel is None:
            return
        import pygame
        if self.channel and pygame.mixer.get_init():
            self.channel.stop()


def with_music(game):
    """Own music for the whole game, including recording and early exits."""
    def decorate(run):
        @wraps(run)
        def wrapped(self, *args, **kwargs):
            self.music = GameMusic(game)
            try:
                return run(self, *args, **kwargs)
            finally:
                self.music.stop()
        return wrapped
    return decorate
