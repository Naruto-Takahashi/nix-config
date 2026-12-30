# 外部脳 (Obsidian) についてのグローバル指示。Claude Code / Codex / Antigravity の各モジュールが読み込む。
# ルール本文は Vault 側の正本 (AGENTS.md / SKILL.md) にのみ置き、ここには
# 「場所」「発火タイミング」「正本への参照」だけを持たせて二重管理・競合を防ぐ。
vaultPath: ''
  ---

  ## Obsidian External Brain 連携

  - **外部脳 (Vault) の場所**: `${vaultPath}`（CLI: `brain` / `AGENT_BRAIN_VAULT` 設定済み、スキル: `brain-reflect`）
  - **セッション開始時**: まず `brain brief` を実行し、進行中案件・未処理 `00-inbox/`・反復シグナルを把握する。
  - **検索・記録・運用ルール**: 検索は `brain find "<語>"`、閲覧は `brain read`、記録は `brain capture` / `brain journal add` / `brain note new` を使用し、運用規則は `${vaultPath}/AGENTS.md` を正本とする。
  - **教訓の記録**: ユーザーに訂正されたとき、または自分の失敗に気づいたときは、その場で `brain note new "<状況と教訓>" --tags mistake,<主題> --by agent:<name> --body "<何が起きたか／次にどう判断するか>"` で1件記録する。対象は今後の別の作業にも当てはまるもの（「いつも」「前にも」と言われた好みを含む）で、その場限りの仕様変更や微調整は記録しない。主題は1つで、`brain reflect --prepare` の一覧にあれば流用し、再発も追記せず新しいノートにする。
  - **出来事の記録**: `brain journal add` は、後で必要になり、Git・PR・ノートのどこにも残らないことだけに使う。
''
