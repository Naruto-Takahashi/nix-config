# hosts/mac — macOS (メイン)

> **役割**: メインのマシン。MacBook と Mac mini で共通の1構成 (`darwinConfigurations."mac"`)。nix-darwin (システム) + Home Manager (ユーザー) の統合設定
> **適用**: `just switch` (sudo は必要な箇所だけ求められる)
> **初回セットアップ**: [docs/setup-mac.md](../../docs/setup-mac.md) (TCC / SIP の都合で手動の GUI 操作が残る)

## 補足

- WM 周りと小さなユーティリティ、Codex CLI、OrbStack、Blender、Brave (huashu-motion の書き出し用) は Homebrew cask で宣言する。Codex の更新は `brew update && brew upgrade --cask codex` で行う。Claude Code と Antigravity CLI は各自のインストーラーで導入する。
- Mac mini 固有の設定は無い。MacBook と同じ構成を適用する。
