# =========================================================================
# Codex CLI 宣言的設定モジュール (~/.codex/AGENTS.md)
# =========================================================================
# Codex CLI は ~/.codex/AGENTS.md をグローバル指示として読み込む。
# AGENTS.md はこのモジュールが唯一のオーナーとして生成する。他モジュール
# (obsidian-brain 等) が独自ルールを注入したい場合は home.file を直接触らず、
# programs.codexCli.extraInstructions に文字列を追加すること。
{
  config,
  lib,
  pkgs,
  ...
}:

let
  cfg = config.programs.codexCli;
in
{
  options.programs.codexCli = {
    enable = lib.mkEnableOption "Codex CLI の宣言的設定";

    extraInstructions = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [ ];
      description = ''
        AGENTS.md に追記する追加ルール (Markdown 文字列)。
        機能ごとに独立したモジュール (例: obsidian-brain) がここに
        追記することで、AGENTS.md 生成のオーナーシップを本モジュールに
        一本化しつつ、各機能のルール定義は元のモジュール側に置ける。
      '';
    };
  };

  config = lib.mkIf cfg.enable {
    home.packages = [ pkgs.codex ];

    home.file.".codex/AGENTS.md".text = lib.concatStringsSep "\n\n" (
      [
        (builtins.readFile ./AGENTS.md)
        (builtins.readFile ../common-rules.md)
      ]
      ++ cfg.extraInstructions
    );

    # config.toml は管理しない: Codex 本体 (ログイン・信頼済みプロジェクト記録) と Orca が
    # 書き込むため、読み取り専用の宣言的ファイルにすると設定変更が書けなくなる。
    # スキルは agent-skills モジュールが配備する ~/.agents/skills を Codex が参照する。
  };
}
