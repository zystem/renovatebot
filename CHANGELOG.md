# Changelog

## Unreleased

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
