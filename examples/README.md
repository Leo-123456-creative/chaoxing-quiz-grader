# 成功案例

六份真实产出的批改报告，覆盖不同的题型组合与判定结果。所有报告都经过脱敏：
不含姓名、学号、学校、课程 ID、班级 ID 或本地路径。

| 文件 | 内容 | 结果 | 展示的能力 |
|---|---|---|---|
| [01-proteins.md](01-proteins.md) | 蛋白质 / 氨基酸，4 单选 + 1 判断 | **5/5，100 分** | 等电点与电泳方向、必需氨基酸、L 构型 |
| [02-carbohydrates.md](02-carbohydrates.md) | 糖类，4 单选 + 1 判断 | **5/5，100 分** | 还原糖、端基异构、Tollens 试剂 |
| [03-lipids.md](03-lipids.md) | 脂类，4 单选 + 1 判断 | **5/5，100 分** | 碘值 / 皂化值、必需脂肪酸、卵磷脂 |
| [04-aromatic-heterocycles.md](04-aromatic-heterocycles.md) | 芳香杂环，3 单选 + 2 判断 | **5/5，100 分** | 题库录入错误（“亲咯”→“吡咯”）的标注方式 |
| [05-alcohols-4of5.md](05-alcohols-4of5.md) | 醇 / 酚 / 醚，1 单选 + 4 判断 | **4/5，80 分** | 错题定位与错因说明，给出改卷建议 |
| [06-amines-10of10.md](06-amines-10of10.md) | 含氮化合物 + 杂环，10 单选 | **10/10，100 分** | 10 题大卷的完整复述与逐题解析 |

## 这些报告是怎么来的

每一份都由同一条流水线产出：

```
MHTML 页面
  → 提取 quiz.html + font-cxsecret 字体
  → 解析 cmap，生成带十六进制标签的字形对照表
  → 视觉识读字形，建立 codepoint → 汉字映射
  → 解码全文，解析题干 / 选项 / 选中项
  → 逐题学科推理判分
  → 生成 Markdown 报告
```

题目文字全部来自页面原始字节，不是截图 OCR。页面上的 `font-cxsecret`
混淆字体每次加载都会随机重新映射，所以每份报告的字形表都必须单独识读。

## 复现

用你自己的 MHTML 页面跑一遍：

```bash
python scripts/prepare.py your-quiz.mhtml -o work/
# 打开 work/glyph_sheet_1.png，写出 work/mapping.json
python scripts/decode_quiz.py work/ -o work/
# 编辑 work/questions.json，填入 answer / explanation
python scripts/build_report.py work/questions.json -o report.md --title "章节名"
```

## 版权说明

报告中的题目文字来自原课程 / 教材，此处仅作为输出格式与批改质量的示例，
版权归原权利人所有。如果你的课程材料不便公开，删除本目录即可，不影响
技能本身的使用。
