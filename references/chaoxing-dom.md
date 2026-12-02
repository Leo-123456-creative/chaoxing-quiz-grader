# Chaoxing page structures

## MHTML layout

A page saved with “网页，仅 HTML” / “Webpage, single file” contains several
MIME parts. The ones that matter:

| Part | Content-Location looks like | Use |
|---|---|---|
| outer page | `https://mooc1.chaoxing.com/mooc-ans/...` | frame shell, often no questions |
| quiz frame | `.../mooc-ans/mooc2/work/dowork?...` or `.../doHomeWorkNew?...` | **the quiz** |
| CSS | `.../font-cxsecret.css` or inline | carries the `@font-face` with base64 TTF |
| images | `https://p.ananas.chaoxing.com/star3/origin/<hash>.png` | structures for chemistry options |

Finding the quiz part: score every `text/html` part, +100 if the URL contains
`doHomeWorkNew` or `/work/dowork`, +60 if the bytes contain `singleQuesId`.
`prepare.py` implements exactly this.

## Two quiz templates

### 测验 / 自测 (quiz) — `doHomeWorkNew`

```html
<h3 class="newTestType">一. 单选题（共4题）</h3>

<div class="singleQuesId" id="question215419583">
  <div class="TiMu newTiMu">
    <div class="Zy_TItle clearfix">
      <i class="fl">1</i>
      <div class="clearfix font-cxsecret fontLabel"> …stem… </div>
    </div>
    <div class="clearfix">
      <ul class="Zy_ulTop w-top fl">
        <li class="font-cxsecret before-after" aria-checked="true">
          <span class="num_option">A</span> …option text…
        </li>
      </ul>
    </div>
  </div>
</div>
```

- Stem: the `div.fontLabel` content, up to `<ul` or `div.stem_answer`.
- Options: `li.before-after`; letter in `span.num_option`; selected =
  `aria-checked="true"` on the `li`.
- Section headings (`h3.newTestType`) sit **between** question divs, so a naive
  split on `singleQuesId` lets the last option swallow the next heading. Trim
  each block at the next `newTestType` and at `</ul>`.

### 作业 (homework) — `/work/dowork`

```html
<div class="padBom50 questionLi fontLabel singleQuesId"
     typename="单选题" aria-label="题目 1.">
  <h3 class="mark_name colorDeep fontLabel workTextWrap">
    1. <span class="colorShallow">(单选题)</span> …stem…
  </h3>
  <div class="stem_answer qtDetail">
    <div class="clearfix answerBg workTextWrap" aria-checked="true">
      <span data="A" class="num_option fl check_answer">A</span>
      <div class="fl answer_p"> …option text… </div>
    </div>
  </div>
</div>
```

- Type comes from the `typename` attribute; the stem is inside `h3.mark_name`.
- Options are `div.answerBg`, letter in `span[data]`, text in `div.answer_p`,
  selected = `aria-checked="true"`.
- Homework pages are **not** font-obfuscated in the samples seen so far; the
  parser still applies the mapping harmlessly.

## Selection semantics

- 单选: exactly one `aria-checked="true"`.
- 多选: several; `selected` becomes `"AC"`.
- 判断: options are `对` / `错`, letters A/B. Reports render them as 对/错.
- An unanswered question has no `aria-checked="true"` anywhere.

## Images in stems

Some stems are pictures (e.g. “下列醇与 Lucas 试剂反应活性最高的是” with four
structures). The image lives in an `image/png` MHTML part; `prepare.py` saves it
under `work/images/` and the parser writes `![图片](<basename>)` into the stem so
the report keeps a pointer. Open the image and describe the structures in the
restatement when the user needs them.

## Encoding

Pages are usually UTF-8, occasionally GBK. `quizlib.detect_charset` reads the
`charset=` declaration and falls back through UTF-8 → GB18030. Do not print
Chinese to a GBK Windows console; set `PYTHONIOENCODING=utf-8` or write files and
read them back.
