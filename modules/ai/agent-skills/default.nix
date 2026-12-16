# =========================================================================
# AI エージェント用共通スキル (Agent Skills) 宣言的配置モジュール
# =========================================================================
# Claude Code (~/.claude/skills), Antigravity CLI (~/.gemini/skills),
# Orca (~/.agents/skills & ~/Library/Application Support/orca/antigravity-chat/config/skills)
# に共通で配備する汎用エンジニアリング・ワークフロースキル群。
# 上流リポジトリは flake inputs (flake.lock) で固定し、週次の lock 更新で追従する。
{
  config,
  lib,
  pkgs,
  skillSources,
  ...
}:

let
  cfg = config.programs.agentSkills;

  vercelSkillsSrc = skillSources.vercel-skills;
  anthropicsSkillsSrc = skillSources.anthropic-skills;
  vercelAgentSkillsSrc = skillSources.vercel-agent-skills;
  mattpocockSkillsSrc = skillSources.mattpocock-skills;
  emilkowalskiSkillsSrc = skillSources.emilkowalski-skills;
  imozuruSkillsSrc = skillSources.imozuru-skills;
  huashuMotionSrc = skillSources.huashu-motion-skills;
  xPostReaderSrc = skillSources.x-post-reader-skills;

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

  # 自作スキル: 実体 (正本) は各リポジトリ側に置き、ここからシンボリックリンクで配置する
  # (obsidian-brain と同じ方式。リポジトリ側の編集が、再 switch なしで即座に反映される)。
  # リポジトリを clone していないマシンではリンク切れになるだけで、実害はない。
  localSkills = {
    # デスクトップペット「もちペット」の開発・拡張の知見と手順 (Naruto-Takahashi/mochi-pet、プライベート)
    mochi-pet = "${config.home.homeDirectory}/ghq/github.com/Naruto-Takahashi/mochi-pet/skills/mochi-pet";
    # 学術スライド (輪講・学会・審査会) を DADS Wine で作る手順と判断基準 (Naruto-Takahashi/academic-slides、ローカルのみ)
    academic-slides = "${config.home.homeDirectory}/ghq/github.com/Naruto-Takahashi/academic-slides/skills/academic-slides";
    # 静かで読みやすいドキュメントサイト・図表集のデザイン一式 (白地・黒い帯・くすんだ5色)。実体はこのリポジトリの skills/ 以下
    docs-site-design = "${config.home.homeDirectory}/ghq/github.com/Naruto-Takahashi/nix-config/modules/ai/agent-skills/skills/docs-site-design";
    # デジタル庁デザインシステム (DADS) の知見で作る、一目で分かる図 (強調1色・直接ラベル・コントラスト検査つき)
    dads-figure = "${config.home.homeDirectory}/ghq/github.com/Naruto-Takahashi/nix-config/modules/ai/agent-skills/skills/dads-figure";
    # Orca の並列ワーカー運用 (worktree の親子付け・割り振り・クロスモデルレビュー・decision gate・片付け)
    orca-parallel-workers = "${config.home.homeDirectory}/ghq/github.com/Naruto-Takahashi/nix-config/modules/ai/agent-skills/skills/orca-parallel-workers";
  };

  deployLocalSkill = name: path: {
    ".claude/skills/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
    ".agents/skills/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
    ".gemini/skills/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
    ".gemini/config/skills/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
    "${orcaChatSkillsDir}/${name}".source = config.lib.file.mkOutOfStoreSymlink path;
  };

  localSkillsFiles = lib.mkIf cfg.enableLocalSkills (
    lib.mkMerge (lib.mapAttrsToList deployLocalSkill localSkills)
  );

  findSkillsFiles = lib.mkIf cfg.enableFindSkills (
    deploySkill "find-skills" "${vercelSkillsSrc}/skills/find-skills"
  );

  frontendSkillsFiles = lib.mkIf cfg.enableFrontendSkills (
    lib.mkMerge [
      (deploySkill "frontend-design" "${anthropicsSkillsSrc}/skills/frontend-design")
      (deploySkill "web-design-guidelines" "${vercelAgentSkillsSrc}/skills/web-design-guidelines")
      # ジェスチャー・spring・半透明素材などの「動きと手触り」。書体は frontend-design と方針が違う (システムフォント優先) ので、UI の操作感の話のときだけ使う
      (deploySkill "apple-design" "${emilkowalskiSkillsSrc}/skills/apple-design")
    ]
  );

  architectureSkillsFiles = lib.mkIf cfg.enableArchitectureSkills (
    lib.mkMerge [
      (deploySkill "improve-codebase-architecture" "${mattpocockSkillsSrc}/skills/engineering/improve-codebase-architecture")
      (deploySkill "codebase-design" "${mattpocockSkillsSrc}/skills/engineering/codebase-design")
    ]
  );

  # 注意: 問いが検索語として外部の検索サービスに送られるため、機密性のある調べ物には使わない。
  researchSkillsFiles = lib.mkIf cfg.enableResearchSkills (
    deploySkill "imozuru" "${imozuruSkillsSrc}/skills/imozuru"
  );

  # 注意: bin/om は ../../../cli/om.js を探すため、スキル単体ではなく repo ごと store に入る flake input を使う。
  # 動画の書き出しには Node 22+・Chrome・FFmpeg が要る (FFmpeg は下の home.packages で入れる。ブラウザ (Chrome / Chromium / Edge / Brave) は未管理。Mac では hosts/mac/darwin.nix の cask で Brave を入れる。Vivaldi は書き出しが止まるので使えない)。
  videoSkillsFiles = lib.mkIf cfg.enableVideoSkills (
    deploySkill "huashu-motion" "${huashuMotionSrc}/skills/huashu-motion"
  );

  # 注意: 非公式のミラー API (fxtwitter) 経由で読むため、ミラーが止まると使えない。読むポストの URL や検索語が外部のミラーに送られる。
  socialSkillsFiles = lib.mkIf cfg.enableSocialSkills (deploySkill "x-post-reader" xPostReaderSrc);

  workflowSkillsFiles = lib.mkIf cfg.enableWorkflowSkills (
    lib.mkMerge [
      (deploySkill "grill-me" "${mattpocockSkillsSrc}/skills/productivity/grill-me")
      (deploySkill "grilling" "${mattpocockSkillsSrc}/skills/productivity/grilling")
      (deploySkill "diagnosing-bugs" "${mattpocockSkillsSrc}/skills/engineering/diagnosing-bugs")
      (deploySkill "skill-creator" "${anthropicsSkillsSrc}/skills/skill-creator")
      (deploySkill "xlsx" "${anthropicsSkillsSrc}/skills/xlsx")
      (deploySkill "pdf" "${anthropicsSkillsSrc}/skills/pdf")
    ]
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
      description = "コードベース設計・アーキテクチャ改善スキル (improve-codebase-architecture / codebase-design) を配置するかどうか。";
    };

    enableResearchSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "リサーチスキル (imozuru: 引用をたどって一次情報まで調べる) を配置するかどうか。";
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
      description = "自作スキル (mochi-pet / academic-slides / docs-site-design / dads-figure。実体は各リポジトリ側) をシンボリックリンクで配置するかどうか。";
    };

    enableWorkflowSkills = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "開発ワークフロー・データ解析スキル (grill-me, grilling, diagnosing-bugs, skill-creator, xlsx, pdf) を配置するかどうか。";
    };
  };

  config = lib.mkIf cfg.enable {
    # huashu-motion の書き出し (動画・音声の合成) に必要。
    home.packages = lib.mkIf cfg.enableVideoSkills [ pkgs.ffmpeg ];

    home.file = lib.mkMerge [
      findSkillsFiles
      frontendSkillsFiles
      architectureSkillsFiles
      workflowSkillsFiles
      researchSkillsFiles
      videoSkillsFiles
      socialSkillsFiles
      localSkillsFiles
    ];
  };
}
