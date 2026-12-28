# =========================================================================
# AI エージェント用共通スキル (Agent Skills) 宣言的配置モジュール
# =========================================================================
# Claude Code (~/.claude/skills), Antigravity CLI (~/.gemini/skills),
# Orca (~/.agents/skills & ~/Library/Application Support/orca/antigravity-chat/config/skills)
# に共通で配備する汎用エンジニアリング・ワークフロースキル群。
# 台帳の正本は catalog.json に置き、上流リポジトリは flake inputs (flake.lock) で固定する。
# catalog.json の projectSkills は常時読み込ませないため、ここでは配置しない (just skills-link で有効化)。
{
  config,
  lib,
  pkgs,
  skillSources,
  ...
}:

let
  cfg = config.programs.agentSkills;
  catalog = builtins.fromJSON (builtins.readFile ./catalog.json);
  localRepoBase = "${config.home.homeDirectory}/ghq/github.com/Naruto-Takahashi";

  orcaChatSkillsDir =
    if pkgs.stdenv.hostPlatform.isDarwin then
      "Library/Application Support/orca/antigravity-chat/config/skills"
    else
      ".config/orca/antigravity-chat/config/skills";

  deploySkill = name: src: {
    ".claude/skills/${name}".source = src;
    ".agents/skills/${name}".source = src;
    ".gemini/skills/${name}".source = src;
    ".gemini/config/skills/${name}".source = src;
    "${orcaChatSkillsDir}/${name}".source = src;
  };

  deployLocalSkill = name: path: {
    ".claude/skills/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
    ".agents/skills/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
    ".gemini/skills/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
    ".gemini/config/skills/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
    "${orcaChatSkillsDir}/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
  };

  mkUpstreamSource =
    spec:
    let
      root = skillSources.${spec.input};
    in
    if spec.subpath == "" then root else "${root}/${spec.subpath}";

  localRepoSkillsFiles = lib.mkMerge (
    lib.mapAttrsToList (
      name: spec:
      lib.mkIf cfg.${spec.option} (
        deployLocalSkill name "${localRepoBase}/nix-config/modules/ai/agent-skills/skills/${name}"
      )
    ) catalog.localRepoSkills
  );

  externalLocalSkillsFiles = lib.mkMerge (
    lib.mapAttrsToList (
      name: spec:
      lib.mkIf cfg.${spec.option} (deployLocalSkill name "${localRepoBase}/${spec.repo}/${spec.subpath}")
    ) catalog.externalLocalSkills
  );

  upstreamSkillsFiles = lib.mkMerge (
    lib.mapAttrsToList (
      name: spec: lib.mkIf cfg.${spec.option} (deploySkill name (mkUpstreamSource spec))
    ) catalog.upstreamSkills
  );
in
{
  options.programs.agentSkills = {
    enable = lib.mkEnableOption "AI エージェント共通スキルの配置";

    enableFindSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "vercel-labs/skills の find-skills (スキル探索・導入メタスキル) を配置するかどうか。";
    };

    enableFrontendSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "フロントエンド・UI/UX品質向上スキル (frontend-design / web-design-guidelines / apple-design) を配置するかどうか。";
    };

    enableArchitectureSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "コードベース設計・アーキテクチャ改善スキル (improve-codebase-architecture / codebase-design / domain-modeling) を配置するかどうか。";
    };

    enableResearchSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "リサーチスキル (imozuru: 引用をたどって一次情報まで調べる / imogui: 集めた原文を統合する) を配置するかどうか。";
    };

    enableVideoSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "動画制作スキル (huashu-motion: プロダクトのローンチ動画を HTML で作る) を配置するかどうか。";
    };

    enableSocialSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "SNS 閲覧スキル (x-post-reader: X の投稿・スレッド・返信を無料で読む) を配置するかどうか。";
    };

    enableLocalSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "自作スキル (catalog.json の localRepoSkills / externalLocalSkills) をシンボリックリンクで配置するかどうか。";
    };

    enableWorkflowSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "開発ワークフロー・データ解析スキル (grill-me, grilling, grill-with-docs, diagnosing-bugs, skill-creator, xlsx, pdf) を配置するかどうか。";
    };
  };

  config = lib.mkIf cfg.enable {
    # huashu-motion の書き出し (動画・音声の合成) に必要。
    home.packages = lib.mkIf cfg.enableVideoSkills [ pkgs.ffmpeg ];

    home.file = lib.mkMerge [
      localRepoSkillsFiles
      externalLocalSkillsFiles
      upstreamSkillsFiles
    ];
  };
}
