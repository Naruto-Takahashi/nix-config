# agent-skills

> **役割**: AI エージェント (Claude Code / Antigravity / Orca) に共通のスキルを宣言的に配置する
> **対象ホスト**: Mac / NixOS / WSL / distrobox (`profiles/ai-agent.nix` 経由)
> **対になる実装**: なし
> **注意**: スキルを足したら、ここの一覧も直す。`localSkills` の実体は各リポジトリ側にあり (シンボリックリンクで配置)、`skills/` 以下の自前スキルも同じ方式で配置する (編集が再 switch なしで反映される)。

## 配置するスキル

| 種類 | スキル | 実体 |
| :--- | :--- | :--- |
| 上流 (flake input) | find-skills / frontend-design / web-design-guidelines / codebase-design / improve-codebase-architecture / imozuru / grill-me / grilling / diagnosing-bugs / skill-creator / xlsx / pdf | `flake.lock` で固定 |
| 自作 (他リポジトリ) | mochi-pet / academic-slides | `~/ghq/github.com/Naruto-Takahashi/` 以下 |
| 自作 (このリポジトリ) | [docs-site-design](skills/docs-site-design/SKILL.md) / [svg-diagram](skills/svg-diagram/SKILL.md) | `skills/` 以下 |

## svg-diagram

技術記事・学術スライド向けの SVG の図を、D2 で作る。配色は `docs-site-design` と揃えている。
スタイル定義 (`assets/style.d2`)、見本 (`assets/example.d2`)、描画スクリプト (`assets/render.sh`) を持つ。

## docs-site-design

ドキュメントサイト・図表集・技術解説ページを、静かで読みやすい見た目で作るデザイン一式。
CSS (`assets/site.css`)、骨組み (`assets/skeleton.html`)、ビルド (`assets/build.py`)、シーケンス図の生成 (`assets/seqgen.py`) を持つ。

**切り替え時の注意**: もとは `~/.claude/skills/docs-site-design` に実体のディレクトリがあった。home-manager は既存のディレクトリを上書きしないので、初回の `just switch` の前に、そのディレクトリを退避する (`command mv ~/.claude/skills/docs-site-design ~/.claude/skills/docs-site-design.bak` など。退避先を `skills/` の中に置くとスキルとして二重に読まれるので、`.bak` は switch 後に消す)。
