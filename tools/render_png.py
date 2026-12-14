"""Render every *.svg in a folder to a 2x PNG with headless Edge or Chrome.

Usage: python render_png.py <images_dir> <work_dir>
The browser writes into <work_dir> (an ASCII-only path); the PNGs are then moved next to the SVGs.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]

if __name__ == "__main__":
    images, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    browser = next(b for b in BROWSERS if Path(b).exists())
    for svg in sorted(images.glob("*.svg")):
        head = svg.read_text(encoding="utf-8")[:400]
        w, h = (int(v) for v in re.search(r'width="(\d+)" height="(\d+)"', head).groups())
        src = work / "in.svg"
        shutil.copyfile(svg, src)
        out = work / "out.png"
        out.unlink(missing_ok=True)
        subprocess.run(
            [browser, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
             f"--window-size={w},{h}", f"--user-data-dir={work / 'profile'}", f"--screenshot={out}", src.as_uri()],
            check=True, capture_output=True, timeout=120)
        for _ in range(100):  # the launcher can return before the browser has written the file
            if out.exists() and out.stat().st_size > 0:
                break
            time.sleep(0.2)
        else:
            raise SystemExit(f"no screenshot for {svg.name}")
        time.sleep(0.3)
        shutil.move(out, svg.with_suffix(".png"))
        print(svg.with_suffix(".png").name, f"{w * 2}x{h * 2}")
