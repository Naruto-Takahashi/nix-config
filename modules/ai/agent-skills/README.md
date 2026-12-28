# agent-skills

> **役割**: AI エージェント (Claude Code / Antigravity / Orca) に共通のスキルを宣言的に配置する
> **対象ホスト**: Mac / NixOS / WSL / distrobox (`profiles/ai-agent.nix` 経由)
> **対になる実装**: なし
> **注意**: 名前と説明文は全セッションで常に読み込まれる。いつも使うもの以外は `projectSkills` に置く。スキルを足す・消すときは `catalog.json` を編集し、`just skills-sync-readme` で下の表を更新する。`localRepoSkills`（`skills/` 以下）と `externalLocalSkills`（別リポジトリ）はシンボリックリンクで配置されるため、編集が再 switch なしで反映される。

## 配置するスキル

<!-- SKILLS-TABLE:START -->
| 種類 | スキル | 実体 |
| :--- | :--- | :--- |
| 上流 (flake input) | find-skills / frontend-design / web-design-guidelines / apple-design / improve-codebase-architecture / codebase-design / domain-modeling / imozuru / imogui / huashu-motion / x-post-reader / grill-me / grilling / grill-with-docs / diagnosing-bugs / skill-creator / xlsx / pdf | `flake.lock` で固定 |
| 自作 (他リポジトリ) | mochi-pet / academic-slides | `~/ghq/github.com/Naruto-Takahashi/` 以下 |
| 自作 (このリポジトリ) | [docs-site-design](skills/docs-site-design/SKILL.md) / [dads-figure](skills/dads-figure/SKILL.md) / [ui-interaction-reference](skills/ui-interaction-reference/SKILL.md) / [avatar-motion-reference](skills/avatar-motion-reference/SKILL.md) / [engineering-qa-security-reference](skills/engineering-qa-security-reference/SKILL.md) / [orca-parallel-workers](skills/orca-parallel-workers/SKILL.md) | `skills/` 以下 |
| プロジェクト単位 | typst / tikz / pgfplots / yomiyasu / scientific-visualization / design-image-to-code / extract-design | `catalog.json` の `rev` で固定。`just skills-link` で有効化 |
| 対象外 (他が管理) | brain-reflect (obsidian-vault) / computer-use (Orca) / orca-cli (Orca) / orca-computer-use (Orca) / orchestration (Orca) / synced (Claude Code) | それぞれの管理元が配置 |
<!-- SKILLS-TABLE:END -->

## 置き方の決め方

エージェントは、グローバルに置いた全スキルの名前と説明文を、毎回コンテキストに読み込む (本文は使うときだけ)。Claude Code の一覧には上限があり、超えると使用頻度の低いスキルから説明文が削られて、発動しにくくなる。そこで次のように分ける。

| `catalog.json` の区分 | 置くもの | 版の固定 |
| :--- | :--- | :--- |
| `upstreamSkills` | どのプロジェクトでも使う上流のスキル | `flake.lock` (`extraPaths` は、スキルのフォルダの外で依存している場所) |
| `projectSkills` | 特定の用途でだけ使う上流のスキル (LaTeX、Typst など) | `catalog.json` の `rev` |
| `localRepoSkills` / `externalLocalSkills` | 自作スキル。`description` は 250 字までを目安にする | なし (作業ツリーを直接参照) |
| `externallyManaged` | Orca や Vault など、他の仕組みが配置するもの | 各管理元 |

### プロジェクト単位で有効にする

```bash
just skills-link typst ~/papers/foo    # 有効化 (次のセッションから)
just skills-unlink typst ~/papers/foo  # 無効化
just skills-link                       # 取得済みのスキルを catalog.json の版に揃える (更新 PR のマージ後に実行)
```

固定した版のフォルダだけを `~/.local/share/agent-skills/` に取得し、プロジェクトの `.claude/skills/` と `.agents/skills/` からリンクする。リンクは個人の環境を指すので、`.git/info/exclude` に書いてコミットの対象から外す。

## 更新

| 方法 | 内容 |
| :--- | :--- |
| 自動 (毎週日曜 06:00) | [update-skills](../../../.github/workflows/update-skills.yml) が、**採用中のスキルに変更があった上流だけ**を更新する PR を作り、`check` を起動する。PR には、スクリプト・説明文・ライセンスの変更の有無を書く |
| `just skills-outdated` | 更新の有無だけを調べる |
| `just skills-update [スキル名]` | 手元で更新する |
| `just skills-status` | 版、見直し時期、未管理のスキル、説明文の合計字数、**自動更新の直近の成否**を表示する |

スキルはエージェントが従う指示なので、自動マージはしない。差分を読んでからマージし、`just switch` と `just skills-link` で反映する。上流で `SKILL.md` が移動・削除されたときは、その上流だけ更新を見送り、workflow を失敗にする。

自作スキルは自動では書き換えない。`just skills-check` が、YAML の破損 (引用符なしの ` #` で説明文が切れるなど)、リンク切れ、説明文の長さ、90 日を超えた見直しを検査する。見直したら `metadata.reviewed_at` を更新する。

## huashu-motion

プロダクトのローンチ動画を、エージェントが HTML + GSAP で書いて MP4 に書き出すスキル (MIT、`alchaincyf/huashu-motion`)。有料の動画生成 API は使わず、サブスクの Claude Code / Codex の範囲で動く。`bin/om` が repo 直下の `cli/` を使うため、スキルだけでなく repo ごと flake input (`huashu-motion-skills`) として取り込む。書き出しには Node 22+・Chrome・FFmpeg が要る。FFmpeg は `enableVideoSkills` と一緒に `home.packages` で入れる。ブラウザは Chrome / Chromium / Edge / Brave を自動で探す。Mac は `hosts/mac/darwin.nix` の cask で Brave を入れる (Vivaldi は検出されず、`OM_CHROME` で指しても書き出しが止まる)。他のホストでは Chrome / Chromium を別途入れる。無効化は `programs.agentSkills.enableVideoSkills = false`。

## x-post-reader

X (Twitter) の投稿・長文記事・スレッド・返信・時間線・検索を、ログインも API キーも無しで読むスキル (MIT、`escape9th/x-post-reader`)。`x.com` を直接取りに行かず、公開ミラー API (FxEmbed / fxtwitter) を使う。リポジトリ直下が `SKILL.md` なので、repo ごと flake input (`x-post-reader-skills`) をそのまま配置する。Python 3 の標準ライブラリだけで動く (`scripts/xpost.py`、通信先は fxtwitter / vxtwitter / twimg のみ)。読み取り専用で、投稿はできない。非公式のミラーなので、止まると使えなくなる。読むポストの URL や検索語が外部のミラーに送られるため、機密性のある調べ物には使わない。無効化は `programs.agentSkills.enableSocialSkills = false`。

## dads-figure

デジタル庁デザインシステム (DADS) のコントラスト・色覚多様性・文字・余白・角の規則を、図づくりの手順に落としたスキル。強調1色・直接ラベル・装飾なしで「一目で分かる」図を、手書き SVG のテンプレート (`assets/`) から作る。`scripts/contrast.py` で色の比を、`scripts/render.sh` で PNG 化を行う。根拠は `references/dads-rules.md`。Zenn 向けの配色は `assets/palette.json` の `zenn` テーマ。読み手の操作が理解を助けるときや見た目の微調整が要るときだけ、Zenn の `html-embed` (JS なし、ラジオで切り替え。土台は `assets/embed-steps.html`) を使う。Zenn 執筆ボット (`zenn-writer`) は、この `SKILL.md` を絶対パスで直接参照する。ボックスが多く自動配置したい図は、D2 を直接使い、配色だけ `assets/palette.json` に揃える。

## docs-site-design

ドキュメントサイト・図表集・技術解説ページを、静かで読みやすい見た目で作るデザイン一式。
CSS (`assets/site.css`)、骨組み (`assets/skeleton.html`)、ビルド (`assets/build.py`)、シーケンス図の生成 (`assets/seqgen.py`) を持つ。

**切り替え時の注意**: もとは `~/.claude/skills/docs-site-design` に実体のディレクトリがあった。home-manager は既存のディレクトリを上書きしないので、初回の `just switch` の前に、そのディレクトリを退避する (`command mv ~/.claude/skills/docs-site-design ~/.claude/skills/docs-site-design.bak` など。退避先を `skills/` の中に置くとスキルとして二重に読まれるので、`.bak` は switch 後に消す)。

## orca-parallel-workers

Orca のワーカー (Claude・Codex・Agy) で Issue を並列に進めるときの運用ルール。worktree を親の子として作って Issue を紐付けること、作業量・重要度・利用枠によるエージェント・モデル・エフォートの割り振り、PR 前のクロスモデルレビュー (往復は最大 2 回)、人の判断を decision gate に載せること、終わったワーカーと worktree の片付けを定める。ワーカーへの指示の共通部分 (`assets/worker-spec-tail.md`) とレビューの指示 (`assets/review-spec.md`) のテンプレートを持つ。Orca CLI の文法は Orca 同梱の `orchestration`・`orca-cli` スキルが正本。
