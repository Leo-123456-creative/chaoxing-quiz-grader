#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Step 3 - render a graded markdown report from questions.json.

Before running, fill in ``answer`` and ``explanation`` for every question in
questions.json (and optionally ``title``). Example:

    {
      "title": "第十二章 糖类 自测题",
      "questions": [
        {
          "no": 1, "type": "单选题", "stem": "...",
          "options": [{"letter": "A", "text": "...", "selected": false}, ...],
          "selected": "B", "answer": "B", "correct": true,
          "explanation": "..."
        }
      ]
    }

Usage:
    python scripts/build_report.py work/questions.json -o report.md
"""

from __future__ import annotations

import argparse
import json
import os


def option_line(option: dict) -> str:
    text = (option.get("text") or "").strip()
    return "- %s. %s" % (option["letter"], text) if text else "- %s." % option["letter"]


def score_of(question: dict) -> bool:
    return bool(question.get("correct"))


def display_choice(question: dict, letter: str) -> str:
    """Render A/B as 对/错 for true-false questions."""
    if not letter:
        return letter
    if question.get("type") == "判断题" and len(question.get("options", [])) == 2:
        return {"A": "对", "B": "错"}.get(letter, letter)
    return letter


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions", help="questions.json with answer/explanation filled")
    parser.add_argument("-o", "--out", default="report.md")
    parser.add_argument("--title", help="override title")
    parser.add_argument("--note", action="append", default=[], help="extra bullet under the header")
    args = parser.parse_args()

    with open(args.questions, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    questions = data.get("questions", [])
    if not questions:
        print("! questions.json contains no questions")
        return 1

    title = args.title or data.get("title") or "测验"
    total = len(questions)
    correct = sum(1 for q in questions if score_of(q))
    points = 100.0 / total

    type_counts = {}
    for question in questions:
        type_counts[question.get("type", "单选题")] = type_counts.get(question.get("type", "单选题"), 0) + 1
    type_summary = " + ".join("%d 道%s" % (count, name) for name, count in type_counts.items())

    lines = []
    lines.append("# %s — 复述与批改" % title)
    lines.append("")
    lines.append("- 题量：%d 题（%s），满分 100 分" % (total, type_summary))
    unanswered = [q for q in questions if not q.get("selected")]
    if unanswered:
        lines.append("- 未作答：%s" % "、".join("第 %s 题" % q["no"] for q in unanswered))
    for note in args.note:
        lines.append("- %s" % note)
    lines.append("")
    lines.append("---")
    lines.append("")

    for question in questions:
        lines.append("## %s.（%s）" % (question["no"], question.get("type", "单选题")))
        lines.append("**%s**" % question.get("stem", "").strip())
        lines.append("")
        for option in question.get("options", []):
            lines.append(option_line(option))
        lines.append("")

        selected = display_choice(question, question.get("selected")) or "未作答"
        answer = display_choice(question, question.get("answer")) or "?"
        if score_of(question):
            mark = "✅ 正确"
        elif not question.get("selected"):
            mark = "⬜ 未作答"
        else:
            mark = "❌ 错误"
        lines.append("**你的答案：%s　正确答案：%s　%s**" % (selected, answer, mark))
        lines.append("")
        explanation = (question.get("explanation") or "").strip()
        if explanation:
            lines.append("解析：%s" % explanation)
            lines.append("")
        lines.append("---")
        lines.append("")

    lines.append("## 汇总")
    lines.append("")
    lines.append("| 题号 | 题型 | 你的答案 | 正确答案 | 判定 |")
    lines.append("|:---:|:---:|:---:|:---:|:---:|")
    for question in questions:
        if score_of(question):
            mark = "✅"
        elif not question.get("selected"):
            mark = "⬜"
        else:
            mark = "❌"
        lines.append(
            "| %s | %s | %s | %s | %s |"
            % (
                question["no"],
                (question.get("type") or "单选题").replace("题", ""),
                display_choice(question, question.get("selected")) or "—",
                display_choice(question, question.get("answer")) or "?",
                mark,
            )
        )
    lines.append("")
    final = correct * points
    final_text = ("%g" % final)
    lines.append(
        "**得分：%d / %d 题正确，折算 %s / 100 分**" % (correct, total, final_text)
    )
    if unanswered:
        lines.append("")
        lines.append("> 有题目未作答，得分按已作答题目的正确率折算，实际提交前请补全。")
    lines.append("")

    output = "\n".join(lines)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(output)

    print("wrote %s (%d questions, %d correct, %.1f points)" % (args.out, total, correct, final))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
