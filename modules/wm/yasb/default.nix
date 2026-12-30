# =========================================================================
# YASB (Yet Another Status Bar) 宣言的設定モジュール
# =========================================================================
{ config, dotfilesPath, ... }:

{
  # --- YASB設定ディレクトリ ---
  # 設定ファイル一式を配置するディレクトリへのシンボリックリンク．
  xdg.configFile."yasb" = {
    source = config.lib.file.mkOutOfStoreSymlink "${dotfilesPath}/modules/wm/yasb";
    force = true;
  };
}
