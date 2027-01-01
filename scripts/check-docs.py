#!/usr/bin/env python3
"""文書 (*.md) を検査する。`just check-docs` から呼ぶ。

- リンク: 相対リンクの先のファイルと、見出しが実在するか
- パス: `modules/...` のように書いたパスが実在するか (* や <> を含むものは対象外)
- 孤立: README.md からリンクでたどれない文書がないか
"""

import os
import re
import subprocess
import sys
from urllib.parse import unquote

# 文書ではなく、AI エージェントに読ませる指示文。どこからもリンクされなくてよい
INSTRUCTIONS = {
    "AGENTS.md",
    "modules/ai/common-rules.md",
    "modules/ai/claude-code/CLAUDE.md",
    "modules/ai/codex/AGENTS.md",
    "modules/ai/antigravity/GEMINI.md",
}
LINK = re.compile(r"\]\(([^)\s]+)\)")
PATH = re.compile(r"`((?:docs|hosts|modules|profiles)/[\w./-]+)`")


def without_code_blocks(text):
    return re.sub(r"^\s*(```|~~~).*?^\s*\1\s*$", "", text, flags=re.M | re.S)


def anchors(text):
    """GitHub と同じ規則で、見出しからアンカーを作る。"""
    found, seen = set(), {}
    for title in re.findall(r"^#{1,6}\s+(.+?)\s*$", text, re.M):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title)
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        found.add(f"{slug}-{n}" if n else slug)
    return found


def main():
    names = subprocess.check_output(["git", "ls-files", "-z", "*.md"], text=True)
    texts = {}
    for name in filter(None, names.split("\0")):
        if os.path.exists(name):
            with open(name, encoding="utf-8") as f:
                texts[name] = without_code_blocks(f.read())

    errors, links = [], {name: set() for name in texts}
    for name, text in texts.items():
        for link in LINK.findall(re.sub(r"`[^`\n]*`", "", text)):
            if re.match(r"[a-z]+:", link):
                continue
            path, _, anchor = unquote(link).partition("#")
            target = os.path.normpath(os.path.join(os.path.dirname(name), path)) if path else name
            if not os.path.exists(target):
                errors.append((name, f"リンク先がない: {link}"))
                continue
            links[name].add(target)
            if anchor and target in texts and anchor not in anchors(texts[target]):
                errors.append((name, f"リンク先の見出しがない: {link}"))
        for path in PATH.findall(text):
            if not os.path.exists(path):
                errors.append((name, f"パスが実在しない: {path}"))

    reached, todo = set(), ["README.md"]
    while todo:
        name = todo.pop()
        if name in texts and name not in reached:
            reached.add(name)
            todo.extend(links[name])
    for name in sorted(texts.keys() - reached - INSTRUCTIONS):
        errors.append((name, "README.md からリンクでたどれない"))

    for name, message in errors:
        print(f"::error file={name}::{message}")
    if errors:
        sys.exit(1)
    print(f"✅ 文書 {len(texts)} 件のリンク・見出し・パスに問題はありません。")


if __name__ == "__main__":
    main()
