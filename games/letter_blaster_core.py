"""Pure gameplay logic for Letter Blaster.

This module deliberately has no camera or UI dependencies so the round logic can
be tested without a webcam or a display.
"""

from dataclasses import dataclass
import math
import random
from typing import List, Optional, Sequence, Tuple


@dataclass
class LetterTarget:
    letter: str
    x: float
    y: float
    vx: float
    vy: float
    radius: int = 52

    def contains(self, point: Tuple[float, float]) -> bool:
        return math.hypot(point[0] - self.x, point[1] - self.y) <= self.radius


class LetterBlasterCore:
    """Creates, moves, and hit-tests a balanced letter-hunt round."""

    def __init__(
        self,
        width: int,
        height: int,
        play_top: int = 150,
        play_bottom: int = 610,
        seed: Optional[int] = None,
    ):
        self.width = width
        self.height = height
        self.play_top = play_top
        self.play_bottom = min(play_bottom, height - 20)
        self.random = random.Random(seed)
        self.targets: List[LetterTarget] = []

    def start_round(
        self,
        letters: Sequence[str],
        speed_range: Tuple[float, float] = (45.0, 85.0),
        target_radius: int = 52,
    ) -> List[LetterTarget]:
        if not letters:
            raise ValueError("A round needs at least one target")

        self.targets = []
        for letter in letters:
            radius = target_radius
            x, y = self._find_position(radius)
            speed = self.random.uniform(*speed_range)
            angle = self.random.uniform(0, math.tau)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            if abs(vx) < 20:
                vx = 20 if vx >= 0 else -20
            if abs(vy) < 15:
                vy = 15 if vy >= 0 else -15
            self.targets.append(LetterTarget(letter, x, y, vx, vy, radius))
        return self.targets

    def _find_position(self, radius: int) -> Tuple[float, float]:
        left = radius + 25
        right = self.width - radius - 25
        top = self.play_top + radius
        bottom = self.play_bottom - radius

        for _ in range(100):
            candidate = (self.random.uniform(left, right), self.random.uniform(top, bottom))
            if all(
                math.hypot(candidate[0] - target.x, candidate[1] - target.y)
                >= radius + target.radius + 30
                for target in self.targets
            ):
                return candidate

        # Deterministic fallback for unusually small windows.
        slot = len(self.targets)
        spacing = max(1, right - left) / max(1, len(self.targets) + 1)
        return left + spacing * (slot + 1), top + ((slot % 2) * max(1, bottom - top))

    def update(self, delta_seconds: float) -> None:
        for target in self.targets:
            target.x += target.vx * delta_seconds
            target.y += target.vy * delta_seconds

            if target.x - target.radius <= 10 or target.x + target.radius >= self.width - 10:
                target.vx *= -1
                target.x = min(max(target.x, target.radius + 10), self.width - target.radius - 10)

            if target.y - target.radius <= self.play_top or target.y + target.radius >= self.play_bottom:
                target.vy *= -1
                target.y = min(
                    max(target.y, self.play_top + target.radius),
                    self.play_bottom - target.radius,
                )

    def target_at(self, point: Tuple[float, float]) -> Optional[LetterTarget]:
        matching = [target for target in self.targets if target.contains(point)]
        if not matching:
            return None
        return min(matching, key=lambda target: math.hypot(point[0] - target.x, point[1] - target.y))
