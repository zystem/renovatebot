import tempfile
import unittest
from pathlib import Path

import nim_sha

OLD = "1" * 64
NEW = "a" * 64
DOCKERFILE = """FROM base@sha256:%s
ARG NIM_VERSION=2.4.2
ARG NIM_SHA256=%s
RUN curl -o /tmp/nim.tar.xz https://nim-lang.org/download/nim-${NIM_VERSION}-linux_x64.tar.xz
""" % ("0" * 64, OLD)


def fake(published=NEW, actual=NEW, calls=None):
    calls = [] if calls is None else calls

    def text_fetch(url):
        calls.append(url)
        return "%s  nim-2.4.2-linux_x64.tar.xz\n" % published

    def sha_fetch(url):
        calls.append(url)
        return actual

    return text_fetch, sha_fetch, calls


class NimSha(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def test_changes_the_sha(self):
        p = self.write("tools/fuzz/Dockerfile", DOCKERFILE)
        t, s, calls = fake()
        self.assertEqual(nim_sha.update(p, t, s), "changed")
        self.assertIn("ARG NIM_SHA256=%s\n" % NEW, p.read_text())
        self.assertNotIn(OLD, p.read_text())
        self.assertEqual(calls, ["https://nim-lang.org/download/nim-2.4.2-linux_x64.tar.xz.sha256",
                                 "https://nim-lang.org/download/nim-2.4.2-linux_x64.tar.xz"])

    def test_same_sha_is_left(self):
        p = self.write("Dockerfile", DOCKERFILE.replace(OLD, NEW))
        t, s, _ = fake()
        self.assertEqual(nim_sha.update(p, t, s), "same")

    def test_archive_not_matching_the_published_value_fails(self):
        p = self.write("Dockerfile", DOCKERFILE)
        t, s, _ = fake(published=NEW, actual="b" * 64)
        with self.assertRaises(nim_sha.Fail):
            nim_sha.update(p, t, s)
        self.assertIn(OLD, p.read_text())

    def test_version_without_sha_fails(self):
        p = self.write("Dockerfile", "FROM x\nARG NIM_VERSION=2.4.2\n")
        t, s, _ = fake()
        with self.assertRaises(nim_sha.Fail):
            nim_sha.update(p, t, s)

    def test_two_versions_fail(self):
        p = self.write("Dockerfile", DOCKERFILE + "ARG NIM_VERSION=2.2.4\n")
        t, s, _ = fake()
        with self.assertRaises(nim_sha.Fail):
            nim_sha.update(p, t, s)

    def test_no_nim_is_none(self):
        p = self.write("Dockerfile", "FROM x\n")
        self.assertEqual(nim_sha.update(p, *fake()[:2]), "none")

    def test_cache_downloads_once(self):
        a = self.write("a/Dockerfile", DOCKERFILE)
        b = self.write("b/Dockerfile.fuzz", DOCKERFILE)
        t, s, calls = fake()
        cache = {}
        nim_sha.update(a, t, s, cache)
        nim_sha.update(b, t, s, cache)
        self.assertEqual(len(calls), 2)

    def test_published_file_forms(self):
        name = "nim-2.4.2-linux_x64.tar.xz"
        self.assertEqual(nim_sha.published_sha(NEW + "  " + name + "\n", name), NEW)
        self.assertEqual(nim_sha.published_sha(NEW + " *" + name, name), NEW)
        self.assertEqual(nim_sha.published_sha(NEW + "\n", name), NEW)
        for bad in ("<html>not found</html>", NEW + "  nim-2.2.4-linux_x64.tar.xz", ""):
            with self.assertRaises(nim_sha.Fail):
                nim_sha.published_sha(bad, name)

    def test_dockerfiles_skips_git(self):
        self.write(".git/Dockerfile", "x")
        self.write("x/Dockerfile.ci", "x")
        self.assertEqual([p.relative_to(self.root).as_posix() for p in nim_sha.dockerfiles(self.root)],
                         ["x/Dockerfile.ci"])
