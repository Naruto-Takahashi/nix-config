#!/usr/bin/env python3
"""catalog.json (どのスキルをどこに置くか) の検査と、プロジェクト単位の有効化。

スキル本体の検査と更新は agent-skills リポジトリの scripts/skills.py が行う。
"""
import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", "..", ".."))
CATALOG_PATH = os.path.join(BASE_DIR, "catalog.json")
README_PATH = os.path.join(BASE_DIR, "README.md")
FLAKE_LOCK_PATH = os.path.join(REPO_ROOT, "flake.lock")
# default.nix の skillsRepo と揃える
SKILLS_REPO = os.path.expanduser("~/ghq/github.com/Naruto-Takahashi/agent-skills")
SKILLS_REPO_SCRIPT = os.path.join(SKILLS_REPO, "scripts", "skills.py")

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
BUCKETS = ("skills", "nixSkills", "externallyManaged")
UPDATE_WORKFLOWS = (
    ("Naruto-Takahashi/agent-skills", "update-upstream"),
    ("Naruto-Takahashi/nix-config", "update-skills"),
    ("Naruto-Takahashi/nix-config", "update-flake-lock"),
)

TABLE_START = "<!-- SKILLS-TABLE:START -->"
TABLE_END = "<!-- SKILLS-TABLE:END -->"


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_catalog():
    return load_json(CATALOG_PATH)


def run(*cmd, cwd=REPO_ROOT, timeout=300):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True, timeout=timeout).stdout


def repo_skills():
    """agent-skills にあるスキルの相対パス。clone がなければ None。"""
    if not os.path.isdir(SKILLS_REPO):
        return None
    return {
        f"{group}/{name}"
        for group in ("first-party", "third-party")
        for name in os.listdir(os.path.join(SKILLS_REPO, group))
        if os.path.exists(os.path.join(SKILLS_REPO, group, name, "SKILL.md"))
    }


def description_length(skill_md):
    """常時読み込まれる説明文のおおよその字数。モデルが自動で使わないスキルは 0。"""
    with open(skill_md, encoding="utf-8") as f:
        m = re.match(r"---\r?\n(.*?)\r?\n---", f.read(), re.S)
    front = m.group(1) if m else ""
    if re.search(r"^disable-model-invocation:\s*true", front, re.M):
        return 0
    d = re.search(r"^description:(.*?)(?=^[A-Za-z0-9_-]+:|\Z)", front, re.S | re.M)
    return len(" ".join(re.sub(r"^\s*[>|][+-]?", "", d.group(1)).split())) if d else 0


def render_readme_table(catalog):
    skills = catalog["skills"]
    own = [n for n, s in skills.items() if s["global"] and s["path"].startswith("first-party/")]
    upstream = [n for n, s in skills.items() if s["global"] and s["path"].startswith("third-party/")]
    project = [n for n, s in {**skills, **catalog["nixSkills"]}.items() if not s["global"]]
    nix = [n for n, s in catalog["nixSkills"].items() if s["global"]]
    managed = [f"{n} ({s['owner']})" for n, s in catalog["externallyManaged"].items()]
    rows = [
        ("グローバル (自作)", own, "`agent-skills/first-party/`"),
        ("グローバル (上流)", upstream, "`agent-skills/third-party/`"),
        ("グローバル (Nix 管理)", nix, "flake input (`flake.lock` で固定)"),
        ("プロジェクト単位", project, "`agent-skills/`。`just skills-link` で有効化"),
        ("対象外 (他が管理)", managed, "それぞれの管理元が配置"),
    ]
    lines = [TABLE_START, "| 種類 | スキル | 実体 |", "| :--- | :--- | :--- |"]
    lines += [f"| {kind} | {' / '.join(names) or 'なし'} | {where} |" for kind, names, where in rows]
    return "\n".join([*lines, TABLE_END])


def latest_runs():
    """自動更新 workflow の直近の結果。gh が使えない環境では None を返す。"""
    def one(item):
        repo, workflow = item
        try:
            runs = json.loads(run(
                "gh", "run", "list", "-R", repo, "--workflow", workflow, "-L", "1",
                "--json", "conclusion,status,createdAt,url", timeout=15,
            ))
        except (OSError, subprocess.SubprocessError, ValueError):
            return workflow, None
        return workflow, runs[0] if runs else {}
    with concurrent.futures.ThreadPoolExecutor() as pool:
        return list(pool.map(one, UPDATE_WORKFLOWS))


def repo_state():
    """agent-skills の未コミット・未 push・リモートからの遅れ。"""
    if not os.path.isdir(os.path.join(SKILLS_REPO, ".git")):
        return f"未 clone ({SKILLS_REPO})"
    notes = []
    changed = len(run("git", "status", "--porcelain", cwd=SKILLS_REPO).splitlines())
    if changed:
        notes.append(f"未コミット {changed} 件")
    try:
        run("git", "fetch", "-q", cwd=SKILLS_REPO, timeout=30)
    except subprocess.SubprocessError:
        notes.append("リモートを確認できません")
    try:
        behind, ahead = run("git", "rev-list", "--left-right", "--count", "@{u}...HEAD", cwd=SKILLS_REPO).split()
        notes += [f"⚠️ リモートより {behind} 件遅れています (git pull)"] if behind != "0" else []
        notes += [f"未 push {ahead} 件"] if ahead != "0" else []
    except subprocess.CalledProcessError:
        notes.append("リモートのブランチが未設定です")
    return "、".join(notes) or "最新"


def cmd_status(_args):
    catalog = load_catalog()
    print(f"=== agent-skills リポジトリ ===\n  {repo_state()}")

    have = repo_skills() or set()
    for title, flag in (("グローバル", True), ("プロジェクト単位 (just skills-link で有効化)", False)):
        print(f"\n=== {title} ===")
        for name, spec in catalog["skills"].items():
            if spec["global"] == flag:
                print(f"  - {name:34s} {spec['path']}{'' if spec['path'] in have else '  ⚠️ 本体がありません'}")
        for name, spec in catalog["nixSkills"].items():
            if spec["global"] == flag:
                print(f"  - {name:34s} Nix ({spec['input']})")
    extra = have - {spec["path"] for spec in catalog["skills"].values()}
    if extra:
        print("\n=== catalog.json に未登録 ===")
        print("".join(f"  - {path}\n" for path in sorted(extra)), end="")

    known = {n for b in ("skills", "nixSkills") for n, s in catalog[b].items() if s["global"]}
    known |= set(catalog["externallyManaged"])
    unmanaged, chars = {}, 0
    for base in GLOBAL_SKILL_DIRS:
        exp = os.path.expanduser(base)
        for entry in sorted(os.listdir(exp)) if os.path.isdir(exp) else []:
            if entry.startswith("."):
                continue
            md = os.path.join(exp, entry, "SKILL.md")
            if base == GLOBAL_SKILL_DIRS[0] and os.path.exists(md):
                chars += description_length(md)
            if entry not in known:
                unmanaged.setdefault(entry, []).append(base)
    print(f"\n常時読み込まれる説明文の合計 (~/.claude/skills): 約 {chars:,} 字")
    if unmanaged:
        print("\n=== 台帳ではグローバルでないのに置かれている ===")
        for entry, locs in sorted(unmanaged.items()):
            print(f"  - {entry:34s} ({', '.join(locs)})")

    print("\n=== 自動更新 (GitHub Actions) の直近の結果 ===")
    for workflow, last in latest_runs():
        if last is None:
            print(f"  - {workflow:34s} 取得できません (gh の認証、または workflow 未登録)")
        elif not last:
            print(f"  - {workflow:34s} 未実行")
        else:
            result = last["conclusion"] or last["status"]
            mark = "" if result in ("success", "in_progress", "queued") else f"  ⚠️ 要確認 {last['url']}"
            print(f"  - {workflow:34s} {result} ({last['createdAt'][:10]}){mark}")
    return 0


def check_catalog(catalog, lock_nodes, have):
    """台帳の誤りと警告を返す。have は agent-skills にあるスキルの相対パス (None は未 clone)。"""
    errors, warnings, seen = [], [], {}
    for bucket in BUCKETS:
        for name, spec in catalog[bucket].items():
            if name in seen:
                errors.append(f"スキル名が重複: {name} ({seen[name]} と {bucket})")
            seen[name] = bucket
            if bucket != "externallyManaged" and not isinstance(spec.get("global"), bool):
                errors.append(f"{name}: global に true か false を書いてください")
    for name, spec in catalog["skills"].items():
        if spec["path"] not in (f"first-party/{name}", f"third-party/{name}"):
            errors.append(f"{name}: path は first-party/{name} か third-party/{name} にしてください ({spec['path']})")
        elif have is not None and spec["path"] not in have:
            errors.append(f"{name}: agent-skills に {spec['path']}/SKILL.md がありません")
    for name, spec in catalog["nixSkills"].items():
        if spec["input"] not in lock_nodes:
            errors.append(f"{name}: input '{spec['input']}' が flake.lock にありません")
    if have is None:
        warnings.append("agent-skills が clone されていないため、本体の有無は未検査です")
    else:
        extra = have - {spec["path"] for spec in catalog["skills"].values()}
        warnings += [f"catalog.json に未登録のスキル: {path}" for path in sorted(extra)]
    return errors, warnings


def readme_table(readme):
    return re.search(rf"{re.escape(TABLE_START)}.*?{re.escape(TABLE_END)}", readme, re.S)


def cmd_check(_args):
    catalog = load_catalog()
    errors, warnings = check_catalog(catalog, load_json(FLAKE_LOCK_PATH)["nodes"], repo_skills())
    with open(README_PATH, encoding="utf-8") as f:
        m = readme_table(f.read())
    if not m or m.group(0) != render_readme_table(catalog):
        errors.append("README.md の表が catalog.json と違います ('just skills-sync-readme' を実行してください)")
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    if errors:
        return 1
    print(f"✅ skills-check: OK (警告 {len(warnings)} 件)")
    return 0


def cmd_sync_readme(_args):
    with open(README_PATH, encoding="utf-8") as f:
        readme = f.read()
    m = readme_table(readme)
    if not m:
        print("ERROR: README.md にマーカーがありません", file=sys.stderr)
        return 1
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(readme[:m.start()] + render_readme_table(load_catalog()) + readme[m.end():])
    print("✅ README.md の表を catalog.json から更新しました。")
    return 0


# --- Nix 管理のスキル (nixSkills) の更新 -----------------------------------


def inspect_input(name, skills):
    """採用中のフォルダ (と extraPaths) に変更があるかを、固定中の版と最新版で比べる。"""
    locked = load_json(FLAKE_LOCK_PATH)["nodes"][name]["locked"]
    repo = f"{locked['owner']}/{locked['repo']}"
    head = run("git", "ls-remote", f"https://github.com/{repo}.git", "HEAD").split()[0]
    diffs = {}
    if head != locked["rev"]:
        old, new = (
            json.loads(run("nix", "flake", "prefetch", "--json", f"github:{repo}/{rev}"))["storePath"]
            for rev in (locked["rev"], head)
        )
        for skill, spec in skills.items():
            for path in [spec["subpath"], *spec.get("extraPaths", [])]:
                done = subprocess.run(
                    ["diff", "-rq", f"{old}/{path}", f"{new}/{path}"], capture_output=True, text=True
                )
                if done.returncode:
                    lines = (done.stdout + done.stderr).replace(old + "/", "旧:").replace(new + "/", "新:")
                    diffs.setdefault(skill, []).extend(lines.splitlines())
    return {"input": name, "repo": repo, "old": locked["rev"], "new": head, "diffs": diffs}


def update_nix_skills(args):
    inputs = {}
    for name, spec in load_catalog()["nixSkills"].items():
        if args.target in (None, name):
            inputs.setdefault(spec["input"], {})[name] = spec
    with concurrent.futures.ThreadPoolExecutor() as pool:
        results = list(pool.map(lambda item: inspect_input(*item), inputs.items()))
    ready = [r for r in results if r["diffs"]]
    for r in results:
        state = "更新あり" if r in ready else "変更なし" if r["old"] == r["new"] else "採用分に変更なし"
        print(f"  {state:10s} {r['repo']:36s} {r['old'][:7]} -> {r['new'][:7]}  {', '.join(r['diffs'])}")
    if args.report and ready:
        lines = ["Nix 管理のスキルを更新します。スキルはエージェントが従う指示なので、マージ前に差分を読んでください。"]
        for r in ready:
            url = f"https://github.com/{r['repo']}/compare/{r['old'][:12]}...{r['new'][:12]}"
            lines += ["", f"### [{r['repo']}]({url}): {', '.join(r['diffs'])}", "", "~~~~text"]
            lines += [ln for diff in r["diffs"].values() for ln in diff] + ["~~~~"]
        with open(args.report, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    if ready and not args.dry_run:
        run("nix", "flake", "update", *(r["input"] for r in ready))
        nodes = load_json(FLAKE_LOCK_PATH)["nodes"]
        moved = [r["input"] for r in ready if nodes[r["input"]]["locked"]["rev"] != r["new"]]
        if moved:
            print(f"ERROR: 点検した後に上流が進みました。flake.lock を戻してやり直してください: {', '.join(moved)}", file=sys.stderr)
            return 1
        print("\nflake.lock を更新しました。差分を確認してから 'just switch' で反映してください。")
    return 0


def cmd_update(args):
    catalog = load_catalog()
    if args.target and args.target not in {**catalog["skills"], **catalog["nixSkills"]}:
        print(f"ERROR: 不明なスキル: {args.target}", file=sys.stderr)
        return 1
    code = 0
    if not args.nix_only and args.target not in catalog["nixSkills"]:
        if not os.path.exists(SKILLS_REPO_SCRIPT):
            print(f"ERROR: agent-skills がありません: {SKILLS_REPO}", file=sys.stderr)
            return 1
        cmd = [sys.executable, "-B", SKILLS_REPO_SCRIPT, "update", *([args.target] if args.target else [])]
        code = subprocess.run(cmd + (["--dry-run"] if args.dry_run else [])).returncode
    if args.target is None or args.target in catalog["nixSkills"]:
        code = update_nix_skills(args) or code
    return code


# --- プロジェクト単位の有効化 ---------------------------------------------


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
    top = run("git", "-C", project, "rev-parse", "--show-toplevel").strip()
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
    spec = load_catalog()["skills"].get(args.name)
    if spec is None:
        raise SystemExit(f"ERROR: catalog.json の skills にありません: {args.name}")
    project = os.path.join(args.base, os.path.expanduser(args.project))
    if not os.path.isdir(project):
        raise SystemExit(f"ERROR: フォルダがありません: {project}")
    return spec, os.path.realpath(project), [f"{d}/{args.name}" for d in PROJECT_LINK_DIRS]


def cmd_link(args):
    spec, project, entries = project_args(args)
    if spec["global"]:
        raise SystemExit(f"ERROR: {args.name} はグローバルなので、有効化は不要です")
    target = os.path.join(SKILLS_REPO, spec["path"])
    if not os.path.exists(os.path.join(target, "SKILL.md")):
        raise SystemExit(f"ERROR: 本体がありません: {target}")
    links = [os.path.join(project, e) for e in entries]
    for link in links:
        if os.path.lexists(link) and not (os.path.islink(link) and os.readlink(link) == target):
            raise SystemExit(f"ERROR: 別のものがあるため中止します: {link}")
    for link in links:
        if not os.path.lexists(link):
            os.makedirs(os.path.dirname(link), exist_ok=True)
            os.symlink(target, link)
    edit_exclude(project, entries, add=True)
    print(f"✅ {args.name} を {project} で有効にしました (次のセッションから)。")
    return 0


def cmd_unlink(args):
    spec, project, entries = project_args(args)
    target = os.path.join(SKILLS_REPO, spec["path"])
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
    p.add_argument("--nix-only", action="store_true", help="flake input で管理するスキルだけを対象にする")
    p.add_argument("--report", help="PR 本文に使う Markdown の出力先 (Nix 管理の分だけ)")
    p.set_defaults(func=cmd_update)
    for cmd, func in (("link", cmd_link), ("unlink", cmd_unlink)):
        p = sub.add_parser(cmd)
        p.add_argument("name")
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
