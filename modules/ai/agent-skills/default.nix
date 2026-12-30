# =========================================================================
# AI エージェント用共通スキル (Agent Skills) 宣言的配置モジュール
# =========================================================================
# Claude Code (~/.claude/skills), Antigravity CLI (~/.gemini/skills),
# Orca (~/.agents/skills & ~/Library/Application Support/orca/antigravity-chat/config/skills)
# に共通のスキルを配置する。スキルの本体は非公開の agent-skills リポジトリに集約し、
# ここでは「どれをグローバルにするか」(catalog.json の global) とリンクだけを受け持つ。
# 本体は評価時に読まない (CI や clone 前の PC でも評価・ビルドできるようにするため)。
{
  config,
  lib,
  pkgs,
  skillSources,
  ...
}:

let
  # スキル本体のリポジトリを置く場所。変えるときは scripts/skills.py の SKILLS_REPO も揃える。
  repoDir = "${config.home.homeDirectory}/ghq/github.com/Naruto-Takahashi/agent-skills";
  # repoDir がないときに clone する URL (非公開なので SSH 鍵が必要)。
  repoUrl = "git@github.com:Naruto-Takahashi/agent-skills.git";

  catalog = builtins.fromJSON (builtins.readFile ./catalog.json);
  onlyGlobal = lib.filterAttrs (_: spec: spec.global);

  skillDirs = [
    ".claude/skills"
    ".agents/skills"
    ".gemini/skills"
    ".gemini/config/skills"
    (import ../orca-chat-skills-dir.nix pkgs)
  ];

  deploy =
    name: source:
    lib.listToAttrs (map (dir: lib.nameValuePair "${dir}/${name}" { inherit source; }) skillDirs);

  # agent-skills の作業ツリーへ直接リンクする。編集が再 switch なしで反映される。
  repoSkills = lib.mapAttrsToList (
    name: spec: deploy name (config.lib.file.mkOutOfStoreSymlink "${repoDir}/${spec.path}")
  ) (onlyGlobal catalog.skills);

  # リポジトリに複製を置けないもの (ライセンス、上流リポジトリ全体への依存) は Nix ストアから配置する。
  nixSkills = lib.mapAttrsToList (
    name: spec: deploy name "${skillSources.${spec.input}}/${spec.subpath}"
  ) (onlyGlobal catalog.nixSkills);
in
{
  # huashu-motion の書き出し (動画・音声の合成) に必要。
  home.packages = lib.mkIf catalog.nixSkills.huashu-motion.global [ pkgs.ffmpeg ];

  home.file = lib.mkMerge (repoSkills ++ nixSkills);

  # 本体がない PC では clone する。既にあれば何もしない (編集中の内容に触れない)。
  # 失敗しても switch は止めない。後から clone すれば、リンクはそのまま有効になる。
  home.activation.cloneAgentSkills = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    run ${pkgs.bash}/bin/bash ${./clone-skills.sh} \
      ${lib.escapeShellArg repoUrl} ${lib.escapeShellArg repoDir} \
      ${lib.makeBinPath [
        pkgs.coreutils
        pkgs.git
        pkgs.openssh
      ]}
  '';
}
