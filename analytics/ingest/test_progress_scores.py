"""progress_scores must date a row logged after midnight on the next day, not on the run's start date.

Invented score tables only, except the last test, which feeds the committed clock times back in and
expects the committed dates. Importing parse_artifacts loads common.py, which reads analytics/.env
when that file exists.
Run: python -B -m unittest discover -s analytics/ingest -p "test_*.py"
"""

from __future__ import annotations

import csv
import sys
import tempfile
import types
import unittest
from pathlib import Path

try:
    import pandas  # noqa: F401
except ModuleNotFoundError:  # importing common.py needs the name only
    sys.modules["pandas"] = types.ModuleType("pandas")

from parse_artifacts import PROGRESS_SCORE_HEADER, progress_scores

VERSIONS_CSV = Path(__file__).resolve().parents[1] / "data" / "raw" / "versions.csv"


def logged_times(labels: list[str], start: str = "START: 2030-01-31 20:00") -> dict[int, str]:
    """Logged times for a score table whose first column holds these labels."""
    rows = [f"| {label} |" + " 5 |" * 10 for label in labels]
    header = f"| {' | '.join(PROGRESS_SCORE_HEADER)} |"
    text = "\n".join([start, "", "## Scores", "", header, "|" + "---|" * 11, *rows, ""])
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "PROGRESS.md"
        path.write_text(text, encoding="utf-8")
        return progress_scores(path)[1]


class LoggedDay(unittest.TestCase):
    def test_a_row_after_midnight_is_on_the_next_day(self) -> None:
        self.assertEqual(
            logged_times(["v1 (22:10)", "v2 (23:50)", "v3 (00:20)", "v4 (01:05)"]),
            {1: "2030-01-31T22:10:00", 2: "2030-01-31T23:50:00", 3: "2030-02-01T00:20:00", 4: "2030-02-01T01:05:00"},
        )

    def test_two_midnights(self) -> None:
        logged = logged_times(["v1 (23:00)", "v2 (02:00)", "v3 (21:00)", "v4 (00:01)"])
        self.assertEqual([t[:10] for t in logged.values()], ["2030-01-31", "2030-02-01", "2030-02-01", "2030-02-02"])

    def test_rows_without_a_time_are_skipped(self) -> None:
        self.assertEqual(
            logged_times(["v1 (23:50)", "v2", "v3 (00:20)"]),
            {1: "2030-01-31T23:50:00", 3: "2030-02-01T00:20:00"},
        )

    def test_the_same_minute_twice_stays_on_the_day(self) -> None:
        self.assertEqual({t[:10] for t in logged_times(["v1 (22:10)", "v2 (22:10)"]).values()}, {"2030-01-31"})

    def test_no_start_date_gives_no_times(self) -> None:
        self.assertEqual(logged_times(["v1 (23:50)", "v2 (00:20)"], start="no start line"), {})

    def test_the_committed_times_do_not_change(self) -> None:
        with VERSIONS_CSV.open(encoding="utf-8", newline="") as handle:
            committed = {int(r["version"]): r["progress_logged_time"] for r in csv.DictReader(handle)}
        expected = {version: stamp for version, stamp in committed.items() if stamp}
        self.assertTrue(expected)
        labels = [f"v{version} ({stamp[11:16]})" if stamp else f"v{version}" for version, stamp in committed.items()]
        self.assertEqual(logged_times(labels, start=f"START: {min(expected.values())[:10]}"), expected)


if __name__ == "__main__":
    unittest.main()
