# 超星测验批改器 · chaoxing-quiz-grader

把超星学习通（Chaoxing / 超星）的测验、作业页面（`.mhtml` / `.mht`）还原成
**逐题复述 + 批改 + 解析 + 得分** 的 Markdown 报告。

An AI-agent skill that turns a saved Chaoxing quiz page into a verbatim
restatement plus a graded, explained Markdown report — including pages whose
Chinese text is scrambled by the `font-cxsecret` webfont.

```
输入  quiz.mhtml
输出  # 第十三章 脂类 自测题 — 复述与批改
      - 题量：5 题（4 道单选题 + 1 道判断题），满分 100 分
      ## 1.（单选题）
      **油脂的碘值大小可用来判断**
      - A. 油脂的分子质量 …
      **你的答案：D　正确答案：D　✅ 正确**
      解析：碘值反映油脂中 C=C 双键的多少 …
      **得分：5 / 5 题正确，折算 100 / 100 分**
```

## 为什么需要它

超星页面用 `font-cxsecret` 字体做文字混淆：HTML 里是完全正常的 UTF-8，
但每个汉字被替换成随机码位（如 `悴`、`惁`），页面内嵌的字体把码位映射回
真实字形。直接复制文本得到的是乱码，截图 OCR 又会因为字号只有 5–7 px 而
产生看似合理的幻觉答案。

本技能走字节级还原：

1. 从 MHTML 中找出真正的答题文档（`doHomeWorkNew` / `/work/dowork`）；
2. 抽取 `@font-face` 里的 base64 TTF，用 `struct` 手写解析 `cmap`（**不需要 fontTools**）；
3. 渲染带十六进制标签的字形对照表，让视觉模型逐个识读；
4. 用映射解码全文，解析题干、选项与 `aria-checked` 选中项；
5. 逐题做学科推理判分，生成固定格式的 Markdown 报告。

代码位 100% 精确，只有字形识读一步需要视觉能力。每次页面加载的码位映射都是
随机重新生成的（实测同一课程 5 次页面，码位零重叠），所以映射必须逐页建立。

## 快速开始

环境：Python 3.9+；渲染字形表需要 Pillow（`pip install pillow`）。
解析与报告生成只用标准库。

```bash
git clone https://github.com/<you>/chaoxing-quiz-grader.git
cd chaoxing-quiz-grader

# 1. 拆包：得到 quiz.html / font.ttf / codepoints.json / glyph_sheet_1.png
python scripts/prepare.py quiz.mhtml -o work/

# 2. 打开 work/glyph_sheet_1.png，把每个字形与红色标签配对，写入 work/mapping.json
#    {"0x60ae": "进", "0x60b0": "泳", ...}

# 3. 解码并解析题目
python scripts/decode_quiz.py work/ -o work/

# 4. 打开 work/questions.json，为每题填 answer / correct / explanation

# 5. 生成报告
python scripts/build_report.py work/questions.json -o 第十三章_批改.md \
  --title "第十三章 脂类 自测题"
```

如果页面没有混淆字体（作业页常见），`prepare.py` 会报告 `codepoints: 0`，
直接跳过第 2 步。

## 可视化工作流

![工作流预览](docs/workflow_preview.png)

浏览器打开 [`docs/workflow.html`](docs/workflow.html) 可查看交互版（自包含，无外部资源）。

## 作为 AI Skill 使用

`SKILL.md` 是入口，`references/` 是按需加载的细节，`scripts/` 可直接执行。

- **Claude Code / Agent Skills**：把整个目录放进 `~/.claude/skills/chaoxing-quiz-grader/`。
- **DeepSeek harness 等通用 agent**：把 `SKILL.md` 的 frontmatter + 正文注入系统提示，
  让 agent 按 Workflow 调用 `scripts/`。
- **纯手动**：按上面五条命令跑即可。

技能的触发条件写在 `description` 里：用户给出 `.mhtml` / `.mht` 页面并要求
“复述题目 / 批改 / 对答案 / 还原题目”，或页面中文显示为乱码时触发。

## 目录结构

```
chaoxing-quiz-grader/
├── SKILL.md                    # 技能入口：工作流、硬规则、质量门禁
├── README.md
├── LICENSE
├── requirements.txt            # 仅 Pillow，用于渲染字形表
├── scripts/
│   ├── quizlib.py              # MHTML 拆包、cmap 解析、题目解析（核心库）
│   ├── prepare.py              # 步骤 1：拆包 + 渲染字形表
│   ├── decode_quiz.py          # 步骤 2：解码 + 解析为 questions.json
│   ├── build_report.py         # 步骤 3：生成批改报告
│   └── sanitize_check.py       # 开源前隐私扫描
├── references/
│   ├── chaoxing-dom.md         # 作业 / 测验两种 DOM 结构
│   ├── font-deobfuscation.md   # font-cxsecret 原理与识读要点
│   └── grading-guide.md        # 判分规范与常见有机化学规则
├── examples/                   # 六份脱敏成功案例
└── docs/workflow.html          # 可视化工作流（浏览器打开）
```

## 输出示例

见 [`examples/`](examples/)：5/5、4/5（错题定位）、10/10 三种典型结果。

格式固定为：

- 头部：题量、题型分布、还原方式；
- 每题：题干原文 → 选项 → `你的答案 / 正确答案 / 判定` → 一两句解析；
- 尾部：汇总表 + 折算得分。

`build_report.py` 会自动把判断题的 A/B 渲染成“对/错”。

## 设计取舍

| 决策 | 原因 |
|---|---|
| 解析 MHTML，而不是 OCR 截图 | 截图字号 5–7 px，OCR 会编造化学式；MHTML 是精确字节 |
| 手写 `cmap` 解析 | 很多 agent 沙箱没有 fontTools，标准库足够 |
| 字形表交给视觉模型 | 混淆字体与系统字体轮廓不匹配（实测 801 个字体无精确命中），模板匹配不可靠 |
| `mapping.json` 显式落盘 | 可复核、可修正、可复用于同一页面的二次处理 |
| 判分与渲染分离 | `questions.json` 是唯一事实源，报告可重复生成 |

## 隐私与开源前检查

仓库内所有示例均已脱敏：无姓名、学号、学校、课程 ID、班级 ID、本地路径。
发布前请自行跑一遍：

```bash
python scripts/sanitize_check.py .
```

它会扫描 Windows/macOS/Linux 用户目录、邮箱、手机号、身份证号、学号/姓名字段、
`courseId` / `classId` / `chapterId` 等 URL 参数。返回 0 表示干净，返回 1 会列出
命中位置。

另外注意：MHTML 原文、`work/` 目录、`mapping.json` 都可能包含课程信息，
不要一并提交。`.gitignore` 已默认忽略 `work/`、`*.mhtml`、`*.mht`。

## 限制

- 只处理“网页，仅 HTML / 单个文件”保存的 MHTML；截图与 PDF 不支持。
- 需要视觉模型识读字形表；纯文本模型无法完成第 2 步。
- 目前覆盖单选、多选、判断；填空/简答能解析出题干，但没有自动判分。
- 页面结构随超星前端版本变化，选择器失效时请对照 `references/chaoxing-dom.md` 调整。
- 题目文字版权归原课程/教材所有，示例仅作格式演示。

## License

MIT。见 [LICENSE](LICENSE)。
