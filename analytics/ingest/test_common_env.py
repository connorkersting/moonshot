"""common.py must read analytics/.env before it sets its constants.

Each case copies common.py into a temporary analytics/ingest/ folder, writes an invented
.env beside it and imports it in a new process. The repo's own .env is never read.
Run: python -B -m unittest discover -s analytics/ingest -p "test_*.py"
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

COMMON = Path(__file__).resolve().parent / "common.py"
SETTINGS = ("SESSION_GAP_HOURS", "ACTIVE_GAP_MINUTES", "ANALYTICS_RAW_DIR")
CHILD = """
import importlib.util, json, sys, types
if importlib.util.find_spec("pandas") is None:
    sys.modules["pandas"] = types.ModuleType("pandas")
sys.path.insert(0, sys.argv[1])
import common
raw = common.RAW_DIR
print(json.dumps([common.SESSION_GAP_HOURS, common.ACTIVE_GAP_MINUTES,
                  raw.name if raw.is_absolute() else f"relative: {raw}"]))
"""


def constants(env_text: str | None, **shell: str) -> list:
    """[session gap, active gap, raw folder name] as common.py sets them at import."""
    with tempfile.TemporaryDirectory() as tmp:
        ingest = Path(tmp) / "analytics" / "ingest"
        ingest.mkdir(parents=True)
        shutil.copy(COMMON, ingest / "common.py")
        if env_text is not None:
            (ingest.parent / ".env").write_text(env_text, encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k not in SETTINGS}
        done = subprocess.run(
            [sys.executable, "-B", "-c", CHILD, str(ingest)],
            env={**env, **shell}, capture_output=True, text=True, check=False,
        )
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


class DotenvReachesConstants(unittest.TestCase):
    def test_values_come_from_the_file(self) -> None:
        text = "SESSION_GAP_HOURS=11\nACTIVE_GAP_MINUTES=7\nANALYTICS_RAW_DIR=elsewhere\n"
        self.assertEqual(constants(text), [11.0, 7.0, "elsewhere"])

    def test_a_shell_value_wins_over_the_file(self) -> None:
        text = "SESSION_GAP_HOURS=11\nACTIVE_GAP_MINUTES=7\nANALYTICS_RAW_DIR=elsewhere\n"
        shell = {"SESSION_GAP_HOURS": "2", "ANALYTICS_RAW_DIR": "run2"}
        self.assertEqual(constants(text, **shell), [2.0, 7.0, "run2"])

    def test_empty_values_keep_the_defaults(self) -> None:
        self.assertEqual(constants("SESSION_GAP_HOURS=\nACTIVE_GAP_MINUTES=\n"), [3.0, 5.0, "raw"])

    def test_no_file_keeps_the_defaults(self) -> None:
        self.assertEqual(constants(None), [3.0, 5.0, "raw"])


if __name__ == "__main__":
    unittest.main()
