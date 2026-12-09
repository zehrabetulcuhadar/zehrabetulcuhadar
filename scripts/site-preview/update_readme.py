"""Keeps the site preview block in README.md up to date.

    python3 scripts/site-preview/update_readme.py <old-images-dir> <new-images-dir>

1. If a new card looks almost the same as the old one (only twinkling stars moved),
   the old file is kept, so the bot does not commit a new image every day.
2. Writes the block between <!-- SITE:START --> and <!-- SITE:END -->. If the markers are
   missing (first run), adds a "My Website" section right above "My Learning Sky".
Image URLs carry ?v=<hash> so GitHub's image cache shows the new card at once.
"""
import hashlib
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageChops

SITE = "https://zehrabetulcuhadar.github.io/"
RAW = "https://raw.githubusercontent.com/zehrabetulcuhadar/zehrabetulcuhadar/main/site-preview"
CHANGED_SHARE = 0.015  # more than 1.5% of the (downscaled) card must differ to count as a real change

old_dir, new_dir = Path(sys.argv[1]), Path(sys.argv[2])


def changed(a: Path, b: Path) -> bool:
    if not a.exists():
        return True
    x = Image.open(a).convert("RGB").resize((320, 180))
    y = Image.open(b).convert("RGB").resize((320, 180))
    diff = ImageChops.difference(x, y).convert("L").point(lambda v: 255 if v > 28 else 0)
    share = diff.histogram()[255] / (320 * 180)
    print(f"{b.name}: {share:.2%} of the card changed")
    return share > CHANGED_SHARE


for theme in ("dark", "light"):
    name = f"preview-{theme}.png"
    if not changed(old_dir / name, new_dir / name):
        shutil.copyfile(old_dir / name, new_dir / name)
        print(f"{name}: kept the old card")

h = hashlib.sha1()
for theme in ("dark", "light"):
    h.update((new_dir / f"preview-{theme}.png").read_bytes())
v = h.hexdigest()[:8]

block = f"""<!-- SITE:START -->
<!-- Filled automatically by the site-preview workflow. Do not edit by hand. -->
<div align="center">

<a href="{SITE}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{RAW}/preview-dark.png?v={v}">
    <source media="(prefers-color-scheme: light)" srcset="{RAW}/preview-light.png?v={v}">
    <img src="{RAW}/preview-dark.png?v={v}" width="100%" alt="Preview of my personal site zehrabetulcuhadar.github.io on desktop and phone">
  </picture>
</a>

**[zehrabetulcuhadar.github.io →]({SITE})**

</div>
<!-- SITE:END -->"""

section = f"""## ✦ My Website

My personal site: who I am, my learning galaxy and what I'm building. Click the preview to visit.

{block}

---

"""

readme = Path("README.md")
text = readme.read_text(encoding="utf-8")
markers = re.compile(r"<!-- SITE:START -->.*?<!-- SITE:END -->", re.S)
if markers.search(text):
    new = markers.sub(lambda m: block, text, count=1)
else:
    anchor = re.search(r"^## .*My Learning Sky.*$", text, re.M) or re.search(r"^## .*Let's Connect.*$", text, re.M)
    if anchor:
        new = text[: anchor.start()] + section + text[anchor.start():]
    else:
        new = text.rstrip() + "\n\n---\n\n" + section
if new != text:
    readme.write_text(new, encoding="utf-8")
    print("README site preview updated")
else:
    print("README site preview already up to date")
