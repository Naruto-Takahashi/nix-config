# =========================================================================
# Antigravity CLI 宣言的設定モジュール (~/.gemini/GEMINI.md)
# =========================================================================
# Antigravity CLI (agy) は ~/.gemini/GEMINI.md をグローバル指示として読み込む。
# GEMINI.md はこのモジュールが唯一のオーナーとして生成する。追加ルールは下の一覧に足す。
{
  config,
  lib,
  pkgs,
  ...
}:

{
  home.file.".gemini/GEMINI.md".text = lib.concatStringsSep "\n\n" [
    (builtins.readFile ./GEMINI.md)
    (builtins.readFile ../common-rules.md)
    (import ../../services/obsidian-instructions.nix config.services.obsidianBrain.vaultPath)
  ];

  # MCP の設定は agy 自身も更新するため、ファイル全体を管理しない。
  # 既存の Beeper 接続と認証設定は上書きしない。
  home.activation.beeperAntigravityMcp = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin (
    lib.hm.dag.entryAfter [ "writeBoundary" ] ''
      mcp_config="$HOME/.gemini/config/mcp_config.json"
      if [ -f "$mcp_config" ] && ! ${pkgs.jq}/bin/jq -e 'type == "object" and ((.mcpServers // {}) | type == "object")' "$mcp_config" >/dev/null; then
        echo "Beeper MCP: Antigravity の設定を解析できないため追加を省略します" >&2
      elif [ -f "$mcp_config" ] && ${pkgs.jq}/bin/jq -e '(.mcpServers // {}) | has("beeper")' "$mcp_config" >/dev/null; then
        echo "Beeper MCP: 既存の Antigravity 設定を保持します"
      elif [ -x "$HOME/.local/bin/agy" ]; then
        run "$HOME/.local/bin/agy" mcp add --type stdio beeper ${pkgs.nodejs_22}/bin/npx -y @beeper/mcp-remote
      else
        echo "Beeper MCP: agy が見つからないため追加を省略します" >&2
      fi
    ''
  );
}
