"""Fail when a tracked text file holds a personal path, an e-mail address or a key-shaped string.

    python .github/scripts/scrub_scan.py              scan this repo
    python .github/scripts/scrub_scan.py --selftest   plant strings in a temp repo and check the scan

Exit codes: 0 clean, 1 a hit (or a failed self-test), 2 git could not run the scan.
Standard library only.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

# Matched without regard to case. "app[d]ata" keeps this file from matching itself.
PATTERN = "|".join(
    [
        r"[A-Z]:[\\/]+Users[\\/]",
        r"/Users/[a-z0-9_]",
        r"/home/[a-z0-9_]",
        r"app[d]ata",
        r"@gmail\.com",
        r"\bsk-[A-Za-z0-9_-]{20,}",
        r"AIza[0-9A-Za-z_-]{30,}",
        r"gh[pousr]_[A-Za-z0-9]{30,}",
    ]
)
GREP_FLAGS = "-nIiE"
EXCLUDES = [":!analytics/dashboard/site/plotly.min.js"]


def scan(repo: Path) -> tuple[int, str]:
    """Return (exit code, output) for one scan of the tracked files in repo."""
    run = subprocess.run(
        ["git", "grep", GREP_FLAGS, f"({PATTERN})", "--", ".", *EXCLUDES],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    # git grep: 0 = match, 1 = no match, anything else = it did not scan.
    if run.returncode == 0:
        return 1, run.stdout
    if run.returncode == 1:
        return 0, ""
    return 2, run.stderr


# Built from pieces so that this file does not match its own pattern.
U, L, H = "Users", "users", "home"
MUST_HIT = {
    "windows backslash": f"C:\\{U}\\someone\\x",
    "windows forward slash": f"C:/{U}/someone/x",
    "windows lower-case backslash": f"c:\\{L}\\someone\\x",
    "windows lower-case forward slash": f"c:/{L}/someone/x",
    "windows JSON-escaped": f'"C:\\\\{U}\\\\someone"',
    "windows name starts with a digit": f"C:/{U}/9lives/x",
    "git bash lower-case": f"/c/{L}/someone/x",
    "wsl mount": f"/mnt/c/{U}/someone",
    "mac": f"/{U}/someone/x",
    "mac capitalised name": f"/{U}/Someone/x",
    "mac name starts with a digit": f"/{U}/9lives/x",
    "wsl mount, name starts with an underscore": f"/mnt/c/{L}/_someone/x",
    "linux name starts with a digit": f"/{H}/9lives/x",
    "linux name starts with an underscore": f"/{H}/_someone/x",
    "linux": f"/{H}/someone/x",
    "linux upper-case": f"/{H.upper()}/someone/x",
    "app data": "App" + "Data",
    "app data lower-case": "app" + "data",
    "e-mail": "someone@" + "gmail.com",
    "sk key": "sk" + "-" + "a1" * 12,
    "google key": "AI" + "za" + "b2" * 17,
    "github token": "gh" + "p_" + "c3" * 18,
}
MUST_PASS = {
    "prose": f"most {L}/viewers watch at {H}/work",
    "relative path": "docs/users.md and analytics/data/raw",
    "environment variable": "%USERPROFILE% and ~/venvs",
    "drive path outside a home folder": "D:/media/renders and C:\\tools\\bin",
    "hyphenated word": "task-based, risk-adjusted-and-hedged-portfolio-weights",
}


def scan_planted(text: str | None) -> int:
    """Scan a throwaway repo whose one tracked file holds text (None: a folder with no repo)."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        if text is not None:
            (repo / "planted.txt").write_text(text + "\n", encoding="utf-8")
            for args in (["init", "-q"], ["-c", "core.autocrlf=false", "add", "planted.txt"]):
                subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
        return scan(repo)[0]


def selftest() -> int:
    """Check every planted string against the real scan. Returns an exit code."""
    cases = [(name, text, 1) for name, text in MUST_HIT.items()]
    cases += [(name, text, 0) for name, text in MUST_PASS.items()]
    cases.append(("no git repo: must not read as clean", None, 2))
    failed = 0
    for name, text, want in cases:
        got = scan_planted(text)
        if got != want:
            failed += 1
            print(f"FAIL {name}: expected exit {want}, got {got}")
    print(f"scrub self-test: {len(cases) - failed} of {len(cases)} passed")
    return 1 if failed else 0


def main() -> int:
    """Run the scan on this repo, or the self-test."""
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    if sys.argv[1:]:
        print(__doc__, file=sys.stderr)
        return 2
    code, output = scan(Path(__file__).resolve().parents[2])
    if code == 1:
        print(output, end="")
        print("::error::scrub scan hit (PUBLISH.md item 3)")
    elif code == 2:
        print(f"::error::scrub scan could not run: {output.strip()}")
    else:
        print("scrub scan: no hits")
    return code


if __name__ == "__main__":
    sys.exit(main())
