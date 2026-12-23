"""parse_codex must count only Codex requests made while the run was going.

Writes invented rollout files to a temporary folder. No real Codex log is read. Importing
parse_sessions loads common.py, which reads analytics/.env when that file exists.
Run: python -B -m unittest discover -s analytics/ingest -p "test_*.py"
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import types
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

try:
    import pandas  # noqa: F401
except ModuleNotFoundError:  # importing common.py needs the name only
    sys.modules["pandas"] = types.ModuleType("pandas")

import parse_sessions

START = datetime(2030, 1, 1, 10, tzinfo=timezone.utc)
END = datetime(2030, 1, 1, 20, tzinfo=timezone.utc)
MOONSHOT = "C:\\work\\moonshot-repo"
CRAFTAPPS = "C:\\work\\craftapps"


def codex_rows(*rollouts: tuple[str, list[str]], run_end: datetime | None = END) -> list[tuple[str, int, str]]:
    """(session, request number, attribution) for each kept request of the invented rollouts."""
    with tempfile.TemporaryDirectory() as tmp:
        for i, (cwd, times) in enumerate(rollouts):
            records = [{"type": "session_meta", "payload": {"id": f"s{i}", "cwd": cwd}}]
            for n, ts in enumerate(times, start=1):
                info = {"total_token_usage": {"total_tokens": 10 * n},
                        "last_token_usage": {"input_tokens": 8, "output_tokens": 2}}
                records.append({"type": "event_msg", "timestamp": ts,
                                "payload": {"type": "token_count", "info": info}})
            text = "".join(json.dumps(r) + "\n" for r in records)
            (Path(tmp) / f"rollout-{i}.jsonl").write_text(text, encoding="utf-8")
        with mock.patch.dict(os.environ, {"CODEX_SESSIONS_DIR": tmp}), \
                mock.patch.object(parse_sessions, "load_dotenv"):
            rows = parse_sessions.parse_codex([START], run_end)
    return [(r["codex_session_id"], r["request_seq"], r["attribution"]) for r in rows]


class OnlyRequestsDuringTheRunCount(unittest.TestCase):
    def test_moonshot_folder_before_and_after_the_run_is_dropped(self) -> None:
        rows = codex_rows(
            (MOONSHOT, ["2029-12-31T12:00:00Z"]),
            (MOONSHOT, ["2030-01-01T12:00:00Z"]),
            (MOONSHOT, ["2030-02-01T12:00:00Z"]),
        )
        self.assertEqual(rows, [("s1", 1, "workdir_moonshot")])

    def test_a_rollout_that_outlives_the_run_is_cut_at_its_end(self) -> None:
        times = ["2030-01-01T19:59:00Z", "2030-01-01T20:01:00Z"]
        rows = codex_rows((MOONSHOT, times), (CRAFTAPPS, times))
        self.assertEqual(rows, [("s0", 1, "workdir_moonshot"), ("s1", 1, "craftapps_during_run")])

    def test_the_first_and_last_moment_of_the_run_count(self) -> None:
        rows = codex_rows((MOONSHOT, ["2030-01-01T10:00:00Z", "2030-01-01T20:00:00Z"]))
        self.assertEqual([r[1] for r in rows], [1, 2])

    def test_a_craftapps_rollout_that_began_before_the_run_stays_out(self) -> None:
        self.assertEqual(codex_rows((CRAFTAPPS, ["2030-01-01T09:00:00Z", "2030-01-01T12:00:00Z"])), [])

    def test_no_known_end_leaves_only_the_start_limit(self) -> None:
        times = ["2030-01-01T09:00:00Z", "2030-01-01T12:00:00Z"]
        self.assertEqual(codex_rows((MOONSHOT, times), run_end=None), [("s0", 2, "workdir_moonshot")])


if __name__ == "__main__":
    unittest.main()
