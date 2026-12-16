---
name: orca-parallel-workers
description: Orca のワーカー（Claude・Codex・Agy）で Issue や作業を並列に進めるときの運用ルール。worktree の親子付けと Issue・PR の紐付け、worktree を常に少なく保つこと、エージェント・モデル・エフォートの割り振り、PR 前のクロスモデルレビュー（往復は最大 2 回）、人の判断を decision gate に載せること、終わったワーカーと worktree の片付け、利用上限への対処を定める。「並列で進めて」「ワーカーで片付けて」「Issue をじゃんじゃん」「Codex でレビューして」「クロスモデルレビュー」など、Orca で複数のワーカーを起動・監督するときは、orchestration スキルと一緒に必ず読む。1 行修正や単発の git 操作には使わない。
metadata:
  origin: local
  reviewed_at: "2026-12-21"
---

# orca-parallel-workers: Orca の並列ワーカー運用

親（coordinator）は、タスクの切り出し・割り振り・レビューの中継・片付けに徹する。コードの全文や長いログを親のコンテキストに持ち込まない。
Orca CLI の文法は `orchestration` と `orca-cli` スキルを正本とし、ここでは運用の判断だけを書く。

## 1. 着手前

1. **範囲を見積もる**: 完了条件が多い、触る層が 3 つ以上ある、追跡や検査の対象が開いている Issue は、着手前に分ける。分け方を推奨付きでユーザーに示し、承認を得てから起動する。範囲の広いまま出すと、レビューのたびに新しい境界条件が見つかり、指摘が収束しない。
2. **人の判断が要る点を先に洗い出す**: 仕様の選択、既定値の変更、ADR の採否、実 API・課金の承認は、ワーカーに推測させない。指示に「推奨を付けて Issue にコメントし、その範囲は実装しない」と書く。
3. **選択肢はまとめて聞く**: 起動前の確認（どの Issue をやるか、場所）は 1 回の質問にまとめる。

## 2. worktree と Orca の表示

- 新しい worktree は、メインのチェックアウトを親にした子として作る（`worker-start --worktree new-child --name issue-<n> --base-branch origin/main`）。既存の worktree を後から親に付けるときは `orca worktree set --parent-worktree path:<メインのチェックアウト>`。
- 作ったら `orca reference add <Issue の URL> --worktree path:<worktree>` で Issue を付ける。
- レビュー役は、実装者と同じ worktree で、読み取り専用で起動する（`--worktree path:<実装者の worktree>`）。worktree を増やさない。指示に「ファイルを変更しない、commit・push しない」と書く。
- 修正のための新しいワーカーも、同じ worktree で起動する。

### worktree の数とボード

worktree は少ないほどユーザーの認知負荷が低い。常にできるだけ少なく保つことを、ボードの見やすさより優先する。

- worktree を持つのは、ワーカーが作業中のもの（実装・調査・レビュー・指摘対応）と、未 push の作業、翌日以降に使う実行用の準備だけにする。
- PR を作ったら、その場で worktree を消す（§6）。PR のレビュー待ちやマージ待ちは、ボードではなく GitHub で追う。レビュー指摘で直すときは、そのとき新しく worktree を作る。
- ボードの列は、残っている worktree にだけ使う。作業中は `in-progress`、実行用の準備は `todo`。コメント（`--comment`、1 行）に今の状態を書く（例: 「実装中」「Codex レビュー中」「明日の API 実行用」）。
- 人の判断を待つ worktree は、`--unread` でサイドバーに点を付け、コメントを「人の判断待ち: <何を>」にする。判断が出たら `--read` で消す。
- PR を作る前に、変更されたファイルをユーザーの画面にタブで開く。`git -C <worktree> diff --name-only origin/main...HEAD` の各ファイルを `orca file open <path> --worktree path:<worktree>` で開く（`--focus` は付けない）。`file open-changed` は未コミットの変更しか開かないため、commit 済みの差分には使えない。差分は PR の画面で見てもらう。worktree を消すとタブも閉じるため、ユーザーが見たいと言ったときだけ消すのを待つ。

## 3. エージェント・モデル・エフォートの割り振り

作業量・重要度・残りの利用枠から、親が自律的に決める。決めた割り振りは報告に 1 行で書く。

| 作業 | 既定 | 上げる条件 | 下げる条件 |
| --- | --- | --- | --- |
| 実装（通常の機能・修正） | Claude Sonnet 5.5 medium | 設計判断・データ境界・判定ロジックに触る → Claude Opus 5.5 high | 機械的な修正 → Sonnet low |
| PR 前のクロスモデルレビュー | Codex `gpt-6.2-sol` | ― | ― |
| 実装者が Codex のときのレビュー | Claude Opus 5.5 high | ― | ― |
| 機械的な作業（件数集計、文書の同期、リンク修正、定型の置換） | Agy Gemini 4 Neon low〜medium | ― | ― |
| 大量の資料を読む調査・要約 | Agy Gemini 4 Neon medium | 結論が設計判断に直結 → Claude Opus | ― |
| 1 行修正、単発の git 操作、PR 本文の修正 | 親が自分で行う | ― | ― |

- **別ベンダーで見る**: レビュー役は、実装者と別のベンダーのモデルにする。同じモデルは同じ見落としをしやすい。
- **利用枠を分散する**: 同じベンダーのワーカーを一度に多く起動しない。Claude の 5 時間の上限に達したワーカーは Orca が自動で再開するので、止めずに待つ。そのあいだに起動する新しい作業は、Codex か Agy に回す。
- Agy のモデル名は `agy models` で、Codex・Claude は Orca の `worker-start --model` で指定する。指定したモデルで起動したかを `worker-show` の `workerSettings` で確かめる。

## 4. PR 前のクロスモデルレビュー

1. 実装者は、実装と検査（終了コード 0）が済んだら commit・push し、PR は作らずに `orchestration ask` で「レビュー準備完了（branch、HEAD、3 文以内の要約）」を伝えて待つ。
2. 親は、テンプレート [assets/review-spec.md](assets/review-spec.md) からレビュー役を起動する。重点的に見てほしい点があれば補足を足す。
3. レビュー役は、レポートを `/tmp/review-<対象>-<HEAD>.md` に書き、worker_done で件数だけを返す。親は重大度の行（`grep 'badge/P'`）だけを読む。
4. 親は、レポートのパスを実装者に `orchestration send` で渡す。P0〜P2 は直す。P3 と確認は、PR に記載するだけにする。
5. 実装者は、指摘ごとに回帰テストを足して直し、検査を通して push してから PR を作る。PR には、指摘ごとに対応した commit を書く。
6. **往復は最大 2 回**。2 回目のレビューでも P1 以上が出たら、3 回目に進まずにユーザーに相談する（範囲を絞る・ここで打ち切って人のレビューに回す・続ける）。続けない場合、残る境界条件は PR 本文の「既知の制約と後続」に書く。
7. 指摘が続くときは、修正の指示に「場当たりの分岐を足さず、既存の判定処理を再利用して同じ判定を共有する」と書く。
8. 外部のレビューボット（`@codex review` など、他人の利用枠を使うもの）は、ユーザーの依頼なしに起動しない。

## 5. 人の判断を decision gate に載せる

- ワーカーや親が人の判断を必要とした時点で、`orchestration gate-create` で該当タスクに gate を作る。gate の文面は、それだけ読めば判断できるように書く（何を決めるか、選択肢、推奨とその理由、決めないと止まる作業）。
- ユーザーへの質問（AskUserQuestion など）でも同じ内容を聞き、答えが出たら `gate-resolve` で閉じ、結果を Issue にも記録する。
- 判断が今すぐ要らないもの（後で決めてよいもの）も gate に載せ、Orca の画面で一覧できるようにする。

## 6. 片付け

ワーカーが終わるたびに、その場で片付ける。worktree は常にできるだけ少なく保つ。

1. worktree に未コミットの変更がないこと（`git status --short` が空）と、push 済みであること（`git log @{u}..HEAD` が空、または `HEAD` と `origin/<branch>` が一致）を確かめる。
2. `orchestration worker-release --dispatch <id>` でワーカーを閉じる。レビュー役は、レポートを受け取ったら閉じる。
3. PR を作り終えた worktree は、その場で `orca worktree rm --worktree path:<path>` で消す。レビュー用に切ったローカルのブランチ（`review-*` など）は `git branch -D` で消す。
4. `orchestration worker-list` で `succeeded` のまま残っているものがあれば、まとめて release する。
5. 未 push の作業や、明日使う準備の worktree（実行用など）は消さず、`todo` に置き、`--comment` で用途を書いて親の下に置く。

## 7. ワーカーへの指示（トークンを節約する）

- 指示は、共通の進め方・禁止事項・報告形式を [assets/worker-spec-tail.md](assets/worker-spec-tail.md) から付け、Issue ごとの差分（目的、重点、関連 Issue・ファイル）だけを書く。ファイルの場所や関連 Issue は、ワーカーが探さなくて済むように指示に書く。
- 指示ファイルは `/tmp/<作業名>-specs/` に置き、`--spec-file` で渡す。
- 報告は worker_done の 3 文以内と、必要なら `/tmp` のレポートのパス。親はレポートを必要な部分だけ読む。
- 「待っていて止まった」という通知（ended its turn without sending worker_done で、最後の出力が待ちを示すもの）は、想定どおりの停止として扱い、対応しない。

## 8. 安全

- 実 API・課金・本番環境・共有の計算機（GPU サーバーなど）を使う作業は、ユーザーの明示の承認と上限がない限り、ワーカーに許さない。禁止事項として指示に書く。
- 実データや機密を扱うリポジトリでは、Issue・PR・レポートに内容を書かないことを指示に書く。
- マージはワーカーにさせない。
