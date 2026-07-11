# Narrow Maintainer Mainline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make privacy-safe diagnosis and bounded logs-only maintenance the supported mainline while isolating broad Codex-state mutation behind an explicit deprecated legacy switch.

**Architecture:** Add a pure archived-log candidate model plus a containment-checked deletion routine used by report, manual logs-only apply, and daemon iterations. Tighten argument parsing so broad maintenance requires `--legacy-full-maintenance`, then update documentation and metadata to describe the narrowed product.

**Tech Stack:** Python 3.11+, standard library (`argparse`, `pathlib`, `shutil`, `datetime`), pytest, Windows PowerShell daemon wrapper.

## Global Constraints

- Default mode remains read-only and pseudonymous.
- Automatic deletion is limited to direct, non-symlink `codex-state-maintainer-*` directories under `<codex-home>/archived_logs`.
- Default retention is exactly 7 days; `0` disables retention and negative values are invalid.
- Daemon retention runs every interval, including below the log-rotation threshold.
- Broad session/worktree/config/SQLite mutations require `--legacy-full-maintenance` and emit a deprecation warning.
- Existing merged-host process detection and daemon PID ownership behavior remain unchanged.
- No third-party runtime dependencies are added.

---

### Task 1: Archived-Log Retention Engine

**Files:**
- Modify: `scripts/codex_state_maintainer.py`
- Create: `tests/test_log_retention.py`
- Modify: `tests/smoke_test.py`

**Interfaces:**
- Produces: `ArchivedLogRetentionResult(candidate_count: int, candidate_bytes: int, removed_count: int, released_bytes: int)`.
- Produces: `archived_log_retention_candidates(codex_home: Path, retention_days: int, *, now: float | None = None) -> list[Path]`.
- Produces: `maintain_archived_logs(codex_home: Path, retention_days: int, apply: bool) -> ArchivedLogRetentionResult`.
- Consumes: `args.archive_retention_days` from manual logs-only and daemon flows.

- [ ] **Step 1: Write the failing retention tests**

Create test fixtures containing an eight-day standard archive, a six-day archive, a nonmatching directory, a matching file, and—where supported—a matching symlink pointing outside the archive root. Assert report mode identifies only the old standard directory without deleting it; apply removes only that directory; zero disables cleanup; and symlinks remain untouched.

- [ ] **Step 2: Run the focused test and verify RED**

Run `python -m pytest tests\test_log_retention.py -q` and expect failures because `maintain_archived_logs` and its result type do not exist.

- [ ] **Step 3: Implement the minimal retention engine**

Add the result dataclass and pure candidate selection. Candidate selection must require a direct child directory, `codex-state-maintainer-*` name, `not path.is_symlink()`, exact canonical parent containment, and `st_mtime < now - retention_days * 86400`.

Add a private recursive deletion helper that walks bottom-up, unlinks regular files and symlinks encountered inside the already validated candidate without following directory symlinks, removes child directories, then removes the candidate. Do not use `shutil.rmtree`, because repository CI intentionally bans it.

`maintain_archived_logs` must always print candidate count and MB, and delete only when `apply=True` and retention is enabled.

- [ ] **Step 4: Integrate manual and daemon flows**

Call retention after rotation from `run_logs_only`. In `run_logs_daemon`, call retention on every loop after the rotation decision. Write `archive_retention_check` every iteration, `archive_retention_cleaned` when removals occur, and `archive_retention_error` on isolated retention failure. Add the retention default to smoke-test `argparse.Namespace` fixtures.

- [ ] **Step 5: Run focused and regression verification**

Run `python -m pytest tests\test_log_retention.py -q`, `python -m pytest tests\smoke_test.py -q`, and `python -m pytest -q`; expect all to pass.

### Task 2: Explicit Legacy Full-Maintenance Gate

**Files:**
- Modify: `scripts/codex_state_maintainer.py`
- Create: `tests/test_cli_scope.py`

**Interfaces:**
- Produces CLI flag: `--legacy-full-maintenance`.
- Preserves: `run(args) -> int` and existing full-maintenance implementation after validation.

- [ ] **Step 1: Write failing CLI parsing tests**

Assert `parse_args(["--apply"])` exits with an argparse error; `parse_args(["--backup-only"])` exits; `--apply --logs-only` succeeds; `--apply --legacy-full-maintenance` succeeds; `--backup-only --legacy-full-maintenance` succeeds; and negative `--archive-retention-days` exits.

- [ ] **Step 2: Run the focused test and verify RED**

Run `python -m pytest tests\test_cli_scope.py -q` and expect failures because the legacy flag and scope validation are absent.

- [ ] **Step 3: Implement minimal parser and runtime messaging changes**

Add `--legacy-full-maintenance`. Validate:

```text
--apply requires exactly one of --logs-only or --legacy-full-maintenance
--backup-only requires --legacy-full-maintenance
--logs-only and --legacy-full-maintenance are mutually exclusive
--daemon cannot combine with apply, backup-only, logs-only, or legacy-full-maintenance
archive-retention-days must be >= 0
```

When the legacy switch is present, print `warning legacy_full_maintenance_deprecated=true` before broad-maintenance reporting.

- [ ] **Step 4: Run focused and full verification**

Run `python -m pytest tests\test_cli_scope.py -q` and `python -m pytest -q`; expect all to pass.

### Task 3: Product Documentation And Final Verification

**Files:**
- Modify: `README.md`
- Modify: `CONTRIBUTING.md`
- Modify: `pyproject.toml`
- Modify: `agents/openai.yaml`
- Modify: `CHANGELOG.md`

**Interfaces:**
- Documents the supported mainline and deprecated legacy invocation.

- [ ] **Step 1: Update product positioning**

Describe the project as privacy-safe diagnosis and bounded log maintenance. Make read-only report, manual logs-only apply, daemon commands, default seven-day retention, and `0` disable behavior prominent. Move broad maintenance into a deprecated legacy section using `python scripts/codex_state_maintainer.py --apply --legacy-full-maintenance --wait-for-codex-exit`.

- [ ] **Step 2: Update contribution and release metadata**

Require retention safety tests for cleanup changes, retain the no-network/no-credentials boundary, update project descriptions, and record the narrowed mainline plus merged-host/PID fixes in the unreleased changelog.

- [ ] **Step 3: Run documentation and repository checks**

Run `rg -n "legacy-full-maintenance|archive-retention-days|Logs-Only Cleanup|Windows Daemon|Output Privacy" README.md CONTRIBUTING.md CHANGELOG.md`, compile the main script and each Python test discovered by PowerShell, run `python -m pytest -q`, and run `git diff --check`. Required terms must be present and every command must exit zero.

- [ ] **Step 4: Commit implementation**

Stage the implementation, tests, documentation, metadata, and this plan, then commit with message `feat: narrow maintainer to bounded log cleanup`.
