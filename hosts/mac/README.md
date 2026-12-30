# mac — macOS

メインのマシンです。MacBook と Mac mini に、同じ構成 (`darwinConfigurations.mac`) を使います。nix-darwin がシステムを、Home Manager がユーザー環境を管理します。

- 適用: `just switch` (`sudo` は付けない。必要なところだけ求められる)
- アプリは Homebrew の cask で入れる。一覧は [darwin.nix](darwin.nix) の `casks`
- `switch` では cask を更新しない。更新は `brew update && brew upgrade` で行う
- Claude Code と Antigravity CLI は、それぞれの公式インストーラーで入れる
- Echo を USB でつなぐと、VOICEVOX への転送を自動で復旧する ([Muse Echo](../../modules/services/muse-echo/README.md))

## 初回セットアップ

Mac を買い替えるときは、先に[旧環境からの持ち出し](#旧環境からの持ち出し)を済ませます。

1. Xcode Command Line Tools を入れます。

   ```bash
   xcode-select --install
   ```

2. Nix を入れます (Determinate Nix)。

   ```bash
   curl --proto '=https' --tlsv1.2 -sSf -L https://install.determinate.systems/nix | sh -s -- install
   ```

3. Homebrew を入れます。nix-darwin は Homebrew 本体を入れません。

   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```

   インストーラーが案内する `~/.zprofile` への追記は不要です。PATH は zsh の設定が足します。

4. リポジトリを取得して適用します。

   ```bash
   mkdir -p ~/ghq/github.com/Naruto-Takahashi
   cd ~/ghq/github.com/Naruto-Takahashi
   git clone https://github.com/Naruto-Takahashi/nix-config.git
   cd nix-config
   sudo nix run github:LnL7/nix-darwin -- switch --flake .#mac
   ```

   2回目からは `just switch` を使います。

5. API キーと SSH 鍵を Bitwarden から復元します。

   ```bash
   just restore-secrets   # ~/.env
   just restore-ssh       # ~/.ssh/
   ```

   鍵を Touch ID で使うときは、Bitwarden のデスクトップアプリで SSH Agent を有効にします。

6. [手動で許可するもの](#手動で許可するもの)を設定します。
7. `gh auth login` で GitHub にログインします (プロトコルは SSH)。
8. [手動で入れるアプリ](#手動で入れるアプリ)を入れます。

## 手動で許可するもの

macOS の保護機能 (SIP / TCC) のため、次の許可だけは自動化できません。

| 対象 | 場所 (システム設定) | 許可するもの |
| :--- | :--- | :--- |
| Karabiner | 一般 → ログイン項目と機能拡張 → ドライバの機能拡張 | `Karabiner-VirtualHIDDevice-Manager` / `Karabiner-DriverKit-VirtualHIDDevice` (表示されるもの) |
| Karabiner | プライバシーとセキュリティ → 入力監視 | `karabiner_grabber` と `karabiner_observer` |
| Karabiner | 一般 → ログイン項目と機能拡張 → バックグラウンドで許可 | Karabiner-Elements の項目 |
| AeroSpace、Hammerspoon、AutoRaise | プライバシーとセキュリティ → アクセシビリティ | 各アプリ |
| Matugen | 初めて壁紙を変えたときのダイアログ | 「システムイベント」の操作 |

## 手動で入れるアプリ

自分で更新するアプリは、cask にせず公式サイトから入れます。

- [Vivaldi](https://vivaldi.com/download/)、[Raycast](https://www.raycast.com/)、[Zotero](https://www.zotero.org/download/)、[Obsidian](https://obsidian.md/download)、[Google Drive](https://www.google.com/drive/download/)
- [Orca](https://github.com/stablyai/orca) (同名の cask `orca` は別のアプリなので使わない)
- マウスのドライバ (KensingtonWorks、Logi Options+ など、使う機種のもの)

## 旧環境からの持ち出し

Nix では再現できないものです。

- [ ] SSH 鍵 (`id_ed25519`、`id_ed25519.pub`) と `~/.ssh/config` を、Bitwarden に `ssh-id_ed25519` という名前で保存する
- [ ] Raycast の `Export Settings & Data` で `.rayconfig` を書き出し、新しい Mac で `Import Settings & Data` を実行する (Cloud Sync を使うなら不要)
- [ ] Vivaldi と Zotero の同期を確認する (Zotero の PDF は Google Drive にある)
- [ ] nix-config と obsidian-vault に、未コミット・未 push の変更がないことを確認する

新しい Mac で全アプリがそろったら、[darwin.nix](darwin.nix) の `homebrew.onActivation.cleanup` を `"uninstall"` に変えます。以後は、宣言から外した cask が `switch` で消えます。

> [!WARNING]
> 切り替える前に、`brew` で入れたのに宣言していない cask を確認してください。宣言しないまま切り替えると削除されます。
