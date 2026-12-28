#!/usr/bin/env python3
"""Manage and verify AI agent skills defined in catalog.json."""
import argparse
import concurrent.futures
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", "..", ".."))
CATALOG_PATH = os.path.join(BASE_DIR, "catalog.json")
SKILLS_DIR = os.path.join(BASE_DIR, "skills")
README_PATH = os.path.join(BASE_DIR, "README.md")
FLAKE_LOCK_PATH = os.path.join(REPO_ROOT, "flake.lock")
LOCAL_GHQ_BASE = os.path.expanduser("~/ghq/github.com/Naruto-Takahashi")

# プロジェクト単位で使うスキルの置き場所。どのエージェントもここは探索しない。
LIBRARY_DIR = os.path.join(
    os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "agent-skills"
)
PROJECT_LINK_DIRS = (".claude/skills", ".agents/skills")
# default.nix の配置先と揃える
GLOBAL_SKILL_DIRS = (
    "~/.claude/skills",
    "~/.agents/skills",
    "~/.gemini/skills",
    "~/.gemini/config/skills",
    "~/Library/Application Support/orca/antigravity-chat/config/skills"
    if sys.platform == "darwin"
    else "~/.config/orca/antigravity-chat/config/skills",
)
BUCKETS = ("localRepoSkills", "externalLocalSkills", "upstreamSkills", "projectSkills", "externallyManaged")
UPDATE_WORKFLOWS = ("update-skills", "update-flake-lock")

DESC_MAX = 1024  # Agent Skills 仕様の上限
DESC_TARGET = 250  # 自作スキルの目安。長いとスキル一覧で途中から切られ、後ろの発動語が効かない
REVIEW_DAYS = 90
SCRIPT_SUFFIXES = (".py", ".sh", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl")

TABLE_START = "<!-- SKILLS-TABLE:START -->"
TABLE_END = "<!-- SKILLS-TABLE:END -->"


def load_catalog():
    with open(CATALOG_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_catalog(catalog):
    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        f.write(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")


def load_flake_lock():
    if not os.path.exists(FLAKE_LOCK_PATH):
        return {}
    with open(FLAKE_LOCK_PATH, encoding="utf-8") as f:
        return json.load(f)


def _scalar(raw, key, problems):
    """1行の YAML スカラーを読む。引用符なしの値が途中で切れる書き方は problems に積む。"""
    raw = raw.strip()
    if raw[:1] in ("'", '"'):
        return raw[1:-1] if len(raw) > 1 and raw[-1] == raw[0] else raw[1:]
    if re.search(r"\s#", raw):
        problems.append(f"{key}: 引用符なしの値に ' #' があり、以降がコメントとして捨てられます ('>-' か引用符を使う)")
        raw = re.split(r"\s#", raw, maxsplit=1)[0]
    if re.search(r":(\s|$)", raw):
        problems.append(f"{key}: 引用符なしの値に ': ' があり、YAML として壊れています ('>-' か引用符を使う)")
    return raw.strip()


def parse_frontmatter(text):
    """SKILL.md の frontmatter を外部依存なしで読み、(データ, 問題点) を返す。

    対応するのはスキルで使う範囲だけ: スカラー、複数行 (>- や | を含む)、1段の入れ子 (metadata)。
    """
    problems = []
    m = re.match(r"---\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", text, re.S)
    if not m:
        return {}, ["frontmatter (--- で囲んだ部分) がありません"]
    groups = []
    for line in m.group(1).splitlines():
        if re.match(r"[A-Za-z0-9_-]+:(\s|$)", line):
            key, _, value = line.partition(":")
            groups.append((key, value.strip(), []))
        elif groups:
            groups[-1][2].append(line)
    data = {}
    for key, value, rest in groups:
        body = [ln.strip() for ln in rest if ln.strip()]
        if re.fullmatch(r"[>|][+-]?\d*", value):
            data[key] = ("\n" if value[0] == "|" else " ").join(body)
        elif not value and body and all(re.match(r"[A-Za-z0-9_-]+:(\s|$)", ln) for ln in body):
            nested = {}
            for ln in body:
                k, _, v = ln.partition(":")
                nested[k] = _scalar(v, f"{key}.{k}", problems)
            data[key] = nested
        else:
            data[key] = _scalar(" ".join([value, *body]), key, problems)
    return data, problems


def read_skill(path):
    with open(path, encoding="utf-8") as f:
        return parse_frontmatter(f.read())


def broken_links(skill_dir):
    """スキル内の *.md から、実在しない相対リンクを列挙する。"""
    broken = []
    for root, _dirs, files in os.walk(skill_dir):
        for name in files:
            if not name.endswith(".md"):
                continue
            path = os.path.join(root, name)
            with open(path, encoding="utf-8") as f:
                text = re.sub(r"```.*?```", "", f.read(), flags=re.S)
            for target in re.findall(r"\]\(([^)\s]+)\)", text):
                if re.match(r"[a-z]+:|#|/|\{", target):
                    continue
                if not os.path.exists(os.path.join(root, target.split("#")[0])):
                    broken.append(f"{os.path.relpath(path, skill_dir)} -> {target}")
    return broken


def upstream_rev_info(lock, input_name):
    node = (lock.get("nodes") or {}).get(input_name, {})
    locked = node.get("locked") or {}
    rev = (locked.get("rev") or "")[:7]
    ts = locked.get("lastModified")
    date_str = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d") if ts else "-"
    return rev or "-", date_str


def render_readme_table(catalog):
    local_links = [
        f"[{name}](skills/{name}/SKILL.md)" for name in catalog["localRepoSkills"].keys()
    ]
    ext_names = list(catalog["externalLocalSkills"].keys())
    up_names = list(catalog["upstreamSkills"].keys())
    project_names = list(catalog["projectSkills"].keys())
    managed = [f"{n} ({spec['owner']})" for n, spec in catalog["externallyManaged"].items()]
    lines = [
        TABLE_START,
        "| 種類 | スキル | 実体 |",
        "| :--- | :--- | :--- |",
        f"| 上流 (flake input) | {' / '.join(up_names)} | `flake.lock` で固定 |",
        f"| 自作 (他リポジトリ) | {' / '.join(ext_names)} | `~/ghq/github.com/Naruto-Takahashi/` 以下 |",
        f"| 自作 (このリポジトリ) | {' / '.join(local_links)} | `skills/` 以下 |",
        f"| プロジェクト単位 | {' / '.join(project_names)} | `catalog.json` の `rev` で固定。`just skills-link` で有効化 |",
        f"| 対象外 (他が管理) | {' / '.join(managed)} | それぞれの管理元が配置 |",
        TABLE_END,
    ]
    return "\n".join(lines)


def review_age(meta):
    """reviewed_at からの経過日数。未記入は None、形式の誤りは ValueError。"""
    value = meta.get("reviewed_at")
    return (dt.date.today() - dt.date.fromisoformat(value)).days if value else None


def external_skill_dir(spec):
    return os.path.join(LOCAL_GHQ_BASE, spec["repo"], spec["subpath"])


def library_rev(name):
    path = os.path.join(LIBRARY_DIR, f".{name}.rev")
    if not os.path.isdir(os.path.join(LIBRARY_DIR, name)) or not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def latest_runs():
    """自動更新 workflow の直近の結果。gh が使えない環境では空を返す。"""
    def one(workflow):
        try:
            out = subprocess.run(
                ["gh", "run", "list", "--workflow", workflow, "-L", "1", "--json", "conclusion,status,createdAt,url"],
                cwd=REPO_ROOT, capture_output=True, text=True, timeout=15, check=True,
            ).stdout
            runs = json.loads(out)
        except (OSError, subprocess.SubprocessError, ValueError):
            return workflow, None
        return workflow, runs[0] if runs else {}
    with concurrent.futures.ThreadPoolExecutor() as pool:
        return list(pool.map(one, UPDATE_WORKFLOWS))


def cmd_status(_args):
    catalog = load_catalog()
    lock = load_flake_lock()

    print("=== 自作スキル (nix-config/modules/ai/agent-skills/skills/) ===")
    for name in catalog["localRepoSkills"]:
        md = os.path.join(SKILLS_DIR, name, "SKILL.md")
        meta = (read_skill(md)[0] if os.path.exists(md) else {}).get("metadata") or {}
        try:
            days = review_age(meta)
        except ValueError:
            days = None
        stale = f" [要見直し: {days}日経過]" if days and days > REVIEW_DAYS else ""
        derived = f" | 由来: {meta['derived_from']}" if meta.get("derived_from") else ""
        print(f"  - {name:34s} reviewed={meta.get('reviewed_at', '-')}{stale}{derived}")

    print("\n=== 自作スキル (別リポジトリ) ===")
    for name, spec in catalog["externalLocalSkills"].items():
        state = "OK" if os.path.exists(os.path.join(external_skill_dir(spec), "SKILL.md")) else "未clone"
        print(f"  - {name:34s} [{state}] ({spec['repo']}/{spec['subpath']})")

    print("\n=== 上流スキル (flake inputs) ===")
    for name, spec in catalog["upstreamSkills"].items():
        rev, date_str = upstream_rev_info(lock, spec["input"])
        print(f"  - {name:34s} {spec['input']:22s} rev={rev} ({date_str})")

    print("\n=== プロジェクト単位のスキル (just skills-link で有効化) ===")
    for name, spec in catalog["projectSkills"].items():
        have = library_rev(name)
        state = "未取得" if have is None else "取得済み" if have == spec["rev"] else "古い: just skills-link で更新"
        print(f"  - {name:34s} {spec['repo']} rev={spec['rev'][:7]} [{state}]")

    managed = {name for bucket in BUCKETS if bucket != "projectSkills" for name in catalog[bucket]}
    unmanaged = {}
    chars = 0
    for base in GLOBAL_SKILL_DIRS:
        exp = os.path.expanduser(base)
        for entry in sorted(os.listdir(exp)) if os.path.isdir(exp) else []:
            if entry.startswith("."):
                continue
            md = os.path.join(exp, entry, "SKILL.md")
            if base == GLOBAL_SKILL_DIRS[0] and os.path.exists(md):
                fm = read_skill(md)[0]
                if fm.get("disable-model-invocation") != "true":
                    chars += len(fm.get("description", ""))
            if entry not in managed:
                unmanaged.setdefault(entry, []).append(base)
    print(f"\n常時読み込まれる説明文の合計 (~/.claude/skills): 約 {chars:,} 字")
    if unmanaged:
        print("\n=== 未管理 (グローバルに置かれている) ===")
        for entry, locs in sorted(unmanaged.items()):
            note = " ← プロジェクト単位に移したスキル" if entry in catalog["projectSkills"] else ""
            print(f"  - {entry:34s} ({', '.join(locs)}){note}")

    print("\n=== 自動更新 (GitHub Actions) の直近の結果 ===")
    for workflow, run in latest_runs():
        if run is None:
            print(f"  - {workflow:34s} 取得できません (gh の認証、または workflow 未登録)")
        elif not run:
            print(f"  - {workflow:34s} 未実行")
        else:
            result = run["conclusion"] or run["status"]
            mark = "" if result in ("success", "in_progress", "queued") else f"  ⚠️ 要確認 {run['url']}"
            print(f"  - {workflow:34s} {result} ({run['createdAt'][:10]}){mark}")
    return 0


def check_skill_dir(label, skill_dir, name, errors, warnings):
    """自作スキル1件の SKILL.md を検査し、frontmatter を返す。"""
    md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.exists(md):
        errors.append(f"{label}/SKILL.md がありません")
        return {}
    fm, problems = read_skill(md)
    errors.extend(f"{label}/SKILL.md の {p}" for p in problems)
    if fm.get("name") != name:
        errors.append(f"{label}/SKILL.md の name ({fm.get('name')!r}) が台帳の名前 ({name}) と不一致")
    desc = fm.get("description") or ""
    if not desc:
        errors.append(f"{label}/SKILL.md に description がありません")
    elif len(desc) > DESC_MAX:
        errors.append(f"{label}/SKILL.md の description が {len(desc)} 字あります (上限 {DESC_MAX})")
    elif len(desc) > DESC_TARGET:
        warnings.append(f"{label}/SKILL.md の description が {len(desc)} 字あります (目安 {DESC_TARGET})")
    errors.extend(f"{label} のリンク切れ: {b}" for b in broken_links(skill_dir))
    return fm


def cmd_check(_args):
    catalog = load_catalog()
    lock = load_flake_lock()
    errors = []
    warnings = []

    # 1. 名前の重複
    seen = {}
    for bucket in BUCKETS:
        for name in catalog[bucket]:
            if name in seen:
                errors.append(f"スキル名が重複: {name} ({seen[name]} と {bucket})")
            seen[name] = bucket

    # 2. skills/ と localRepoSkills の対応
    actual_dirs = {
        d for d in os.listdir(SKILLS_DIR)
        if os.path.isdir(os.path.join(SKILLS_DIR, d)) and not d.startswith(".")
    }
    expected_dirs = set(catalog["localRepoSkills"])
    for missing in sorted(expected_dirs - actual_dirs):
        errors.append(f"catalog.json に登録されているが skills/{missing} が存在しません")
    for extra in sorted(actual_dirs - expected_dirs):
        errors.append(f"skills/{extra} が存在するが catalog.json に未登録です")

    # 3. このリポジトリの自作スキル
    for name in sorted(expected_dirs & actual_dirs):
        label = f"skills/{name}"
        fm = check_skill_dir(label, os.path.join(SKILLS_DIR, name), name, errors, warnings)
        meta = fm.get("metadata") or {}
        if meta.get("origin") != "local":
            errors.append(f"{label}/SKILL.md の metadata.origin が 'local' ではありません")
        try:
            days = review_age(meta)
            if days is None:
                errors.append(f"{label}/SKILL.md に metadata.reviewed_at がありません")
            elif days > REVIEW_DAYS:
                warnings.append(f"{label}/SKILL.md の reviewed_at が {days} 日経過しています")
        except ValueError:
            errors.append(f"{label}/SKILL.md の reviewed_at ({meta['reviewed_at']!r}) が YYYY-MM-DD 形式ではありません")

    # 4. 別リポジトリの自作スキル (CI には clone が無いので、あるときだけ検査する)
    for name, spec in catalog["externalLocalSkills"].items():
        label = f"{spec['repo']}/{spec['subpath']}"
        if os.path.isdir(external_skill_dir(spec)):
            check_skill_dir(label, external_skill_dir(spec), name, errors, warnings)
        else:
            warnings.append(f"別リポジトリの自作スキル {name} がローカルにないため未検査です ({label})")

    # 5. 上流の固定
    nodes = lock.get("nodes") or {}
    for name, spec in catalog["upstreamSkills"].items():
        if spec["input"] not in nodes:
            errors.append(f"上流スキル {name} の input '{spec['input']}' が flake.lock にありません")
    for name, spec in catalog["projectSkills"].items():
        if not re.fullmatch(r"[0-9a-f]{40}", spec["rev"]):
            errors.append(f"プロジェクト単位のスキル {name} の rev が 40 桁のコミットではありません")

    # 6. README の表
    with open(README_PATH, encoding="utf-8") as f:
        readme = f.read()
    m = re.search(rf"{re.escape(TABLE_START)}.*?{re.escape(TABLE_END)}", readme, re.S)
    if not m:
        errors.append("README.md に SKILLS-TABLE マーカーがありません")
    elif m.group(0) != render_readme_table(catalog):
        errors.append("README.md のスキル一覧表が catalog.json と乖離しています ('just skills-sync-readme' を実行してください)")

    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    if errors:
        return 1
    print(f"✅ skills-check: OK (警告 {len(warnings)} 件)")
    return 0


def cmd_sync_readme(_args):
    catalog = load_catalog()
    expected_table = render_readme_table(catalog)
    with open(README_PATH, encoding="utf-8") as f:
        readme = f.read()
    m = re.search(rf"{re.escape(TABLE_START)}.*?{re.escape(TABLE_END)}", readme, re.S)
    if not m:
        print("ERROR: README.md にマーカーがありません", file=sys.stderr)
        return 1
    updated = readme[:m.start()] + expected_table + readme[m.end():]
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)
    print("✅ README.md のスキル一覧表を catalog.json から更新しました。")
    return 0


# --- 上流の更新 -----------------------------------------------------------


def git(repo_dir, *args):
    return subprocess.run(
        ["git", "-C", repo_dir, *args], capture_output=True, text=True, check=True, timeout=300
    ).stdout


def fetch_commits(tmp, repo, *revs):
    """ファイルの中身を除いてコミットだけ取得する。中身は必要になった分だけ git が取りに行く。"""
    git(tmp, "init", "-q")
    git(tmp, "remote", "add", "origin", f"https://github.com/{repo}.git")
    git(tmp, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", *revs)


def load_sources(catalog, lock):
    """更新の単位 (上流リポジトリ) ごとに、固定中の版と採用中のスキルをまとめる。"""
    sources = {}
    for name, spec in catalog["upstreamSkills"].items():
        locked = lock["nodes"][spec["input"]]["locked"]
        src = sources.setdefault(
            spec["input"],
            {"input": spec["input"], "repo": f"{locked['owner']}/{locked['repo']}", "old": locked["rev"], "skills": {}},
        )
        src["skills"][name] = spec
    for name, spec in catalog["projectSkills"].items():
        src = sources.setdefault(
            f"{spec['repo']}@{spec['rev']}", {"input": None, "repo": spec["repo"], "old": spec["rev"], "skills": {}}
        )
        src["skills"][name] = spec
    return list(sources.values())


def inspect_skill(tmp, name, spec, old, new):
    """採用中のフォルダだけを比べる。変更なしは None。"""
    subpath = spec["subpath"]
    paths = [subpath or ".", *spec.get("extraPaths", [])]
    files = [
        line.split("\t", 1)
        for line in git(tmp, "-c", "core.quotepath=off", "diff", "--no-renames", "--name-status", old, new, "--", *paths).splitlines()
    ]
    if not files:
        return None
    md = f"{subpath}/SKILL.md" if subpath else "SKILL.md"
    result = {"name": name, "files": files, "problem": None}
    try:
        after, problems = parse_frontmatter(git(tmp, "show", f"{new}:{md}"))
    except subprocess.CalledProcessError:
        return {**result, "problem": f"新しい版に {md} がありません (移動または削除)"}
    if not after.get("description"):
        return {**result, "problem": "新しい版の SKILL.md から説明文を読めません: " + " / ".join(problems)}
    try:
        before, _ = parse_frontmatter(git(tmp, "show", f"{old}:{md}"))
    except subprocess.CalledProcessError:
        before = {}  # 台帳に足したばかりで、固定中の版にはまだ無い
    result["before"] = before.get("description", "")
    result["after"] = after["description"]
    result["scripts"] = [path for _state, path in files if path.endswith(SCRIPT_SUFFIXES)]
    return result


def inspect_source(src):
    head = git(".", "ls-remote", f"https://github.com/{src['repo']}.git", "HEAD").split()[0]
    src = {**src, "new": head, "changes": []}
    if head != src["old"]:
        with tempfile.TemporaryDirectory() as tmp:
            fetch_commits(tmp, src["repo"], src["old"], head)
            found = [inspect_skill(tmp, n, spec, src["old"], head) for n, spec in src["skills"].items()]
        src["changes"] = [c for c in found if c]
    return src


def fence(text):
    # コードブロックの中では、上流の文中の @名前 が通知にならない
    return "~~~~text\n" + text.replace("~~~~", "~~~") + "\n~~~~"


def render_report(sources):
    lines = [
        "採用中のスキルに変更があった上流だけを更新します。スキルはエージェントが従う指示なので、マージ前に差分を読んでください。",
        "",
        "| スキル | 上流の差分 | ファイル (追加/変更/削除) | 確認する点 |",
        "| :--- | :--- | :--- | :--- |",
    ]
    details = []
    for src in sources:
        url = f"https://github.com/{src['repo']}/compare/{src['old'][:12]}...{src['new'][:12]}"
        for c in src["changes"]:
            count = "/".join(str(sum(state == s for state, _ in c["files"])) for s in "AMD")
            notes = []
            if c["problem"]:
                notes.append(f"❌ 更新を見送り: {c['problem']}")
            else:
                if c["scripts"]:
                    notes.append(f"スクリプト {len(c['scripts'])} 件")
                if c["before"] != c["after"]:
                    notes.append("説明文 (発動条件)")
                    details += ["", f"### `{c['name']}` の説明文", "", "変更前", "", fence(c["before"]), "", "変更後", "", fence(c["after"])]
                if any(path.rsplit("/", 1)[-1].startswith("LICENSE") for _s, path in c["files"]):
                    notes.append("ライセンス")
            lines.append(f"| `{c['name']}` | [{src['repo']}]({url}) | {count} | {'、'.join(notes) or '本文のみ'} |")
    return "\n".join(lines + details) + "\n"


def cmd_update(args):
    catalog = load_catalog()
    sources = load_sources(catalog, load_flake_lock())
    if args.target:
        sources = [s for s in sources if args.target in (s["input"], s["repo"]) or args.target in s["skills"]]
        if not sources:
            print(f"ERROR: 不明なスキル・input・リポジトリ: {args.target}", file=sys.stderr)
            return 1

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        sources = list(pool.map(inspect_source, sources))

    changed = [s for s in sources if s["changes"]]
    blocked = [s for s in changed if any(c["problem"] for c in s["changes"])]
    ready = [s for s in changed if s not in blocked]
    for s in sources:
        state = "更新あり" if s in ready else "要対応" if s in blocked else "変更なし" if s["old"] == s["new"] else "採用分に変更なし"
        names = ", ".join(c["name"] for c in s["changes"])
        print(f"  {state:10s} {s['repo']:36s} {s['old'][:7]} -> {s['new'][:7]}  {names}")
        for c in s["changes"]:
            if c["problem"]:
                print(f"    ERROR: {c['name']}: {c['problem']}", file=sys.stderr)

    if args.report and changed:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(render_report(changed))
    if args.dry_run or not ready:
        return 1 if blocked else 0

    inputs = [s["input"] for s in ready if s["input"]]
    if inputs:
        with open(FLAKE_LOCK_PATH, encoding="utf-8") as f:
            lock_before = f.read()
        subprocess.run(["nix", "flake", "update", *inputs], cwd=REPO_ROOT, check=True)
        nodes = load_flake_lock()["nodes"]
        moved = [s["input"] for s in ready if s["input"] and nodes[s["input"]]["locked"]["rev"] != s["new"]]
        if moved:
            with open(FLAKE_LOCK_PATH, "w", encoding="utf-8") as f:
                f.write(lock_before)
            print(f"ERROR: 点検した後に上流が進んだため、更新を取り消しました。もう一度実行してください: {', '.join(moved)}", file=sys.stderr)
            return 1
    for s in ready:
        if not s["input"]:
            for name in s["skills"]:
                catalog["projectSkills"][name]["rev"] = s["new"]
    save_catalog(catalog)
    print("\n更新しました。差分を確認してから 'just switch' で反映してください。")
    return 1 if blocked else 0


# --- プロジェクト単位の有効化 ---------------------------------------------


def ensure_library(name, spec):
    """固定した版のスキルのフォルダだけを取得し、LIBRARY_DIR に置く。"""
    dest = os.path.join(LIBRARY_DIR, name)
    if library_rev(name) == spec["rev"]:
        return dest
    os.makedirs(LIBRARY_DIR, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LIBRARY_DIR, prefix=".tmp-") as tmp:
        repo_dir, out = os.path.join(tmp, "repo"), os.path.join(tmp, "out")
        os.makedirs(repo_dir)
        fetch_commits(repo_dir, spec["repo"], spec["rev"])
        archive = os.path.join(tmp, "skill.tar")
        git(repo_dir, "archive", "-o", archive, spec["rev"], "--", spec["subpath"])
        with tarfile.open(archive) as tar:
            tar.extractall(out, filter="data")
        new = os.path.join(out, spec["subpath"])
        if not os.path.exists(os.path.join(new, "SKILL.md")):
            raise SystemExit(f"ERROR: {spec['repo']} の {spec['subpath']} に SKILL.md がありません")
        if os.path.isdir(dest):
            os.rename(dest, os.path.join(tmp, "old"))
        os.rename(new, dest)
    with open(os.path.join(LIBRARY_DIR, f".{name}.rev"), "w", encoding="utf-8") as f:
        f.write(spec["rev"] + "\n")
    print(f"取得: {name} ({spec['repo']} {spec['rev'][:7]})")
    return dest


def exclude_file(project):
    """リンクは個人の環境を指すので、.gitignore ではなく各自の info/exclude で無視する。"""
    done = subprocess.run(
        ["git", "-C", project, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"],
        capture_output=True, text=True,
    )
    return done.stdout.strip() if done.returncode == 0 else None


def edit_exclude(project, entries, add):
    path = exclude_file(project)
    if not path:
        return
    top = git(project, "rev-parse", "--show-toplevel").strip()
    prefix = os.path.relpath(os.path.realpath(project), os.path.realpath(top))
    prefix = "" if prefix == "." else prefix + "/"
    entries = [f"/{prefix}{e}" for e in entries]
    lines = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    updated = lines + [e for e in entries if e not in lines] if add else [ln for ln in lines if ln not in entries]
    if updated != lines:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(ln + "\n" for ln in updated))


def project_args(args):
    spec = load_catalog()["projectSkills"].get(args.name)
    if spec is None:
        raise SystemExit(f"ERROR: プロジェクト単位のスキルではありません: {args.name}")
    project = os.path.join(args.base, os.path.expanduser(args.project))
    if not os.path.isdir(project):
        raise SystemExit(f"ERROR: フォルダがありません: {project}")
    return spec, os.path.realpath(project), [f"{d}/{args.name}" for d in PROJECT_LINK_DIRS]


def cmd_link(args):
    if not args.name:
        for name, spec in load_catalog()["projectSkills"].items():
            if library_rev(name):
                ensure_library(name, spec)
        print("✅ 取得済みのスキルを catalog.json の版に揃えました。")
        return 0
    spec, project, entries = project_args(args)
    links = [os.path.join(project, e) for e in entries]
    target = os.path.join(LIBRARY_DIR, args.name)
    for link in links:
        if os.path.lexists(link) and not (os.path.islink(link) and os.readlink(link) == target):
            raise SystemExit(f"ERROR: 別のものがあるため中止します: {link}")
    ensure_library(args.name, spec)
    for link in links:
        if not os.path.lexists(link):
            os.makedirs(os.path.dirname(link), exist_ok=True)
            os.symlink(target, link)
    edit_exclude(project, entries, add=True)
    print(f"✅ {args.name} を {project} で有効にしました (次のセッションから)。")
    return 0


def cmd_unlink(args):
    _spec, project, entries = project_args(args)
    target = os.path.join(LIBRARY_DIR, args.name)
    for entry in entries:
        link = os.path.join(project, entry)
        if os.path.islink(link) and os.readlink(link) == target:
            os.unlink(link)
    edit_exclude(project, entries, add=False)
    print(f"✅ {args.name} を {project} で無効にしました。")
    return 0


def main():
    parser = argparse.ArgumentParser(prog="skills.py", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(func=cmd_status)
    sub.add_parser("check").set_defaults(func=cmd_check)
    sub.add_parser("sync-readme").set_defaults(func=cmd_sync_readme)
    p = sub.add_parser("update")
    p.add_argument("target", nargs="?")
    p.add_argument("--dry-run", action="store_true", help="確認だけして書き換えない")
    p.add_argument("--report", help="PR 本文に使う Markdown の出力先")
    p.set_defaults(func=cmd_update)
    for cmd, func in (("link", cmd_link), ("unlink", cmd_unlink)):
        p = sub.add_parser(cmd)
        p.add_argument("name", nargs="?" if cmd == "link" else None)
        p.add_argument("project", nargs="?", default=".")
        p.add_argument("--base", default=os.getcwd(), help="相対パスの起点")
        p.set_defaults(func=func)
    args = parser.parse_args()
    try:
        return args.func(args)
    except subprocess.CalledProcessError as e:
        print(f"ERROR: {' '.join(e.cmd)} (終了コード {e.returncode})\n{e.stderr or ''}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
