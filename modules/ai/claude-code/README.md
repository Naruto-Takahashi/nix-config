# Claude Code

> **役割**: Claude Code のグローバル指示ファイルを生成する
> **対象ホスト**: 全ホスト
> **対になる実装**: なし
> **注意**: CLI 本体は別途導入する

`~/.claude/CLAUDE.md` に共通ルールと追加指示を結合します。CLI 本体は各環境で別途導入します。Mac ではネイティブ版を使い、自動更新に任せます。`settings.json` は Claude Code が書き込むため管理しません。

Mac の設定適用時、`~/.local/bin/claude` があれば Beeper Desktop の MCP をユーザー設定に登録します。既存の `beeper` または `beeper-oauth` は保持します。各 Mac で Beeper Desktop の API を有効にして起動し、`claude mcp login beeper-oauth` で認証してください。承認画面で期限を選び、送信する場合は「Allow sensitive actions」をオンにします。既存の名前が `beeper` の場合はその名前でログインします。

## 常に読み込まれるスキルを減らす (`skillOverrides`)

claude.ai から同期されるスキルのうち手元と重複するものと、自動で発動する必要がない組み込みスキルを、`programs.claudeCode.skillOverrides` で一覧から外している。`settings.json` は Claude Code と Orca も書き込むため丸ごとは管理せず、switch のときに宣言した項目だけを `~/.claude/settings.json` と Orca の各プロファイルの `settings.json` に書き足す (`merge-skill-overrides.sh`)。

- `off`: 使えなくする / `user-invocable-only`: `/` メニューからだけ呼べる / `name-only`: 名前だけ載せる / `on`: 通常どおり
- 元に戻すときは、項目を消さずに `"on"` にする (消しても `settings.json` 側の指定は残る)。
- 効果は、`/context` の「Skills」で確認する。
