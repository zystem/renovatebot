import unittest

import nim_registry

PACKAGES = [
    {"name": "yyjson", "url": "https://github.com/zystem/nim-yyjson"},
    {"name": "Zippy", "url": "https://github.com/guzba/zippy.git"},
    {"name": "oldname", "alias": "zippy"},
    {"name": "gitlabpkg", "url": "https://gitlab.com/o/r"},
]


class NimRegistry(unittest.TestCase):
    def setUp(self):
        self.reg = nim_registry.registry_map(PACKAGES)

    def test_map_follows_aliases_and_strips_git(self):
        self.assertEqual(self.reg["yyjson"], "zystem/nim-yyjson")
        self.assertEqual(self.reg["zippy"], "guzba/zippy")
        self.assertEqual(self.reg["oldname"], "guzba/zippy")
        self.assertIsNone(self.reg["gitlabpkg"])

    def test_add_sorted_and_idempotent(self):
        preset = {"packageRules": [{"description": "other", "enabled": False}]}
        nim_registry.add(preset, ["zippy", "yyjson"], self.reg)
        nim_registry.add(preset, ["yyjson"], self.reg)
        names = [r["matchDepNames"][0] for r in nim_registry.rules(preset)]
        self.assertEqual(names, ["yyjson", "zippy"])
        self.assertEqual(preset["packageRules"][0]["description"], "other")
        self.assertEqual(nim_registry.rules(preset)[0]["overridePackageName"], "zystem/nim-yyjson")

    def test_unknown_name_needs_repo(self):
        with self.assertRaises(nim_registry.Fail):
            nim_registry.add({"packageRules": []}, ["kubeclient"], self.reg)
        preset = nim_registry.add({"packageRules": []}, ["kubeclient"], self.reg, repo="zystem/nim-kubeclient")
        self.assertIn(nim_registry.OWN, nim_registry.rules(preset)[0]["description"])
        self.assertEqual(nim_registry.check(preset, self.reg), [])

    def test_refusals(self):
        for names, repo in ((["gitlabpkg"], None), (["bad-name"], None), (["x"], "not a repo")):
            with self.assertRaises(nim_registry.Fail):
                nim_registry.add({"packageRules": []}, names, self.reg, repo)

    def test_check_finds_a_moved_repository(self):
        preset = nim_registry.add({"packageRules": []}, ["yyjson"], self.reg)
        moved = nim_registry.registry_map([{"name": "yyjson", "url": "https://github.com/other/yyjson"}])
        self.assertEqual(len(nim_registry.check(preset, moved)), 1)
