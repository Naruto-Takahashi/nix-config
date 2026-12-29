# hosts/distrobox — sudo 無しの共有 Linux (rootless podman)

> **役割**: sudo が使えない共有 Linux ホスト上の、distrobox コンテナ内の CLI 環境。Home Manager のスタンドアロン構成 (`homeConfigurations.distrobox`)。GUI・systemd ユーザーサービス・カーネルのキー入力リマップは対象外
> **適用**: コンテナ内で `just switch`
> **初回セットアップ**: [docs/setup-distrobox.md](../../docs/setup-distrobox.md)

## 補足

ホストの `$HOME` とは共有しない設計 (共有すると、ホストが直接読む `.zshrc` などと Home Manager 管理のファイルが同じパスで衝突し、switch のたびに壊れるため)。実データを持たないコンテナ用の [sandbox](../sandbox/README.md) とは、コンテナの作り方が違う。
