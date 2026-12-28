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
        self.assertEqual(self.check(catalog(a={"path": "own/a", "global": True}), {"own/a"}), ([], []))

    def test_missing_body_is_error_only_when_cloned(self):
        cat = catalog(a={"path": "own/a", "global": True})
        self.assertEqual(len(self.check(cat, set())[0]), 1)
        self.assertEqual(tuple(map(len, self.check(cat, None))), (0, 1))

    def test_duplicate_bad_path_and_flag(self):
        cat = catalog(pdf={"path": "own/pdf", "global": True}, b={"path": "own/x", "global": "true"})
        self.assertEqual(len(self.check(cat, {"own/pdf"})[0]), 3)

    def test_unregistered_is_warning(self):
        self.assertEqual(self.check(catalog(), {"own/new"}), ([], ["catalog.json に未登録のスキル: own/new"]))


if __name__ == "__main__":
    unittest.main()
