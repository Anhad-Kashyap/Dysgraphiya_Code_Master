import unittest

from games.letter_blaster_core import LetterBlasterCore


class LetterBlasterCoreTests(unittest.TestCase):
    def test_round_contains_every_requested_letter(self):
        core = LetterBlasterCore(1000, 700, seed=7)
        targets = core.start_round(["b", "d", "p", "q"])
        self.assertEqual([target.letter for target in targets], ["b", "d", "p", "q"])

    def test_targets_do_not_overlap(self):
        core = LetterBlasterCore(1000, 700, seed=9)
        targets = core.start_round(["b", "d", "p", "q"])
        for index, target in enumerate(targets):
            for other in targets[index + 1:]:
                distance_squared = (target.x - other.x) ** 2 + (target.y - other.y) ** 2
                minimum = target.radius + other.radius + 30
                self.assertGreaterEqual(distance_squared, minimum ** 2)

    def test_hit_testing(self):
        core = LetterBlasterCore(1000, 700, seed=3)
        target = core.start_round(["d"])[0]
        self.assertEqual(core.target_at((target.x, target.y)).letter, "d")
        self.assertIsNone(core.target_at((0, 0)))

    def test_targets_bounce_inside_play_area(self):
        core = LetterBlasterCore(1000, 700, seed=2)
        target = core.start_round(["b"])[0]
        target.x = target.radius + 9
        target.vx = -60
        core.update(0.1)
        self.assertGreater(target.vx, 0)
        self.assertGreaterEqual(target.x, target.radius + 10)


if __name__ == "__main__":
    unittest.main()

