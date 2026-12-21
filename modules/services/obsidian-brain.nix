# =========================================================================
# Obsidian External Brain (Medallion × Johnny.Decimal 1X.YZ) 連携モジュール
# =========================================================================
# 責務の分離:
# - Vault構造・ルール・Skill (.agents/skills/obsidian-brain/SKILL.md) および
#   機械実行スクリプト本体 (_scripts/ob.sh, _scripts/sync.sh, _scripts/check-secrets.sh) は
#   すべて obsidian-vault リポジトリ側が正本として自己完結保持する。
# - 本モジュール (nix-config) は純粋な OS インフラ配線のみを担う:
#   1. ripgrep / git / gitleaks 等の依存を PATH に保証して Vault 内の _scripts/*.sh を呼ぶラッパー
#   2. Claude Code / Antigravity CLI の skills ディレクトリから Vault 内 SKILL.md への結線
#   3. グローバル指示 (CLAUDE.md / GEMINI.md) への最小ポインタ注入
#   4. 30分おきの自動同期タイマー (Linux: systemd.user / macOS: launchd.agents)
{
  config,
  pkgs,
  lib,
  ...
}:

let
  cfg = config.services.obsidianBrain;

  orcaChatSkillsDir =
    if pkgs.stdenv.hostPlatform.isDarwin then
      "Library/Application Support/orca/antigravity-chat/config/skills"
    else
      ".config/orca/antigravity-chat/config/skills";

  # --- 双方向Git自動同期ラッパー (実体は Vault 内の _scripts/sync.sh) ---
  obsidian-vault-sync = pkgs.writeShellApplication {
    name = "obsidian-vault-sync";
    runtimeInputs = [
      pkgs.bash
      pkgs.git
      pkgs.openssh
      pkgs.coreutils
      pkgs.gitleaks
    ];
    text = ''
      export OBSIDIAN_VAULT_PATH="''${OBSIDIAN_VAULT_PATH:-${cfg.vaultPath}}"
      if [ ! -f "$OBSIDIAN_VAULT_PATH/_scripts/sync.sh" ]; then
        echo "obsidian-vault-sync: $OBSIDIAN_VAULT_PATH/_scripts/sync.sh が見つからないためスキップ"
        exit 0
      fi
      exec bash "$OBSIDIAN_VAULT_PATH/_scripts/sync.sh" "$@"
    '';
  };

  # --- CLAUDE.md / GEMINI.md に注入する最小限の外部脳ポインタ ---
  # ルール本文は Vault 側の正本 (AGENTS.md / SKILL.md) にのみ置き、グローバル指示には
  # 「場所」「発火タイミング」「正本への参照」だけを持たせて二重管理・競合を防ぐ。
  obsidianBrainInstructions = ''
    ---

    ## Obsidian External Brain 連携

    - **外部脳 (Vault) の場所**: `${cfg.vaultPath}`（CLI: `brain` / `AGENT_BRAIN_VAULT` 設定済み、スキル: `brain-reflect`・`obsidian-brain`）
    - **セッション開始時**: まず `brain brief` を実行し、進行中案件・未処理 `00-inbox/`・反復シグナルを把握する。
    - **検索・記録・運用ルール**: 検索は `brain find "<語>"`、閲覧は `brain read`、記録は `brain capture` / `brain journal add` / `brain note new` を使用し、運用規則は `${cfg.vaultPath}/AGENTS.md` を正本とする。
  '';
in
{
  options.services.obsidianBrain = {
    enable = lib.mkEnableOption "Obsidian External Brain 連携 (brain CLI / Skill配線 / 自動git sync)";

    vaultPath = lib.mkOption {
      type = lib.types.str;
      default = "${config.home.homeDirectory}/ghq/github.com/Naruto-Takahashi/obsidian-vault";
      description = ''
        Obsidian Vault (obsidian-vault リポジトリ) のローカルパス。
        WSL では /mnt/c/Users/tnaru/Obsidian/Vault、Mac/NixOS では
        ~/ghq/github.com/Naruto-Takahashi/obsidian-vault を指す。
      '';
    };
  };

  config = lib.mkIf cfg.enable {
    home.packages = [
      obsidian-vault-sync
      pkgs.gitleaks
    ];

    home.sessionVariables = {
      OBSIDIAN_VAULT_PATH = cfg.vaultPath;
      AGENT_BRAIN_VAULT = cfg.vaultPath;
    };

    # Claude Code, Codex CLI, Antigravity CLI 各々のグローバル指示に最小ポインタを注入
    programs.claudeCode.extraInstructions = [ obsidianBrainInstructions ];
    programs.codexCli.extraInstructions = [ obsidianBrainInstructions ];
    programs.antigravityCli.extraInstructions = [ obsidianBrainInstructions ];

    # Vault 自体が持つ .agents/skills/obsidian-brain/SKILL.md を
    # Claude Code, Antigravity CLI, Orca の各グローバルスキルへ直結する。
    home.file.".claude/skills/obsidian-brain/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/obsidian-brain/SKILL.md";
    home.file.".agents/skills/obsidian-brain/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/obsidian-brain/SKILL.md";
    home.file.".gemini/skills/obsidian-brain/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/obsidian-brain/SKILL.md";
    home.file.".gemini/config/skills/obsidian-brain/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/obsidian-brain/SKILL.md";
    home.file."${orcaChatSkillsDir}/obsidian-brain/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/obsidian-brain/SKILL.md";
    home.file.".claude/skills/brain-reflect/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/brain-reflect/SKILL.md";
    home.file.".agents/skills/brain-reflect/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/brain-reflect/SKILL.md";
    home.file.".gemini/skills/brain-reflect/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/brain-reflect/SKILL.md";
    home.file."${orcaChatSkillsDir}/brain-reflect/SKILL.md".source =
      config.lib.file.mkOutOfStoreSymlink "${cfg.vaultPath}/.agents/skills/brain-reflect/SKILL.md";

    # 旧 @bitbonsai/mcpvault 設定を空にして不要な Node.js MCP 起動を防ぐ
    home.file.".gemini/config/mcp_config.json".text = builtins.toJSON {
      mcpServers = { };
    };

    # Vault ディレクトリ初期化 & ~/.claude.json に残存する旧 obsidian MCP 定義の自動クリーンアップ
    # (旧 MCP 撤去の移行処理。全ホストで一度 switch した後、2026-12 以降に削除してよい)
    home.activation.setupObsidianBrain = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
      $DRY_RUN_CMD mkdir -p $VERBOSE_ARG "${cfg.vaultPath}"
      if [ -f "$HOME/.claude.json" ] && ${pkgs.jq}/bin/jq -e '.mcpServers.obsidian' "$HOME/.claude.json" >/dev/null 2>&1; then
        $DRY_RUN_CMD ${pkgs.jq}/bin/jq 'del(.mcpServers.obsidian)' "$HOME/.claude.json" > "$HOME/.claude.json.tmp"
        $DRY_RUN_CMD mv "$HOME/.claude.json.tmp" "$HOME/.claude.json"
      fi
    '';

    # --- Linux / WSL: systemd --user タイマー (30分おきに双方向sync) ---
    systemd.user.services = lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
      obsidian-vault-sync = {
        Unit.Description = "Obsidian Vault の双方向 git sync (pull --rebase & gitleaks & commit & push)";
        Service = {
          Type = "oneshot";
          ExecStart = "${obsidian-vault-sync}/bin/obsidian-vault-sync";
        };
      };
    };
    systemd.user.timers = lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
      obsidian-vault-sync = {
        Unit.Description = "obsidian-vault-sync を30分おきに実行";
        Timer = {
          OnStartupSec = "5m";
          OnUnitActiveSec = "30m";
          Persistent = true;
        };
        Install.WantedBy = [ "timers.target" ];
      };
    };

    # --- macOS: launchd エージェント (30分おきに双方向sync) ---
    launchd.agents = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
      obsidian-vault-sync = {
        enable = true;
        config = {
          ProgramArguments = [ "${obsidian-vault-sync}/bin/obsidian-vault-sync" ];
          StartInterval = 1800;
          RunAtLoad = true;
          # /tmp は再起動で消えるため、Console.app からも見える ~/Library/Logs に置く
          StandardOutPath = "${config.home.homeDirectory}/Library/Logs/obsidian-vault-sync.log";
          StandardErrorPath = "${config.home.homeDirectory}/Library/Logs/obsidian-vault-sync.err";
        };
      };
    };
  };
}
