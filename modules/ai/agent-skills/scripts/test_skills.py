"""skills.py のうち、壊れたスキルを見逃すと気づきにくい部分のテスト。"""
import os
import tempfile
import unittest

import skills


def front(body):
    return f"---\n{body}\n---\n本文\n"


class FrontmatterTest(unittest.TestCase):
    def test_block_scalar_and_nested(self):
        data, problems = skills.parse_frontmatter(
            front('name: a\ndescription: >-\n  色 #85023E と\n  例: 続き\nmetadata:\n  origin: local\n  reviewed_at: "2026-12-28"')
        )
        self.assertEqual(problems, [])
        self.assertEqual(data["description"], "色 #85023E と 例: 続き")
        self.assertEqual(data["metadata"], {"origin": "local", "reviewed_at": "2026-12-28"})

    def test_unquoted_hash_is_reported(self):
        # academic-slides で実際に起きた: ' #' 以降がコメントになり、発動語が全部消えていた
        data, problems = skills.parse_frontmatter(front("name: a\ndescription: ワイン色 #85023E で作る"))
        self.assertEqual(data["description"], "ワイン色")
        self.assertEqual(len(problems), 1)

    def test_unquoted_colon_is_reported(self):
        self.assertEqual(len(skills.parse_frontmatter(front("name: a\ndescription: Use when: x"))[1]), 1)

    def test_quoted_value_is_safe(self):
        data, problems = skills.parse_frontmatter(front('name: a\ndescription: "色 #1: x"'))
        self.assertEqual((data["description"], problems), ("色 #1: x", []))

    def test_missing_frontmatter(self):
        self.assertEqual(len(skills.parse_frontmatter("# 見出しだけ\n")[1]), 1)


class SkillDirTest(unittest.TestCase):
    def test_broken_link_and_name_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(front("name: b\ndescription: x") + "[無い](references/none.md) [外](https://example.com)\n")
            errors, warnings = [], []
            skills.check_skill_dir("t", tmp, "a", errors, warnings)
        self.assertEqual(len(errors), 2, errors)


class ReportTest(unittest.TestCase):
    def test_description_stays_inside_fence(self):
        change = {"name": "s", "files": [["M", "SKILL.md"]], "problem": None, "scripts": [],
                  "before": "a", "after": "~~~~\n@someone"}
        report = skills.render_report([{"repo": "o/r", "old": "1" * 40, "new": "2" * 40, "changes": [change]}])
        self.assertEqual(sum(line == "~~~~" for line in report.splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
