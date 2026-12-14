"""Put the page images of each rendered document on contact sheets, eight pages to a sheet.

Usage: python contact_sheets.py <work folder made by check_pages.ps1>
"""
import math
import sys
from pathlib import Path

from PIL import Image

work = Path(sys.argv[1])
for folder in sorted(p for p in work.iterdir() if p.is_dir()):
    pages = sorted(folder.glob("p*.png"))
    for k in range(0, len(pages), 8):
        ims = [Image.open(f).convert("RGB") for f in pages[k:k + 8]]
        w, h = ims[0].size
        tw, th = w // 2, h // 2
        cols, rows = 4, math.ceil(len(ims) / 4)
        sheet = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * th + (rows + 1) * 8), (120, 120, 120))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((tw, th)), (8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + 8)))
        sheet.save(work / f"{folder.name}-sheet{k // 8 + 1}.png")
    print(folder.name, len(pages), "pages")
