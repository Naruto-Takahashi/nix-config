# =========================================================================
# AI エージェント統合プロファイル (ai-agent.nix)
# =========================================================================
# Claude Code, Codex CLI, Antigravity CLI, Orca スキル群,
# および Obsidian 外部脳 (CLI) 連携を一元管理する。import すれば有効になる。
# Orca 特有のスキル (orchestration, orca-cli 等) はアプリ本体と密結合しているため、
# Orca 自身 (orca skills install) に管理を委ねる。
{
  imports = [
    ../modules/ai/claude-code
    ../modules/ai/codex
    ../modules/ai/antigravity
    ../modules/ai/agent-skills
    ../modules/services/obsidian-brain.nix
  ];
}
