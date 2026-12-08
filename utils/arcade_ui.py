"""Dashboard-matched presentation for camera games; never changes sensor data."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from utils.session_style import SHADE, session_color

INK = (220, 244, 255)
MUTED = (174, 199, 212)
PANEL = session_color(2, bgr=True)
ACCENTS = {1: (56, 107, 242), 2: (218, 194, 85)}


def text(image, value, xy, size=.65, color=INK):
    """Fit a single line within its available width."""
    available = max(1, image.shape[1] - xy[0] - 24)
    width = cv2.getTextSize(value, cv2.FONT_HERSHEY_SIMPLEX, size, 1)[0][0]
    scale = min(size, size * available / max(width, 1))
    cv2.putText(image, value, xy, cv2.FONT_HERSHEY_SIMPLEX, scale,
                color, 1, cv2.LINE_AA)


@lru_cache(maxsize=8)
def background(width, height):
    path = Path(__file__).resolve().parents[1] / 'frontend/src/assets/retro-arcade-workshop.png'
    source = cv2.imread(str(path)) if path.exists() else None
    base = np.full((height, width, 3), (29, 25, 9), np.uint8)
    if source is not None:
        scale = max(width / source.shape[1], height / source.shape[0])
        source = cv2.resize(source, (int(np.ceil(source.shape[1] * scale)),
                                     int(np.ceil(source.shape[0] * scale))))
        y, x = (source.shape[0] - height) // 2, (source.shape[1] - width) // 2
        base = cv2.addWeighted(source[y:y+height, x:x+width], .25, base, .75, 0)
    return base


def game_frame(content, game, title, subtitle, controls, status=''):
    """Frame a BGR image without altering the drawing/camera coordinate space."""
    h, w = content.shape[:2]
    width = max(720, w + 40)
    result = background(width, h + 184).copy()
    accent = session_color(1, bgr=True)
    cv2.rectangle(result, (0, 0), (width, 94), PANEL, -1)
    cv2.line(result, (0, 94), (width, 94), accent, 3)
    cv2.rectangle(result, (20, 20), (68, 69), accent, -1)
    text(result, f'{game:02}', (28, 52), .8, (29, 25, 9))
    text(result, title, (84, 42), .9)
    text(result, subtitle, (84, 72), .5, MUTED)
    x = (width - w) // 2
    cv2.rectangle(result, (x-2, 108), (x+w+2, h+113), accent, 2)
    result[111:111+h, x:x+w] = content
    text(result, f"{SHADE[0]} session  |  {status}", (22, h+139), .53, accent)
    text(result, controls, (22, h+166), .5, MUTED)
    return result


def mirror_content(tutor, user, accuracy, lag, elapsed):
    """Two equally sized live feeds and readable assessment metrics."""
    w, h = 560, 350
    board = np.full((h+132, w*2+16, 3), PANEL, np.uint8)
    for frame, x, label in ((tutor, 0, 'TUTOR / Follow this movement'),
                             (user, w+16, 'YOU / Mirror the tutor')):
        text(board, label, (x+16, 28), .55, session_color(1, bgr=True))
        scale = min(w/frame.shape[1], h/frame.shape[0])
        feed = cv2.resize(frame, (max(1, int(frame.shape[1]*scale)),
                                  max(1, int(frame.shape[0]*scale))))
        fh, fw = feed.shape[:2]
        left, top = x+(w-fw)//2, 42+(h-fh)//2
        board[top:top+fh, left:left+fw] = feed
    values = [('POSE DIFFERENCE', f'{accuracy:.3f}' if accuracy is not None else 'Waiting for pose'),
              ('MOVEMENT LAG', f'{lag:.2f} s'), ('SESSION TIME', f'{int(elapsed)} s')]
    for i, (label, value) in enumerate(values):
        x = 16 + i * 370
        text(board, label, (x, h+72), .45, MUTED)
        text(board, value, (x, h+107), .8)
    return board
