# Changelog

## Unreleased

- Narrowed the supported mainline to privacy-safe diagnosis and bounded logs-only maintenance.
- Added automatic cleanup of `codex-state-maintainer-*` log archives older than seven days, with strict containment and symlink protection.
- Added `--archive-retention-days`; use `0` to disable archived-log cleanup.
- Required `--legacy-full-maintenance` for deprecated session, worktree, config, SQLite, and backup-only operations.
- Added merged ChatGPT/Codex desktop-host detection.
- Hardened daemon PID ownership validation to avoid stopping unrelated processes.

## 0.1.0 - 2026-06-04

- Reframed the repository as an independent open source utility rather than a bundled Codex skill.
- Renamed the project to Codex State Maintainer to avoid confusion with the original `vibeforge1111/keep-codex-fast` skill.
- Added GitHub-ready contribution, security, issue, and pull request documentation.
- Updated CI validation for the standalone repository layout.
- Added read-only report mode for local Codex state.
- Added backup-first full apply mode.
- Added logs-only apply mode.
- Added Windows logs-only daemon.
- Added fake Codex-home smoke tests.
