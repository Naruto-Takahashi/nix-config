# =========================================================================
# nix-config コマンドランナー (justfile)
# =========================================================================
# 使い方:
#   just --list      利用可能なタスク一覧を表示
#   just switch [host]  現在の環境に合わせて switch を実行 (host で明示指定も可。新規ファイルは git add -N)
#   just check       全構成の静的評価・構文検証 (CI と同等)
#   just lint        全リント検証 (shellcheck / starship同期 / ドキュメントリンク)
#   just fmt         全 Nix ファイルを nixfmt で自動整形
#   just sync-win    Windows 側へ設定を同期 (WSL 専用)
#   just restore-secrets [item] [path]  Bitwarden から ~/.env を復元
#   just restore-ssh [item] [target_dir] [key_name]  Bitwarden から SSH 鍵と config を復元

set shell := ["bash", "-cu"]

# デフォルト: タスク一覧を表示
default:
    @just --list

# 全構成の静的評価・Flake 検証 (CI と同等)
check:
    nix flake check --no-build

# 全リント検証 (CI lint ジョブと同等)
lint: lint-shell lint-starship check-links check-sync skills-check
    @echo "✅ すべてのリント検証を通過しました。"

# シェルスクリプトの静的解析 (shellcheck)
lint-shell:
    #!/usr/bin/env bash
    set -euo pipefail
    files=$(git ls-files '*.sh' | while read -r f; do head -1 "$f" | grep -q zsh || echo "$f"; done)
    if [ -n "$files" ]; then
        echo "$files" | xargs nix run nixpkgs#shellcheck -- --severity=warning
        echo "✅ shellcheck: 警告なし"
    fi

# starship.toml のフォールバック版と matugen テンプレート版の同期チェック
lint-starship:
    #!/usr/bin/env bash
    set -euo pipefail
    strip() { awk '/^\[palettes\.matugen\]/{exit} !/^#/' "$1"; }
    if ! diff -u <(strip modules/shell/starship/starship.toml) \
                 <(strip modules/theming/matugen/templates/starship.toml); then
        echo "::error:: starship.toml のフォールバック版とテンプレート版の内容が乖離しています" >&2
        exit 1
    fi
    echo "✅ starship.toml: テンプレート同期正常"

# 全 Nix ファイルの自動フォーマット
fmt:
    nix fmt

# 現在の OS / 環境を自動判別して設定を適用 (host で明示指定も可)
switch host="":
    #!/usr/bin/env bash
    set -euo pipefail
    # Mac は内部で sudo darwin-rebuild を呼ぶ。just ごと sudo すると git 操作も root で走り、
    # .git に root 所有のファイルができうるため止める (sandbox は root 前提なので対象外)
    if [[ "$OSTYPE" == darwin* && $EUID -eq 0 ]]; then
        echo "::error:: Mac では sudo を付けずに 'just switch' を実行してください (必要な箇所だけ sudo を求めます)。" >&2
        exit 1
    fi
    # flake は git が追跡するファイルしか評価しないため、新規ファイルを追跡対象に加える。
    # 中身は stage せず (-N)、意図しないファイル (秘密情報等) に気づけるよう一覧を表示する。
    if [ -n "$(git ls-files --others --exclude-standard)" ]; then
        echo "⚠ 未追跡ファイルを評価対象に加えます (git add -N):"
        git ls-files --others --exclude-standard | sed 's/^/    /'
        git ls-files -z --others --exclude-standard | xargs -0 git add -N --
    fi
    host="{{host}}"
    # 判定順の注意:
    #   - wslc 等のコンテナは WSL カーネル上で動き /proc/version に microsoft を含むため、
    #     コンテナ判定は WSL 判定より前に置く。
    #   - distrobox も CONTAINER_ID / /run/.containerenv を持つため、sandbox 判定より前に置く。
    #   - どれにも当てはまらない場合は誤った構成を適用しないようエラーで止める。
    if [ -z "$host" ]; then
        if [[ "$OSTYPE" == darwin* ]]; then
            host=mac
        elif [ -f /etc/NIXOS ]; then
            host=nixos
        elif [ -n "${DISTROBOX_ENTER_PATH:-}" ]; then
            host=distrobox
        elif [ -n "${CONTAINER_ID:-}" ] || [ -f /run/.containerenv ] || [ -f /.dockerenv ]; then
            host=sandbox
        elif grep -qi microsoft /proc/version 2>/dev/null; then
            host=wsl
        else
            echo "::error:: 環境を判別できません。'just switch <mac|nixos|wsl|distrobox|sandbox>' で明示してください。" >&2
            exit 1
        fi
    fi
    echo "▶ host=$host の構成を適用します..."
    case "$host" in
        mac)
            sudo darwin-rebuild switch --flake ".#$host" ;;
        nixos)
            sudo nixos-rebuild switch --flake .#nixos ;;
        wsl)
            home-manager switch --flake .#wsl
            if command -v sync-win >/dev/null 2>&1; then
                echo "Windows 側へ設定を同期します..."
                sync-win
            fi ;;
        distrobox)
            # home.homeDirectory を $HOME から読むため --impure が必須 (hosts/distrobox 参照)
            home-manager switch --flake .#distrobox --impure ;;
        sandbox)
            home-manager switch --flake .#sandbox ;;
        *)
            echo "::error:: 未知のホストです: $host" >&2
            exit 1 ;;
    esac

# Windows 側へ設定を同期 (WSL 環境専用)
sync-win:
    #!/usr/bin/env bash
    if command -v sync-win >/dev/null 2>&1; then
        sync-win
    else
        echo "::error:: sync-win コマンドが見つかりません。WSL 環境でのみ利用可能です。" >&2
        exit 1
    fi

# Bitwarden CLI から ~/.env を復元
restore-secrets item="developer-env" target="$HOME/.env":
    ./modules/shell/zsh/scripts/restore-secrets.sh "{{item}}" "{{target}}"

# Bitwarden CLI から SSH 鍵 (id_ed25519) と config を復元
restore-ssh item="ssh-id_ed25519" target_dir="$HOME/.ssh" key_name="id_ed25519":
    ./modules/shell/zsh/scripts/restore-ssh.sh "{{item}}" "{{target_dir}}" "{{key_name}}"

# ドキュメント内リンクの死活チェック
check-links:
    #!/usr/bin/env bash
    fail=0
    while IFS= read -r file; do
      dir=$(dirname "$file")
      while IFS= read -r link; do
        path="${link%%#*}"
        [ -z "$path" ] && continue
        case "$path" in
          http://*|https://*|mailto:*|"...") continue ;;
        esac
        target="$dir/$path"
        if [ ! -e "$target" ]; then
          echo "broken link in $file -> $link"
          fail=1
        fi
      done < <(grep -oE "\]\([^)]+\)" "$file" | sed -E "s/^\]\((.*)\)$/\1/")
    done < <(git ls-files "*.md")
    if [ "$fail" -eq 0 ]; then
      echo "✅ すべてのドキュメント内リンクが正常です。"
    fi
    exit $fail

# 対になる実装 (SYNC-PAIR) の整合性を検査する。
#   - 参照先のファイルが実在すること
#   - 相互に参照し合っていること (片方だけに書いて忘れない)
# 書式と運用は CONTRIBUTING.md を参照。
check-sync:
    #!/usr/bin/env bash
    fail=0
    while IFS= read -r hit; do
      file="${hit%%:*}"; rest="${hit#*:}"; rest="${rest#*:}"
      kind=SYNC-PAIR
      targets="${rest#*${kind}:}"
      targets="${targets%\*/*}"
      IFS=',' read -ra arr <<<"$targets"
      for t in "${arr[@]}"; do
        t=$(echo "$t" | xargs)
        [ -z "$t" ] && continue
        if [ ! -f "$t" ]; then
          echo "::error file=$file::$kind の参照先が存在しません -> $t"; fail=1; continue
        fi
        if ! git grep -q -E "${kind}:.*${file}" -- "$t"; then
          echo "::error file=$file::$kind が片方向です。$t にも '$kind: $file' を書いてください"; fail=1
        fi
      done
    done < <(git grep -n -I -E 'SYNC-PAIR:' -- . ':!*.md' ':!justfile' ':!.github')
    [ "$fail" -eq 0 ] && echo "✅ 対になる実装の整合性は問題ありません。"
    exit $fail

# 変更したファイルの「対になる実装」が、同じ変更に含まれているか確認する (警告のみ)。
# 使い方: just check-sync-changed [比較元(既定: main)]。CI では PR の base を渡す。
check-sync-changed base="main":
    #!/usr/bin/env bash
    changed=$(git diff --name-only "{{base}}")
    warned=0
    while IFS= read -r hit; do
      file="${hit%%:*}"; rest="${hit#*:}"; rest="${rest#*:}"
      grep -qxF "$file" <<<"$changed" || continue
      targets="${rest#*:}"; targets="${targets%\*/*}"
      IFS=',' read -ra arr <<<"$targets"
      touched=0; list=""
      for t in "${arr[@]}"; do
        t=$(echo "$t" | xargs); [ -z "$t" ] && continue
        list="$list $t"
        grep -qxF "$t" <<<"$changed" && touched=1
      done
      if [ "$touched" -eq 0 ]; then
        echo "::warning file=$file::対になる実装も更新が必要か確認してください:$list"
        warned=1
      fi
    done < <(git grep -n -I -E 'SYNC-PAIR:' -- . ':!*.md' ':!justfile' ':!.github')
    [ "$warned" -eq 0 ] && echo "✅ 変更したファイルの対になる実装は、同じ変更に含まれています。"
    exit 0

# AI エージェント用スキルの状態・来歴・未管理スキルを一覧表示する
skills-status:
    python3 modules/ai/agent-skills/scripts/skills.py status

# AI エージェント用スキルの台帳・メタデータ・README表の整合性を検査する
skills-check:
    python3 -B modules/ai/agent-skills/scripts/test_skills.py
    python3 modules/ai/agent-skills/scripts/skills.py check

# catalog.json から modules/ai/agent-skills/README.md のスキル一覧表を再生成する
skills-sync-readme:
    python3 modules/ai/agent-skills/scripts/skills.py sync-readme

# 上流スキルの更新の有無だけを調べる (書き換えない)
skills-outdated target="":
    python3 modules/ai/agent-skills/scripts/skills.py update --dry-run {{target}}

# 採用中のスキルに変更がある上流だけを更新する (スキル名・input・リポジトリで絞り込み可)
skills-update target="":
    python3 modules/ai/agent-skills/scripts/skills.py update {{target}}

# プロジェクト単位のスキルを有効にする (例: just skills-link typst ~/papers)。引数なしは取得済みの版を揃える
skills-link name="" project=".":
    python3 modules/ai/agent-skills/scripts/skills.py link --base '{{invocation_directory()}}' {{ if name == "" { "" } else { quote(name) + " " + quote(project) } }}

# プロジェクト単位のスキルを無効にする
skills-unlink name project=".":
    python3 modules/ai/agent-skills/scripts/skills.py unlink --base '{{invocation_directory()}}' {{quote(name)}} {{quote(project)}}
