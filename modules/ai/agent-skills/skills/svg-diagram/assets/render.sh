#!/usr/bin/env bash
# 図 (D2 または SVG) を SVG にし、確認用・記事用の PNG も作る。
# 使い方: render.sh <図.d2|図.svg> [出力ディレクトリ] [PNG の幅 px (既定 1600。Zenn など記事用は 2400)]
# - .d2 は `...@style` で、同じ場所の style.d2 を取り込める。d2 が無ければ nix shell nixpkgs#d2 を使う。
# - .svg (直書き) はそのまま PNG にする。SVG は出力ディレクトリにコピーする。
# - PNG は macOS の qlmanage (WebKit) で描く。D2 の埋め込みフォントを正しく表示できるため。
#   resvg など埋め込みフォントに非対応の描画器では、ラベルの字体が崩れて見える。
# - PNG は余白を削って、四方に 40px の白い余白を足し、白背景にする。
set -euo pipefail

src=${1:?usage: render.sh <図.d2|図.svg> [出力ディレクトリ] [PNG の幅]}
out=${2:-$(dirname "$src")}
width=${3:-1600}
here=$(cd "$(dirname "$0")" && pwd)
name=$(basename "${src%.*}")
mkdir -p "$out"

work=$(mktemp -d)
trap 'command rm -rf "$work"' EXIT

case "$src" in
  *.d2)
    # `...@style` を解決できるよう、style.d2 を図の隣に置いた作業ディレクトリで実行する。
    command cp "$src" "$work/$name.d2"
    command cp "$here/style.d2" "$work/style.d2"
    if command -v d2 >/dev/null 2>&1; then d2 "$work/$name.d2" "$out/$name.svg"; else nix shell nixpkgs#d2 -c d2 "$work/$name.d2" "$out/$name.svg"; fi
    ;;
  *.svg)
    if [ "$(cd "$(dirname "$src")" && pwd)/$(basename "$src")" != "$(cd "$out" && pwd)/$name.svg" ]; then command cp -f "$src" "$out/$name.svg"; fi
    ;;
  *) echo "対応するのは .d2 と .svg だけです: $src" >&2; exit 1 ;;
esac
echo "svg: $out/$name.svg"

if command -v qlmanage >/dev/null 2>&1; then
  qlmanage -t -s "$width" -o "$work" "$out/$name.svg" >/dev/null 2>&1
  [ -s "$work/$name.svg.png" ] || { echo "PNG の描画に失敗しました" >&2; exit 1; }
  magick "$work/$name.svg.png" -background white -alpha remove -alpha off -trim +repage -bordercolor white -border 40 "$out/$name.png"
  echo "png: $out/$name.png"
else
  echo "qlmanage が無いので PNG は作りません (macOS 以外)。SVG をブラウザで開いて確認してください。" >&2
fi
