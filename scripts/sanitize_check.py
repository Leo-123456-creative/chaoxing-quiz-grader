#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pre-publish privacy scan for an open-source repository.

Usage:
    python scripts/sanitize_check.py .                 # scan the current repo
    python scripts/sanitize_check.py . --deny "张三"

Exit code 0 = clean, 1 = findings. Binary files are skipped.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

TEXT_EXTENSIONS = {
    ".md", ".markdown", ".txt", ".json", ".py", ".js", ".ts", ".html", ".htm",
    ".css", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".csv", ".xml", ".gitignore",
}

PATTERNS = [
    ("Windows 用户目录", re.compile(r"[A-Za-z]:\\\\?Users\\\\?[^\\\\/\s\"']+", re.I)),
    ("macOS 用户目录", re.compile(r"/Users/[^/\s\"']+")),  # sanitize:ignore
    ("Linux 用户目录", re.compile(r"/home/[^/\s\"']+")),  # sanitize:ignore
    ("电子邮箱", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]{2,}\b")),
    ("手机号", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("身份证号", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")),
    ("学号字段", re.compile(r"(学号|student\s*id)\s*[:：=]\s*\d{4,}", re.I)),
    ("姓名字段", re.compile(r"(姓名|真实姓名)\s*[:：=]\s*[一-龥]{2,4}")),
    ("课程 ID 参数", re.compile(r"(courseId|classId|chapterId|clazzid|enc)=[^&\s\"']+", re.I)),
]

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


def iter_files(root: str):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            ext = os.path.splitext(name)[1].lower()
            if ext in TEXT_EXTENSIONS or name in (".gitignore", "LICENSE"):
                yield os.path.join(dirpath, name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--deny", action="append", default=[], help="extra regex to flag")
    parser.add_argument("--allow", action="append", default=[], help="regex of allowed matches")
    args = parser.parse_args()

    deny = [(pattern, re.compile(pattern, re.I)) for pattern in args.deny]
    allow = [re.compile(pattern, re.I) for pattern in args.allow]

    findings = []
    for path in iter_files(args.root):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                lines = fh.readlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            if "sanitize:ignore" in line:
                continue
            for label, regex in PATTERNS + deny:
                for match in regex.finditer(line):
                    text = match.group(0)
                    if any(rule.search(text) for rule in allow):
                        continue
                    findings.append((path, lineno, label, text[:80]))

    if findings:
        print("发现 %d 处可能泄露个人信息的内容：\n" % len(findings))
        for path, lineno, label, text in findings:
            print("  %s:%d  [%s]  %s" % (path, lineno, label, text))
        print("\n请脱敏后重跑本脚本。")
        return 1

    print("未发现个人信息泄露风险。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
