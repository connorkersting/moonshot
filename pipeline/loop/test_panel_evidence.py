"""Tests for which evidence reaches a critic and the panel's scorecard.

Every file here is made up. No subprocess, model or video is used.

Run: python -B -m unittest discover -s pipeline/loop -p "test_*.py"
"""

from __future__ import annotations

import importlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


class CodexKeyFrames(unittest.TestCase):
    """The critic must see the whole cut, end cards included."""

    def sent(self, count: int) -> list[int]:
        """Return the numbers of the key frames attached for `count` files."""
        critic = importlib.import_module("codex_critic")
        scores = {name: 5 for name in critic.CATS}
        reply = subprocess.CompletedProcess([], 0, json.dumps({"scores": scores}), "")
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "build.py").write_text("TOTAL = 10.0\n", encoding="utf-8")
            vdir = base / "v3"
            vdir.mkdir()
            (vdir / "audio_qc.md").write_text("invented", encoding="utf-8")
            for i in range(count):
                (vdir / f"k360_{i:03d}.jpg").write_bytes(b"x")
            with (
                patch.object(critic, "QC", base),
                patch.object(critic, "WORK", base),
                patch.object(critic, "codex_bin", return_value="codex"),
                patch.object(critic.subprocess, "run", return_value=reply) as run,
                patch("builtins.print"),
            ):
                critic.main(3)
        command = run.call_args.args[0]
        names = [Path(arg).stem for arg in command if "k360_" in str(arg)]
        return [int(name.removeprefix("k360_")) for name in names]

    def test_long_list_is_spread_to_the_last_frame(self) -> None:
        for count in (15, 27, 28, 33, 35, 60):
            with self.subTest(count=count):
                picks = self.sent(count)
                self.assertEqual(len(picks), 14)
                self.assertEqual((picks[0], picks[-1]), (0, count - 1))
                gaps = {b - a for a, b in zip(picks, picks[1:])}
                self.assertGreaterEqual(min(gaps), 1)
                self.assertLessEqual(max(gaps) - min(gaps), 1)

    def test_short_list_is_sent_whole(self) -> None:
        for count in (0, 1, 14):
            with self.subTest(count=count):
                self.assertEqual(self.sent(count), list(range(count)))


class PanelScorecard(unittest.TestCase):
    """A step that did not finish must not show an earlier run's result."""

    def setUp(self) -> None:
        # panel.py reads the build.py beside it, so it runs from a copy of the work folder.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name) / "a" / "b" / "work"
        self.work.mkdir(parents=True)
        for name in ("panel.py", "eval_snapshot.py"):
            shutil.copyfile(HERE / name, self.work / name)
        (self.work / "build.py").write_text("TOTAL = 10.0\n", encoding="utf-8")
        for name in ("panel", "eval_snapshot"):
            sys.modules.pop(name, None)
            self.addCleanup(sys.modules.pop, name, None)
        sys.path.insert(0, str(self.work))
        self.addCleanup(sys.path.remove, str(self.work))
        self.panel: ModuleType = importlib.import_module("panel")
        self.qc: Path = self.panel.EXPORTS / "qc" / "v9"
        self.qc.mkdir(parents=True)
        self.write("audio_qc.md", "## Click/pop scan at joins\nnone\n")
        self.write("techqc.json", json.dumps({"flags": ["old"], "status": "FAIL"}))
        self.write("trailer_metrics.json", json.dumps({"rules": ["old"]}))
        for critic in ("codex", "gemini"):
            self.write(f"{critic}_critic.json", json.dumps({"scores": {"overall": 1}}))

    def write(self, name: str, text: str) -> None:
        """Write one invented report into the version's QC folder."""
        (self.qc / name).write_text(text, encoding="utf-8")

    def run_panel(
        self, codes: dict[str, int], extra: tuple[str, ...] = (),
        techqc: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run main() with faked steps and return the scorecard it wrote."""
        def fake(step: Any, cwd: Path, log: Path) -> dict[str, Any]:
            if step.name == "techqc" and techqc is not None:
                self.write("techqc.json", json.dumps(techqc))
            code = codes.get(step.name, 0)
            return {"step": step.name, "returncode": code,
                    "status": "ok" if code == 0 else "failed"}

        with (
            patch.object(self.panel, "run_step", fake),
            patch.object(sys, "argv", ["panel.py", "9", "--vs", "8", *extra]),
            patch.dict("os.environ", {"GEMINI_API_KEY": "invented"}),
            patch("builtins.print"),
        ):
            self.panel.main()
        card: dict[str, Any] = json.loads(
            (self.qc / "scorecard.json").read_text(encoding="utf-8"))
        return card

    def test_finished_steps_are_merged(self) -> None:
        card = self.run_panel({})
        self.assertEqual(card["codex_scores"], {"overall": 1})
        self.assertEqual(card["trailer_metrics_rules"], ["old"])
        self.assertEqual(card["click_count_above_3x"], 0)
        self.assertEqual(card["errors"], [])

    def test_failed_steps_are_blank_and_named(self) -> None:
        card = self.run_panel({"audio": 1, "techqc": 1, "metrics": 2, "codex": 1})
        for field in ("click_count_above_3x", "techqc_flags",
                      "trailer_metrics_rules", "codex_scores"):
            self.assertIsNone(card[field], field)
            self.assertIn(field, card["missing"])
        self.assertIsNone(card["techqc_status"])
        self.assertEqual(card["gemini_scores"], {"overall": 1})
        self.assertEqual([error.split(":")[0] for error in card["errors"]],
                         ["audio", "techqc", "metrics", "codex"])
        self.assertTrue((self.qc / "codex_critic.json").is_file())

    def test_skipped_step_is_blank(self) -> None:
        card = self.run_panel({}, ("--skip", "gemini"))
        self.assertIsNone(card["gemini_scores"])
        self.assertIn("gemini: skipped", card["errors"][0])

    def test_techqc_that_found_faults_in_this_run_is_kept(self) -> None:
        card = self.run_panel(
            {"techqc": 1}, techqc={"flags": ["new", "fault"], "status": "FAIL"})
        self.assertEqual(card["techqc_flags"], ["new", "fault"])
        self.assertEqual(card["techqc_status"], "FAIL")
        self.assertEqual(card["errors"], [])

    def test_techqc_that_could_not_analyse_the_file_is_blank(self) -> None:
        card = self.run_panel(
            {"techqc": 2},
            techqc={"flags": ["Analysis error: invented"], "status": "FAIL"})
        self.assertIsNone(card["techqc_flags"])
        self.assertIsNone(card["techqc_status"])
        self.assertIn("techqc: failed", card["errors"][0])


if __name__ == "__main__":
    unittest.main()
