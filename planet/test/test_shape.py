"""The planet's shape, its camera and the days on the collar (no Blender needed)."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "render"))
import shape


def planet(today, years):
    """years: {year: {day index: level}}; every year ends on its last day or on today."""
    out = []
    for y, busy in years.items():
        end = min(np.datetime64(today), np.datetime64(f"{y}-12-31"))
        n = int((end - np.datetime64(f"{y}-01-01")).astype(int)) + 1
        out.append({"year": y, "days": [[busy.get(i, 0) * 3, busy.get(i, 0)] for i in range(n)]})
    return {"today": today, "years": out}


class Collar(unittest.TestCase):
    def test_every_day_of_53_weeks_once_with_today_in_the_newest_week(self):
        days = shape.recent_days(planet("2026-12-23", {2025: {}, 2026: {356: 4}}))  # a Wednesday
        self.assertEqual(len(days), 53 * 7)
        self.assertEqual(len({(wd, wb) for wd, wb, *_ in days}), 53 * 7)
        self.assertEqual([d for d in days if d[3]], [(3, 0, 4, True)])

    def test_january_still_shows_december(self):
        days = shape.recent_days(planet("2026-01-02", {2025: {364: 3, 363: 1}, 2026: {0: 2}}))  # a Friday
        self.assertEqual({(wd, wb): lv for wd, wb, lv, _ in days if lv}, {(3, 0): 3, (2, 0): 1, (4, 0): 2})

    def test_the_rest_of_this_week_is_empty(self):
        days = shape.recent_days(planet("2026-12-21", {2026: dict.fromkeys(range(365), 4)}))  # a Monday
        self.assertEqual([lv for wd, wb, lv, _ in days if wb == 0], [4, 4, 0, 0, 0, 0, 0])


class Frame(unittest.TestCase):
    def setUp(self):
        self.angles = -np.arange(48) / 48 * shape.TAU
        self.far = np.linalg.norm(shape.CAM)

    def test_satellites_stay_whole_inside_the_picture(self):
        for orbit in shape.SATELLITES:
            x, y, s = np.array(shape.orbit_path(*orbit, self.angles, self.far)).T
            r = 42 * s**1.6
            self.assertGreater(min((x - r).min(), (y - r).min()), 0)
            self.assertLess((x + r).max(), shape.W)
            self.assertLess((y + r).max(), shape.H)

    def test_satellites_never_cross_the_face(self):
        mouth = shape.project(shape.headify(shape.ll([-0.1], [0.0])))[0][1]
        left, right = (shape.project(shape.headify(shape.ll([0.0], [lon])))[0][0] for lon in (-0.8, 0.8))
        for orbit in shape.SATELLITES:
            x, y, s = np.array(shape.orbit_path(*orbit, self.angles, self.far)).T
            front = (s > 1) & (x > left) & (x < right)
            self.assertTrue(front.any())
            self.assertGreater((y - 20 * s**1.6)[front].min(), mouth)

    def test_rings_fit(self):
        for radius in shape.RINGS:
            p = shape.project(shape.ring_point(radius, self.angles))
            self.assertTrue(((p[:, :2] > 20) & (p[:, :2] < [shape.W - 20, shape.H - 20])).all())


if __name__ == "__main__":
    unittest.main()
