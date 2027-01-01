# distrobox — sudo のない共有 Linux

sudo が使えず `/nix` を作れない共有 Linux で、普段と同じ CLI を使うための構成です (`homeConfigurations.distrobox`)。[distrobox](https://github.com/89luca89/distrobox) で作った rootless podman コンテナの中に Nix を入れます。

- 適用: コンテナ内で `just switch`
- GUI、systemd のユーザーサービス、キーリマップは含まない

## ホストの `$HOME` を共有しない理由

distrobox は標準でホストの `$HOME` を共有しますが、この構成では `--home` で分けています。共有すると次の問題が起きます。

- ホストが読む `.zshrc` などと Home Manager のリンクが同じパスで衝突し、`switch` のたびに壊れる
- atuin のように、版の違うバイナリが同じデータベースを使うとエラーになる

## 初回セットアップ

1. distrobox を `~/.local` に入れます。

   ```bash
   curl -fsSL https://raw.githubusercontent.com/89luca89/distrobox/main/install | bash -s -- --prefix ~/.local
   export PATH="$HOME/.local/bin:$PATH"
   ```

2. リポジトリをホストに取得し、[bootstrap.sh](bootstrap.sh) でコンテナ `nixcli` を作ります。Nix のインストールまで自動で進みます。

   ```bash
   git clone https://github.com/Naruto-Takahashi/nix-config.git ~/ghq/github.com/Naruto-Takahashi/nix-config
   bash ~/ghq/github.com/Naruto-Takahashi/nix-config/hosts/distrobox/bootstrap.sh
   ```

3. SSH 鍵をコンテナの `$HOME` にコピーします。

   ```bash
   mkdir -p ~/distrobox-homes/nixcli-dev/.ssh
   cp ~/.ssh/id_ed25519 ~/.ssh/id_ed25519.pub ~/.ssh/known_hosts ~/distrobox-homes/nixcli-dev/.ssh/
   chmod 700 ~/distrobox-homes/nixcli-dev/.ssh
   chmod 600 ~/distrobox-homes/nixcli-dev/.ssh/id_ed25519
   ```

4. コンテナの中にもリポジトリを取得し、適用します。`$HOME` を環境変数から読むため、`--impure` が必要です。

   ```bash
   distrobox enter nixcli -- bash -c '
     . ~/.nix-profile/etc/profile.d/nix.sh
     mkdir -p ~/ghq/github.com/Naruto-Takahashi
     cd ~/ghq/github.com/Naruto-Takahashi
     git clone git@github.com:Naruto-Takahashi/nix-config.git
     cd nix-config
     nix run --impure github:nix-community/home-manager -- switch --flake .#distrobox --impure
   '
   ```

5. Yazi の配色を作ります。このホストには壁紙連動の仕組みがないため、決まった色で1回だけ作ります。

   ```bash
   distrobox enter nixcli -- bash -c '
     sed -e "s/@@COMPLEMENT@@/#f2d4ad/g" -e "s/@@ERROR@@/#ffb4ab/g" \
         -e "s/@@SECONDARY@@/#bbc7db/g" -e "s/@@TERTIARY@@/#d7bde4/g" \
         -e "s/@@TEXT@@/#e1e2e8/g" -e "s/@@TRIAD@@/#f2adcb/g" \
         ~/.config/yazi/theme-template.toml > ~/.config/yazi/theme.toml
   '
   ```

## ホストから呼び出す

ホストの `~/.zshrc` に次の関数を書くと、`nixcli` でコンテナに入り、`exit` でホストに戻れます。

```bash
nixcli() {
  if ! command -v distrobox >/dev/null 2>&1; then
    echo "distroboxが見つかりません" >&2
    return 1
  fi
  local dev_home="$HOME/distrobox-homes/nixcli-dev"
  env \
    -u 'BASH_FUNC__module_raw%%' -u 'BASH_FUNC_ml%%' -u 'BASH_FUNC_module%%' \
    -u 'BASH_FUNC_scl%%' -u 'BASH_FUNC_switchml%%' -u 'BASH_FUNC_which%%' \
    distrobox enter nixcli -- env \
      PATH="$dev_home/.local/state/nix/profiles/home-manager/home-path/bin:$dev_home/.nix-profile/bin:/usr/bin:/bin" \
      CONTAINER_HOST="unix:///run/user/$(id -u)/podman/podman.sock" \
      bash -c "cd \"$dev_home\" && exec zsh"
}
```

- `-u 'BASH_FUNC_…'` は、大学や職場の Lmod (`module` コマンド) がある環境でのエラーを防ぎます。
- `CONTAINER_HOST` を指定すると、コンテナ内の `podman` からホストのコンテナを操作できます。先にホストで `systemctl --user enable --now podman.socket` を実行します。

> [!WARNING]
> ログインシェルはコンテナ経由にしないでください。コンテナが起動しないと、ホストにログインできなくなります。ホストにも zsh や Neovim などの最低限の道具を、単体のバイナリで入れておくと安全です。
