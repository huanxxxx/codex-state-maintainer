from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / "scripts" / "codex-state-maintainerd.ps1"
POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")


pytestmark = pytest.mark.skipif(
    os.name != "nt" or POWERSHELL is None,
    reason="daemon wrapper PID validation is Windows/PowerShell specific",
)


def run_wrapper(command: str, user_profile: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["USERPROFILE"] = str(user_profile)
    return subprocess.run(
        [
            POWERSHELL,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(WRAPPER),
            command,
        ],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=15,
        check=False,
    )


def start_unrelated_process() -> subprocess.Popen[str]:
    return subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )


def test_status_and_stop_reject_live_unrelated_pid() -> None:
    with tempfile.TemporaryDirectory() as td:
        user_profile = Path(td)
        run_dir = user_profile / ".codex" / "maintenance-runs"
        run_dir.mkdir(parents=True)

        child = start_unrelated_process()
        try:
            (run_dir / "codex-state-maintainerd.pid").write_text(str(child.pid), encoding="utf-8")

            status = run_wrapper("status", user_profile)

            assert status.returncode == 0, status.stderr
            assert "state: stopped (stale pid)" in status.stdout
            assert f"pid: {child.pid}" in status.stdout

            stop = run_wrapper("stop", user_profile)

            assert stop.returncode == 0, stop.stderr
            assert child.poll() is None, "stop must not kill a live process that is not the maintainer daemon"
            assert "stale pid" in stop.stdout
            assert not (run_dir / "codex-state-maintainerd.pid").exists()
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
