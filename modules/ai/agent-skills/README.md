# agent-skills

> **役割**: AI エージェント (Claude Code / Antigravity / Orca) に共通のスキルを宣言的に配置する
> **対象ホスト**: Mac / NixOS / WSL / distrobox (`profiles/ai-agent.nix` 経由)
> **対になる実装**: なし
> **注意**: スキルを足したら、ここの一覧も直す。`localSkills` の実体は各リポジトリ側にあり (シンボリックリンクで配置)、`skills/` 以下の自前スキルも同じ方式で配置する (編集が再 switch なしで反映される)。

## 配置するスキル

| 種類 | スキル | 実体 |
| :--- | :--- | :--- |
| 上流 (flake input) | find-skills / frontend-design / web-design-guidelines / codebase-design / improve-codebase-architecture / imozuru / huashu-motion / grill-me / grilling / diagnosing-bugs / skill-creator / xlsx / pdf | `flake.lock` で固定 |
| 自作 (他リポジトリ) | mochi-pet / academic-slides | `~/ghq/github.com/Naruto-Takahashi/` 以下 |
| 自作 (このリポジトリ) | [docs-site-design](skills/docs-site-design/SKILL.md) / [svg-diagram](skills/svg-diagram/SKILL.md) / [dads-figure](skills/dads-figure/SKILL.md) | `skills/` 以下 |

## huashu-motion

プロダクトのローンチ動画を、エージェントが HTML + GSAP で書いて MP4 に書き出すスキル (MIT、`alchaincyf/huashu-motion`)。有料の動画生成 API は使わず、サブスクの Claude Code / Codex の範囲で動く。`bin/om` が repo 直下の `cli/` を使うため、スキルだけでなく repo ごと flake input (`huashu-motion-skills`) として取り込む。書き出しには Node 22+・Chrome・FFmpeg が要る。FFmpeg は `enableVideoSkills` と一緒に `home.packages` で入れる。ブラウザは Chrome / Chromium / Edge / Brave を自動で探す。Mac は `hosts/mac/darwin.nix` の cask で Brave を入れる (Vivaldi は検出されず、`OM_CHROME` で指しても書き出しが止まる)。他のホストでは Chrome / Chromium を別途入れる。無効化は `programs.agentSkills.enableVideoSkills = false`。

## dads-figure

デジタル庁デザインシステム (DADS) のコントラスト・色覚多様性・文字・余白・角の規則を、図づくりの手順に落としたスキル。強調1色・直接ラベル・装飾なしで「一目で分かる」図を、手書き SVG のテンプレート (`assets/`) から作る。`scripts/contrast.py` で色の比を、`scripts/render.sh` で PNG 化を行う。根拠は `references/dads-rules.md`。`svg-diagram` (D2) とは独立で、ボックスが多く自動配置したい図だけ D2 に任せる。

## svg-diagram

技術記事・学術スライド向けの SVG の図を、D2 で作る。配色は `docs-site-design` と揃えている。
スタイル定義 (`assets/style.d2`)、見本 (`assets/example.d2`)、描画スクリプト (`assets/render.sh`) を持つ。

## docs-site-design

ドキュメントサイト・図表集・技術解説ページを、静かで読みやすい見た目で作るデザイン一式。
CSS (`assets/site.css`)、骨組み (`assets/skeleton.html`)、ビルド (`assets/build.py`)、シーケンス図の生成 (`assets/seqgen.py`) を持つ。

**切り替え時の注意**: もとは `~/.claude/skills/docs-site-design` に実体のディレクトリがあった。home-manager は既存のディレクトリを上書きしないので、初回の `just switch` の前に、そのディレクトリを退避する (`command mv ~/.claude/skills/docs-site-design ~/.claude/skills/docs-site-design.bak` など。退避先を `skills/` の中に置くとスキルとして二重に読まれるので、`.bak` は switch 後に消す)。
