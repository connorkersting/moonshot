# Release checklist

The repo went public on 2026-10-09 at github.com/connorkersting/moonshot, built from the
`v28-final` tag of the pipeline repo. It is pinned on the profile and CI runs on every pull
request. Still open: items 1, 2 and 8 below, the v28 raw-vs-final rebuild and the video release.
Checked 2026-11-09.

## Before anything goes public

1. **Music.** The old Holst caveat is closed. Versions v2 to v12 used Holst's "Mars" in a US Air
   Force Band recording whose 1998 wind-band transcription had an unconfirmed status. v13
   replaced it with Beethoven's Egmont overture (Czech National Symphony Orchestra, released by
   Musopen, public domain worldwide), and v28 uses only Musopen recordings: Dvořák's finale and
   Largo plus the Egmont. Publish v13 or later only; v2 to v12 stay private. One loose end
   remains: CREDITS.md names the Egmont performers but the two Dvořák rows say only "Musopen".
   Check the performers on their Commons pages before quoting them in a post.
2. **Watch the final cut once with sound.** The AI critics never heard it. The director's ear is
   the only audio check that counts, and he made the audio calls on 0:33, 1:02 and the v24
   staging sound. The final Fable review of v28 could not hear it either (its sound score of 8 is
   from structure).
3. **Re-run the scrub scan** after any edit:
   `git grep -n -i -E "conno[^r]|users[\\/]|app[d]ata|@gmail|api[_-]?key|sk-|\.env"`. Review every
   hit; the expected ones are the `.env.example` file, the `.gitignore` entry and the docs that
   describe them. "Connor Kersting" is the director's public credit (it is on screen in the
   video) and appears in the credits-card code and in comments; that is intended.
4. **NASA media guidelines.** No NASA insignia is used; keep "Not affiliated with or endorsed by
   NASA" in the video credits and the README.
5. **Sonniss files** must never be committed. The licence forbids redistributing the files and
   forbids AI/ML training. `.gitignore` blocks audio formats; check `git status` before every
   push. The released MP4 has Sonniss effects mixed into its sound; read the licence once more
   before you attach it to a release. Do not upload a mix containing them to any service that
   may train on uploads.
6. **Large assets are not in this repo.** The pre-rendered Blender frames, the 10K scans, the
   RIFE slow-mo clip and the v24 audio master are listed with their sizes in
   `pipeline/ASSETS.md`, with the manifests that pin their hashes in `pipeline/asset_manifests/`.
7. **Local-only folders.** `analytics/.env`, `analytics/.tmp/`, `analytics/.venv/`, the DuckDB
   file and the study packs are git-ignored. Don't copy the `analytics/` folder by hand; clone.
8. **Your own words.** The README's "Who decided what" section is drawn from the run log. A
   short first-person paragraph about your role, in your voice, belongs next to it before
   you post anything. Nothing in this refresh was written as you.

## Create the GitHub repo and push

Done. Repo created 2026-10-09; PRs #1 and #4 to #7 merged by 2026-10-15.

## Release with the video

`MOONSHOT_RAW_vs_FINAL.mp4` in the exports folder was built from v12 and has not been rebuilt for
v28; rebuild it (`pipeline/raw_conform.py 28`) or leave it out of the release.

```bash
gh release create v2.0 MOONSHOT_FINAL.mp4 --title "MOONSHOT v28" --notes "Final trailer (87.5 s, 1080p24, -13.8 LUFS). Media: NASA public domain; music: public-domain Musopen recordings; not affiliated with or endorsed by NASA."
```

The MP4 is under GitHub's 2 GB release-asset limit; check the size first.

## Pin

Done.
