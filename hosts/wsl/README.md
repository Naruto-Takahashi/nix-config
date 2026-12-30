# wsl — WSL2

Windows 上の WSL2 (Ubuntu) です (`homeConfigurations.wsl`)。Linux 側の CLI に加えて、Windows 側の komorebi、YASB、Kanata、AutoHotkey、WezTerm の設定もここで管理します。

- 適用: `just switch` (最後に `sync-win` も実行される)
- Windows 側の設定だけを送り直すとき: `just sync-win`
- WSL からは Windows の物理キーボードを扱えないため、キーリマップは Windows 側の Kanata と AutoHotkey が行う

## 初回セットアップ

1. Nix を入れます (Determinate Nix)。

   ```bash
   curl --proto '=https' --tlsv1.2 -sSf -L https://install.determinate.systems/nix | sh -s -- install
   . /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh
   ```

2. リポジトリを取得して適用します。2回目からは `just switch` を使います。

   ```bash
   mkdir -p ~/ghq/github.com/Naruto-Takahashi
   cd ~/ghq/github.com/Naruto-Takahashi
   git clone https://github.com/Naruto-Takahashi/nix-config.git
   cd nix-config
   nix run github:nix-community/home-manager -- switch --flake .#wsl
   ```

3. API キーと SSH 鍵を Bitwarden から復元します。

   ```bash
   just restore-secrets   # ~/.env
   just restore-ssh       # ~/.ssh/
   ```

4. Windows 側へ設定を送り、シェルを開き直します。

   ```bash
   just sync-win
   exec zsh
   ```
