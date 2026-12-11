# Codex CLI

> **役割**: Codex CLI のグローバル指示ファイルを生成する
> **対象ホスト**: 全ホスト
> **対になる実装**: なし
> **注意**: CLI 本体は Mac では Homebrew、他のホストでは別途導入する

このモジュールは `~/.codex/AGENTS.md` を生成し、`AGENTS.md` と共通ルール、各機能から追加された指示を結合します。Mac の CLI 本体は [Homebrew cask](../../../hosts/mac/darwin.nix) で宣言し、`brew update && brew upgrade --cask codex` で更新します。他のホストでは CLI 本体を別途導入してください。

ログイン状態やプロジェクトの信頼記録を保存する `~/.codex/config.toml` も管理対象外です。共通スキルは [agent-skills](../agent-skills/README.md)、Obsidian 外部脳の指示追加は [obsidian-brain](../../services/README.md) が担当します。
