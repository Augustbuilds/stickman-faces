# Music (optional, bring your own)

No music ships with this repo. Drop tracks here and the example stories pick them up by file name. A missing file is fine:
that track is skipped (a one-line notice is printed) and the video renders without it.

Accepted formats: `.m4a`, `.mp3`, `.wav`, `.ogg`, `.flac`. Use music you have the rights to (your own, licensed, or royalty-free with a compatible license).

| File name (any accepted extension) | Used by | Role |
|---|---|---|
| `calm.*` | `stories/_template.py` | one soft track under the whole short |
| `build.*` | `stories/build_machine_v2b.py`, `stories/missed_calls.py` | v2b: the single track; Missed Calls: the playful build for the montage |
| `reflection.*` | `stories/missed_calls.py` | quiet, melancholy opening (it is dipped almost to silence under the photo shot) |
| `glow.*` | `stories/missed_calls.py` | warm ending after the call connects |

Tips: tracks are mixed under the sound effects at a fixed gain and the final mix is mastered to -16 LUFS, so loudness of the source does not matter.
Each story chooses where in your file to start (the `start` argument of `a.music(...)`); change it to skip a slow intro.
Use another folder with `--assets DIR` or `STICKMAN_ASSETS=DIR` (it should contain `music/` and `sfx/`).
