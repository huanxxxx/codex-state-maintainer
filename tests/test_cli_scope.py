from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "codex_state_maintainer.py"


def load_module():
    spec = importlib.util.spec_from_file_location("codex_state_maintainer_cli_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("argv", [["--apply"], ["--backup-only"]])
def test_broad_mutation_requires_legacy_scope(argv: list[str]) -> None:
    module = load_module()

    with pytest.raises(SystemExit) as exc:
        module.parse_args(argv)

    assert exc.value.code == 2


@pytest.mark.parametrize(
    "argv",
    [
        ["--apply", "--logs-only"],
        ["--apply", "--legacy-full-maintenance"],
        ["--backup-only", "--legacy-full-maintenance"],
    ],
)
def test_explicit_supported_scopes_parse(argv: list[str]) -> None:
    module = load_module()

    args = module.parse_args(argv)

    assert args.apply or args.backup_only


@pytest.mark.parametrize(
    "argv",
    [
        ["--apply", "--logs-only", "--legacy-full-maintenance"],
        ["--daemon", "--legacy-full-maintenance"],
        ["--archive-retention-days", "-1"],
    ],
)
def test_conflicting_or_invalid_scopes_are_rejected(argv: list[str]) -> None:
    module = load_module()

    with pytest.raises(SystemExit) as exc:
        module.parse_args(argv)

    assert exc.value.code == 2
