# moonshot

Public portfolio repo. It is the record of one 24-hour Claude Code agent loop that cut an
Apollo 11 trailer, a dbt + DuckDB warehouse that measures the run, and two studies of the AI
critic. The run is over. Work here is documentation, analysis and release tasks.

## Files that stay as they are
- `analytics/studies/s1/` and `s2/`: `prompt.md`, `manifest.json`, `key.json`, `results/`, and
  the `s1_analyze.py` / `s2_analyze.py` scripts are a pre-registered design and its raw results.
  The manifests pin the prompt hashes and the analysis scripts warn when a hash no longer
  matches. To extend a study, add a new file (as `s1_vs_original.py` did). Do not re-run a
  critic that returned a valid result.
- `prompts/moonshot_loop_prompt.md`, `pipeline/ab_rubric.md` and `pipeline/patches/` are history
  of the run.
- `analytics/data/raw/*.csv` are written by `analytics/ingest/reconcile.py` from logs that live
  outside the repo. Do not edit them by hand.

## Licences
- No footage, audio, video or renders in git. `.gitignore` blocks audio, video and images outside
  `docs/`; the stills, GIF and charts in `docs/` are the only images. `LICENSE` stays the plain MIT
  text so GitHub reads it as MIT; the media note lives in the README licence section.
- The Sonniss sound effects forbid redistribution and AI training. Never commit them. Never send
  a mix that contains them (any `moonshot_v*.mp4`, the final, the cutdowns) to an outside service.

## Verify before a PR
- From `analytics/warehouse`: `uv run dbt build --full-refresh --profiles-dir .`. ERROR must be 0.
  One WARN is deliberate (warehouse README, "Data-quality findings" item 8).
- From the repo root: `python -m compileall -q pipeline analytics`.
- The scrub scan in `PUBLISH.md` item 3. Review each new hit.
CI runs the first two on every PR, plus two self-tests and a stricter scrub scan for media,
personal paths and key-shaped strings.

## Publishing
The repo is public and the README numbers are resume claims. Every number in `README.md` must
trace to a file in the repo. Ask Connor before each push. Once he approves a push and the PR
checks pass, merging that PR needs no second ask.

## Environment
Windows 11. Use `uv run` for the warehouse and the ingest, from `analytics/`. The study scripts
also need Pillow, which the uv environment lacks; the `py` launcher named in the study docs is
not installed on this machine. The run's work and export folders are outside the
repo; `analytics/.env` (git-ignored) holds their paths.
