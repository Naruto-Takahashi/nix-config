# グローバル指示 (Claude Code)

このファイルは `modules/ai/claude-code` が生成する `~/.claude/CLAUDE.md` のベース部分である。全エージェント共通の行動規範 (`common-rules.md`) および機能別の追加ルール（Obsidian外部脳連携など）がこの下に自動結合される。

## advisor の使い方

- `~/.claude/settings.json` の `advisorModel` は `opus` (Claude Code が書き込むため nix では管理しない)。
- advisor は「実装前の方針決定」と「完了宣言の前」の2回を基本とする。1行修正や単発の git 操作など些細な作業では呼ばない。
- 機密情報を扱うセッションなど、履歴を外に出したくないときは `/advisor off` で止める。
