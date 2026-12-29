"""skills.py のうち、誤ると気づきにくい台帳の検査のテスト。"""
import unittest

import skills


def catalog(**skill_specs):
    return {
        "skills": skill_specs,
        "nixSkills": {"pdf": {"input": "anthropic-skills", "subpath": "skills/pdf", "global": True}},
        "externallyManaged": {"synced": {"owner": "Claude Code"}},
    }


class CatalogTest(unittest.TestCase):
    nodes = {"anthropic-skills": {}}

    def check(self, cat, have):
        return skills.check_catalog(cat, self.nodes, have)

    def test_ok(self):
        self.assertEqual(self.check(catalog(a={"path": "first-party/a", "global": True}), {"first-party/a"}), ([], []))

    def test_missing_body_is_error_only_when_cloned(self):
        cat = catalog(a={"path": "first-party/a", "global": True})
        self.assertEqual(len(self.check(cat, set())[0]), 1)
        self.assertEqual(tuple(map(len, self.check(cat, None))), (0, 1))

    def test_duplicate_bad_path_and_flag(self):
        cat = catalog(pdf={"path": "first-party/pdf", "global": True}, b={"path": "first-party/x", "global": "true"})
        self.assertEqual(len(self.check(cat, {"first-party/pdf"})[0]), 3)

    def test_unregistered_is_warning(self):
        self.assertEqual(self.check(catalog(), {"first-party/new"}), ([], ["catalog.json に未登録のスキル: first-party/new"]))


if __name__ == "__main__":
    unittest.main()
