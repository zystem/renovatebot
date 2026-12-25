"""The regex managers of nim.json, run on real lines of .nimble files.

Renovate uses JavaScript named groups (?<name>); Python needs (?P<name>), the
only change made here. Both managers must find a tag or a version and must not
take a commit hash for one (a hash that starts with a digit did, before).
"""
import json
import re
import unittest
from pathlib import Path

PRESET = Path(__file__).resolve().parent.parent / "nim.json"


def managers():
    preset = json.loads(PRESET.read_text(encoding="utf-8"))
    out = {}
    for m in preset["customManagers"]:
        if any("nimble" in f for f in m.get("managerFilePatterns", [])):
            for s in m["matchStrings"]:
                out["tag" if "#" in s else "name"] = re.compile(s.replace("(?<", "(?P<"))
    return out


def found(rx, text):
    return [m.groupdict() for m in rx.finditer(text)]


class NimblePins(unittest.TestCase):
    def setUp(self):
        self.rx = managers()

    def test_both_managers_exist(self):
        self.assertEqual(sorted(self.rx), ["name", "tag"])

    def test_tags_are_found(self):
        for tag in ("v0.2.0", "0.3.1", "v1.2.3.4", "v0.6.1-tls13.4"):
            line = '"https://github.com/zystem/nim-kubeclient#%s"' % tag
            self.assertEqual(found(self.rx["tag"], line),
                             [{"depName": "zystem/nim-kubeclient", "currentValue": tag}], tag)

    def test_commit_hashes_are_not_versions(self):
        # the pins of nimgrpc.nimble (2026-12-25) and one that starts with each digit
        hashes = ["ce8ff94f2482322ea9ca684f1d456af994ea67bb",
                  "411348fc98657ac273338b5606151228d5ab35ec"]
        hashes += ["%d%s" % (d, "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678"[:39]) for d in range(10)]
        for h in hashes:
            line = '"https://github.com/zystem/nim-bearssl-tls#%s"' % h
            self.assertEqual(found(self.rx["tag"], line), [], h)

    def test_hash_of_only_digits_is_not_a_version(self):
        line = '"https://github.com/o/r#%s"' % ("1234567890" * 4)
        self.assertEqual(found(self.rx["tag"], line), [])

    def test_name_pins(self):
        self.assertEqual(found(self.rx["name"], 'requires "yyjson == 1.0.0"'),
                         [{"depName": "yyjson", "currentValue": "1.0.0"}])
        self.assertEqual(found(self.rx["name"], 'requires "zippy >= 0.10.0"'), [])
        self.assertEqual(found(self.rx["name"], 'requires "nim >= 2.2.4"'), [])


if __name__ == "__main__":
    unittest.main()
