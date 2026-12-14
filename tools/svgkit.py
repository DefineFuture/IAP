"""Small SVG helper for the diagrams of the specifications (cards with wrapped text, arrows).

Text is wrapped by an estimated width; a card whose text does not fit raises an error instead of overflowing.
"""
from __future__ import annotations

import sys
from pathlib import Path
from xml.sax.saxutils import escape

FONT = "'Noto Sans CJK SC','PingFang SC','Microsoft YaHei','Segoe UI',Helvetica,Arial,sans-serif"
MONO = "Consolas,'Courier New',monospace"
INK, SUB, MUTE = "#1F2937", "#4B5563", "#9CA3AF"
W = 1200
C = {  # stroke, tint
    "blue": ("#1D4ED8", "#DBEAFE"),
    "teal": ("#0F766E", "#CCFBF1"),
    "green": ("#15803D", "#DCFCE7"),
    "orange": ("#C2410C", "#FFEDD5"),
    "amber": ("#B45309", "#FEF3C7"),
    "gray": ("#6B7280", "#F3F4F6"),
}
FULL = set("，。：；、？！（）“”《》—…·｜")
NO_START = set("，。：；、？！）”》…")


def tw(s: str, size: float) -> float:
    return sum(size if (ord(ch) > 0x2E7F or ch in FULL) else size * 0.56 for ch in s)


def tokens(s: str) -> list[str]:
    out, cur = [], ""
    for ch in s:
        if ch.isascii() and (ch.isalnum() or ch in "._-+/%"):
            cur += ch
        else:
            if cur:
                out.append(cur)
                cur = ""
            out.append(ch)
    if cur:
        out.append(cur)
    return out


def wrap(s: str, maxw: float, size: float) -> list[str]:
    if "|" in s:  # "|" forces a line break
        return [ln for part in s.split("|") for ln in wrap(part, maxw, size)]
    lines, cur = [], ""
    for t in tokens(s):
        if cur and tw(cur + t, size) > maxw and t not in NO_START and t != " ":
            lines.append(cur.rstrip())
            cur = t.lstrip()
        else:
            cur += t
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


class Svg:
    def __init__(self, name: str, h: int, title: str, sub: str = "") -> None:
        self.name, self.h, self.title = name, h, title
        self.b: list[str] = []
        self.text(40, 40, title, size=22, bold=True)
        if sub:
            self.text(40, 66, sub, size=14, fill=SUB)

    def rect(self, x, y, w, h, fill="#FFFFFF", stroke="none", sw=0.0, rx=12, dash=None) -> None:
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                      f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, size=14.0, fill=INK, anchor="start", bold=False, mono=False) -> None:
        self.b.append(f'<text x="{x}" y="{y}" font-family="{MONO if mono else FONT}" font-size="{size}" '
                      f'fill="{fill}" text-anchor="{anchor}" font-weight="{"bold" if bold else "normal"}">'
                      f'{escape(s)}</text>')

    def para(self, x, y, s, maxw, size=14.0, lh=None, fill=INK, anchor="start", bold=False, mono=False) -> float:
        """Draw wrapped text; y is the first baseline. Returns the baseline after the last line."""
        lh = lh or size * 1.5
        for ln in wrap(s, maxw, size):
            self.text(x, y, ln, size=size, fill=fill, anchor=anchor, bold=bold, mono=mono)
            y += lh
        return y

    def arrow(self, x1, y1, x2, y2, color="gray", sw=2.0, dash=None) -> None:
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.b.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{C[color][0]}" '
                      f'stroke-width="{sw}"{d} marker-end="url(#arr-{color})"/>')

    def path(self, d, color="gray", sw=2.0, dash=None, arrow=True) -> None:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        me = f' marker-end="url(#arr-{color})"' if arrow else ""
        self.b.append(f'<path d="{d}" fill="none" stroke="{C[color][0]}" stroke-width="{sw}"{da}{me}/>')

    def card(self, x, y, w, h, head, body, scheme, *, big="", head_h=44, head_size=17.0, body_size=14.0,
             align="middle", emph=False, dash=None, pad=16, tag="", gap=6.0, mono_head=False) -> None:
        """A card with a tinted header band. body: list of str or (str, {"mono"/"fill"/"bold"/"size"})."""
        stroke, tint = C[scheme]
        self.rect(x, y, w, h, stroke=stroke, sw=3 if emph else 2, dash=dash)
        self.b.append(f'<path d="M{x + 1.5},{y + head_h} V{y + 13} a11.5,11.5 0 0 1 11.5,-11.5 H{x + w - 13} '
                      f'a11.5,11.5 0 0 1 11.5,11.5 V{y + head_h} z" fill="{tint}"/>')
        if tw(head, head_size) > w - 2 * pad:
            raise ValueError(f"{self.name}: head too wide: {head}")
        self.text(x + w / 2, y + head_h / 2 + head_size * 0.36, head, size=head_size, fill=stroke,
                  anchor="middle", bold=True, mono=mono_head)
        if tag:
            tw_ = tw(tag, 12) + 16
            self.rect(x + w - tw_ - 10, y - 12, tw_, 24, fill=stroke, rx=12)
            self.text(x + w - 10 - tw_ / 2, y + 4.5, tag, size=12, fill="#FFFFFF", anchor="middle", bold=True)
        yy = y + head_h + pad
        if big:
            yy += 22
            self.text(x + w / 2, yy, big, size=22, fill=stroke, anchor="middle", bold=True)
            yy += 14
        tx = x + w / 2 if align == "middle" else x + pad
        for item in body:
            s, o = (item, {}) if isinstance(item, str) else item
            size = o.get("size", body_size)
            yy += size
            yy = self.para(tx, yy, s, w - 2 * pad, size=size, lh=size * 1.5, fill=o.get("fill", INK),
                           anchor="middle" if align == "middle" else "start", bold=o.get("bold", False),
                           mono=o.get("mono", False)) - size + gap
        if yy > y + h - 4:
            raise ValueError(f"{self.name}: text overflows card '{head}' by {yy - (y + h - 4):.0f}px")

    def foot(self, s, y=None, fill=MUTE) -> None:
        y = y or self.h - 22
        lines = wrap(s, W - 80, 13.5)
        for i, ln in enumerate(lines):
            self.text(W / 2, y + i * 20, ln, size=13.5, fill=fill, anchor="middle")

    def render(self) -> str:
        markers = "".join(
            f'<marker id="arr-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{v[0]}"/></marker>'
            for k, v in C.items())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.h}" width="{W}" '
                f'height="{self.h}" role="img" aria-label="{escape(self.title)}">\n'
                f'<title>{escape(self.title)}</title>\n<defs>{markers}</defs>\n'
                f'<rect width="{W}" height="{self.h}" fill="#FFFFFF"/>\n' + "\n".join(self.b) + "\n</svg>\n")


def chips(g: Svg, x, y, w, items, scheme="teal", per_row=3, ch=26, gap=8) -> None:
    cw = (w - (per_row - 1) * gap) / per_row
    for i, it in enumerate(items):
        cx = x + (i % per_row) * (cw + gap)
        cy = y + (i // per_row) * (ch + gap)
        g.rect(cx, cy, cw, ch, fill=C[scheme][1], rx=13)
        g.text(cx + cw / 2, cy + ch / 2 + 4.5, it, size=12.5, fill=C[scheme][0], anchor="middle", mono=True, bold=True)


