# sandbox — 使い捨てのコンテナ

wslc (WSL Containers) など、ホストのファイルが見えないコンテナで、普段と同じ CLI と Neovim を使うための最小構成です (`homeConfigurations.sandbox`)。使い捨てなので、root のまま動かします。

- 適用: コンテナ内で `just switch sandbox` (2回目から)
- GUI、systemd のユーザーサービス、キーリマップは含まない
- ホストと行き来しながら使うコンテナには、[distrobox](../distrobox/README.md) を使う

## 初回セットアップ

Nix が入っていて Flakes が使えるコンテナで、次を実行します。Nix を入れる手順は、使うイメージによって違うため、ここでは扱いません。

```bash
mkdir -p ~/ghq/github.com/Naruto-Takahashi
cd ~/ghq/github.com/Naruto-Takahashi
git clone https://github.com/Naruto-Takahashi/nix-config.git
cd nix-config
nix run github:nix-community/home-manager -- switch --flake .#sandbox
```
