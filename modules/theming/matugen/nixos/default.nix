# =========================================================================
# matugen NixOS 連携モジュール
# =========================================================================
# matugen は設定を ~/.config/matugen/config.toml から読むので、このフォルダごと
# ~/.config/matugen にリンクする。壁紙ピッカー (wppicker.sh) も同じ場所に入り、
# Hyprland のキーバインドと Waybar から呼ばれる。
# matugen 本体は hosts/nixos/configuration.nix で入れている。
{ config, dotfilesPath, ... }:

{
  xdg.configFile."matugen".source =
    config.lib.file.mkOutOfStoreSymlink "${dotfilesPath}/modules/theming/matugen/nixos";
}
