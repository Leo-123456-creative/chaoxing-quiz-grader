---
name: chaoxing-quiz-grader
description: Restore and grade quizzes saved from Chaoxing / 超星学习通 as MHTML pages, including pages whose text is scrambled by the font-cxsecret webfont. Use when the user provides an .mhtml/.mht quiz page and asks to 复述题目、批改、对答案、还原题目, or when Chinese text from a Chaoxing page appears garbled, random, or unreadable.
license: MIT
metadata:
  version: 1.0.0
  requires: Python 3.9+, Pillow, a vision-capable model
---

# Chaoxing Quiz Grader

Turns a saved Chaoxing quiz page into a verbatim restatement of every question
plus a graded, explained markdown report.

```
quiz.mhtml ──► prepare.py ──► glyph_sheet.png ──► (vision) mapping.json
                                                        │
                                                        ▼
                                   decode_quiz.py ──► questions.json
                                                        │  (fill answer + explanation)
                                                        ▼
                                   build_report.py ──► report.md
```

## Hard rules

1. **Never transcribe question text from a screenshot when an MHTML exists.**
   Screenshots of these pages are usually 5–7 px tall per glyph and OCR will
   hallucinate chemistry. The MHTML carries exact text, options and selections.
2. **Restate every question verbatim** from the decoded text, including the
   options and the selected letter. This is the user's guard against
   recognition errors — do not paraphrase.
3. **Grade by subject reasoning, not by "selected = correct".** Work out the
   answer yourself; if the question bank itself is wrong, say so explicitly and
   grade against the scientifically correct answer, flagging the discrepancy.
4. **Report a score** = correct / total × 100, assuming equal weights.
5. Never upload the user's MHTML, mapping, or report anywhere without consent.

## Workflow

Copy this checklist and tick as you go:

```
- [ ] 0. Identify the quiz type and course context
- [ ] 1. prepare.py  → quiz.html, font.ttf, codepoints.json, glyph sheets
- [ ] 2. Read glyph sheet, write mapping.json (all codepoints)
- [ ] 3. decode_quiz.py → questions.json (verify every stem/option/selection)
- [ ] 4. Fill answer + explanation for every question
- [ ] 5. build_report.py → report.md
- [ ] 6. Run the quality gates, deliver the file
```

### Step 0 — Identify the input

Chaoxing saves two different page types under the same look:

| Page | URL fragment | Text obfuscated? | Question container |
|---|---|---|---|
| 作业 (homework) | `/work/dowork` | usually **no** | `div.padBom50.questionLi` (also has `singleQuesId`) |
| 测验 / 自测 (quiz) | `doHomeWorkNew` | **yes**, `font-cxsecret` | `div.singleQuesId` |

`prepare.py` scores all HTML parts, so both types work without configuration.
If a page has no `font-cxsecret`, `meta.json` reports `codepoints: 0` and you can
skip Step 2.

Ask the user for the course/chapter title only if it is not visible in the page;
otherwise leave the title empty and set it later with `--title`.

**If the user only has a screenshot**, do not OCR it. Ask them to reopen the quiz,
press `Ctrl+S`, and save as “网页，单个文件 (*.mhtml)” — this takes ten seconds and
turns an unreliable task into an exact one. Explain that the page renders glyphs
at 5–7 px, which is below OCR's reliable range.

### Step 1 — Unpack the page

```bash
python scripts/prepare.py quiz.mhtml -o work/
```

Outputs `work/quiz.html`, `work/font.ttf`, `work/codepoints.json`,
`work/glyph_sheet_1.png` (36 glyphs per sheet, labelled `0x60ae` etc.),
`work/images/`, and `work/meta.json`.

If `meta.json` warns that no font was found, the page is plain — skip to Step 3.

### Step 2 — Read the glyph sheet into a mapping

Open every `glyph_sheet_*.png` with a vision model. For each cell, read the
glyph and pair it with the red hex label underneath. Write:

```json
{
  "0x51c4": "组",
  "0x60ae": "进",
  "0x60b0": "泳"
}
```

Rules for this step:

- Cover **all** codepoints listed in `codepoints.json`; do not stop at the ones
  that appear in the first question.
- Read the glyph shape, not the surrounding text. These fonts render the *real*
  character at a scrambled codepoint, so guessing from context corrupts the
  mapping.
- Watch for near-identical pairs (葡/萄, 微/徽, 己/已/巳, 未/末). When two cells
  look alike, render a side-by-side comparison with a reference font before
  deciding; use the word context (e.g. 葡萄糖) to disambiguate.
- A few cells may be unused filler glyphs. Map them anyway; it costs one line.
- Mappings are randomised per page — zero codepoint overlap between pages of the
  same course. Never reuse a mapping from another quiz.

Store the result as `work/mapping.json`.

### Step 3 — Decode and parse

```bash
python scripts/decode_quiz.py work/ -o work/
```

This writes `work/questions.json` and `work/decoded.txt`. It also reports any
obfuscated codepoint that is present in the page but missing from the mapping —
fix the mapping and rerun until that warning disappears.

Verify the parse before grading:

- question count equals the page's stated total (“共 N 题”);
- every stem is complete Chinese (no leftover rare characters such as 悴/惁);
- options are in A/B/C/D order and none is empty;
- the `selected` field matches what the page shows (blue/checked option);
- 判断题 has exactly two options (对/错).

### Step 4 — Grade

Edit `work/questions.json`: set `title`, and for each question set `answer`,
`correct` and `explanation`.

```json
{
  "no": 1,
  "type": "单选题",
  "stem": "下列哪个氨基酸在 pH=6 的溶液中进行电泳时向负极泳动（ ）",
  "options": [{"letter": "A", "text": "甘氨酸（pI＝5.97）", "selected": false}],
  "selected": "D",
  "answer": "D",
  "correct": true,
  "explanation": "pH < pI 时氨基酸带正电，向负极泳动；组氨酸 pI＝7.59 > 6。"
}
```

Grading standard:

- One or two sentences of reasoning per question — the *why*, not a restatement.
- Cite the rule or reaction that decides it (e.g. “pH < pI 带正电”, “仲胺与亚硝酸生成黄色油状 N-亚硝基胺”).
- If the selected answer is wrong, name the misconception in one clause.
- If the question bank itself is wrong or the stem is mistyped, keep the
  verbatim stem, grade against the correct chemistry, and add a note such as
  `> 题库录入有误：……`.
- For calculation questions, show the formula and the substituted numbers.

### Step 5 — Build the report

```bash
python scripts/build_report.py work/questions.json -o 第十三章_脂类_批改.md \
  --title "第十三章 脂类 自测题" \
  --note "页面文字用 font-cxsecret 混淆，已用内嵌字体精确还原"
```

The template is fixed: header bullets → one section per question (stem, options,
你的答案/正确答案/判定, 解析) → 汇总 table → score.

### Step 6 — Quality gates

Do not deliver until all pass:

- [ ] Every question from the page appears exactly once, in page order.
- [ ] Stems are verbatim; options are complete; selected letters are right.
- [ ] Every question has an answer and an explanation.
- [ ] Score arithmetic matches the summary table.
- [ ] No personal paths, names, student IDs or course IDs in the report.
- [ ] `python scripts/sanitize_check.py .` returns clean before publishing.

## Output template

```markdown
# <章节名> — 复述与批改

- 题量：N 题（…），满分 100 分
- <备注：还原方式 / 未提交状态>

---

## 1.（单选题）
**<题干原文>**

- A. …
- B. …
- C. …
- D. …

**你的答案：B　正确答案：B　✅ 正确**

解析：…

---

## 汇总

| 题号 | 题型 | 你的答案 | 正确答案 | 判定 |
|:---:|:---:|:---:|:---:|:---:|
| 1 | 单选 | B | B | ✅ |

**得分：5 / 5 题正确，折算 100 / 100 分**
```

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `questions.json` empty | wrong HTML part picked | inspect `meta.json.quiz_location`; the quiz part contains `singleQuesId` |
| Stems contain 悴/惁/慳 | mapping incomplete | add the missing codepoints reported by `decode_quiz.py` |
| Option text starts with “A A …” | duplicated letter from template | already handled; if it persists, extend the cleanup in `quizlib.py` |
| 判断题 shows A/B | template uses letters | `build_report.py` renders 对/错 automatically |
| Chinese prints as `һ. ѡ` | Windows console is GBK | `set PYTHONIOENCODING=utf-8` or write to a file and read it |
| `fontTools` missing | not required | the bundled `quizlib.py` parses `cmap` with `struct` |
| Sheet labels cut off | more than 36 glyphs | open the next `glyph_sheet_2.png` |

## References

- [references/chaoxing-dom.md](references/chaoxing-dom.md) — page structures, selectors, MHTML layout
- [references/font-deobfuscation.md](references/font-deobfuscation.md) — how `font-cxsecret` works, cmap parsing, glyph-reading pitfalls
- [references/grading-guide.md](references/grading-guide.md) — how to grade like a subject teacher
- [examples/](examples/) — six completed reports (5/5, 4/5, 10/10 cases)

## Privacy

Reports contain only the quiz content. Before publishing a repository of
examples, run `scripts/sanitize_check.py` and strip course/class IDs from any
exported URL. See `README.md` for the full pre-publish checklist.
