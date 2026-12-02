#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Step 1 - unpack a saved Chaoxing quiz page and render the glyph sheet.

Usage:
    python scripts/prepare.py quiz.mhtml -o work/

Outputs:
    work/quiz.html         the quiz document (doHomeWorkNew / doWork)
    work/font.ttf          embedded font-cxsecret obfuscation font (if any)
    work/codepoints.json   codepoints mapped by that font
    work/glyph_sheet_1.png labelled glyph contact sheet (needs Pillow)
    work/images/           embedded images used by question stems
    work/meta.json         source basename, part counts, warnings
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import quizlib  # noqa: E402


def _label_font(size: int = 18):
    """Pick a small Latin font for the hex labels, with a portable fallback."""
    from PIL import ImageFont

    candidates = [
        "arial.ttf",
        "Arial.ttf",
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_sheets(font_path: str, codepoints, out_dir: str, per_sheet: int = 36):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("! Pillow not installed - skipping glyph sheet (pip install pillow)")
        return []

    glyph_font = ImageFont.truetype(font_path, 110)
    label_font = _label_font(18)
    columns = 6
    cell = 150
    written = []
    for page in range(0, len(codepoints), per_sheet):
        chunk = codepoints[page : page + per_sheet]
        rows = (len(chunk) + columns - 1) // columns
        sheet = Image.new("RGB", (columns * cell, rows * cell + 8), "white")
        draw = ImageDraw.Draw(sheet)
        for index, codepoint in enumerate(chunk):
            row, col = divmod(index, columns)
            x, y = col * cell, row * cell
            mask = Image.new("L", (130, 130), 255)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.text((5, 0), chr(codepoint), font=glyph_font, fill=0)
            sheet.paste(Image.merge("RGB", (mask, mask, mask)), (x + 8, y + 4))
            draw.text((x + 8, y + 136), "0x%04x" % codepoint, font=label_font, fill=(190, 0, 0))
        path = os.path.join(out_dir, "glyph_sheet_%d.png" % (page // per_sheet + 1))
        sheet.save(path)
        written.append(path)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mhtml", help="saved .mhtml/.mht page")
    parser.add_argument("-o", "--out", default="work", help="output directory")
    parser.add_argument("--max-images", type=int, default=200)
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    os.makedirs(os.path.join(args.out, "images"), exist_ok=True)

    message = quizlib.load_mhtml(args.mhtml)
    parts = list(quizlib.iter_parts(message))

    quiz_html, quiz_location = quizlib.pick_quiz_html(parts)
    quiz_path = os.path.join(args.out, "quiz.html")
    with open(quiz_path, "w", encoding="utf-8") as fh:
        fh.write(quiz_html)

    warnings = []
    font_path = None
    codepoints = []
    font_bytes = quizlib.extract_obfuscation_font(parts, quiz_html)
    if font_bytes:
        font_path = os.path.join(args.out, "font.ttf")
        with open(font_path, "wb") as fh:
            fh.write(font_bytes)
        try:
            codepoints = sorted(set(quizlib.parse_cmap_codepoints(font_bytes)))
            with open(os.path.join(args.out, "codepoints.json"), "w", encoding="utf-8") as fh:
                json.dump(codepoints, fh)
        except Exception as exc:  # pragma: no cover - defensive
            warnings.append("cmap parse failed: %s" % exc)
    else:
        warnings.append("no font-cxsecret webfont found (text may be plain)")

    image_count = 0
    for ctype, location, payload in parts:
        if not ctype.startswith("image/") or image_count >= args.max_images:
            continue
        name = quizlib.basename_from_location(location)
        if not os.path.splitext(name)[1]:
            name += ".png"
        target = os.path.join(args.out, "images", name)
        stem, suffix = os.path.splitext(target)
        serial = 1
        while os.path.exists(target):
            target = "%s_%d%s" % (stem, serial, suffix)
            serial += 1
        with open(target, "wb") as fh:
            fh.write(payload)
        image_count += 1

    sheets = render_sheets(font_path, codepoints, args.out) if font_path and codepoints else []

    meta = {
        "source": os.path.basename(args.mhtml),
        # Query strings carry courseId / classId / enc - strip them by default.
        "quiz_location": quiz_location.split("?")[0],
        "quiz_bytes": len(quiz_html),
        "font_bytes": len(font_bytes) if font_bytes else 0,
        "codepoints": len(codepoints),
        "images": image_count,
        "glyph_sheets": [os.path.basename(p) for p in sheets],
        "warnings": warnings,
    }
    with open(os.path.join(args.out, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)

    print(json.dumps(meta, ensure_ascii=False, indent=2))
    print("\nNext: open the glyph sheet(s), read each cell, and write mapping.json")
    print('      {"0x60ae": "进", ...}   (keys may be hex or decimal)')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
