# Obsidian External Brain 連携 (`modules/services/obsidian-brain.nix`)

全 OS 共通で、Obsidian Vault（`obsidian-vault`）を [`agent-brain`](https://github.com/Naruto-Takahashi/agent-brain)（CLI: `brain`）ベースの AI 外部脳として運用するためのインフラ配線モジュール。

## 責務の分離

- **正本（`obsidian-vault` 側）**: Vault 構造・`AGENTS.md`・`_brain/config.toml`・`.agents/skills/brain-reflect/SKILL.md`
- **エンジン（`agent-brain`）**: 単一バイナリ CLI `brain`（`~/.local/bin/brain`、`brain sync` 含む）
- **OS 配線（本モジュール `nix-config`）**:
  1. 環境変数 `AGENT_BRAIN_VAULT` / `OBSIDIAN_VAULT_PATH` と、`brain` の PATH（`~/.local/bin`。SSH などの非対話シェルでも有効）の設定
  2. Claude Code / Codex / Antigravity / Orca への `brain-reflect` スキル symlink 結線
  3. グローバル指示（`CLAUDE.md` / `GEMINI.md` / `AGENTS.md`）に載せる最小ポインタ（[obsidian-instructions.nix](obsidian-instructions.nix)。各 AI ツールのモジュールが読み込む）
  4. 30 分おきの双方向 Git 自動同期タイマー（`obsidian-vault-sync` → `brain sync`、macOS: launchd / Linux: systemd）

## Vault 標準構成

```text
obsidian-vault/
├── 00-inbox/          # Create-only 未処理投入口
├── 10-journal/        # 人間日誌 (YYYY/MM/YYYY-MM-DD.md) + AI events/
├── 20-sources/        # Write-once 外部一次情報原本
├── 30-notes/          # 永続知識・進行中案件 (<project>/<project>.md)・self/
├── 90-local/          # Git 除外 (private/・blob/・trash/)
├── _brain/            # config.toml・checks/*.toml・views/*.base・templates/
├── .agents/skills/    # Agent Skills 標準 (brain-reflect)
└── _scripts/          # sync.sh・lit_search.py
```

## 主なコマンド

| コマンド | 役割 |
| :--- | :--- |
| `brain brief` | 起動時の進行中案件・未処理 `00-inbox/`・反復シグナルを固定予算で表示 |
| `brain find "<語>"` | 日本語 2-gram FTS5 検索（`superseded` は最新決定へ自動案内） |
| `brain read "<target>"` | `rev` 付き閲覧（外部原本は Nonce ラップ） |
| `brain capture` / `journal add` / `note new` | 安全な追記・新規起票（`note new --dir` でサブフォルダ指定） |
| `brain note edit` | 1 か所だけの置換（frontmatter も可、`rev` 照合つき） |
| `brain reflect --prepare` / `--apply` | `00-inbox/` 整理・スキル昇格・機械チェック卒業と元ルール退役 |
| `brain check --staged` / `brain doctor` | `pre-commit` ガード（`gitleaks` 含む）・環境診断 |
| `brain sync` / `obsidian-vault-sync` | 排他ロック・`pull --rebase`・`check`・commit・push・増分索引更新を一括実行する安全同期（30 分自動実行＋手動実行可） |
