"""Models and renders small planets in Blender: the tree must fit the picture in any year (about half a minute)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parents[1] / "render"))
import draw


def year(days, asleep=False):
    today = str(np.datetime64("2026-01-01") + np.timedelta64(len(days) - 1, "D"))
    return {"today": today, "stats": {"asleep": asleep}, "repos": [], "years": [{"year": 2026, "days": days}]}


def render(planet, only):
    with tempfile.TemporaryDirectory() as d:
        Path(d, "p.json").write_text(json.dumps(planet))
        draw.main(
            [
                "--data",
                f"{d}/p.json",
                "--out",
                d,
                "--scale",
                "0.5",
                "--samples",
                "2",
                "--quality",
                "0.05",
                "--only",
                only,
            ]
        )
        alpha = {f.stem: np.asarray(Image.open(f).convert("RGBA"))[..., 3] for f in Path(d).glob("*.png")}
        return alpha, json.loads(Path(d, "layout.json").read_text())


class Draw(unittest.TestCase):
    def whole(self, a):
        self.assertGreater(a.max(), 200, "nothing drawn")
        self.assertEqual(max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()), 0, "cut off at the edge")

    def test_new_year_day_without_a_single_commit(self):
        alpha, _ = render(year([[0, 0]]), "tree")
        self.whole(alpha["tree"])

    def test_a_commit_every_day_of_the_year(self):
        alpha, lay = render(year([[20, 4]] * 365), "base,tree,tail")
        for name in ("base", "tree", "tail"):
            self.whole(alpha[name])
        self.assertLess(lay["crown"][1], lay["tree"][1])

    def test_no_blink_while_asleep(self):
        alpha, _ = render(year([[5, 2]] * 3 + [[0, 0]] * 4, asleep=True), "blink,cube")
        self.assertEqual(set(alpha), {"cube"})


if __name__ == "__main__":
    unittest.main()
