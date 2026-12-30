# nix-config

[![CI](https://img.shields.io/github/actions/workflow/status/Naruto-Takahashi/nix-config/check.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI)](https://github.com/Naruto-Takahashi/nix-config/actions/workflows/check.yml)
[![Nix Flakes](https://img.shields.io/badge/Nix-Flakes-5277C3?style=flat-square&logo=nixos&logoColor=white)](flake.nix)
[![Platforms](https://img.shields.io/badge/platform-macOS%20%7C%20NixOS%20%7C%20WSL2-555?style=flat-square)](#対応表)

macOS・NixOS・WSL2 の環境を、1つの Nix Flake で管理する個人用の設定 (dotfiles) です。OS の設定からシェル、エディタ、ウィンドウマネージャーまでを、`just switch` で再現します。

- ⌨️ **どの OS でも同じキー操作**: Vim 風のカーソル移動とウィンドウ操作を、OS ごとのツールで同じキーに揃えています。
- 🎨 **壁紙から作る配色**: 壁紙を変えると、[Matugen](modules/theming/matugen/README.md) がターミナル、エディタ、バーの色を作り直します。
- 📦 **コンテナにも同じ CLI**: sudo のない共有 Linux や使い捨てのコンテナでも、同じシェルと Neovim を使えます。
- 🤖 **AI エージェントの設定も一元管理**: [Claude Code](modules/ai/claude-code/README.md)・[Codex](modules/ai/codex/README.md)・[Antigravity](modules/ai/antigravity/README.md) の共通ルールと[スキル](modules/ai/agent-skills/README.md)をまとめて配置します。

## 対応表

| 機能 | macOS | NixOS | WSL2 |
| :--- | :--- | :--- | :--- |
| ウィンドウマネージャー | [AeroSpace](modules/wm/aerospace/README.md) | [Hyprland](modules/wm/hyprland/README.md) | [komorebi](modules/wm/komorebi/README.md) 🪟 |
| ステータスバー | [AeroSpaceBar](modules/wm/aerospace/README.md) | Waybar | YASB 🪟 |
| キーリマップ | [Karabiner-Elements](modules/input/karabiner/README.md) | [Kanata](modules/input/kanata/README.md) | [Kanata](modules/input/kanata/README.md) + AutoHotkey 🪟 |
| トラックパッド操作 | [Hammerspoon](modules/wm/hammerspoon/README.md) | — | — |
| 壁紙連動の配色 | [Matugen](modules/theming/matugen/README.md) | [Matugen](modules/theming/matugen/README.md) | [Matugen](modules/theming/matugen/README.md) |
| 日本語入力 | macOS 標準 | fcitx5 + Mozc | Google 日本語入力 🪟 |
| リモートデスクトップ | — | [Tailscale + Sunshine](hosts/nixos/README.md#リモートデスクトップ) | — |

🪟 は Windows 側で動くものです。WSL から `sync-win` で設定を送ります。

次のツールは、どのホストでも同じ設定です: [Neovim](modules/cli/neovim/README.md)、[Yazi](modules/cli/yazi/README.md)、[zsh まわりの CLI](docs/cli-tools.md) (starship、atuin、eza、btop など)、[gitmoji の自動付与](modules/cli/git-hooks/README.md)。macOS・NixOS・WSL2 では、[WezTerm](modules/gui/wezterm/README.md) と [Obsidian 連携](modules/services/README.md)も使います。

## 始め方

自分のホストの手順を開いてください。初回セットアップと、自動化できない作業を書いてあります。

| ホスト | 用途 |
| :--- | :--- |
| [mac](hosts/mac/README.md) | MacBook と Mac mini (メイン) |
| [nixos](hosts/nixos/README.md) | NixOS のデスクトップ |
| [wsl](hosts/wsl/README.md) | Windows 上の WSL2 |
| [distrobox](hosts/distrobox/README.md) | sudo のない共有 Linux (CLI だけ) |
| [sandbox](hosts/sandbox/README.md) | 使い捨てのコンテナ (CLI だけ) |

> [!IMPORTANT]
> リポジトリは `~/ghq/github.com/Naruto-Takahashi/nix-config` に置きます。多くの設定がこの場所へのリンクなので、別の場所では動きません。

## 日常の使い方

```bash
just switch   # 設定を適用する (ホストは自動で判別)
just check    # 構成を評価する (ビルドはしない)
just lint     # スクリプト、文書、対になる設定を検査する
just          # コマンドの一覧を見る
```

## 構成

```text
flake.nix    ホストの定義
hosts/       ホストごとの設定と手順 (ここから読み始める)
profiles/    複数のホストで使うモジュールの組み合わせ
modules/     機能ごとの設定。modules/<機能>/<ツール>/ に設定と README がある
docs/        複数のツールにまたがる文書
```

設定を変えるときは、先に [CONTRIBUTING.md](CONTRIBUTING.md) を読んでください。
