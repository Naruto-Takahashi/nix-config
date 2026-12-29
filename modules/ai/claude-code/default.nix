# =========================================================================
# Claude Code 宣言的設定モジュール (~/.claude/CLAUDE.md)
# =========================================================================
# CLAUDE.md はこのモジュールが唯一のオーナーとして生成する。他モジュール
# (obsidian-brain 等) が独自ルールを注入したい場合は home.file を直接触らず、
# programs.claudeCode.extraInstructions に文字列を追加すること。
{
  config,
  lib,
  pkgs,
  ...
}:

let
  cfg = config.programs.claudeCode;
  orcaProfiles =
    if pkgs.stdenv.hostPlatform.isDarwin then
      "Library/Application Support/orca/claude-profiles"
    else
      ".config/orca/claude-profiles";
in
{
  options.programs.claudeCode = {
    enable = lib.mkEnableOption "Claude Code の宣言的設定";

    extraInstructions = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [ ];
      description = ''
        CLAUDE.md に追記する追加ルール (Markdown 文字列)。
        機能ごとに独立したモジュール (例: obsidian-brain) がここに
        追記することで、CLAUDE.md 生成のオーナーシップを本モジュールに
        一本化しつつ、各機能のルール定義は元のモジュール側に置ける。
      '';
    };

    skillOverrides = lib.mkOption {
      type = lib.types.attrsOf (
        lib.types.enum [
          "on"
          "name-only"
          "user-invocable-only"
          "off"
        ]
      );
      default = {
        # agent-skills で配置しているスキルと同じものが claude.ai からも同期される
        "anthropic-skills:pdf" = "off";
        "anthropic-skills:skill-creator" = "off";
        "anthropic-skills:xlsx" = "off";
        # 自動で発動する必要がない組み込みスキル (/ メニューからは呼べる)
        "claude-approvals" = "user-invocable-only";
        "eval-builder" = "user-invocable-only";
        "fewer-permission-prompts" = "user-invocable-only";
        "keybindings-help" = "user-invocable-only";
      };
      description = ''
        常に読み込まれるスキル一覧から外すスキル。settings.json の skillOverrides に
        書き足すだけなので、元に戻すときは項目を消さずに "on" にする。
      '';
    };
  };

  config = lib.mkIf cfg.enable {
    home.file.".claude/CLAUDE.md".text = lib.concatStringsSep "\n\n" (
      [
        (builtins.readFile ./CLAUDE.md)
        (builtins.readFile ../common-rules.md)
      ]
      ++ cfg.extraInstructions
    );

    # settings.json は管理しない: Claude Code 本体・Orca (hooks 注入)・/config が書き込むため、
    # 読み取り専用の宣言的ファイルにすると承認記録や設定変更が書けなくなる。
    # skillOverrides の宣言した項目だけを、通常用と Orca のプロファイル用の両方に書き足す。
    home.activation.claudeSkillOverrides = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
      PATH="${pkgs.jq}/bin:$PATH" run ${pkgs.bash}/bin/bash ${./merge-skill-overrides.sh} \
        ${lib.escapeShellArg (builtins.toJSON cfg.skillOverrides)} \
        "$HOME/.claude/settings.json" "$HOME/${orcaProfiles}"/*/home/settings.json
    '';

    home.activation.beeperClaudeMcp = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin (
      lib.hm.dag.entryAfter [ "writeBoundary" ] ''
        claude_config="$HOME/.claude.json"
        if [ -f "$claude_config" ] && ! ${pkgs.jq}/bin/jq -e 'type == "object" and ((.mcpServers // {}) | type == "object")' "$claude_config" >/dev/null; then
          echo "Beeper MCP: Claude Code の設定を解析できないため追加を省略します" >&2
        elif [ -f "$claude_config" ] && ${pkgs.jq}/bin/jq -e '(.mcpServers // {}) | has("beeper") or has("beeper-oauth")' "$claude_config" >/dev/null; then
          echo "Beeper MCP: 既存の Claude Code 設定を保持します"
        elif [ -x "$HOME/.local/bin/claude" ]; then
          run "$HOME/.local/bin/claude" mcp add --transport http --scope user beeper-oauth http://localhost:23373/v0/mcp
        else
          echo "Beeper MCP: Claude Code が見つからないため追加を省略します" >&2
        fi
      ''
    );
  };
}
