#!/usr/bin/env bash
# settings.json の skillOverrides に、宣言した項目だけを書き足す。
# 使い方: merge-skill-overrides.sh <上書きする JSON> <settings.json>...
# 他の設定や、宣言していないスキルの指定には触れない。壊れた JSON は変更しない。
set -euo pipefail

overrides=$1
shift
for file in "$@"; do
  [ -f "$file" ] || continue
  file=$(readlink -f "$file")
  if ! jq -e 'type == "object" and ((.skillOverrides // {}) | type == "object")' "$file" >/dev/null 2>&1; then
    echo "skillOverrides: 解析できないため変更しません: $file" >&2
    continue
  fi
  if jq -e --argjson o "$overrides" '(.skillOverrides // {}) as $c | ($c + $o) == $c' "$file" >/dev/null; then
    continue
  fi
  tmp=$(mktemp "$file.XXXXXX")
  cp -p "$file" "$tmp" # 権限を引き継ぐ
  jq --argjson o "$overrides" '.skillOverrides = ((.skillOverrides // {}) + $o)' "$file" >"$tmp"
  mv -f "$tmp" "$file"
  echo "skillOverrides: 更新しました: $file"
done
