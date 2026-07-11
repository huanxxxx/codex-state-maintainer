# Narrow Maintainer Mainline Design

## Objective

Refocus Codex State Maintainer on two durable responsibilities:

1. privacy-safe, read-only diagnosis of local Codex state;
2. conservative rotation and bounded retention of Codex log files.

Broad mutation of Codex sessions, worktrees, configuration, and SQLite state remains available only through an explicitly deprecated legacy path.

## Primary CLI Contract

The supported mainline consists of:

- default read-only reporting;
- `--apply --logs-only` for manual log maintenance;
- `--daemon` for resident logs-only maintenance.

`--apply` without a scope must refuse to run. Its error must direct the operator to either `--logs-only` or the explicit deprecated `--legacy-full-maintenance` switch.

The existing broad maintenance operations remain behaviorally intact behind:

```text
--apply --legacy-full-maintenance
```

`--backup-only` is also a legacy full-maintenance operation and requires `--legacy-full-maintenance`. Legacy invocation emits a deprecation warning. This transition deliberately favors a safe compatibility break over silently retaining a broad mutation default.

## Log Retention Contract

Add:

```text
--archive-retention-days N
```

The default is `7`. A value of `0` disables automatic archived-log deletion. Negative values are invalid.

Retention applies only to direct children matching:

```text
<codex-home>/archived_logs/codex-state-maintainer-*
```

A candidate becomes eligible when its filesystem modification time is older than the configured number of days. The implementation must:

- canonicalize the archive root and candidate;
- require the candidate's canonical parent to equal the canonical archive root;
- reject symlink candidates and never follow directory symlinks;
- ignore files and nonmatching directory names;
- delete only eligible candidate directory contents and the candidate directory itself;
- never touch `archived_sessions`, `archived_worktrees`, metadata backups, or arbitrary paths.

The daemon evaluates retention on every interval, even when active logs are below the rotation threshold. Manual `--apply --logs-only` evaluates the same retention policy. Report mode only reports retention candidates and bytes; it never deletes.

The retention pass runs after any attempted rotation so a newly rotated archive participates in future checks but cannot be old enough for immediate removal.

## Reporting And Audit Events

Human-readable report output adds:

```text
archived_log_retention_candidates <count>
archived_log_retention_candidate_mb <size>
```

Daemon JSONL adds:

- `archive_retention_check`: candidate count and candidate bytes;
- `archive_retention_cleaned`: removed directory count and released bytes;
- `archive_retention_error`: exception type and message.

Normal events do not include full local paths. Existing rotation events remain unchanged.

Retention errors are isolated to the current daemon iteration, recorded, and retried on the next interval. A retention failure must not terminate the daemon or broaden the cleanup scope.

## Documentation And Positioning

README and command help lead with diagnosis and logs-only maintenance. Full maintenance moves to a clearly labeled deprecated legacy section explaining that it mutates Codex internal state and may be incompatible with future Codex schemas.

Project descriptions should use “diagnosis and bounded log maintenance” rather than imply general automatic Codex cleanup.

## Tests And Acceptance Criteria

Automated tests must demonstrate:

- an archive directory older than eight days is eligible and removed in apply mode;
- an archive directory six days old is retained with the default seven-day policy;
- nonmatching directories and files are ignored;
- symlink candidates are never followed or removed;
- `0` disables retention cleanup;
- report mode reports candidates without deleting them;
- daemon retention runs even below the active-log rotation threshold;
- manual logs-only apply uses the same retention implementation;
- `--apply` alone is rejected;
- `--backup-only` without the legacy switch is rejected;
- explicit legacy full maintenance still reaches the existing behavior and emits a deprecation warning;
- existing privacy, logs-only scope, merged-host detection, and PID-ownership tests remain green.

Success requires passing focused tests, the complete pytest suite, syntax compilation, and `git diff --check`.
