# zystem/renovatebot

Self-hosted [Renovate](https://github.com/renovatebot/renovate) for the
**public** repositories of zystem: one scheduled GitHub Actions workflow and a
GitHub App, instead of the hosted Mend app. It exists for one thing the hosted
app cannot do: run a command of ours in the branch of an update. Here that
command puts the right `NIM_SHA256` next to a new `NIM_VERSION` in a
Dockerfile, so a Nim update is one green pull request instead of a red one.

**Use it** for a public repository of zystem that is on Renovate (the Nim
projects; the others use Dependabot). **Do not use it** for a private
repository: this repository is public and so are its Actions logs, which name
every repository Renovate processes. A private repository stays on Dependabot
or the hosted app.

```
schedule (every 4 h) / button
        │
        ▼
.github/workflows/renovate.yml  (this repository)
  ├─ actions/create-github-app-token  ── App "zystem-renovatebot" ──▶ a 1-hour token
  └─ renovatebot/github-action  ── docker ghcr.io/renovatebot/renovate:<version>@<digest>
        │   renovate-global.json: autodiscover + autodiscoverFilter,
        │   allowedCommands = tools/nim_sha.py only (mounted read-only)
        ▼
  each repository with the App installed and a renovate.json
        └─ branch renovatebot/…, pull request; for nim-lang/Nim also
           python3 -I /opt/zystem-tools/nim_sha.py in that branch
```

Only outgoing requests (GitHub API, registries, nim-lang.org): no webhook, no
public endpoint. A click in the Dependency Dashboard takes effect at the next
run (at most 4 hours, or press "Run workflow").

## Bring a repository in

1. The repository is public and has a `renovate.json` (Renovate runs only
   where one exists: `requireConfig: required`, no onboarding pull request).
   The shape for a Nim project is in the README of
   [zystem/ci](https://github.com/zystem/ci#how-to-call-them-by-commit-hash-never-by-tag-or-branch).
2. Add it to `autodiscoverFilter` in [`renovate-global.json`](renovate-global.json)
   (a pull request here).
3. Add it to the App's repositories (App settings → Install → Configure).
4. Remove the hosted Mend app from it, or there are two bots.
5. Watch the first run: the Dependency Dashboard issue appears and the first
   pull requests come from `renovatebot/…` branches.

## The Nim SHA-256

[`tools/nim_sha.py`](tools/nim_sha.py) runs (as a `postUpgradeTasks` command of
the pull requests of `nim-lang/Nim`) in the repository's branch. For every
`Dockerfile*` with one `ARG NIM_VERSION=x.y.z` and one `ARG NIM_SHA256=<64 hex>`
it downloads `nim-x.y.z-linux_x64.tar.xz.sha256` and the archive from
nim-lang.org, computes the SHA-256 of the archive, and writes it only when it
equals the published value. A mismatch, a failed download, or a
`NIM_VERSION` without a `NIM_SHA256` fails the task: Renovate shows the
failure on the pull request and nothing is guessed.

Run on 2026-12-21, on this machine, on a Dockerfile with
`ARG NIM_VERSION=2.4.2` and a wrong SHA (the same in the pinned Renovate image,
after `install-tool python`):

```
$ python3 -I tools/nim_sha.py
tools/fuzz/Dockerfile: NIM_SHA256 changed
$ grep NIM_SHA256 tools/fuzz/Dockerfile
ARG NIM_SHA256=0ee5b16e81852a956d4fddb4aa44b5958c645c992132fa43be45f489573ee325
$ python3 -I tools/nim_sha.py
tools/fuzz/Dockerfile: NIM_SHA256 same
```

The value is the one imagepin's Dockerfile already carries for Nim 2.4.2.

## Set it up

[docs/github-app.md](docs/github-app.md): create the App, its key and the
four settings of this repository. Only the owner can create the App and its
key.

## What was run, and what was not (2026-12-21)

- Run: the tests of `tools/` (JUnit XML); `tools/nim_sha.py` against
  nim-lang.org, on this machine and inside the pinned Renovate image;
  `renovate-config-validator --strict` (the pinned image) on both configs;
  actionlint v1.7.12.
- Not run: the scheduled workflow (the App does not exist yet), Renovate's
  `installTools` for python inside a real run, the first pull request in
  nim-posixglob.

## Files

| File | What |
|---|---|
| [`.github/workflows/renovate.yml`](.github/workflows/renovate.yml) | the scheduled run |
| [`renovate-global.json`](renovate-global.json) | the global config: which repositories, the allowed command, the Nim rule |
| [`renovate.json`](renovate.json) | this repository's own config (Renovate updates its actions and its own image) |
| [`tools/nim_sha.py`](tools/nim_sha.py) | the NIM_SHA256 helper |
| [`docs/github-app.md`](docs/github-app.md) | setting up the App |

This repository is updated by its own Renovate, not by Dependabot: the Renovate
image is pinned by version and digest in the workflow, which only Renovate's
own regex manager can move.

License: MIT ([LICENSE](LICENSE)). Renovate itself is AGPL-3.0; it is run
unchanged from its image.
