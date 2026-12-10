#!/usr/bin/env python3
"""skeleton.html に、site.css(<style>の中)と pages/*.html(<!--PAGES--> の所)を埋め込んで、1枚の index.html にする。
使い方: このディレクトリを作業用にコピーして、pages/ に各ページの断片(<section data-page="id">…</section>)を置き、
ORDER に id を並べて `python3 build.py`。Artifact として出すのは、できた index.html(外部ファイルは Google Fonts だけ)。"""
import pathlib, sys

HERE = pathlib.Path(__file__).parent
ORDER = ["example"]  # ページの id。skeleton.html の PAGES と合わせる

tpl = (HERE / "skeleton.html").read_text(encoding="utf-8")
css = (HERE / "site.css").read_text(encoding="utf-8")
parts = []
for pid in ORDER:
    f = HERE / "pages" / f"{pid}.html"
    if not f.exists():
        print(f"skip: {pid}.html が無い", file=sys.stderr)
        continue
    parts.append(f.read_text(encoding="utf-8"))
out = tpl.replace("/*CSS*/", css).replace("<!--PAGES-->", "\n".join(parts))
(HERE / "index.html").write_text(out, encoding="utf-8")
print(f"{len(parts)} pages -> index.html ({len(out)//1024} KB)")
