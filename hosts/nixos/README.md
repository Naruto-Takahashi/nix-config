# nixos — NixOS

Hyprland を使うデスクトップ機です (`nixosConfigurations.nixos`)。

- 適用: `just switch`
- システム側の設定は [configuration.nix](configuration.nix)、ユーザー側は [default.nix](default.nix)
- Kanata はシステムのサービスなので、Home Manager ではなく [configuration.nix](configuration.nix) の `services.kanata` で設定する

## 初回セットアップ

NixOS を公式インストーラーで最小構成として入れ、ユーザー名を `nalt` にしておきます。

1. リポジトリを取得します。`git` がなければ、先に `nix-shell -p git` を実行します。

   ```bash
   mkdir -p ~/ghq/github.com/Naruto-Takahashi
   cd ~/ghq/github.com/Naruto-Takahashi
   git clone https://github.com/Naruto-Takahashi/nix-config.git
   cd nix-config
   ```

2. このマシンのハードウェア設定で上書きします。Git に追加しないと、Flake から見えません。

   ```bash
   cp /etc/nixos/hardware-configuration.nix hosts/nixos/hardware-configuration.nix
   git add hosts/nixos/hardware-configuration.nix
   ```

3. 適用します。2回目からは `just switch` を使います。

   ```bash
   sudo nixos-rebuild switch --flake .#nixos
   ```

4. API キーと SSH 鍵を Bitwarden から復元します。

   ```bash
   just restore-secrets   # ~/.env
   just restore-ssh       # ~/.ssh/
   ```

5. 再起動します (Kanata などのサービスを確実に動かすため)。

## リモートデスクトップ

Tailscale と Sunshine の認証は、最初に1回だけ手で行います。

1. `sudo tailscale up` でログインし、`tailscale ip -4` で IP アドレスを確認します。
2. ブラウザで `https://localhost:47990` を開き、Sunshine のアカウントを作ります。
3. 接続元の Moonlight に表示された PIN を、Sunshine の画面で入力します。
