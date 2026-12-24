"""The animated SVG: what GitHub allows in it, and that it shows what the data says."""

import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parents[1] / "render"))
import svg

PATH = [[480 + 300 * np.cos(a), 330 + 90 * np.sin(a), 1 + 0.3 * np.sin(a)] for a in np.arange(48) / 48 * 2 * np.pi]
LAYOUT = {
    "width": 960, "height": 660, "blink": [300, 320, 560, 420], "tree": [457, 218], "crown": [457, 147], "crownR": 60,
    "tail": [600, 520], "today": [530, 490], "air": [270, 240], "centre": [450, 370],
    "rings": [PATH] * 3, "orbits": [PATH] * 3, "sprite": {"cube": 24, "sat": 44},
}  # fmt: skip
PIC = 'x="0" y="0" width="9" height="9" href="data:image/webp;base64,AA=="'
ART = {"base": PIC, "tree": PIC, "tail": PIC} | dict.fromkeys(("cube", "sat", "blink"), "data:image/webp;base64,AA==")


def build(repos=3, streaks5=2, last7=9, asleep=False):
    stats = {"streaks5": streaks5, "last7": last7, "asleep": asleep}
    art = {k: v for k, v in ART.items() if not (asleep and k == "blink")}
    return svg.build({"stats": stats, "repos": [{}] * repos, "years": [{"year": 2026}]}, LAYOUT, art)


class Build(unittest.TestCase):
    def test_is_valid_and_needs_nothing_from_outside(self):
        text = build()
        ET.fromstring(text)
        self.assertNotRegex(text, r"<script|<foreignObject|\son\w+=|@import")
        for link in re.findall(r'href="([^"]*)"|url\(([^)]*)\)', text):
            self.assertRegex("".join(link), r"^(#|data:image/webp;base64,)")

    def test_every_animation_has_its_key_frames(self):
        for asleep in (False, True):
            text = build(asleep=asleep)
            frames = set(re.findall(r"@keyframes (\w+)", text))
            used = set(re.findall(r"(?:animation:|infinite,)(\w+)", text))
            self.assertEqual(used - frames, set())

    def test_stands_still_for_reduced_motion(self):
        self.assertRegex(build(), r"prefers-reduced-motion:reduce\)\{\*\{animation-play-state:paused!important")

    def test_counts_follow_the_data(self):
        for repos, shown in ((0, 0), (2, 2), (5, 3)):
            self.assertEqual(build(repos=repos).count('href="#sat"'), 2 * shown)  # one behind, one in front
        for streaks, shown in ((0, 0), (3, 3), (40, 8)):
            self.assertEqual(build(streaks5=streaks).count('class="wing"'), shown)
        self.assertEqual(build(last7=0).count('class="ff"'), 0)

    def test_asleep_it_snores_and_does_not_blink(self):
        awake, asleep = build(), build(asleep=True)
        self.assertEqual((awake.count('class="blink"'), awake.count('class="z"')), (1, 0))
        self.assertEqual((asleep.count('class="blink"'), asleep.count('class="z"')), (0, 3))

    def test_an_orbiting_sprite_is_never_in_front_and_behind_at_once(self):
        css = svg.orbit("o", PATH)
        front = re.findall(r"([\d.]+)%\{opacity:(\d)", css.split("@keyframes of")[1].split("@keyframes")[0])
        back = re.findall(r"([\d.]+)%\{opacity:(\d)", css.split("@keyframes ob")[1])
        self.assertEqual([p for p, _ in front], [p for p, _ in back])
        self.assertTrue(all(f != b for (_, f), (_, b) in zip(front, back, strict=True)))


class Glow(unittest.TestCase):
    def test_keeps_the_picture_and_fades_out_before_the_edge(self):
        a = np.zeros((330, 480, 4), np.uint8)
        a[150:180, 220:260] = (60, 255, 120, 255)
        out = np.asarray(svg.glow(Image.fromarray(a, "RGBA")))
        self.assertTrue((out[150:180, 220:260, 3] >= 254).all())
        self.assertGreater(out[145, 240, 3], 20)
        self.assertEqual(max(out[0, :, 3].max(), out[-1, :, 3].max(), out[:, 0, 3].max(), out[:, -1, 3].max()), 0)


if __name__ == "__main__":
    unittest.main()
