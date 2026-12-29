# =========================================================================
# NixOS 環境用 Home Manager 設定ファイル
# =========================================================================
{
  config,
  pkgs,
  ...
}:

{
  # -----------------------------------------------------------------------
  # 各種機能・アプリケーションモジュールの読み込み
  # -----------------------------------------------------------------------
  imports = [
    ../../profiles/core.nix
    ../../profiles/ai-agent.nix
    ../../modules/gui/wezterm
    ../../modules/theming/matugen
    ../../modules/wm/hyprland
    ../../modules/gui/vivaldi
    ../../modules/gui/vivaldi/linux.nix
    ../../modules/ai/orca
  ];

  # Orca デスクトップアプリの有効化
  programs.orca.enable = true;

  # ユーザーメタデータ
  home.username = "nalt";
  home.homeDirectory = "/home/nalt";
  home.stateVersion = "25.11";

  # Home Manager 自体の管理を有効化
  programs.home-manager.enable = true;

  # インストールするパッケージの定義 (NixOS固有パッケージ)
  home.packages = with pkgs; [
    smassh # タイピング練習 TUI
    hackgen-nf-font # WezTerm で指定しているフォント
    feh # 画像ビューア
    gcc
    gnumake
    python3
    nodejs_22
    xclip
    wl-clipboard
    kanata
  ];

  # Nixでインストールしたフォントを認識させる
  fonts.fontconfig.enable = true;

  # デフォルトターミナル環境変数の設定
  home.sessionVariables = {
    TERMINAL = "wezterm";
    # NixOS には /etc/ssl/cert.pem もハッシュ名の証明書リンクもないため、
    # 外部配布のバイナリ（Orca が落とす Antigravity の agy_acp_server.par など）が
    # 内蔵 OpenSSL の既定パスで CA を見つけられず CERTIFICATE_VERIFY_FAILED になる。
    # OpenSSL が必ず参照する SSL_CERT_FILE で明示する。
    SSL_CERT_FILE = "/etc/ssl/certs/ca-certificates.crt";
  };

  # カーソルテーマの設定 (Bibata Modern Ice)
  home.pointerCursor = {
    enable = true;
    gtk.enable = true;
    x11.enable = true;
    package = pkgs.bibata-cursors;
    name = "Bibata-Modern-Ice";
    size = 24;
  };

  # Bash の基本設定
  programs.bash = {
    enable = true;
  };

  # Fcitx5 の入力メソッド設定 (US配列キーボード + Mozc) をコードで管理
  xdg.configFile."fcitx5/profile".text = ''
    [Groups/0]
    Name=Default
    Default Layout=us
    IMList/0/Name=keyboard-us
    IMList/1/Name=mozc

    [Groups]
    NumberOfGroups=1
  '';

}
