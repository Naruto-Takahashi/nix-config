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
    # CLI の mcp add は対話的 OAuth を開始するため、既存 TOML を検証し、
    # 未登録の場合だけ追加する。認証情報は各マシンの Codex が管理する。
    home.activation.beeperCodexMcp = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin (
      lib.hm.dag.entryAfter [ "writeBoundary" ] ''
        run ${pkgs.python3}/bin/python3 -c '
import pathlib, sys, tomllib
path = pathlib.Path.home() / ".codex" / "config.toml"
try:
    content = path.read_text() if path.exists() else ""
    servers = tomllib.loads(content).get("mcp_servers", {})
    if not isinstance(servers, dict):
        raise ValueError("mcp_servers is not a table")
    if "beeper" in servers or "beeper-oauth" in servers:
        print("Beeper MCP: 既存の Codex 設定を保持します")
    else:
        updated = content + "\n[mcp_servers.beeper-oauth]\nurl = \"http://localhost:23373/v0/mcp\"\n"
        tomllib.loads(updated)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(updated)
except (OSError, ValueError, tomllib.TOMLDecodeError) as error:
    print(f"Beeper MCP: Codex の設定を更新できません: {error}", file=sys.stderr)
    sys.exit(1)
'
      ''
    );
  };
}
