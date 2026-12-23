"""The run accounting report must warn about a window that holds requests and has no written note.

duckdb and pandas are stubbed for the import only: the function under test uses neither.
Run: python -B -m unittest discover -s analytics/ingest -p "test_*.py"
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPORT = Path(__file__).resolve().parents[1] / "reports" / "build_run_accounting.py"


def load_report() -> types.ModuleType:
    spec = importlib.util.spec_from_file_location("build_run_accounting", REPORT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    stubs = {name: types.ModuleType(name) for name in ("duckdb", "pandas")}
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(module)
    return module


class PhaseNotes(unittest.TestCase):
    def setUp(self) -> None:
        self.report = load_report()

    def note(self, phase_id: str, requests: float) -> tuple[str, str]:
        """(table cell, what was printed on stderr), with one invented note on file."""
        err = io.StringIO()
        with mock.patch.dict(self.report.PHASE_NOTES, {"gap_x": "Planning."}, clear=True), contextlib.redirect_stderr(err):
            return self.report.phase_note(phase_id, requests), err.getvalue()

    def test_a_written_note_is_used_without_a_warning(self) -> None:
        self.assertEqual(self.note("gap_x", 4), ("Planning.", ""))

    def test_requests_without_a_note_warn_and_name_the_phase(self) -> None:
        cell, printed = self.note("gap_y", 6)
        self.assertEqual(cell, "no note written")
        self.assertIn("gap_y", printed)
        self.assertIn("6 requests", printed)

    def test_no_requests_no_warning(self) -> None:
        self.assertEqual(self.note("gap_y", 0), ("", ""))


if __name__ == "__main__":
    unittest.main()
