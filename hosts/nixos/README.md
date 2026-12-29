# hosts/nixos — NixOS

> **役割**: NixOS 機 (Hyprland のデスクトップ)。NixOS (システム) + Home Manager (ユーザー) の構成 (`nixosConfigurations.nixos`)
> **適用**: `just switch` (または `nixos-rebuild switch`)
> **初回セットアップ**: [docs/setup-nixos.md](../../docs/setup-nixos.md) (Tailscale + Sunshine のリモートデスクトップ設定を含む)

## 補足

- Kanata はシステムのサービスとして動かすため、Home Manager の `default.nix` ではなく [configuration.nix](configuration.nix) の `services.kanata` で設定する。
