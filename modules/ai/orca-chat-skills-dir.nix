# Orca の Antigravity チャットが読むスキルの置き場所 (ホームからの相対パス)。
# agent-skills と obsidian-brain が使う。
pkgs:
if pkgs.stdenv.hostPlatform.isDarwin then
  "Library/Application Support/orca/antigravity-chat/config/skills"
else
  ".config/orca/antigravity-chat/config/skills"
