#!/usr/bin/env bash
# スキル本体のリポジトリがなければ clone する。default.nix の activation から呼ぶ。
# 使い方: clone-skills.sh <URL> <置き場所> <追加する PATH>
# switch の途中で動くので、入力を求めず、失敗しても警告だけ出して 0 で終わる。
set -u
url="$1"
dest="$2"
export PATH="$3:$PATH"

[ -e "$dest" ] && exit 0

export GIT_TERMINAL_PROMPT=0
export GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new"
mkdir -p "$(dirname "$dest")"
echo "agent-skills: $dest がないため clone します"
if ! timeout 120 git clone --quiet "$url" "$dest"; then
    echo "agent-skills: [警告] clone できませんでした。GitHub に接続できるようにしてから、次を実行してください:" >&2
    echo "  git clone $url $dest" >&2
fi
exit 0
