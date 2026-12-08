"""Reusable MediaPipe fingertip pointer with a debounced pinch trigger."""

from dataclasses import dataclass
from typing import Optional
import math

import cv2
import mediapipe as mp


@dataclass
class PointerSample:
    x: int
    y: int
    tracked: bool
    trigger_pressed: bool
    pinch_ratio: float
    source: str = "webcam"


class HandPointerTracker:
    """Converts a mirrored camera frame into screen coordinates and shot edges."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        pinch_on: float = 0.34,
        pinch_off: float = 0.46,
    ):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self._hands = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6,
        )
        self._smooth_x: Optional[float] = None
        self._smooth_y: Optional[float] = None
        self._pinched = False
        self._pinch_on = pinch_on
        self._pinch_off = pinch_off
        self._smoothing = 0.42

    def process(self, frame) -> Optional[PointerSample]:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = self._hands.process(rgb)
        if not result.multi_hand_landmarks:
            self._smooth_x = None
            self._smooth_y = None
            self._pinched = False
            return None

        landmarks = result.multi_hand_landmarks[0].landmark
        index_tip = landmarks[8]
        thumb_tip = landmarks[4]
        wrist = landmarks[0]
        middle_mcp = landmarks[9]

        raw_x = index_tip.x * self.screen_width
        raw_y = index_tip.y * self.screen_height
        if self._smooth_x is None:
            self._smooth_x, self._smooth_y = raw_x, raw_y
        else:
            alpha = self._smoothing
            self._smooth_x = alpha * raw_x + (1 - alpha) * self._smooth_x
            self._smooth_y = alpha * raw_y + (1 - alpha) * self._smooth_y

        pinch_distance = math.hypot(index_tip.x - thumb_tip.x, index_tip.y - thumb_tip.y)
        hand_scale = max(math.hypot(middle_mcp.x - wrist.x, middle_mcp.y - wrist.y), 1e-6)
        pinch_ratio = pinch_distance / hand_scale

        was_pinched = self._pinched
        if self._pinched:
            self._pinched = pinch_ratio < self._pinch_off
        else:
            self._pinched = pinch_ratio < self._pinch_on

        return PointerSample(
            x=max(0, min(self.screen_width - 1, int(self._smooth_x))),
            y=max(0, min(self.screen_height - 1, int(self._smooth_y))),
            tracked=True,
            trigger_pressed=self._pinched and not was_pinched,
            pinch_ratio=float(pinch_ratio),
        )

    def close(self) -> None:
        self._hands.close()
