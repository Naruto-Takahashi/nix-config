# =========================================================================
# AeroSpace タイリングウィンドウマネージャ宣言的設定モジュール
# =========================================================================
# キーバインドを変更したら modules/wm/aerospace/README.md も直すこと
# (このファイルから自動生成されるドキュメントではないため乖離に注意)。
{
  config,
  pkgs,
  dotfilesPath,
  ...
}:

{
  # AeroSpace自身の`start-at-login`はmacOSのログインアイテムとして働くため、
  # ログインセッションが完全に立ち上がる前に起動してしまうことがある。
  # その場合カスタム設定(キーバインド・gaps等)を読み込めずデフォルト値
  # (ギャップ0・独自バインド無し)のまま起動してしまう。
  # ログイン後に少し待ってから reload-config を確実に行う。
  launchd.agents.aerospace-reload-config = {
    enable = true;
    config = {
      ProgramArguments = [
        "/bin/sh"
        "-c"
        "sleep 20 && /opt/homebrew/bin/aerospace reload-config"
      ];
      RunAtLoad = true;
      StandardOutPath = "/tmp/aerospace-reload-config.out.log";
      StandardErrorPath = "/tmp/aerospace-reload-config.err.log";
    };
  };

  # --- AeroSpace設定 ---
  # 設定ファイル (aerospace.toml) はリポジトリ実ファイルへの直結リンクで配置する。
  # switch 不要で aerospace reload-config による即時反映が可能。
  xdg.configFile."aerospace/aerospace.toml".source =
    config.lib.file.mkOutOfStoreSymlink "${dotfilesPath}/modules/wm/aerospace/aerospace.toml";
}
