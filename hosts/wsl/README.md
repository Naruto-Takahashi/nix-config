# hosts/wsl — WSL2 (Windows)

> **役割**: Windows 上の WSL2。Home Manager のスタンドアロン構成 (`homeConfigurations.wsl`)。WSL 側 (Linux) の設定と、Windows 側 (komorebi / YASB / AutoHotkey / Kanata) の設定をまとめて管理し、`sync-win` で Windows に反映する
> **適用**: `just switch` のあと、`just sync-win` (Windows 側へ設定を同期)
> **初回セットアップ**: [docs/setup-wsl.md](../../docs/setup-wsl.md)

## 補足

WSL からは Windows 側の物理キーボードを直接掴めないため、Kanata は Windows 側のバイナリとして動く。Windows 側のファイルを変えたときは `just sync-win` を忘れない。
