#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Step 2 - decode the quiz and emit questions.json.

Usage:
    python scripts/decode_quiz.py work/quiz.html work/mapping.json -o work/
    python scripts/decode_quiz.py work/ -o work/          # uses files inside work/

Outputs:
    work/questions.json   questions with stem, options, selected letters
    work/decoded.txt      full decoded plain text (for eyeballing)
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import quizlib  # noqa: E402


def strip_page(raw_html: str, mapping) -> str:
    text = re.sub(r"<script.*?</script>", "", raw_html, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", "", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = html.unescape(text)
    text = quizlib.decode_text(text, mapping)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quiz", help="quiz.html or the prepare.py output directory")
    parser.add_argument("mapping", nargs="?", help="mapping.json (codepoint -> character)")
    parser.add_argument("-o", "--out", default="work", help="output directory")
    args = parser.parse_args()

    if os.path.isdir(args.quiz):
        work = args.quiz
        quiz_path = os.path.join(work, "quiz.html")
        mapping_path = args.mapping or os.path.join(work, "mapping.json")
    else:
        quiz_path = args.quiz
        mapping_path = args.mapping or os.path.join(os.path.dirname(quiz_path), "mapping.json")

    mapping = {}
    if os.path.exists(mapping_path):
        mapping = quizlib.load_mapping(mapping_path)
    else:
        print("! mapping.json not found - parsing text as-is")

    with open(quiz_path, "r", encoding="utf-8", errors="replace") as fh:
        raw = fh.read()

    # Warn about obfuscated codepoints that the mapping does not cover.
    missing = {}
    cps_path = os.path.join(os.path.dirname(quiz_path), "codepoints.json")
    if os.path.exists(cps_path) and mapping:
        with open(cps_path, "r", encoding="utf-8") as fh:
            codepoints = set(json.load(fh))
        for char in raw:
            codepoint = ord(char)
            if codepoint in codepoints and codepoint not in mapping:
                missing[codepoint] = missing.get(codepoint, 0) + 1
        if missing:
            sample = ", ".join("0x%04x x%d" % (cp, n) for cp, n in sorted(missing.items())[:20])
            print("! %d codepoint(s) still unmapped, e.g. %s" % (len(missing), sample))

    decoded = quizlib.decode_text(raw, mapping)
    questions = quizlib.parse_questions(decoded)

    os.makedirs(args.out, exist_ok=True)
    payload = {
        "title": "",
        "total": len(questions),
        "questions": questions,
    }
    out_path = os.path.join(args.out, "questions.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    with open(os.path.join(args.out, "decoded.txt"), "w", encoding="utf-8") as fh:
        fh.write(strip_page(raw, mapping))

    print("parsed %d question(s) -> %s" % (len(questions), out_path))
    for question in questions:
        print(
            "  Q%s [%s] selected=%s options=%d  %s"
            % (
                question["no"],
                question["type"],
                question["selected"] or "-",
                len(question["options"]),
                question["stem"][:42],
            )
        )
    if not questions:
        print("! no questions parsed - inspect decoded.txt and the DOM selectors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
