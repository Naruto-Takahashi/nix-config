# Antigravity CLI

> **役割**: Antigravity CLI のグローバル指示ファイルを生成する
> **対象ホスト**: 全ホスト
> **対になる実装**: なし
> **注意**: `agy` 本体は別途導入する

`~/.gemini/GEMINI.md` に共通ルールと追加指示を結合します。CLI 本体は各環境で別途導入します。Mac ではローカル版を使い、`agy update` で更新できます。

Mac では適用時に `~/.local/bin/agy` がある場合、Beeper 公式の `@beeper/mcp-remote` を介して Beeper Desktop のローカル MCP を登録します。既存の `beeper` 設定は変更しません。Beeper Desktop の Integrations で API を有効にし、接続時の承認画面で必要な権限と有効期限を選んでください。送信には「Allow sensitive actions」が必要です。Beeper Desktop の起動が必要です。承認後に Antigravity の `/mcp` やチャット検索で接続を確認できます。
