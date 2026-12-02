#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared helpers for the Chaoxing quiz grader.

Only the Python standard library is required for extraction and parsing.
Pillow is required only by ``prepare.py`` when rendering the glyph sheet.
"""

from __future__ import annotations

import base64
import email
import html
import os
import re
import struct
from typing import Dict, Iterable, List, Optional, Tuple

# --------------------------------------------------------------------------
# MHTML
# --------------------------------------------------------------------------


def load_mhtml(path: str) -> email.message.Message:
    with open(path, "rb") as fh:
        return email.message_from_bytes(fh.read())


def iter_parts(msg: email.message.Message) -> Iterable[Tuple[str, str, bytes]]:
    """Yield (content-type, content-location, decoded payload) for every part."""
    for part in msg.walk():
        ctype = part.get_content_type()
        location = part.get("Content-Location", "") or ""
        payload = part.get_payload(decode=True)
        if payload:
            yield ctype, location, payload


def detect_charset(raw: bytes, default: str = "utf-8") -> str:
    head = raw[:4096].decode("latin-1", "ignore")
    match = re.search(r"charset\s*=\s*[\"']?([\w-]+)", head, re.I)
    candidates = []
    if match:
        candidates.append(match.group(1))
    candidates += ["utf-8", "gb18030"]
    for candidate in candidates:
        try:
            raw.decode(candidate)
            return candidate
        except (LookupError, UnicodeDecodeError):
            continue
    return default


def pick_quiz_html(parts: List[Tuple[str, str, bytes]]) -> Tuple[str, str]:
    """Return (html, location) of the most likely quiz document."""
    best: Optional[Tuple[str, str]] = None
    best_score = -1.0
    for ctype, location, payload in parts:
        if ctype != "text/html":
            continue
        low = location.lower()
        score = 0.0
        if "dohomeworknew" in low or "/work/dowork" in low:
            score += 100
        if b"singleQuesId" in payload:
            score += 60
        if b"font-cxsecret" in payload:
            score += 20
        score += min(len(payload) / 50000.0, 10)
        if score > best_score:
            charset = detect_charset(payload)
            best = (payload.decode(charset, "replace"), location)
            best_score = score
    if best is None:
        raise RuntimeError("no HTML part found in this MHTML file")
    return best


FONT_FACE_RE = re.compile(
    r"@font-face\s*\{[^}]*?font-family\s*:\s*[\"']?font-cxsecret[\"']?[^}]*?\}",
    re.I | re.S,
)
BASE64_RE = re.compile(r"base64,\s*([A-Za-z0-9+/=\s]+?)\s*[\"')}]", re.S)


def extract_obfuscation_font(
    parts: List[Tuple[str, str, bytes]], quiz_html: str
) -> Optional[bytes]:
    """Return the TTF/OTF bytes of the font-cxsecret webfont, if present."""
    blobs = [quiz_html]
    for ctype, _location, payload in parts:
        if ctype == "text/css":
            blobs.append(payload.decode("utf-8", "ignore"))
    for blob in blobs:
        face = FONT_FACE_RE.search(blob)
        if not face:
            continue
        match = BASE64_RE.search(face.group(0))
        if not match:
            continue
        raw = re.sub(r"\s+", "", match.group(1))
        try:
            return base64.b64decode(raw)
        except Exception:
            continue
    return None


# --------------------------------------------------------------------------
# TrueType cmap parsing (no fontTools dependency)
# --------------------------------------------------------------------------


def _table_directory(data: bytes) -> Dict[str, Tuple[int, int]]:
    if len(data) < 12:
        raise RuntimeError("font file is too short")
    num_tables = struct.unpack(">H", data[4:6])[0]
    tables: Dict[str, Tuple[int, int]] = {}
    for index in range(num_tables):
        offset = 12 + index * 16
        if offset + 16 > len(data):
            break
        tag = data[offset : offset + 4].decode("latin-1")
        _checksum, table_off, length = struct.unpack(">III", data[offset + 4 : offset + 16])
        tables[tag] = (table_off, length)
    return tables


def _cmap_format4(data: bytes, base: int) -> List[int]:
    seg_x2 = struct.unpack(">H", data[base + 6 : base + 8])[0]
    segments = seg_x2 // 2
    if segments == 0:
        return []
    end_offsets = base + 14
    start_offsets = end_offsets + seg_x2 + 2
    codepoints: List[int] = []
    for index in range(segments):
        end = struct.unpack(">H", data[end_offsets + index * 2 : end_offsets + index * 2 + 2])[0]
        start = struct.unpack(
            ">H", data[start_offsets + index * 2 : start_offsets + index * 2 + 2]
        )[0]
        if start == 0xFFFF and end == 0xFFFF:
            continue
        codepoints.extend(range(start, end + 1))
    return codepoints


def _cmap_format12(data: bytes, base: int) -> List[int]:
    num_groups = struct.unpack(">I", data[base + 12 : base + 16])[0]
    codepoints: List[int] = []
    for index in range(num_groups):
        offset = base + 16 + index * 12
        start, end, _glyph = struct.unpack(">III", data[offset : offset + 12])
        codepoints.extend(range(start, end + 1))
    return codepoints


def parse_cmap_codepoints(data: bytes) -> List[int]:
    """Extract every Unicode codepoint mapped by a TTF/OTF cmap table."""
    tables = _table_directory(data)
    if "cmap" not in tables:
        raise RuntimeError("font has no cmap table")
    cmap_off, _cmap_len = tables["cmap"]
    if len(data) < cmap_off + 4:
        raise RuntimeError("truncated cmap table")
    _version, num_tables = struct.unpack(">HH", data[cmap_off : cmap_off + 4])
    subtables: List[Tuple[int, int, int, int]] = []
    for index in range(num_tables):
        record = cmap_off + 4 + index * 8
        platform, encoding, sub_off = struct.unpack(">HHI", data[record : record + 8])
        fmt = struct.unpack(">H", data[cmap_off + sub_off : cmap_off + sub_off + 2])[0]
        subtables.append((platform, encoding, fmt, cmap_off + sub_off))

    # Prefer a full-Unicode subtable, then a BMP subtable.
    subtables.sort(
        key=lambda item: (
            0 if (item[0], item[1]) in ((3, 10), (0, 4), (0, 6)) else 1,
            0 if item[2] == 12 else 1,
        )
    )
    for _platform, _encoding, fmt, base in subtables:
        if fmt == 4:
            return _cmap_format4(data, base)
        if fmt == 12:
            return _cmap_format12(data, base)
    raise RuntimeError("no supported cmap subtable (format 4 or 12)")


# --------------------------------------------------------------------------
# Decoding
# --------------------------------------------------------------------------


def load_mapping(path: str) -> Dict[int, str]:
    import json

    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    mapping: Dict[int, str] = {}
    for key, value in raw.items():
        if isinstance(key, str):
            key = key.strip()
            codepoint = int(key, 16) if key.lower().startswith("0x") else int(key)
        else:
            codepoint = int(key)
        mapping[codepoint] = value
    return mapping


def decode_text(text: str, mapping: Dict[int, str]) -> str:
    return "".join(mapping.get(ord(char), char) for char in text)


# --------------------------------------------------------------------------
# Question parsing
# --------------------------------------------------------------------------

OPTION_TAG_RE = re.compile(
    r"<div[^>]*class=\"[^\"]*answerBg[^\"]*\"[^>]*>"
    r"|<li[^>]*class=\"[^\"]*before-after[^\"]*\"[^>]*>",
    re.I | re.S,
)
IMG_RE = re.compile(r"<img[^>]*src=\"([^\"]+)\"[^>]*>", re.I)
LETTER_RE = re.compile(r"num_option[^>]*>\s*([A-Za-z])", re.S)
DATA_LETTER_RE = re.compile(r"data=\"([A-Za-z])\"")
ANSWER_P_RE = re.compile(
    r"<div[^>]*class=\"[^\"]*answer_p[^\"]*\"[^>]*>(.*?)</div>", re.S
)
TYPE_HEADING_RE = re.compile(
    r"<h[1-6][^>]*class=\"[^\"]*newTestType[^\"]*\"[^>]*>(.*?)</h[1-6]>", re.S
)


def html_to_text(fragment: str) -> str:
    fragment = IMG_RE.sub(lambda m: " ![图片](%s) " % os.path.basename(m.group(1)), fragment)
    fragment = re.sub(r"<br\s*/?>", " ", fragment, flags=re.I)
    fragment = re.sub(r"</p\s*>", " ", fragment, flags=re.I)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    fragment = html.unescape(fragment).replace("\xa0", " ")
    return re.sub(r"\s+", " ", fragment).strip()


def normalize_type(label: str) -> str:
    if "多选" in label:
        return "多选题"
    if "判断" in label:
        return "判断题"
    if "填空" in label:
        return "填空题"
    if "简答" in label or "问答" in label or "论述" in label:
        return "简答题"
    return "单选题"


def _slice_inner(block: str, tag_re: str, end_re: str) -> Optional[str]:
    match = re.search(tag_re, block, re.S)
    if not match:
        return None
    rest = block[match.end() :]
    end = re.search(end_re, rest, re.S)
    return rest[: end.start()] if end else rest[:2000]


def parse_questions(quiz_html: str) -> List[dict]:
    """Parse Chaoxing doHomeWorkNew / doWork pages into question dicts."""
    openings = list(
        re.finditer(
            r"<div[^>]*class=\"[^\"]*singleQuesId[^\"]*\"[^>]*>", quiz_html, re.S
        )
    )
    questions: List[dict] = []
    last_type = "单选题"

    for index, opening in enumerate(openings):
        block_end = openings[index + 1].start() if index + 1 < len(openings) else len(quiz_html)
        block = quiz_html[opening.end() : block_end]
        # A 测验 page separates sections with an <h3 class="newTestType">; a
        # block must not swallow the next section heading or the page footer.
        heading = TYPE_HEADING_RE.search(block)
        if heading:
            block = block[: heading.start()]
        if "</ul>" in block:
            block = block[: block.index("</ul>")]
        opening_tag = opening.group(0)

        # ---- question type -------------------------------------------------
        type_match = re.search(r'typename="([^"]+)"', opening_tag)
        if type_match:
            qtype = normalize_type(type_match.group(1))
        else:
            headings = list(TYPE_HEADING_RE.finditer(quiz_html[: opening.start()]))
            if headings:
                last_type = normalize_type(html_to_text(headings[-1].group(1)))
            qtype = last_type

        # ---- question number ----------------------------------------------
        number = index + 1
        num_match = re.search(r'aria-label="[^"]*?(\d+)\s*\.', opening_tag)
        if num_match:
            number = int(num_match.group(1))
        else:
            num_i = re.search(r'<i[^>]*class="[^"]*fl[^"]*"[^>]*>\s*(\d+)\s*</i>', block)
            if num_i:
                number = int(num_i.group(1))

        # ---- stem ----------------------------------------------------------
        stem_html = _slice_inner(
            block, r"<h[1-6][^>]*class=\"[^\"]*mark_name[^\"]*\"[^>]*>", r"</h[1-6]>"
        )
        if stem_html is None:
            stem_html = _slice_inner(
                block,
                r"<div[^>]*class=\"[^\"]*fontLabel[^\"]*\"[^>]*>",
                r"<ul|class=\"[^\"]*stem_answer",
            )
        stem = html_to_text(stem_html or "")
        stem = re.sub(r"^\d+\s*[.、．]\s*", "", stem)
        stem = re.sub(r"^\(\s*[^)]*题\s*\)\s*", "", stem)
        stem = re.sub(r"^【[^】]*题】\s*", "", stem)

        # ---- options -------------------------------------------------------
        options = []
        option_tags = list(OPTION_TAG_RE.finditer(block))
        for opt_index, opt_tag in enumerate(option_tags):
            opt_end = (
                option_tags[opt_index + 1].start()
                if opt_index + 1 < len(option_tags)
                else len(block)
            )
            chunk = block[opt_tag.end() : opt_end]
            letter_match = LETTER_RE.search(chunk) or DATA_LETTER_RE.search(opt_tag.group(0))
            letter = letter_match.group(1).upper() if letter_match else chr(65 + opt_index)
            text_match = ANSWER_P_RE.search(chunk)
            if text_match:
                opt_text = html_to_text(text_match.group(1))
            else:
                opt_text = html_to_text(re.sub(r"^\s*<span[^>]*>[A-Za-z]</span>", "", chunk))
            # Drop a duplicated leading "A " that some templates keep in text.
            opt_text = re.sub(r"^%s\s+" % re.escape(letter), "", opt_text)
            options.append(
                {
                    "letter": letter,
                    "text": opt_text,
                    "selected": 'aria-checked="true"' in opt_tag.group(0),
                }
            )

        questions.append(
            {
                "no": number,
                "type": qtype,
                "stem": stem,
                "options": options,
                "selected": "".join(o["letter"] for o in options if o["selected"]),
                "answer": None,
                "correct": None,
                "explanation": None,
            }
        )
    return questions


# --------------------------------------------------------------------------
# Misc
# --------------------------------------------------------------------------


def basename_from_location(location: str) -> str:
    clean = location.split("?")[0].split("#")[0]
    return os.path.basename(clean) or "asset"
