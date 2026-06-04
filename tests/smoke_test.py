#!/usr/bin/env python3
"""Smoke tests for Codex State Maintainer using a fake Codex home."""

from __future__ import annotations

import argparse
import contextlib
import io
import importlib.util
import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "codex_state_maintainer.py"


def load_module():
    spec = importlib.util.spec_from_file_location("codex_state_maintainer", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["codex_state_maintainer"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    module.codex_processes_running = lambda: []
    module.top_node_processes = lambda details=False: module.report("top_node_processes skipped_in_smoke")
    return module


def make_fake_home(root: Path) -> dict[str, Path]:
    codex_home = root / ".codex"
    sessions = codex_home / "sessions" / "2026" / "01" / "01"
    sessions.mkdir(parents=True)
    rollout = sessions / "rollout-2026-01-01T00-00-00-aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa.jsonl"
    rollout.write_text('{"type":"test"}\n', encoding="utf-8")
    old_time = time.time() - 30 * 86400
    os.utime(rollout, (old_time, old_time))

    (codex_home / ".codex-global-state.json").write_text('{"pinned-thread-ids":[]}', encoding="utf-8")
    (codex_home / "config.toml").write_text(
        '[projects."C:\\\\DefinitelyMissingKeepCodexFast"]\ntrust_level = "trusted"\n',
        encoding="utf-8",
    )

    worktree = codex_home / "worktrees" / "oldtree"
    worktree.mkdir(parents=True)
    (worktree / "file.txt").write_text("x", encoding="utf-8")
    os.utime(worktree, (old_time, old_time))

    log_file = codex_home / "logs_2.sqlite"
    log_file.write_text("log", encoding="utf-8")
    tui_log = codex_home / "log" / "codex-tui.log"
    tui_log.parent.mkdir(parents=True)
    tui_log.write_text("tui log", encoding="utf-8")

    state_db = codex_home / "state_5.sqlite"
    conn = sqlite3.connect(state_db)
    conn.execute(
        "create table threads (id text primary key, title text, rollout_path text, cwd text, updated_at integer, archived_at integer, archived integer)"
    )
    conn.execute(
        "insert into threads values (?,?,?,?,?,?,?)",
        (
            "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
            "Old test thread",
            str(rollout),
            r"\\?\C:\DefinitelyMissingKeepCodexFast",
            int(old_time),
            None,
            0,
        ),
    )
    conn.commit()
    conn.close()

    return {
        "codex_home": codex_home,
        "rollout": rollout,
        "worktree": worktree,
        "log_file": log_file,
        "tui_log": tui_log,
        "state_db": state_db,
    }


def assert_report_mode(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        paths = make_fake_home(Path(td))
        backup = Path(td) / "backup-report"
        args = argparse.Namespace(
            apply=False,
            backup_only=False,
            details=False,
            wait_for_codex_exit=False,
            codex_home=str(paths["codex_home"]),
            backup_root=str(backup),
            archive_older_than_days=10,
            worktree_older_than_days=7,
            rotate_logs_above_mb=0,
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            assert module.run(args) == 0
        text = output.getvalue()
        assert paths["rollout"].exists(), "report mode must not move sessions"
        assert paths["worktree"].exists(), "report mode must not move worktrees"
        assert paths["log_file"].exists(), "report mode must not rotate logs"
        assert paths["tui_log"].read_text(encoding="utf-8") == "tui log", "report mode must not rotate TUI logs"
        assert not backup.exists(), "report mode must not create backup artifacts"
        assert "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" not in text
        assert "Old test thread" not in text
        assert str(paths["codex_home"]) not in text
        assert "logs_plaintext_mb" in text


def assert_backup_only_mode(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        paths = make_fake_home(Path(td))
        backup = Path(td) / "backup-only"
        args = argparse.Namespace(
            apply=False,
            backup_only=True,
            details=False,
            wait_for_codex_exit=False,
            codex_home=str(paths["codex_home"]),
            backup_root=str(backup),
            archive_older_than_days=10,
            worktree_older_than_days=7,
            rotate_logs_above_mb=0,
        )
        assert module.run(args) == 0
        assert paths["rollout"].exists(), "backup-only mode must not move sessions"
        assert paths["worktree"].exists(), "backup-only mode must not move worktrees"
        assert paths["log_file"].exists(), "backup-only mode must not rotate logs"
        assert paths["tui_log"].read_text(encoding="utf-8") == "tui log", "backup-only mode must not rotate TUI logs"
        assert (backup / "state_5.sqlite").exists()
        assert (backup / "config.toml").exists()
        assert not (backup / "moved-sessions.jsonl").exists()


def assert_session_alias_detection(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        real_root = root / "real"
        alias_root = root / "alias"
        real_root.mkdir()
        try:
            alias_root.symlink_to(real_root, target_is_directory=True)
        except OSError:
            return

        paths = make_fake_home(real_root)
        alias_home = alias_root / ".codex"
        conn = module.sqlite_connect(alias_home / "state_5.sqlite", readonly=True)
        try:
            candidates = module.active_session_candidates(conn, alias_home, 10)
        finally:
            conn.close()
        assert len(candidates) == 1


def assert_apply_mode(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        paths = make_fake_home(Path(td))
        backup = Path(td) / "backup-apply"
        args = argparse.Namespace(
            apply=True,
            backup_only=False,
            details=False,
            wait_for_codex_exit=False,
            codex_home=str(paths["codex_home"]),
            backup_root=str(backup),
            archive_older_than_days=10,
            worktree_older_than_days=7,
            rotate_logs_above_mb=0,
        )
        assert module.run(args) == 0

        conn = sqlite3.connect(paths["state_db"])
        archived, archived_at, rollout_path, cwd = conn.execute(
            "select archived, archived_at, rollout_path, cwd from threads where id=?",
            ("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",),
        ).fetchone()
        conn.close()

        assert archived == 1
        assert archived_at is not None
        assert "archived_sessions" in rollout_path
        assert cwd == r"C:\DefinitelyMissingKeepCodexFast"
        assert not paths["rollout"].exists()
        assert not paths["worktree"].exists()
        assert not paths["log_file"].exists()
        assert paths["tui_log"].exists()
        assert paths["tui_log"].read_text(encoding="utf-8") == ""
        archived_tui_logs = list((paths["codex_home"] / "archived_logs").glob("codex-state-maintainer-*/codex-tui.log"))
        assert len(archived_tui_logs) == 1
        assert archived_tui_logs[0].read_text(encoding="utf-8") == "tui log"
        assert "DefinitelyMissingKeepCodexFast" not in (paths["codex_home"] / "config.toml").read_text(
            encoding="utf-8"
        )
        assert (backup / "restore-sessions.py").exists()
        assert (backup / "moved-sessions.jsonl").exists()
        assert (backup / "moved-worktrees.jsonl").exists()


def assert_logs_only_apply_mode(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        paths = make_fake_home(Path(td))
        backup = Path(td) / "backup-logs-only"
        args = argparse.Namespace(
            apply=True,
            backup_only=False,
            details=False,
            wait_for_codex_exit=False,
            logs_only=True,
            daemon=False,
            codex_home=str(paths["codex_home"]),
            backup_root=str(backup),
            archive_older_than_days=10,
            worktree_older_than_days=7,
            rotate_logs_above_mb=0,
        )
        assert module.run(args) == 0

        conn = sqlite3.connect(paths["state_db"])
        archived, archived_at, rollout_path, cwd = conn.execute(
            "select archived, archived_at, rollout_path, cwd from threads where id=?",
            ("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",),
        ).fetchone()
        conn.close()

        assert archived == 0
        assert archived_at is None
        assert rollout_path == str(paths["rollout"])
        assert cwd == r"\\?\C:\DefinitelyMissingKeepCodexFast"
        assert paths["rollout"].exists(), "logs-only mode must not move sessions"
        assert paths["worktree"].exists(), "logs-only mode must not move worktrees"
        assert "DefinitelyMissingKeepCodexFast" in (paths["codex_home"] / "config.toml").read_text(
            encoding="utf-8"
        )
        assert not backup.exists(), "logs-only apply should not create full metadata backups"
        assert not paths["log_file"].exists()
        assert paths["tui_log"].exists()
        assert paths["tui_log"].read_text(encoding="utf-8") == ""


def assert_logs_daemon_once(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        paths = make_fake_home(Path(td))
        daemon_log = Path(td) / "codex-state-maintainerd.log.jsonl"
        pid_file = Path(td) / "codex-state-maintainerd.pid"
        args = argparse.Namespace(
            daemon=True,
            daemon_once=True,
            daemon_interval_seconds=5,
            daemon_log=str(daemon_log),
            daemon_pid_file=str(pid_file),
            codex_home=str(paths["codex_home"]),
            rotate_logs_above_mb=0,
        )
        assert module.run(args) == 0
        assert not pid_file.exists()
        assert daemon_log.exists()
        text = daemon_log.read_text(encoding="utf-8")
        assert '"event": "started"' in text
        assert '"event": "check"' in text
        assert '"event": "rotated"' in text
        assert '"event": "stopped"' in text
        assert paths["rollout"].exists(), "daemon must not move sessions"
        assert paths["worktree"].exists(), "daemon must not move worktrees"
        assert not paths["log_file"].exists()
        assert paths["tui_log"].exists()
        assert paths["tui_log"].read_text(encoding="utf-8") == ""


def assert_logs_daemon_records_rotation_errors(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        paths = make_fake_home(Path(td))
        daemon_log = Path(td) / "codex-state-maintainerd.log.jsonl"
        pid_file = Path(td) / "codex-state-maintainerd.pid"
        original_rotate_logs = module.rotate_logs
        calls = 0

        def failing_apply(codex_home, threshold_mb, stamp, apply):
            nonlocal calls
            calls += 1
            if apply:
                raise PermissionError("locked wal")
            return original_rotate_logs(codex_home, threshold_mb, stamp, apply)

        module.rotate_logs = failing_apply
        try:
            args = argparse.Namespace(
                daemon=True,
                daemon_once=True,
                daemon_interval_seconds=5,
                daemon_log=str(daemon_log),
                daemon_pid_file=str(pid_file),
                codex_home=str(paths["codex_home"]),
                rotate_logs_above_mb=0,
            )
            assert module.run(args) == 0
        finally:
            module.rotate_logs = original_rotate_logs

        assert calls >= 2
        assert not pid_file.exists()
        text = daemon_log.read_text(encoding="utf-8")
        assert '"event": "rotation_error"' in text
        assert "PermissionError" in text
        assert '"event": "stopped"' in text


def assert_log_candidates_prioritize_sqlite_sidecars(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        codex_home = Path(td) / ".codex"
        codex_home.mkdir()
        for name in ["logs_2.sqlite", "logs_2.sqlite-shm", "logs_2.sqlite-wal"]:
            (codex_home / name).write_text(name, encoding="utf-8")

        names = [item.path.name for item in module.log_candidates(codex_home)]

        assert names == ["logs_2.sqlite-shm", "logs_2.sqlite-wal", "logs_2.sqlite"]


def main() -> int:
    module = load_module()
    assert_report_mode(module)
    assert_backup_only_mode(module)
    assert_session_alias_detection(module)
    assert_apply_mode(module)
    assert_logs_only_apply_mode(module)
    assert_logs_daemon_once(module)
    assert_logs_daemon_records_rotation_errors(module)
    assert_log_candidates_prioritize_sqlite_sidecars(module)
    print("smoke tests passed")
    return 0


def test_smoke_suite() -> None:
    assert main() == 0


if __name__ == "__main__":
    raise SystemExit(main())
