# Grading guide

The grader is a subject teacher, not a diff tool. The user already knows which
option the page marked; what they need is an independent judgement.

## Procedure per question

1. **Read the stem exactly as decoded.** Note what is being asked: which is
   largest / which cannot / which reacts / calculate.
2. **Classify the knowledge point** (e.g. amine basicity, isoelectric point,
   glycoside hydrolysis, iodine value). This decides the rule to apply.
3. **Solve from first principles**, not from the selected option:
   - write the rule or reaction;
   - substitute the actual species in the options;
   - rank or eliminate.
4. **Compare** with the selected answer.
5. **Write one or two sentences**: the decisive rule, then the elimination that
   settles it. Name the misconception when the answer is wrong.

## Rules that recur in organic chemistry quizzes

| Topic | Rule |
|---|---|
| Amino-acid electrophoresis | pH < pI → cation → cathode (负极); pH > pI → anion → anode (正极); pH = pI → no movement |
| Amine basicity (aqueous) | 仲胺 > 伯胺 > 叔胺 > NH₃ > 芳胺; 季铵碱 is a strong base |
| Pyrrole vs pyridine | Pyrrole N–H is weakly acidic, almost non-basic; pyridine is a weak base; pyrrole is π-rich (electrophilic substitution fast), pyridine is π-deficient (slow) |
| Hinsberg test | 伯/仲胺 + benzenesulfonyl chloride → white sulfonamide; 叔胺 no reaction |
| Nitrous acid | 脂肪伯胺 → N₂ + alcohol; 仲胺 → yellow oily N-nitrosamine; 叔胺 → salt only; 芳伯胺 → diazonium (stable only cold) |
| Diazonium coupling | phenol / arylamine, weak acid or neutral, cold → azo dye |
| Reducing sugars | free hemiacetal OH → Tollens/Fehling positive; glycosides, sucrose, starch negative; fructose is positive in alkali via enediol |
| Iodine value | measures C=C unsaturation |
| Saponification value | measures average molecular mass / chain length |
| Essential fatty acids | 亚油酸、亚麻酸、花生四烯酸 (stearic acid is not) |
| Protein configuration | all natural amino acids L except glycine (achiral) |
| Essential amino acids | 8: Val, Ile, Leu, Phe, Met, Trp, Thr, Lys (+His for infants); Ala is non-essential |

## Score

Equal weights unless the page states otherwise:

```
score = correct / total × 100
```

Show both the fraction and the converted score. If a question is unanswered,
mark it ⬜ and note that the conversion assumes the remaining questions.

## When the question bank is wrong

Keep the stem verbatim, grade against the correct chemistry, and add a note:

```markdown
> 题库录入有误：选项 C 应为“吡咯”，原页面写作“亲咯”，按吡咯作答。
```

Do not silently "fix" the restatement — the user uses it to check the page.

## Tone

- 中文, concise, teacher-like.
- No praise padding. “✅ 正确” plus the reason is enough.
- For wrong answers, state the correct reasoning first, then the misconception in
  one clause. Never just say “选错了”.
