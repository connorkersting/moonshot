"""Fail when a tracked text file holds a personal path, an e-mail address or a key-shaped string.

    python .github/scripts/scrub_scan.py              scan this repo
    python .github/scripts/scrub_scan.py --selftest   plant strings in a temp repo and check the scan

Exit codes: 0 clean, 1 a hit (or a failed self-test), 2 git could not run the scan
or found nothing but fails the self-test.
Standard library only.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

# First byte of a user name: a-z, 0-9, _ or any byte that is not ASCII, such as an accented letter.
# So "/home/" before an ellipsis character is a hit too: better a false alarm than a missed name.
NAME = r"([a-z0-9_]|[^[:cntrl:] -~])"

# Matched without regard to case. "app[d]ata" keeps this file from matching itself.
PATTERN = "|".join(
    [
        r"[A-Z]:[\\/]+Users[\\/]",
        rf"/Users/{NAME}",
        rf"/home/{NAME}",
        r"app[d]ata",
        r"@gmail\.com",
        # Not \b: git grep -E on macOS reads it as a plain "b" and misses every key.
        r"(^|[^A-Za-z0-9_])sk-[A-Za-z0-9_-]{20,}",
        r"AIza[0-9A-Za-z_-]{30,}",
        r"gh[pousr]_[A-Za-z0-9]{30,}",
    ]
)
GREP_FLAGS = "-nIiE"
EXCLUDES = [":!analytics/dashboard/site/plotly.min.js"]


def scan(repo: Path, env: dict[str, str] | None = None) -> tuple[int, str]:
    """Return (exit code, output) for one scan of the tracked files in repo (env: default ours)."""
    run = subprocess.run(
        ["git", "grep", GREP_FLAGS, f"({PATTERN})", "--", ".", *EXCLUDES],
        cwd=repo,
        # Match bytes: in a UTF-8 locale macOS can miss a hit on a line that is not valid UTF-8.
        env={**(os.environ if env is None else env), "LC_ALL": "C"},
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
SK = "sk" + "-" + "a1" * 12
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
    # On Linux a UTF-8 locale folds the first two to "s" and "i"; matching bytes, NAME must catch them.
    "linux name starts with a long s": f"/{H}/\u017fomeone/x",
    "linux name starts with a dotless i": f"/{H}/\u0131da/x",
    "linux name starts with an accented letter": f"/{H}/\u00e9lodie/x",
    "mac name starts with a long s": f"/{U}/\u017fomeone/x",
    "mac name starts with a dotless i": f"/{U}/\u0131da/x",
    "mac name starts with an accented letter": f"/{U}/\u00e9lodie/x",
    "app data": "App" + "Data",
    "app data lower-case": "app" + "data",
    "e-mail": "someone@" + "gmail.com",
    "sk key": SK,
    "sk key, shortest, with - and _": "sk" + "-" + "a-_1" * 5,
    "sk key after a space": f"key {SK}",
    "sk key in quotes": f'KEY="{SK}"',
    # "\udce9" is written as the single byte 0xE9: Latin-1 text, not valid UTF-8.
    "sk key right after a Latin-1 byte": f"caf\udce9{SK}",
    "mac path later on a line with a Latin-1 byte": f"caf\udce9 /{U}/someone/x",
    "linux name starts with a Latin-1 byte": f"/{H}/\udce9lodie/x",
    "google key": "AI" + "za" + "b2" * 17,
    "github token": "gh" + "p_" + "c3" * 18,
}
MUST_PASS = {
    "prose": f"most {L}/viewers watch at {H}/work",
    "relative path": "docs/users.md and analytics/data/raw",
    "environment variable": "%USERPROFILE% and ~/venvs",
    "placeholder home paths": f"/{H}/<name>, /{U}/$USER, /{H}/ and /{H}/\tx",
    "drive path outside a home folder": "D:/media/renders and C:\\tools\\bin",
    "hyphenated word": "task-based, risk-adjusted-and-hedged-portfolio-weights",
}


def scan_planted(text: str | None) -> int:
    """Scan a throwaway repo whose one tracked file holds text (None: a folder with no repo)."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        # Drop GIT_*: in a hook, GIT_DIR or GIT_INDEX_FILE would point these commands at the real
        # repo. The UTF-8 locale is the hard case; scan() has to override it.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CEILING_DIRECTORIES=str(repo.parent), LC_ALL="en_US.UTF-8")
        if text is not None:
            (repo / "planted.txt").write_text(
                text + "\n", encoding="utf-8", errors="surrogateescape"
            )
            for args in (["init", "-q"], ["-c", "core.autocrlf=false", "add", "-f", "planted.txt"]):
                subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)
        return scan(repo, env)[0]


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
    try:
        code, output = scan(Path(__file__).resolve().parents[2])
        # git can misread a pattern without an error, so "no hits" needs a passing self-test.
        if code == 0 and selftest():
            code, output = 2, "no hits, but this git fails the self-test, so it may have missed one"
    except (OSError, subprocess.CalledProcessError) as err:
        code, output = 2, f"{err} {getattr(err, 'stderr', None) or ''}"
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
