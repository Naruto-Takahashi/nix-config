# =========================================================================
# matugen WSL 連携モジュール
# =========================================================================
# 壁紙から抽出したパレットを ~/.local/bin/matugen-apply 経由で、Windows 側の
# YASB / komorebi と WSL 側の各ツールへ反映する。matugen-apply は YASB の
# wallpapers ウィジェット、壁紙ピッカー、sync-win から呼ばれる。
{
  config,
  pkgs,
  dotfilesPath,
  ...
}:

{
  home.packages = [
    pkgs.matugen
  ];

  xdg.configFile."matugen-wsl" = {
    source = config.lib.file.mkOutOfStoreSymlink "${dotfilesPath}/modules/theming/matugen/wsl";
    force = true;
  };
  home.file.".local/bin/matugen-apply" = {
    source = config.lib.file.mkOutOfStoreSymlink "${dotfilesPath}/modules/theming/matugen/wsl/matugen-apply.sh";
    force = true;
  };
  home.file.".local/bin/wallpaper-pick" = {
    source = config.lib.file.mkOutOfStoreSymlink "${dotfilesPath}/modules/theming/matugen/wsl/wallpaper-pick.sh";
    force = true;
  };
  home.file.".local/bin/wallpaper-pick-popup" = {
    source = config.lib.file.mkOutOfStoreSymlink "${dotfilesPath}/modules/theming/matugen/wsl/wallpaper-pick-popup.sh";
    force = true;
  };
}
