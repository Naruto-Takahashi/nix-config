#!/usr/bin/env bash
# D2 の図を SVG にし、確認用の PNG も作る。
# 使い方: render.sh <図.d2> [出力ディレクトリ]   (図.d2 と同じ場所の style.d2 を `...@style` で取り込める)
# - d2 が無ければ nix shell nixpkgs#d2 を使う。
# - PNG は macOS の qlmanage (WebKit) で描く。D2 の埋め込みフォントを正しく表示できるため。
#   resvg など埋め込みフォントに非対応の描画器では、ラベルの字体が崩れて見える。
set -euo pipefail

src=${1:?usage: render.sh <図.d2> [出力ディレクトリ]}
out=${2:-$(dirname "$src")}
here=$(cd "$(dirname "$0")" && pwd)
name=$(basename "${src%.d2}")
mkdir -p "$out"

# `...@style` を解決できるよう、style.d2 を図の隣に置いた作業ディレクトリで実行する。
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$src" "$work/$name.d2"
cp "$here/style.d2" "$work/style.d2"

run_d2() {
  if command -v d2 >/dev/null 2>&1; then d2 "$@"; else nix shell nixpkgs#d2 -c d2 "$@"; fi
}
run_d2 "$work/$name.d2" "$out/$name.svg"
echo "svg: $out/$name.svg"

if command -v qlmanage >/dev/null 2>&1; then
  qlmanage -t -s 1600 -o "$work" "$out/$name.svg" >/dev/null 2>&1
  if command -v magick >/dev/null 2>&1; then
    magick "$work/$name.svg.png" -trim +repage -bordercolor white -border 24 "$out/$name.png"
  else
    cp -f "$work/$name.svg.png" "$out/$name.png"
  fi
  echo "png: $out/$name.png"
else
  echo "qlmanage が無いので PNG は作りません (macOS 以外)。SVG をブラウザで開いて確認してください。" >&2
fi
