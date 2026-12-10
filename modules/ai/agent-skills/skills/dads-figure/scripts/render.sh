#!/usr/bin/env bash
# SVG -> PNG (macOS の qlmanage = WebKit。日本語フォントが正しく出る)。
# 使い方: render.sh <図.svg> [出力ディレクトリ(既定: 図と同じ場所)] [PNG 幅 px(既定 2400)]
set -euo pipefail
src="${1:?usage: render.sh <図.svg> [出力dir] [幅px]}"
out="${2:-$(dirname "$src")}"
w="${3:-2400}"
command -v qlmanage >/dev/null || { echo "qlmanage が無い(macOS 専用)。Chrome の --screenshot を使う" >&2; exit 1; }
tmp="$(mktemp -d)"; trap 'command rm -rf "$tmp"' EXIT
qlmanage -t -s "$w" -o "$tmp" "$src" >/dev/null 2>&1
png="$tmp/$(basename "$src").png"
base="$(basename "${src%.*}")"
if command -v magick >/dev/null; then
  magick "$png" -background white -alpha remove -alpha off -trim +repage -bordercolor white -border 40 "$out/$base.png"
else
  command cp -f "$png" "$out/$base.png"
fi
echo "$out/$base.png"
