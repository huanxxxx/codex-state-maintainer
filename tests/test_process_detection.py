from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "codex_state_maintainer.py"


def load_module():
    spec = importlib.util.spec_from_file_location("codex_state_maintainer_process_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("name", "command_line", "expected"),
    [
        (
            "ChatGPT.exe",
            r'"C:\Program Files\WindowsApps\OpenAI.Codex_26.707.3748.0_x64__2p2nqsd0c76g0\app\ChatGPT.exe"',
            True,
        ),
        (
            "ChatGPT.exe",
            r'ChatGPT.exe --user-data-dir=C:\Users\tester\AppData\Roaming\Codex\web\Codex',
            True,
        ),
        ("ChatGPT.exe", r'"C:\Program Files\ChatGPT\ChatGPT.exe"', False),
        ("Codex.exe", r'"C:\Program Files\Codex\Codex.exe"', True),
        ("codex.exe", "codex.exe app-server --analytics-default-enabled", True),
        ("codex.exe", "codex.exe exec --help", False),
    ],
)
def test_is_codex_windows_process(name: str, command_line: str, expected: bool) -> None:
    module = load_module()

    assert module.is_codex_windows_process(name, command_line) is expected
