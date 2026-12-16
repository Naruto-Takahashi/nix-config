#!/usr/bin/env python3
"""Manage and verify AI agent skills defined in catalog.json."""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", "..", ".."))
CATALOG_PATH = os.path.join(BASE_DIR, "catalog.json")
SKILLS_DIR = os.path.join(BASE_DIR, "skills")
README_PATH = os.path.join(BASE_DIR, "README.md")
FLAKE_LOCK_PATH = os.path.join(REPO_ROOT, "flake.lock")
LOCAL_GHQ_BASE = os.path.expanduser("~/ghq/github.com/Naruto-Takahashi")

TABLE_START = "<!-- SKILLS-TABLE:START -->"
TABLE_END = "<!-- SKILLS-TABLE:END -->"


def load_catalog():
    with open(CATALOG_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_flake_lock():
    if not os.path.exists(FLAKE_LOCK_PATH):
        return {}
    with open(FLAKE_LOCK_PATH, encoding="utf-8") as f:
        return json.load(f)


def parse_frontmatter(skill_md_path):
    """Minimal YAML frontmatter parser for SKILL.md without external deps."""
    with open(skill_md_path, encoding="utf-8") as f:
        text = f.read()
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        end = text.find("\n---", 4)
    if end == -1:
        return {}
    block = text[4:end].splitlines()
    data = {}
    meta = {}
    in_meta = False
    for line in block:
        if not line.strip() or line.strip().startswith("#"):
            continue
        if re.match(r"^[A-Za-z0-9_-]+:", line):
            in_meta = False
            k, _, v = line.partition(":")
            v = v.strip().strip('"').strip("'")
            if k == "metadata" and not v:
                in_meta = True
            else:
                data[k] = v
        elif in_meta and line.startswith("  ") and ":" in line:
            mk, _, mv = line.strip().partition(":")
            meta[mk.strip()] = mv.strip().strip('"').strip("'")
    if meta:
        data["metadata"] = meta
    return data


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
    lines = [
        TABLE_START,
        "| 種類 | スキル | 実体 |",
        "| :--- | :--- | :--- |",
        f"| 上流 (flake input) | {' / '.join(up_names)} | `flake.lock` で固定 |",
        f"| 自作 (他リポジトリ) | {' / '.join(ext_names)} | `~/ghq/github.com/Naruto-Takahashi/` 以下 |",
        f"| 自作 (このリポジトリ) | {' / '.join(local_links)} | `skills/` 以下 |",
        TABLE_END,
    ]
    return "\n".join(lines)


def cmd_status(_args):
    catalog = load_catalog()
    lock = load_flake_lock()
    today = dt.date.today()

    print("=== 自作スキル (nix-config/modules/ai/agent-skills/skills/) ===")
    for name in catalog["localRepoSkills"]:
        md = os.path.join(SKILLS_DIR, name, "SKILL.md")
        fm = parse_frontmatter(md) if os.path.exists(md) else {}
        meta = fm.get("metadata") or {}
        rev_at = meta.get("reviewed_at", "-")
        stale = ""
        if rev_at != "-":
            try:
                days = (today - dt.date.fromisoformat(rev_at)).days
                if days > 90:
                    stale = f" [要見直し: {days}日経過]"
            except ValueError:
                pass
        derived = meta.get("derived_from", "")
        d_str = f" | 由来: {derived}" if derived else ""
        print(f"  - {name:34s} reviewed={rev_at}{stale}{d_str}")

    print("\n=== 自作スキル (別リポジトリ) ===")
    for name, spec in catalog["externalLocalSkills"].items():
        path = os.path.join(LOCAL_GHQ_BASE, spec["repo"], spec["subpath"])
        exists = os.path.exists(os.path.join(path, "SKILL.md"))
        state = "OK" if exists else "未clone"
        print(f"  - {name:34s} [{state}] ({spec['repo']}/{spec['subpath']})")

    print("\n=== 上流スキル (flake inputs) ===")
    for name, spec in catalog["upstreamSkills"].items():
        rev, date_str = upstream_rev_info(lock, spec["input"])
        print(f"  - {name:34s} {spec['input']:22s} rev={rev} ({date_str})")

    managed = (
        set(catalog["localRepoSkills"])
        | set(catalog["externalLocalSkills"])
        | set(catalog["upstreamSkills"])
    )
    unmanaged = {}
    for base in ("~/.claude/skills", "~/.agents/skills", "~/.gemini/skills"):
        exp = os.path.expanduser(base)
        if not os.path.isdir(exp):
            continue
        for entry in sorted(os.listdir(exp)):
            if entry.startswith(".") or entry in managed:
                continue
            unmanaged.setdefault(entry, []).append(base)
    if unmanaged:
        print("\n=== 未管理 (野良スキル) ===")
        for entry, locs in sorted(unmanaged.items()):
            print(f"  - {entry:34s} ({', '.join(locs)})")
    return 0


def cmd_check(_args):
    catalog = load_catalog()
    lock = load_flake_lock()
    today = dt.date.today()
    errors = []
    warnings = []

    # 1. Name collisions across buckets
    seen = {}
    for bucket in ("localRepoSkills", "externalLocalSkills", "upstreamSkills"):
        for name in catalog[bucket]:
            if name in seen:
                errors.append(f"配布名が重複: {name} ({seen[name]} と {bucket})")
            seen[name] = bucket

    # 2. Match skills/ subdirectories with localRepoSkills
    actual_dirs = set()
    if os.path.isdir(SKILLS_DIR):
        actual_dirs = {
            d for d in os.listdir(SKILLS_DIR)
            if os.path.isdir(os.path.join(SKILLS_DIR, d)) and not d.startswith(".")
        }
    expected_dirs = set(catalog["localRepoSkills"].keys())
    for missing in sorted(expected_dirs - actual_dirs):
        errors.append(f"catalog.json に登録されているが skills/{missing} が存在しません")
    for extra in sorted(actual_dirs - expected_dirs):
        errors.append(f"skills/{extra} が存在するが catalog.json に未登録です")

    # 3. Validate SKILL.md frontmatter for localRepoSkills
    for name in sorted(expected_dirs & actual_dirs):
        md = os.path.join(SKILLS_DIR, name, "SKILL.md")
        if not os.path.exists(md):
            errors.append(f"skills/{name}/SKILL.md がありません")
            continue
        fm = parse_frontmatter(md)
        if fm.get("name") != name:
            errors.append(f"skills/{name}/SKILL.md の name ({fm.get('name')!r}) がディレクトリ名と不一致")
        if not fm.get("description"):
            errors.append(f"skills/{name}/SKILL.md に description がありません")
        meta = fm.get("metadata") or {}
        if meta.get("origin") != "local":
            errors.append(f"skills/{name}/SKILL.md の metadata.origin が 'local' ではありません")
        rev_at = meta.get("reviewed_at")
        if not rev_at:
            errors.append(f"skills/{name}/SKILL.md に metadata.reviewed_at がありません")
        else:
            try:
                days = (today - dt.date.fromisoformat(rev_at)).days
                if days > 90:
                    warnings.append(f"skills/{name}/SKILL.md の reviewed_at ({rev_at}) が {days} 日経過しています")
            except ValueError:
                errors.append(f"skills/{name}/SKILL.md の reviewed_at ({rev_at!r}) が YYYY-MM-DD 形式ではありません")

    # 4. External local skills check (warning only if not cloned)
    for name, spec in catalog["externalLocalSkills"].items():
        path = os.path.join(LOCAL_GHQ_BASE, spec["repo"], spec["subpath"], "SKILL.md")
        if not os.path.exists(path):
            warnings.append(f"別リポジトリ自作スキル {name} がローカルに見つかりません ({spec['repo']}/{spec['subpath']})")

    # 5. Upstream inputs present in flake.lock
    nodes = lock.get("nodes") or {}
    for name, spec in catalog["upstreamSkills"].items():
        if spec["input"] not in nodes:
            errors.append(f"上流スキル {name} の input '{spec['input']}' が flake.lock にありません")

    # 6. README table sync check
    with open(README_PATH, encoding="utf-8") as f:
        readme = f.read()
    expected_table = render_readme_table(catalog)
    m = re.search(rf"{re.escape(TABLE_START)}.*?{re.escape(TABLE_END)}", readme, re.S)
    if not m:
        errors.append("README.md に SKILLS-TABLE マーカーがありません")
    elif m.group(0) != expected_table:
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


def cmd_update(args):
    catalog = load_catalog()
    all_inputs = sorted({spec["input"] for spec in catalog["upstreamSkills"].values()})
    target = args.target
    if target:
        if target in all_inputs:
            inputs = [target]
        elif target in catalog["upstreamSkills"]:
            inputs = [catalog["upstreamSkills"][target]["input"]]
        else:
            print(f"ERROR: 不明な input またはスキル名: {target}", file=sys.stderr)
            print("指定可能な input:", ", ".join(all_inputs), file=sys.stderr)
            return 1
    else:
        inputs = all_inputs

    before_lock = load_flake_lock()
    before_revs = {inp: upstream_rev_info(before_lock, inp) for inp in inputs}

    cmd = ["nix", "flake", "update", *inputs]
    print("実行:", " ".join(cmd))
    subprocess.run(cmd, cwd=REPO_ROOT, check=True)

    after_lock = load_flake_lock()
    print("\n=== 更新差分 ===")
    changed = False
    for inp in inputs:
        b_rev, b_dt = before_revs[inp]
        a_rev, a_dt = upstream_rev_info(after_lock, inp)
        if b_rev != a_rev:
            changed = True
            print(f"  * {inp:22s}: {b_rev} ({b_dt}) -> {a_rev} ({a_dt})")
        else:
            print(f"    {inp:22s}: {a_rev} (変更なし)")
    if changed:
        print("\n内容を確認し、問題なければ 'just switch' で反映してください。")
    return 0


def main():
    parser = argparse.ArgumentParser(prog="skills.py")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("check")
    sub.add_parser("sync-readme")
    p_up = sub.add_parser("update")
    p_up.add_argument("target", nargs="?", default=None)

    args = parser.parse_args()
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "check":
        return cmd_check(args)
    if args.cmd == "sync-readme":
        return cmd_sync_readme(args)
    if args.cmd == "update":
        return cmd_update(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
