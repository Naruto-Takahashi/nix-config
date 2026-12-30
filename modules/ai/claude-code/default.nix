# =========================================================================
# Claude Code 宣言的設定モジュール (~/.claude/CLAUDE.md)
# =========================================================================
# CLAUDE.md はこのモジュールが唯一のオーナーとして生成する。追加ルールは下の一覧に足す。
{
  config,
  lib,
  pkgs,
  ...
}:

let
  orcaProfiles =
    if pkgs.stdenv.hostPlatform.isDarwin then
      "Library/Application Support/orca/claude-profiles"
    else
      ".config/orca/claude-profiles";

  # 常に読み込まれるスキル一覧から外すスキル。settings.json の skillOverrides に
  # 書き足すだけなので、元に戻すときは項目を消さずに "on" にする。
  # 値: "on" / "name-only" / "user-invocable-only" / "off"
  skillOverrides = {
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
in
{
  home.file.".claude/CLAUDE.md".text = lib.concatStringsSep "\n\n" [
    (builtins.readFile ./CLAUDE.md)
    (builtins.readFile ../common-rules.md)
    (import ../../services/obsidian-instructions.nix config.services.obsidianBrain.vaultPath)
  ];

  # settings.json は管理しない: Claude Code 本体・Orca (hooks 注入)・/config が書き込むため、
  # 読み取り専用の宣言的ファイルにすると承認記録や設定変更が書けなくなる。
  # skillOverrides の宣言した項目だけを、通常用と Orca のプロファイル用の両方に書き足す。
  home.activation.claudeSkillOverrides = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    PATH="${pkgs.jq}/bin:$PATH" run ${pkgs.bash}/bin/bash ${./merge-skill-overrides.sh} \
      ${lib.escapeShellArg (builtins.toJSON skillOverrides)} \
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
}
