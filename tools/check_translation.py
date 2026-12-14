"""Does each English specification have the structure of its Chinese original?

Usage: python tools/check_translation.py
Compares, per document: headings by level and their numbering, table rows, code blocks and their content,
requirement words (MUST, MUST NOT, SHOULD, SHOULD NOT, MAY against the bold Chinese words), and inline code.
It cannot tell whether a sentence is translated well; it tells when one is missing or was changed on one side only.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZH_WORDS = {"必须": "MUST", "不得": "MUST NOT", "应当": "SHOULD", "不应": "SHOULD NOT", "可以": "MAY"}


def shape(text: str, english: bool) -> dict:
    code = re.findall(r"```.*?```", text, flags=re.S)
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    heads = re.findall(r"^(#{1,4}) (.*)$", prose, flags=re.M)
    if english:
        prose = re.sub(r"^.*as described in RFC 2119.*$", "", prose, flags=re.M)  # the line that defines the words
        prose = re.sub(r"`[^`]*`", "", prose)
        words = Counter(re.findall(r"\bMUST NOT\b|\bSHOULD NOT\b|\bMUST\b|\bSHOULD\b|\bMAY\b", prose))
    else:
        words = Counter(ZH_WORDS[w] for w in re.findall(r"\*\*(必须|不得|应当|不应|可以)\*\*", prose))
    return {
        "headings": [(len(h), re.match(r"[0-9.]*", t).group()) for h, t in heads],
        "table rows": len(re.findall(r"^\|", prose, flags=re.M)),
        "code blocks": len(code),
        "json in code": [re.sub(r"\s+", "", c) for c in code if c.startswith("```json") and not re.search(r"[\u4e00-\u9fff]", c)],
        "inline code": Counter(re.findall(r"`[^`\n]+`", re.sub(r"```.*?```", "", text, flags=re.S))),
        "requirement words": words,
    }


def main() -> int:
    problems = 0
    for zh in sorted((ROOT / "specs").glob("*.md")):
        en = ROOT / "specs" / "en" / zh.name
        if not en.is_file():
            print(f"{zh.name}: no translation")
            problems += 1
            continue
        a, b = shape(zh.read_text(encoding="utf-8"), False), shape(en.read_text(encoding="utf-8"), True)
        notes = []
        for key in ("headings", "table rows", "code blocks"):
            extra = 1 if key == "table rows" else 0  # the English header table has one more row: Language
            if key == "table rows" and zh.name == "IAP.md":
                extra = 0
            if (a[key] if key == "headings" else a[key] + extra) != b[key]:
                notes.append(f"{key}: zh {len(a[key]) if key == 'headings' else a[key]}, en {len(b[key]) if key == 'headings' else b[key]}")
        if len(a["json in code"]) == len(b["json in code"]) and a["json in code"] != b["json in code"]:
            notes.append("a JSON example differs")
        if a["requirement words"] != b["requirement words"]:
            diff = {k: (a["requirement words"][k], b["requirement words"][k]) for k in ZH_WORDS.values()
                    if a["requirement words"][k] != b["requirement words"][k]}
            notes.append(f"requirement words (zh, en): {diff}")
        missing = [k for k in a["inline code"] if k not in b["inline code"] and k != "`specs/en/`"
                   and not re.search(r"[\u4e00-\u9fff]", k)]
        if missing:
            notes.append(f"inline code only in zh: {missing[:6]}")
        print(f"{zh.name}: {'same structure' if not notes else '; '.join(notes)}")
        problems += bool(notes)
    print("OK" if not problems else f"{problems} document(s) differ")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
