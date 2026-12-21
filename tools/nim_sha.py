#!/usr/bin/env python3
"""Puts the right NIM_SHA256 next to NIM_VERSION in every Dockerfile.

Renovate runs it as a post-upgrade task in the branch of a pull request that
moves the Nim version (the depName nim-lang/Nim), from the root of the
repository:

  python3 -I /opt/zystem-tools/nim_sha.py

For each file named Dockerfile* (in any folder) that has both

  ARG NIM_VERSION=x.y.z
  ARG NIM_SHA256=<64 hex>

it downloads https://nim-lang.org/download/nim-x.y.z-linux_x64.tar.xz.sha256
(the value nim-lang.org publishes) and the archive itself, computes the
SHA-256 of the archive, and writes it into ARG NIM_SHA256 only when it equals
the published value. A mismatch, a download that fails, or a file with
NIM_VERSION but no NIM_SHA256 ends with exit 1: Renovate then reports the
task as failed on the pull request, and the SHA is not guessed.

Only the standard library; no shell, no other program.
"""
import hashlib
import re
import sys
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True

BASE = "https://nim-lang.org/download/"
VERSION = re.compile(r"^ARG NIM_VERSION=(\d+\.\d+\.\d+)[ \t]*$", re.MULTILINE)
SHA = re.compile(r"^(ARG NIM_SHA256=)([0-9a-f]{64})([ \t]*)$", re.MULTILINE)
PUBLISHED = re.compile(r"^([0-9a-f]{64})(\s+\*?\S+)?\s*$")
SKIP_DIRS = {".git", "node_modules", "vendor"}
# nim-lang.org refuses Python's default User-Agent (HTTP 403)
HEADERS = {"User-Agent": "nim-sha-check/1 (+https://github.com/zystem/renovatebot)"}


class Fail(Exception):
    pass


def archive_name(version):
    return "nim-%s-linux_x64.tar.xz" % version


def fetch_text(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
        return r.read(4096).decode("ascii", "replace")


def fetch_sha256(url):
    h = hashlib.sha256()
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=300) as r:
        for block in iter(lambda: r.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def published_sha(text, name):
    for line in text.splitlines():
        m = PUBLISHED.match(line.strip())
        if m and (m.group(2) is None or m.group(2).strip().lstrip("*") == name):
            return m.group(1)
    raise Fail("no SHA-256 for %s in the published file: %r" % (name, text[:200]))


def dockerfiles(root):
    for p in sorted(Path(root).rglob("Dockerfile*")):
        if p.is_file() and not SKIP_DIRS.intersection(p.relative_to(root).parts):
            yield p


def right_sha(version, text_fetch=fetch_text, sha_fetch=fetch_sha256):
    name = archive_name(version)
    want = published_sha(text_fetch(BASE + name + ".sha256"), name)
    got = sha_fetch(BASE + name)
    if got != want:
        raise Fail("%s: the archive has SHA-256 %s, nim-lang.org publishes %s" % (name, got, want))
    return want


def update(path, text_fetch=fetch_text, sha_fetch=fetch_sha256, cache=None):
    """Returns 'changed', 'same' or 'none' (no NIM_VERSION); raises Fail."""
    text = path.read_text(encoding="utf-8")
    versions = set(VERSION.findall(text))
    if not versions:
        return "none"
    if len(versions) > 1:
        raise Fail("%s has more than one NIM_VERSION: %s" % (path, sorted(versions)))
    shas = SHA.findall(text)
    if len(shas) != 1:
        raise Fail("%s has NIM_VERSION but %d lines ARG NIM_SHA256=<64 hex> (needs one)" % (path, len(shas)))
    version = versions.pop()
    cache = {} if cache is None else cache
    if version not in cache:
        cache[version] = right_sha(version, text_fetch, sha_fetch)
    want = cache[version]
    if shas[0][1] == want:
        return "same"
    path.write_text(SHA.sub(lambda m: m.group(1) + want + m.group(3), text), encoding="utf-8")
    return "changed"


def main(argv):
    if argv:
        print("usage: nim_sha.py (no arguments; run in the repository)", file=sys.stderr)
        return 2
    cache = {}
    failed = False
    for p in dockerfiles(Path(".")):
        try:
            result = update(p, cache=cache)
        except (Fail, OSError, ValueError) as e:
            print("FAIL: %s" % e, file=sys.stderr)
            failed = True
            continue
        if result != "none":
            print("%s: NIM_SHA256 %s" % (p, result))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
