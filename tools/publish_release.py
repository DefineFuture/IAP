"""Build the reading copies of the specifications: Markdown, PDF and Word.

Usage: python tools/publish_release.py specs release <ascii work folder>
       python tools/publish_release.py specs/en release/en <ascii work folder> en
Needs: mistune, python-docx, Pillow; Microsoft Edge or Chrome for the PDFs.

  <output>/md    cleaned Markdown (draft notes removed) with an images/ folder beside it
  <output>/pdf   one PDF per document, printed by the browser from HTML
  <output>/word  one .docx per document, built with python-docx (pictures embedded)
Each format also gets one combined volume with a cover and a table of contents.
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import mistune
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

DOCS = [  # source file under specs/, output name
    ("IAP.md", "IAP-总纲"),
    ("IA-1.md", "IA-1-术语分类与标识"),
    ("IAP-1.md", "IAP-1-证据记录数据模型"),
    ("IAP-2.md", "IAP-2-签名与证明封装"),
    ("IAP-3.md", "IAP-3-发现与传输"),
    ("IAP-5.md", "IAP-5-使用方处理模型"),
    ("IAP-6.md", "IAP-6-检查项目录"),
    ("IAP-7.md", "IAP-7-回应更正与披露"),
    ("IAP-4.md", "IAP-4-一致性与测试"),
    ("IAP-0.md", "IAP-0-治理与流程"),
]
VOLUME = "IAP-0.1-draft-第一版公开草案-待审阅稿-全文"
VOLUME_TITLE = "IAP 智能接入协议"
VOLUME_SUB = "第一版公开草案（0.1-draft）· 待审阅稿"
VOLUME_NOTE = "南京定义未来科技有限公司 · 2026 年 11 月 30 日 · 经版权方批准后公开"
STATUS = "IAP 是 CapaLens 项目提出的草案，不是已获采纳的标准，也不是 MCP 的组成部分。"
FIGURE, CONTENTS, HTML_LANG = "图：", "目录", "zh-CN"
EN = {
    "DOCS": [("IAP.md", "IAP-Overview"), ("IA-1.md", "IA-1-Terms-Classification-Identification"),
             ("IAP-1.md", "IAP-1-Evidence-Record"), ("IAP-2.md", "IAP-2-Signing-and-Envelope"),
             ("IAP-3.md", "IAP-3-Discovery-and-Transport"), ("IAP-5.md", "IAP-5-Consumer-Processing"),
             ("IAP-6.md", "IAP-6-Check-Catalogues"), ("IAP-7.md", "IAP-7-Responses-Corrections-Disclosure"),
             ("IAP-4.md", "IAP-4-Conformance-and-Testing"), ("IAP-0.md", "IAP-0-Governance-and-Process")],
    "VOLUME": "IAP-0.1-draft-first-public-draft-review-copy",
    "VOLUME_TITLE": "IAP — Intelligent Access Protocol",
    "VOLUME_SUB": "First public draft (0.1-draft) · review copy",
    "VOLUME_NOTE": "Nanjing Define Future Technology Co., Ltd. · 30 November 2026 · public once the copyright holder approves",
    "STATUS": "IAP is a draft proposed by the CapaLens project. It is not an adopted standard and not part of MCP. "
              "Translation of the Chinese text, which governs for now.",
    "FIGURE": "Figure: ", "CONTENTS": "Contents", "HTML_LANG": "en",
}
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]
CJK, LATIN, MONO = "Microsoft YaHei", "Segoe UI", "Consolas"
INK, SUB, BLUE = RGBColor(0x1F, 0x29, 0x37), RGBColor(0x4B, 0x55, 0x63), RGBColor(0x1D, 0x4E, 0xD8)
TEXT_W = Cm(16.6)  # A4 with 2.2 cm side margins

CSS = """
@page { size: A4; margin: 20mm 18mm 20mm 18mm; @bottom-center { content: counter(page); font-size: 9pt; color: #6B7280; } }
* { box-sizing: border-box; }
body { font-family: "Segoe UI","Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif; color: #1F2937;
       font-size: 10.5pt; line-height: 1.75; margin: 0; }
h1 { font-size: 21pt; line-height: 1.35; margin: 0 0 10pt; }
h2 { font-size: 14.5pt; margin: 22pt 0 8pt; padding-left: 8pt; border-left: 4px solid #1D4ED8; break-after: avoid; }
h3 { font-size: 12pt; margin: 16pt 0 6pt; break-after: avoid; }
p { margin: 7pt 0; orphans: 2; widows: 2; }
figure { margin: 12pt 0 14pt; text-align: center; break-inside: avoid; }
figure img { width: 100%; height: auto; border: 1px solid #E5E7EB; border-radius: 4px; }
figcaption { font-size: 9pt; color: #6B7280; margin-top: 3pt; }
pre { background: #F3F4F6; border: 1px solid #E5E7EB; border-radius: 4px; padding: 8pt 10pt; font-size: 8.6pt;
      line-height: 1.5; white-space: pre-wrap; overflow-wrap: anywhere; break-inside: avoid; }
code { font-family: Consolas,"Courier New",monospace; font-size: 0.92em; background: #F3F4F6; padding: 0 3px; border-radius: 3px; }
pre code { background: none; padding: 0; font-size: 1em; }
table { border-collapse: collapse; width: 100%; font-size: 9.4pt; line-height: 1.55; margin: 9pt 0; }
th, td { border: 1px solid #D1D5DB; padding: 4pt 6pt; text-align: left; vertical-align: top; overflow-wrap: anywhere; }
th { background: #F1F5F9; }
th:first-child, td:first-child { min-width: 4.6em; }
p:has(+ figure), p:has(+ table), p:has(+ pre), p:has(+ ul), p:has(+ ol) { break-after: avoid; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
blockquote { border-left: 4px solid #9CA3AF; margin: 9pt 0; padding: 2pt 12pt; color: #4B5563; background: #F9FAFB; }
hr { border: 0; border-top: 1px solid #E5E7EB; margin: 18pt 0; }
a { color: #1D4ED8; text-decoration: none; }
ul, ol { margin: 6pt 0; padding-left: 20pt; }
li { margin: 2pt 0; }
.cover { text-align: center; padding-top: 80mm; break-after: page; }
.cover h1 { font-size: 26pt; }
.cover .sub { font-size: 14pt; margin: 6pt 0 26pt; }
.cover .note { color: #6B7280; font-size: 10pt; }
.toc { break-after: page; }
.toc h2 { border: 0; padding: 0; }
.toc ol { line-height: 2.1; }
article { break-before: page; }
article:first-of-type { break-before: auto; }
"""


def clean(md: str) -> str:
    """Drop the draft notes (HTML comments) and leading blank lines."""
    return re.sub(r"<!--.*?-->\s*", "", md, flags=re.S).lstrip()


def title_of(md: str) -> str:
    return re.search(r"^# (.+)$", md, flags=re.M).group(1).strip()


def images_in(md: str) -> list[str]:
    return re.findall(r"!\[[^\]]*\]\(images/([^)]+)\)", md)


# --------------------------------------------------------------------------- HTML and PDF
to_html = mistune.create_markdown(plugins=["table"], escape=False)


def body_html(md: str, images: Path) -> str:
    out = to_html(md)

    def figure(m: re.Match) -> str:
        alt, src = m.group(2), m.group(1)
        uri = (images / Path(src).name).resolve().as_uri()
        return f'<figure><img src="{uri}" alt="{alt}"/><figcaption>{FIGURE}{alt}</figcaption></figure>'

    out, n = re.subn(r'<p><img src="([^"]+)" alt="([^"]*)" ?/?></p>', figure, out)
    if n != len(images_in(md)):
        raise SystemExit(f"{title_of(md)}: {len(images_in(md))} images in the text, {n} placed in the HTML")
    return out


def page(title: str, body: str) -> str:
    return (f'<!doctype html><html lang="{HTML_LANG}"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f"<style>{CSS}</style></head><body>{body}</body></html>")


def print_pdf(browser: str, src: Path, out: Path) -> None:
    out.unlink(missing_ok=True)
    subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out}",
                    src.resolve().as_uri()], check=False, capture_output=True, timeout=180)
    for _ in range(60):
        if out.exists() and out.stat().st_size > 0:
            return
        time.sleep(0.5)
    raise SystemExit(f"no PDF for {src.name}")


# --------------------------------------------------------------------------- Word
to_ast = mistune.create_markdown(renderer="ast", plugins=["table"])


def set_font(run, size: float | None = None, mono: bool = False, color: RGBColor | None = None) -> None:
    run.font.name = MONO if mono else LATIN
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:eastAsia"), CJK)
    fonts.set(qn("w:ascii"), MONO if mono else LATIN)
    fonts.set(qn("w:hAnsi"), MONO if mono else LATIN)
    if size:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color


def shade(element, fill: str) -> None:
    pr = element.get_or_add_pPr() if element.tag == qn("w:p") else element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pr.append(shd)


def border(paragraph, side: str, color: str, size: int = 12, space: int = 6) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    box = ppr.find(qn("w:pBdr"))
    if box is None:
        box = OxmlElement("w:pBdr")
        ppr.append(box)
    edge = OxmlElement(f"w:{side}")
    for key, value in (("val", "single"), ("sz", str(size)), ("space", str(space)), ("color", color)):
        edge.set(qn(f"w:{key}"), value)
    box.append(edge)


def hyperlink(paragraph, url: str, text: str, size: float) -> None:
    rid = paragraph.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                                   is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), rid)
    run = paragraph.add_run(text)
    set_font(run, size, color=BLUE)
    run.font.underline = True
    link.append(run._element)
    paragraph._p.append(link)


def flatten(nodes):
    for n in nodes:
        yield n
        yield from flatten(n.get("children", []))


class Word:
    def __init__(self, title: str) -> None:
        self.doc = Document()
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2.2)
        sec.top_margin = sec.bottom_margin = Cm(2.3)
        normal = self.doc.styles["Normal"]
        normal.font.name, normal.font.size = LATIN, Pt(10.5)
        normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), CJK)
        normal.paragraph_format.space_after = Pt(6)
        normal.paragraph_format.line_spacing = 1.3
        for level, size in ((1, 20), (2, 14.5), (3, 12)):
            st = self.doc.styles[f"Heading {level}"]
            st.font.name, st.font.size, st.font.bold = LATIN, Pt(size), True
            st.font.color.rgb = INK
            st.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), CJK)
            st.paragraph_format.space_before = Pt(8 if level == 1 else 16 if level == 2 else 12)
            st.paragraph_format.space_after = Pt(6)
            st.paragraph_format.keep_with_next = True
        self.doc.core_properties.title = title
        self.doc.core_properties.author = "南京定义未来科技有限公司"
        footer = sec.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        field = OxmlElement("w:fldSimple")
        field.set(qn("w:instr"), "PAGE")
        run = OxmlElement("w:r")
        text = OxmlElement("w:t")
        text.text = "1"
        run.append(text)
        field.append(run)
        footer._p.append(field)
        self.pictures = 0
        self.last = None  # the last ordinary paragraph, so that what it introduces can stay on its page

    def lead_in(self) -> None:
        if self.last is not None:
            self.last.paragraph_format.keep_with_next = True
        self.last = None

    # ---- inline
    def inline(self, par, nodes, size: float = 10.5, bold: bool = False, italic: bool = False,
               color: RGBColor | None = None) -> None:
        for n in nodes:
            kind = n["type"]
            if kind == "text":
                run = par.add_run(n["raw"])
                set_font(run, size, color=color)
                run.bold, run.italic = bold or None, italic or None
            elif kind == "strong":
                self.inline(par, n["children"], size, True, italic, color)
            elif kind == "emphasis":
                self.inline(par, n["children"], size, bold, True, color or SUB)
            elif kind == "codespan":
                run = par.add_run(n["raw"])
                set_font(run, size - (0.4 if size > 10 else 0), mono=True, color=RGBColor(0x9A, 0x34, 0x12))
            elif kind == "link":
                hyperlink(par, n["attrs"]["url"], "".join(c.get("raw", "") for c in n["children"]), size)
            elif kind in ("softbreak", "linebreak"):
                par.add_run().add_break() if kind == "linebreak" else None
            else:
                raise SystemExit(f"inline node not handled: {kind}")

    # ---- blocks
    def blocks(self, nodes, images: Path, indent: float = 0.0, quote: bool = False) -> None:
        for n in nodes:
            kind = n["type"]
            if kind == "blank_line":
                continue
            if kind == "heading":
                level = n["attrs"]["level"]
                par = self.doc.add_heading(level=min(level, 3))
                self.inline(par, n["children"], {1: 20, 2: 14.5, 3: 12}[min(level, 3)], bold=True, color=INK)
                if level == 2:
                    border(par, "left", "1D4ED8", size=24, space=8)
            elif kind in ("paragraph", "block_text"):
                kids = n["children"]
                if len(kids) == 1 and kids[0]["type"] == "image":
                    self.picture(images / Path(kids[0]["attrs"]["url"]).name,
                                 "".join(c.get("raw", "") for c in kids[0]["children"]))
                    continue
                par = self.doc.add_paragraph()
                par.paragraph_format.left_indent = Cm(indent) if indent else None
                self.inline(par, kids, color=SUB if quote else None)
                self.last = par
                if quote:
                    par.paragraph_format.left_indent = Cm(indent + 0.5)
                    border(par, "left", "9CA3AF", size=18, space=8)
                    shade(par._p, "F9FAFB")
            elif kind == "block_quote":
                self.blocks(n["children"], images, indent, quote=True)
            elif kind == "list":
                self.listing(n, images, indent)
            elif kind == "block_code":
                self.code(n["raw"].rstrip("\n"))
            elif kind == "table":
                self.table(n)
            elif kind == "thematic_break":
                par = self.doc.add_paragraph()
                par.paragraph_format.space_before, par.paragraph_format.space_after = Pt(4), Pt(10)
                border(par, "bottom", "D1D5DB", size=6, space=1)
            else:
                raise SystemExit(f"block not handled: {kind}")

    def listing(self, node, images: Path, indent: float) -> None:
        ordered = node["attrs"]["ordered"]
        for i, item in enumerate(node["children"], node["attrs"].get("start") or 1):
            first = True
            for child in item["children"]:
                if child["type"] in ("paragraph", "block_text") and first:
                    par = self.doc.add_paragraph()
                    fmt = par.paragraph_format
                    fmt.left_indent, fmt.first_line_indent = Cm(indent + 0.75), Cm(-0.6)
                    fmt.space_after = Pt(3)
                    marker = par.add_run(f"{i}.\t" if ordered else "•\t")
                    set_font(marker, 10.5)
                    self.inline(par, child["children"])
                    first = False
                else:
                    self.blocks([child], images, indent + 0.75)

    def code(self, text: str) -> None:
        self.lead_in()
        par = self.doc.add_paragraph()
        par.paragraph_format.keep_together = True
        fmt = par.paragraph_format
        fmt.left_indent = fmt.right_indent = Cm(0.2)
        fmt.line_spacing, fmt.space_before, fmt.space_after = 1.15, Pt(4), Pt(8)
        fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        shade(par._p, "F3F4F6")
        for side in ("top", "left", "bottom", "right"):
            border(par, side, "E5E7EB", size=4, space=4)
        for k, line in enumerate(text.split("\n")):
            run = par.add_run(line)
            set_font(run, 8.5, mono=True)
            if k < text.count("\n"):
                run.add_break()

    def table(self, node) -> None:
        head = node["children"][0]["children"]
        rows = [r["children"] for r in node["children"][1]["children"]]
        self.lead_in()
        table = self.doc.add_table(rows=1 + len(rows), cols=len(head))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False

        def width(cell) -> int:  # CJK characters count double
            text = "".join(c.get("raw", "") for c in flatten(cell["children"]))
            return sum(2 if ord(ch) > 0x2E7F else 1 for ch in text)

        weights = [min(46, max(10, 4 + max(width(r[c]) for r in [head, *rows]))) for c in range(len(head))]
        widths = [int(TEXT_W * w / sum(weights)) for w in weights]
        short = len(rows) <= 10
        for c, wd in enumerate(widths):  # Word lays the table out from the grid, not from the cells
            table.columns[c].width = wd
        for r, cells in enumerate([head, *rows]):
            row = table.rows[r]
            trpr = row._tr.get_or_add_trPr()
            trpr.append(OxmlElement("w:cantSplit"))
            if r == 0:
                trpr.append(OxmlElement("w:tblHeader"))
            for c, cell in enumerate(cells):
                target = row.cells[c]
                par = target.paragraphs[0]
                target.width = widths[c]
                par.paragraph_format.space_after, par.paragraph_format.line_spacing = Pt(1), 1.25
                par.paragraph_format.keep_with_next = short and r < len(rows)
                self.inline(par, cell["children"], size=9.5, bold=(r == 0))
                if r == 0:
                    shade(target._tc, "F1F5F9")
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def picture(self, path: Path, caption: str) -> None:
        if not path.is_file():
            raise SystemExit(f"picture missing: {path}")
        with Image.open(path) as im:
            w, h = im.size
        self.lead_in()
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.paragraph_format.space_before, par.paragraph_format.space_after = Pt(6), Pt(2)
        par.add_run().add_picture(str(path), width=TEXT_W, height=int(TEXT_W * h / w))
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(10)
        set_font(cap.add_run(f"{FIGURE}{caption}"), 9, color=SUB)
        self.pictures += 1

    def page_break(self) -> None:
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def cover(self, titles: list[str]) -> None:
        for _ in range(9):
            self.doc.add_paragraph()
        for text, size, bold, color in ((VOLUME_TITLE, 24, True, INK), (VOLUME_SUB, 14, False, INK),
                                        ("", 10, False, SUB), (VOLUME_NOTE, 10, False, SUB), (STATUS, 10, False, SUB)):
            par = self.doc.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = par.add_run(text)
            set_font(run, size, color=color)
            run.bold = bold
        self.page_break()
        par = self.doc.add_paragraph()
        run = par.add_run(CONTENTS)
        set_font(run, 14.5)
        run.bold = True
        for i, t in enumerate(titles, 1):
            par = self.doc.add_paragraph()
            par.paragraph_format.left_indent = Cm(0.4)
            par.paragraph_format.space_after = Pt(8)
            set_font(par.add_run(f"{i}.  {t}"), 11)
        self.page_break()


def main(src: Path, out: Path, work: Path) -> None:
    browser = next(b for b in BROWSERS if Path(b).exists())
    for sub in ("md", "pdf", "word"):
        shutil.rmtree(out / sub, ignore_errors=True)
        (out / sub).mkdir(parents=True)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    (out / "md" / "images").mkdir()
    texts = []
    for source, name in DOCS:
        md = clean((src / source).read_text(encoding="utf-8"))
        texts.append((name, md))
        for pic in images_in(md):
            if not (src / "images" / pic).is_file():
                raise SystemExit(f"{source}: picture {pic} does not exist")
            shutil.copyfile(src / "images" / pic, out / "md" / "images" / pic)
        (out / "md" / f"{name}.md").write_text(md, encoding="utf-8", newline="\n")
    titles = [title_of(md) for _, md in texts]

    # combined Markdown
    parts = [f"# {VOLUME_TITLE}\n\n> {VOLUME_SUB} ｜ {VOLUME_NOTE}\n>\n> {STATUS}\n\n## {CONTENTS}\n"]
    parts.append("\n".join(f"{i}. {t}" for i, t in enumerate(titles, 1)) + "\n")
    for _, md in texts:
        parts.append("\n---\n\n" + md)
    (out / "md" / f"{VOLUME}.md").write_text("\n".join(parts), encoding="utf-8", newline="\n")

    # PDF, one per document and one volume
    bodies = [body_html(md, src / "images") for _, md in texts]
    jobs = [(name, page(title_of(md), b)) for (name, md), b in zip(texts, bodies)]
    cover = (f'<div class="cover"><h1>{VOLUME_TITLE}</h1><p class="sub">{VOLUME_SUB}</p>'
             f'<p class="note">{VOLUME_NOTE}</p><p class="note">{STATUS}</p></div>'
             '<div class="toc"><h2>' + CONTENTS + '</h2><ol>' + "".join(f"<li>{html.escape(t)}</li>" for t in titles) + "</ol></div>")
    jobs.append((VOLUME, page(VOLUME_TITLE, cover + "".join(f"<article>{b}</article>" for b in bodies))))
    for k, (name, doc) in enumerate(jobs):
        h = work / f"doc{k}.html"
        h.write_text(doc, encoding="utf-8")
        print_pdf(browser, h, work / f"doc{k}.pdf")
        shutil.move(work / f"doc{k}.pdf", out / "pdf" / f"{name}.pdf")
        print("pdf ", name)

    # Word
    for name, md in texts:
        w = Word(title_of(md))
        w.blocks(to_ast(md), src / "images")
        if w.pictures != len(images_in(md)):
            raise SystemExit(f"{name}: {len(images_in(md))} pictures in the text, {w.pictures} in the Word file")
        w.doc.save(out / "word" / f"{name}.docx")
        print("word", name, w.pictures, "pictures")
    w = Word(VOLUME_TITLE)
    w.cover(titles)
    for k, (_, md) in enumerate(texts):
        if k:
            w.page_break()
        w.blocks(to_ast(md), src / "images")
    w.doc.save(out / "word" / f"{VOLUME}.docx")
    print("word", VOLUME, w.pictures, "pictures")


if __name__ == "__main__":
    if len(sys.argv) > 4 and sys.argv[4] == "en":
        globals().update(EN)
        # English words must not be split inside narrow columns
        globals()["CSS"] = CSS + "th, td:first-child, td:last-child { overflow-wrap: normal; }\n"
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
