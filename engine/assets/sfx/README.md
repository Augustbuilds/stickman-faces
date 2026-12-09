# Sound effects (optional, bring your own)

Nothing is required here. For every named effect below, the mixer uses your file when it exists and otherwise a **built-in synthesized
sound** (written in code, see `stickman/audio.py`), so renders always have sound. The keyboard clicks, coin clinks, claps, boing, phone buzz,
paper flicks, pops, whirs and rattles are always synthesized and need no files.

Accepted formats: `.wav`, `.mp3`, `.m4a`, `.ogg`, `.flac`. Only use sounds you have the rights to.

| File name (any accepted extension) | Use | Notes |
|---|---|---|
| `boom.*` | the big breakthrough moment | deep hit; its loud peak should land ~0.24 s into the file |
| `thud.*` | medium impacts (desk landing, jumps, heartbeat) | soft body hit, peak ~0.2 s in |
| `tap.*` | small hits (ending words, footsteps, taps) | a single short knock, peak ~15 ms in |
| `chime.*` | sparkle on top of a boom, "done" moments | peak at the start |
| `whoosh.*` | rises, camera moves, flying things | peak ~0.3 s in |

The mixer trims each file to a fixed length (boom 3 s, thud 1.3 s, tap 0.3 s, chime 1.2 s, whoosh 1.6 s), fades it, and aligns the "peak" offset to the cue time.
If your sound peaks somewhere else, trim the file so its peak sits near the offset above (or edit `SFX_SPEC` in `stickman/audio.py`).
Use another folder with `--assets DIR` or `STICKMAN_ASSETS=DIR`.
