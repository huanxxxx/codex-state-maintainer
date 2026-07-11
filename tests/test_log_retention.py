from __future__ import annotations

import importlib.util
import argparse
import os
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "codex_state_maintainer.py"


def load_module():
    spec = importlib.util.spec_from_file_location("codex_state_maintainer_retention_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_archive(root: Path, name: str, age_days: int) -> Path:
    archive = root / name
    archive.mkdir(parents=True)
    (archive / "logs_2.sqlite").write_bytes(b"archived-log")
    timestamp = time.time() - age_days * 86400
    os.utime(archive, (timestamp, timestamp))
    return archive


def test_report_and_apply_only_remove_eligible_archives() -> None:
    module = load_module()
    with tempfile.TemporaryDirectory() as td:
        codex_home = Path(td) / ".codex"
        archive_root = codex_home / "archived_logs"
        old_archive = make_archive(archive_root, "codex-state-maintainer-old", 8)
        recent_archive = make_archive(archive_root, "codex-state-maintainer-recent", 6)
        unrelated = make_archive(archive_root, "other-tool-old", 8)
        matching_file = archive_root / "codex-state-maintainer-file"
        matching_file.write_text("keep", encoding="utf-8")

        report_result = module.maintain_archived_logs(codex_home, 7, apply=False)

        assert report_result.candidate_count == 1
        assert report_result.removed_count == 0
        assert old_archive.exists()

        apply_result = module.maintain_archived_logs(codex_home, 7, apply=True)

        assert apply_result.candidate_count == 1
        assert apply_result.removed_count == 1
        assert apply_result.released_bytes == len(b"archived-log")
        assert not old_archive.exists()
        assert recent_archive.exists()
        assert unrelated.exists()
        assert matching_file.exists()


def test_zero_retention_disables_cleanup() -> None:
    module = load_module()
    with tempfile.TemporaryDirectory() as td:
        codex_home = Path(td) / ".codex"
        old_archive = make_archive(
            codex_home / "archived_logs", "codex-state-maintainer-old", 30
        )

        result = module.maintain_archived_logs(codex_home, 0, apply=True)

        assert result.candidate_count == 0
        assert result.removed_count == 0
        assert old_archive.exists()


def test_matching_symlink_is_not_followed_or_removed() -> None:
    module = load_module()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        codex_home = root / ".codex"
        archive_root = codex_home / "archived_logs"
        archive_root.mkdir(parents=True)
        outside = root / "outside"
        outside.mkdir()
        marker = outside / "keep.txt"
        marker.write_text("keep", encoding="utf-8")
        link = archive_root / "codex-state-maintainer-link"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError:
            return

        result = module.maintain_archived_logs(codex_home, 7, apply=True)

        assert result.candidate_count == 0
        assert link.is_symlink()
        assert marker.exists()


def test_symlink_inside_eligible_archive_does_not_delete_target() -> None:
    module = load_module()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        codex_home = root / ".codex"
        old_archive = make_archive(
            codex_home / "archived_logs", "codex-state-maintainer-old", 8
        )
        outside = root / "outside"
        outside.mkdir()
        marker = outside / "keep.txt"
        marker.write_text("keep", encoding="utf-8")
        link = old_archive / "external"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError:
            return
        timestamp = time.time() - 8 * 86400
        os.utime(old_archive, (timestamp, timestamp))

        result = module.maintain_archived_logs(codex_home, 7, apply=True)

        assert result.removed_count == 1
        assert not old_archive.exists()
        assert marker.exists()


def test_manual_logs_only_apply_runs_retention() -> None:
    module = load_module()
    module.codex_processes_running = lambda: []
    module.top_node_processes = lambda details=False: None
    with tempfile.TemporaryDirectory() as td:
        codex_home = Path(td) / ".codex"
        codex_home.mkdir()
        old_archive = make_archive(
            codex_home / "archived_logs", "codex-state-maintainer-old", 8
        )
        args = argparse.Namespace(
            apply=True,
            backup_only=False,
            details=False,
            wait_for_codex_exit=False,
            logs_only=True,
            daemon=False,
            codex_home=str(codex_home),
            backup_root=None,
            archive_older_than_days=10,
            worktree_older_than_days=7,
            rotate_logs_above_mb=64,
            archive_retention_days=7,
        )

        assert module.run(args) == 0

        assert not old_archive.exists()


def test_daemon_runs_retention_below_rotation_threshold() -> None:
    module = load_module()
    module.codex_processes_running = lambda: []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        codex_home = root / ".codex"
        codex_home.mkdir()
        old_archive = make_archive(
            codex_home / "archived_logs", "codex-state-maintainer-old", 8
        )
        daemon_log = root / "daemon.jsonl"
        args = argparse.Namespace(
            daemon=True,
            daemon_once=True,
            daemon_interval_seconds=5,
            daemon_log=str(daemon_log),
            daemon_pid_file=str(root / "daemon.pid"),
            codex_home=str(codex_home),
            rotate_logs_above_mb=64,
            archive_retention_days=7,
        )

        assert module.run(args) == 0

        assert not old_archive.exists()
        events = daemon_log.read_text(encoding="utf-8")
        assert '"event": "archive_retention_check"' in events
        assert '"event": "archive_retention_cleaned"' in events


def test_daemon_records_retention_errors_and_stops_cleanly() -> None:
    module = load_module()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        codex_home = root / ".codex"
        codex_home.mkdir()
        daemon_log = root / "daemon.jsonl"
        module.maintain_archived_logs = lambda *args, **kwargs: (_ for _ in ()).throw(
            PermissionError("archive locked")
        )
        args = argparse.Namespace(
            daemon=True,
            daemon_once=True,
            daemon_interval_seconds=5,
            daemon_log=str(daemon_log),
            daemon_pid_file=str(root / "daemon.pid"),
            codex_home=str(codex_home),
            rotate_logs_above_mb=64,
            archive_retention_days=7,
        )

        assert module.run(args) == 0

        events = daemon_log.read_text(encoding="utf-8")
        assert '"event": "archive_retention_error"' in events
        assert "PermissionError" in events
        assert '"event": "stopped"' in events
