# font-cxsecret de-obfuscation

## What the page does

Chaoxing replaces every Chinese character with an arbitrary codepoint and ships a
matching subset font. The HTML looks like valid UTF-8, but the characters are
wrong; the font maps each scrambled codepoint to the **real glyph**. Copying the
text out gives nonsense such as `下列悴个氨基酸在pH=6的慳液悱悮行电悰`.

Properties observed across five quizzes of the same course:

- The codepoint set is randomised **per page** — zero overlap between pages.
- The subset font contains only the characters used on that page (30–50 glyphs).
- The glyphs are real CJK outlines; vector-matching against system fonts
  (SimSun/SimHei/YaHei) does not produce exact hits, so vision reading is the
  reliable route.
- `post` table version 3 — no glyph names to read.
- GIDs are renumbered 1..N, so glyph order leaks nothing.

## Extracting the font

The `@font-face` block lives in a `text/css` MHTML part (sometimes inline in the
quiz HTML):

```css
@font-face {
  font-family: font-cxsecret;
  src: url(data:font/truetype;charset=utf-8;base64,AAEAAAALAIAAAwAwR1NVQiCLJXoAAAE4AAAAVE9TLzI8O0l+AAABjAAAAGBjbWFw...);
}
```

`quizlib.extract_obfuscation_font` finds the block whose family is
`font-cxsecret`, base64-decodes it and writes `font.ttf`.

## Parsing the cmap without fontTools

Many agent sandboxes have no `fontTools`. `quizlib.parse_cmap_codepoints` reads
the table directory with `struct`:

- offset table at byte 0: `sfntVersion`, `numTables`;
- 16-byte records: tag, checksum, offset, length;
- `cmap` header: version, `numTables`, then 8-byte encoding records;
- format 4: segment arrays `endCode`, `startCode`, `idDelta`, `idRangeOffset`;
  every codepoint in `[start, end]` is mapped;
- format 12: groups `(startChar, endChar, startGlyph)`.

It prefers a full-Unicode subtable (platform 3/10 or 0/4) and falls back to a BMP
format-4 subtable.

## Reading the glyph sheet

`prepare.py` renders 36 glyphs per sheet, 6 columns, 110 px glyph, red hex label.
Practical rules:

1. Read the **shape**, never the context. The same codepoint may be 萄 on one
   page and 葡 on another.
2. Near-identical pairs need a side-by-side check. Render the candidates with a
   reference font at the same size:
   ```python
   from PIL import ImageFont
   f = ImageFont.truetype("C:/Windows/Fonts/simsun.ttc", 110)
   ```
   Compare 葡/萄, 微/徽, 己/已/巳, 未/末, 日/曰, 折/拆.
3. Some cells are filler glyphs that never appear in the text. Map them anyway
   so `decode_quiz.py` has no missing-codepoint warning.
4. If a glyph looks like a rare character (宋, 悴), it probably is — the font is
   a plain subset, not a synthetic substitution.
5. Record the mapping as `{"0x60ae": "进"}`; decimal keys are also accepted.

## Verification loop

`decode_quiz.py` cross-checks the mapping against `codepoints.json`:

- any codepoint present in the page but absent from the mapping is counted and
  printed (`0x60xx xN`);
- any mapped codepoint whose glyph is unused is harmless.

After decoding, the text must read as normal Chinese. If a stem still contains
rare characters, the mapping is wrong at that codepoint — re-open the sheet.

## Why not OCR the rendered page

Screenshots of these quizzes render questions at 5–7 px per glyph. Upscaling,
thresholding, Windows.Media.Ocr and general vision models all either fail or
hallucinate plausible-looking chemistry (e.g. inventing MnO₂/KMnO₄). The MHTML
carries exact bytes; use it.
