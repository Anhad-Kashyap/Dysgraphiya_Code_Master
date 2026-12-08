#!/usr/bin/env python3
"""Letter Blaster: visual letter discrimination using webcam or mouse input."""

import argparse
import json
import os
import random
import sys
import time
from typing import Dict, List, Optional, Tuple

import cv2
import pygame

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from games.letter_blaster_core import LetterBlasterCore
from utils.data_collector import DisgraphiaDataCollector
from utils.session_style import with_music, session_color
from utils.hand_pointer import HandPointerTracker, PointerSample
from utils.ui_theme import PygameThemeHelper


class LetterBlasterGame:
    WIDTH = 1000
    HEIGHT = 700
    PLAY_TOP = 155
    PLAY_BOTTOM = 610

    def __init__(self, user_id: str = None, input_mode: str = None, rounds: int = None):
        config_path = os.path.join(PROJECT_ROOT, "config.json")
        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                config = json.load(config_file).get("game4_letter_blaster", {})
        except (OSError, ValueError):
            config = {}

        self.user_id = user_id
        self.input_mode = input_mode or config.get("input_mode", "auto")
        self.round_count = max(4, rounds or int(config.get("rounds", 12)))
        self.letters = list(config.get("letters", ["b", "d", "p", "q"]))
        self.maximum_attempts = int(config.get("maximum_attempts", 3))
        self.target_radius = int(config.get("target_radius", 52))
        self.speed_range = (
            float(config.get("target_speed_min", 45)),
            float(config.get("target_speed_max", 85)),
        )
        self.pinch_on_ratio = float(config.get("pinch_on_ratio", 0.34))
        self.pinch_off_ratio = float(config.get("pinch_off_ratio", 0.46))
        self.round_targets = [self.letters[i % len(self.letters)] for i in range(self.round_count)]
        random.shuffle(self.round_targets)

        self.collector = DisgraphiaDataCollector(user_id=user_id)
        self.core = LetterBlasterCore(self.WIDTH, self.HEIGHT, self.PLAY_TOP, self.PLAY_BOTTOM)
        self.camera = None
        self.hand_tracker = None
        self.camera_enabled = False

        self.state = "instructions"
        self.round_index = -1
        self.target_letter = ""
        self.round_started_at = 0.0
        self.attempts = 0
        self.first_hovered: Optional[str] = None
        self.feedback = ""
        self.feedback_color = (255, 255, 255)
        self.feedback_until = 0.0
        self.pending_advance = False
        self.shots: List[Dict] = []
        self.round_results: List[Dict] = []
        self.explosions: List[Dict] = []
        self.pointer = (self.WIDTH // 2, self.HEIGHT // 2)
        self.pointer_source = "mouse"
        self.tracking_lost_since: Optional[float] = None
        self.tracking_lost_seconds = 0.0

    def _initialize_camera(self) -> None:
        if self.input_mode == "mouse":
            return
        camera = cv2.VideoCapture(0)
        if not camera.isOpened():
            camera.release()
            if self.input_mode == "webcam":
                raise RuntimeError("Could not open webcam")
            return
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        camera.set(cv2.CAP_PROP_FPS, 30)
        self.camera = camera
        self.hand_tracker = HandPointerTracker(
            self.WIDTH,
            self.HEIGHT,
            pinch_on=self.pinch_on_ratio,
            pinch_off=self.pinch_off_ratio,
        )
        self.camera_enabled = True
        self.pointer_source = "webcam"

    def _start_round(self) -> None:
        self.round_index += 1
        if self.round_index >= self.round_count:
            self.state = "summary"
            return
        self.target_letter = self.round_targets[self.round_index]
        self.core.start_round(
            self.letters,
            speed_range=self.speed_range,
            target_radius=self.target_radius,
        )
        self.round_started_at = time.time()
        self.attempts = 0
        self.first_hovered = None
        self.feedback = ""
        self.pending_advance = False
        self.collector.log_game4_event("round_started", {
            "round_number": self.round_index + 1,
            "level": "letter_hunt",
            "target": self.target_letter,
            "choices": self.letters,
            "input_source": self.pointer_source,
        })

    def _read_webcam_pointer(self) -> Optional[PointerSample]:
        if not self.camera_enabled:
            return None
        ok, frame = self.camera.read()
        if not ok:
            return None
        frame = cv2.flip(frame, 1)
        return self.hand_tracker.process(frame)

    def _update_tracking_loss(self, tracked: bool, now: float) -> None:
        if tracked:
            if self.tracking_lost_since is not None:
                self.tracking_lost_seconds += now - self.tracking_lost_since
                self.tracking_lost_since = None
        elif self.tracking_lost_since is None:
            self.tracking_lost_since = now

    def _shoot(self, position: Tuple[int, int], source: str, pinch_ratio: Optional[float] = None) -> None:
        if self.state != "playing" or self.pending_advance:
            return
        now = time.time()
        selected_target = self.core.target_at(position)
        selected = selected_target.letter if selected_target else None
        correct = selected == self.target_letter
        self.attempts += 1

        event = {
            "round_number": self.round_index + 1,
            "level": "letter_hunt",
            "target": self.target_letter,
            "selected": selected,
            "correct": correct,
            "attempt_number": self.attempts,
            "reaction_time_seconds": now - self.round_started_at,
            "first_hovered": self.first_hovered,
            "pointer": [int(position[0]), int(position[1])],
            "input_source": source,
        }
        if pinch_ratio is not None:
            event["pinch_ratio"] = pinch_ratio
        self.shots.append(event)
        self.collector.log_game4_event("shot", event)

        if selected_target:
            self.explosions.append({
                "x": selected_target.x,
                "y": selected_target.y,
                "started": now,
                "correct": correct,
            })

        if correct:
            self.feedback = "Great shot!"
            self.feedback_color = (46, 204, 113)
            self._finish_round(True, now)
        elif self.attempts >= self.maximum_attempts:
            self.feedback = f"The answer was {self.target_letter.upper()}"
            self.feedback_color = (241, 196, 15)
            self._finish_round(False, now)
        else:
            self.feedback = "Try again"
            self.feedback_color = (231, 76, 60)
            self.feedback_until = now + 0.55

    def _finish_round(self, solved: bool, now: float) -> None:
        result = {
            "round_number": self.round_index + 1,
            "level": "letter_hunt",
            "target": self.target_letter,
            "solved": solved,
            "attempts": self.attempts,
            "first_attempt_correct": solved and self.attempts == 1,
            "completion_time_seconds": now - self.round_started_at,
            "first_hovered": self.first_hovered,
        }
        self.round_results.append(result)
        self.collector.log_game4_event("round_completed", result)
        self.feedback_until = now + 0.9
        self.pending_advance = True

    def _draw_target(self, screen, target, hovered: bool) -> None:
        center = (int(target.x), int(target.y))
        fill = (255, 244, 214) if hovered else (240, 247, 255)
        border = (52, 152, 219) if hovered else (70, 90, 120)
        pygame.draw.circle(screen, fill, center, target.radius)
        pygame.draw.circle(screen, border, center, target.radius, 5)
        font = pygame.font.SysFont("Segoe UI", 64, bold=True)
        text = font.render(target.letter, True, (30, 45, 65))
        screen.blit(text, text.get_rect(center=center))

    def _draw_crosshair(self, screen) -> None:
        x, y = self.pointer
        color = (231, 76, 60) if self.pointer_source == "webcam" else (52, 152, 219)
        pygame.draw.circle(screen, color, (x, y), 18, 3)
        pygame.draw.line(screen, color, (x - 26, y), (x + 26, y), 3)
        pygame.draw.line(screen, color, (x, y - 26), (x, y + 26), 3)

    def _draw_explosions(self, screen, now: float) -> None:
        active = []
        for explosion in self.explosions:
            age = now - explosion["started"]
            if age > 0.45:
                continue
            active.append(explosion)
            radius = int(20 + age * 150)
            color = (46, 204, 113) if explosion["correct"] else (231, 76, 60)
            pygame.draw.circle(screen, color, (int(explosion["x"]), int(explosion["y"])), radius, 6)
        self.explosions = active

    def _draw_instructions(self, screen) -> None:
        title = PygameThemeHelper.get_font("title").render("Letter Blaster", True, (31, 78, 121))
        screen.blit(title, title.get_rect(center=(self.WIDTH // 2, 130)))
        lines = [
            "Point at the requested letter.",
            "Touch your thumb and index finger to shoot.",
            "You can also aim and click with the mouse.",
            "Press SPACE to begin  •  ESC to exit",
        ]
        font = PygameThemeHelper.get_font("large")
        for index, line in enumerate(lines):
            text = font.render(line, True, (45, 55, 70))
            screen.blit(text, text.get_rect(center=(self.WIDTH // 2, 250 + index * 65)))
        mode = "Webcam + mouse fallback" if self.camera_enabled else "Mouse mode (webcam unavailable)"
        mode_text = PygameThemeHelper.get_font("normal").render(mode, True, (100, 110, 125))
        screen.blit(mode_text, mode_text.get_rect(center=(self.WIDTH // 2, 570)))

    def _draw_playing(self, screen, now: float) -> None:
        prompt_font = PygameThemeHelper.get_font("title")
        prompt = prompt_font.render(f"Shoot the letter {self.target_letter.upper()}!", True, (31, 78, 121))
        screen.blit(prompt, prompt.get_rect(center=(self.WIDTH // 2, 55)))

        progress = PygameThemeHelper.get_font("normal").render(
            f"Round {self.round_index + 1}/{self.round_count}    Attempts {self.attempts}/{self.maximum_attempts}",
            True,
            (80, 90, 105),
        )
        screen.blit(progress, progress.get_rect(center=(self.WIDTH // 2, 105)))

        hovered_target = self.core.target_at(self.pointer)
        for target in self.core.targets:
            self._draw_target(screen, target, target is hovered_target)
        self._draw_explosions(screen, now)
        self._draw_crosshair(screen)

        if self.feedback and now <= self.feedback_until:
            feedback = PygameThemeHelper.get_font("large").render(self.feedback, True, self.feedback_color)
            screen.blit(feedback, feedback.get_rect(center=(self.WIDTH // 2, 655)))

        tracking = "Webcam tracking" if self.pointer_source == "webcam" else "Mouse control"
        status = PygameThemeHelper.get_font("small").render(tracking, True, (100, 110, 125))
        screen.blit(status, (20, 665))

    def _draw_summary(self, screen) -> None:
        solved = sum(1 for result in self.round_results if result["solved"])
        first_try = sum(1 for result in self.round_results if result["first_attempt_correct"])
        average_time = (
            sum(result["completion_time_seconds"] for result in self.round_results) / len(self.round_results)
            if self.round_results else 0.0
        )
        title = PygameThemeHelper.get_font("title").render("Letter Hunt Complete!", True, (31, 78, 121))
        screen.blit(title, title.get_rect(center=(self.WIDTH // 2, 150)))
        lines = [
            f"Letters solved: {solved}/{self.round_count}",
            f"Correct on first try: {first_try}/{self.round_count}",
            f"Average response time: {average_time:.2f} seconds",
            "Press ESC to return to the main application",
        ]
        font = PygameThemeHelper.get_font("large")
        for index, line in enumerate(lines):
            text = font.render(line, True, (45, 55, 70))
            screen.blit(text, text.get_rect(center=(self.WIDTH // 2, 275 + index * 70)))

    def _log_session_complete(self) -> None:
        if self.tracking_lost_since is not None:
            self.tracking_lost_seconds += time.time() - self.tracking_lost_since
            self.tracking_lost_since = None
        solved = sum(1 for result in self.round_results if result["solved"])
        first_try = sum(1 for result in self.round_results if result["first_attempt_correct"])
        metrics = {
            "rounds_completed": len(self.round_results),
            "rounds_solved": solved,
            "first_attempt_correct": first_try,
            "total_shots": len(self.shots),
            "tracking_lost_seconds": self.tracking_lost_seconds,
            "input_source": self.pointer_source,
        }
        self.collector.log_game4_event("session_complete", {"session_metrics": metrics})

    @with_music(4)
    def run(self) -> None:
        pygame.init()
        screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("Letter Blaster - Letter Hunt")
        clock = pygame.time.Clock()
        self._initialize_camera()
        running = True

        try:
            while running:
                delta_seconds = clock.tick(60) / 1000.0
                now = time.time()
                mouse_shot = False

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            running = False
                        elif event.key == pygame.K_m:
                            self.music.toggle()
                        elif event.key == pygame.K_SPACE and self.state == "instructions":
                            self.state = "playing"
                            self.round_index = -1
                            self._start_round()
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mouse_shot = True

                sample = self._read_webcam_pointer()
                if sample:
                    self.pointer = (sample.x, sample.y)
                    self.pointer_source = "webcam"
                    self._update_tracking_loss(True, now)
                    if sample.trigger_pressed:
                        self._shoot(self.pointer, "webcam", sample.pinch_ratio)
                else:
                    self.pointer = pygame.mouse.get_pos()
                    self.pointer_source = "mouse"
                    self._update_tracking_loss(not self.camera_enabled, now)

                if mouse_shot:
                    self.pointer = pygame.mouse.get_pos()
                    self._shoot(self.pointer, "mouse")

                if self.state == "playing":
                    self.core.update(delta_seconds)
                    hovered = self.core.target_at(self.pointer)
                    if hovered and self.first_hovered is None:
                        self.first_hovered = hovered.letter
                    if self.pending_advance and now >= self.feedback_until:
                        self._start_round()

                screen.fill(session_color(3))
                if self.state == "instructions":
                    self._draw_instructions(screen)
                elif self.state == "playing":
                    self._draw_playing(screen, now)
                else:
                    self._draw_summary(screen)
                music_label = PygameThemeHelper.get_font("small").render(self.music.label, True, session_color(2))
                screen.blit(music_label, (self.WIDTH - music_label.get_width() - 20, self.HEIGHT - 24))
                pygame.display.flip()
        finally:
            self._log_session_complete()
            self.collector.save_session_data()
            if self.hand_tracker:
                self.hand_tracker.close()
            if self.camera:
                self.camera.release()
            pygame.quit()


def main():
    parser = argparse.ArgumentParser(description="Letter Blaster visual discrimination game")
    parser.add_argument("--user_id", type=str, help="User ID for data collection")
    parser.add_argument("--input_mode", choices=["auto", "webcam", "mouse"], default=None)
    parser.add_argument("--rounds", type=int, default=None)
    args = parser.parse_args()
    game = LetterBlasterGame(args.user_id, args.input_mode, args.rounds)
    game.run()


if __name__ == "__main__":
    main()
