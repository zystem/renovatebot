# Changelog

## Unreleased

- `zystem/nim-bearssl` in `autodiscoverFilter`. It is a fork, and Renovate skips a fork in
  autodiscover mode even when it has a `renovate.json`, unless that file has
  `"forkProcessing": "enabled"` (Renovate docs, forkProcessing). Not run: the
  first run on it.

- `nim.json`: the manager for `requires "https://github.com/o/r#TAG"` took a commit
  hash that starts with a digit (about 10 of 16) for a version, for example
  `nim-bearssl-tls#411348fc…` in nimgrpc. It now needs a dotted version
  (`v0.2.0`, `0.3.1`); a hash is left alone. Found by the nimgrpc session on
  2026-12-25; `tests/test_nim_preset.py` runs the regexes on real lines (it fails
  on the old one). Not seen: what a real run did with such a line.

- The repository is public (the owner's choice, 2026-12-24). The schedule is every
  hour (`23 * * * *`): minutes of a public repository are not limited, and a
  run of 13 repositories took 6 min 43 s (run 51635681698). `scorecard.yml`
  is back (the shared one of zystem/ci v0.1.2). Only public repositories may
  be in `autodiscoverFilter`: the logs and the report are public.

- `nim.json`, the preset for Nim projects (`github>zystem/renovatebot:nim`):
  the Nim version in workflows and Dockerfiles, dependencies by URL and tag,
  dependencies pinned by name through the registry of Nim packages
  (`tools/nim_registry.py`, checked in CI), the runner label kept.

- The repository is private and the App is on all repositories (the owner's
  choice, 2026-12-21); `scorecard.yml` removed (Scorecard publishes only for
  public repositories).
- The run's verdict comes from Renovate's report (`reportType: file`,
  `tools/check_report.py`, JUnit): no repository processed, or an error,
  fails the job. The first real run passed but processed nothing and stayed
  green; this would have shown it.
- The token step takes `client-id` (`RENOVATE_APP_CLIENT_ID`, falling back to
  `RENOVATE_APP_ID`); `app-id` is deprecated in create-github-app-token v3.

- The scheduled self-hosted Renovate (renovate 45.47.1), the global config for
  zystem/renovatebot and zystem/nim-posixglob, and `tools/nim_sha.py` for the
  NIM_SHA256 of Nim updates.
