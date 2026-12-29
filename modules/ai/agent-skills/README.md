# agent-skills

> **役割**: AI エージェント (Claude Code / Antigravity / Orca) に共通のスキルを選び、リンクで配置する
> **対象ホスト**: Mac / NixOS / WSL / distrobox (`profiles/ai-agent.nix` 経由)
> **対になる実装**: なし
> **注意**: スキルの本体はここに置かない。非公開の `agent-skills` リポジトリ (`~/ghq/github.com/Naruto-Takahashi/agent-skills`) が正本。このリポジトリは公開なので、本体を戻さないこと。

## 分担

| 役割 | 場所 |
| :--- | :--- |
| スキルの本体、上流の版、週次更新 (Obsidian で開くのはここ) | `agent-skills` リポジトリ |
| どれをグローバルにするか | [catalog.json](catalog.json) |
| 各エージェントのフォルダへのリンク | [default.nix](default.nix) (`just switch`) |

本体は作業ツリーへの直リンクなので、**編集した時点で反映される** (`switch` は不要)。その代わり、nix の世代を戻しても本文は戻らない。戻すときは `agent-skills` の Git を使う。

`agent-skills` がない PC では、`switch` 時に [clone-skills.sh](clone-skills.sh) が SSH で clone する。失敗しても `switch` は続き、警告に手動のコマンドを出す。既にある場合は何もしないので、更新は `git pull` で受け取る (遅れは `just skills-status` に出る)。

## 配置するスキル

<!-- SKILLS-TABLE:START -->
| 種類 | スキル | 実体 |
| :--- | :--- | :--- |
| グローバル (自作) | docs-site-design / dads-figure / ui-interaction-reference / avatar-motion-reference / engineering-qa-security-reference / orca-parallel-workers / mochi-pet / academic-slides | `agent-skills/first-party/` |
| グローバル (上流) | find-skills / frontend-design / web-design-guidelines / apple-design / improve-codebase-architecture / codebase-design / domain-modeling / imozuru / imogui / x-post-reader / grill-me / grilling / grill-with-docs / diagnosing-bugs / skill-creator | `agent-skills/third-party/` |
| グローバル (Nix 管理) | huashu-motion / xlsx / pdf | flake input (`flake.lock` で固定) |
| プロジェクト単位 | typst / tikz / pgfplots / yomiyasu / scientific-visualization / design-image-to-code / extract-design | `agent-skills/`。`just skills-link` で有効化 |
| 対象外 (他が管理) | brain-reflect (obsidian-vault) / computer-use (Orca) / orca-cli (Orca) / orca-computer-use (Orca) / orchestration (Orca) / synced (Claude Code) | それぞれの管理元が配置 |
<!-- SKILLS-TABLE:END -->

`pdf` と `xlsx` は、ライセンスが複製の保持を禁じているため `agent-skills` に置けない。`huashu-motion` は上流リポジトリ全体に依存する。この3件だけ `nixSkills` に書き、flake input から配置する。

## スキルを足す・選ぶ

エージェントは、グローバルに置いた全スキルの名前と説明文を、毎回コンテキストに読み込む (本文は使うときだけ)。どのプロジェクトでも使うもの以外は `global: false` にする。

1. 本体を `agent-skills` の `first-party/` か `third-party/` に置く (手順は同リポジトリの README)。
2. `catalog.json` の `skills` に1行足す: `"名前": {"path": "first-party/名前", "global": true}`
3. `just skills-sync-readme` → `just lint` → `just switch`

グローバルかどうかを変えるときは、`global` を書き換えて `just switch` する。

`global: false` のスキルは、使うプロジェクトでだけ有効にする。

```bash
just skills-link typst ~/papers/foo    # 有効化 (次のセッションから)
just skills-unlink typst ~/papers/foo  # 無効化
```

プロジェクトの `.claude/skills/` と `.agents/skills/` からリンクする。リンクは個人の環境を指すので、`.git/info/exclude` に書いてコミットの対象から外す。

## 更新

| 方法 | 内容 |
| :--- | :--- |
| 自動 (毎週日曜 06:00) | 採用中のスキルに変更があった上流だけを更新する PR を作る。`agent-skills` の分は同リポジトリの `update-upstream`、Nix 管理の3件は [update-skills](../../../.github/workflows/update-skills.yml) |
| `just skills-outdated` | 両方の更新の有無だけを調べる |
| `just skills-update [スキル名]` | 両方を手元で更新する |
| `just skills-status` | 配置、`agent-skills` の未コミットや遅れ、説明文の合計字数、**自動更新の直近の成否**を表示する |

スキルはエージェントが従う指示なので、自動マージはしない。差分を読んでからマージする。

## huashu-motion

プロダクトのローンチ動画を、エージェントが HTML + GSAP で書いて MP4 に書き出すスキル (MIT、`alchaincyf/huashu-motion`)。有料の動画生成 API は使わず、サブスクの Claude Code / Codex の範囲で動く。`bin/om` が repo 直下の `cli/` を使うため、スキルだけでなく repo ごと flake input (`huashu-motion-skills`) として取り込む。書き出しには Node 22+・Chrome・FFmpeg が要る。FFmpeg は `global` が `true` のとき `home.packages` で入れる。ブラウザは Chrome / Chromium / Edge / Brave を自動で探す。Mac は `hosts/mac/darwin.nix` の cask で Brave を入れる (Vivaldi は検出されず、`OM_CHROME` で指しても書き出しが止まる)。他のホストでは Chrome / Chromium を別途入れる。

## x-post-reader

X (Twitter) の投稿・長文記事・スレッド・返信・時間線・検索を、ログインも API キーも無しで読むスキル (MIT、`escape9th/x-post-reader`)。`x.com` を直接取りに行かず、公開ミラー API (FxEmbed / fxtwitter) を使う。Python 3 の標準ライブラリだけで動く (`scripts/xpost.py`、通信先は fxtwitter / vxtwitter / twimg のみ)。読み取り専用で、投稿はできない。非公式のミラーなので、止まると使えなくなる。読むポストの URL や検索語が外部のミラーに送られるため、機密性のある調べ物には使わない。
