# Stickman Faces

A design by [innocrafted codes](https://codes.innocrafted.com) · [@Augustbuilds](https://x.com/Augustbuilds).

Vertical stick-figure shorts with a recurring office cast, expressive faces and sound-led timing, rendered in Python and Skia.

![The Office Cast: Pip, Barley, Zip, Urvi and Mr. Gilt](engine/docs/cast_sheet.png)

## Features

- Vertical 1080 × 1920 stick-figure shorts at 30 fps, rendered from one Python file per story.
- A recurring cast of five office characters with full sets of expressions, plus office sets by day and by night.
- Faces carry the acting: eyes, brows and mouths that make an idea land with the sound off.
- A top caption with one amber key word, and a word-by-word ending caption.
- A code-synthesised sound kit, optional music, and a two-pass master to -16 LUFS.
- A QA report and contact sheet that check loudness, the first frame and the final hold.

## How it's made

- **Python** with **skia-python** for drawing, NumPy and Pillow. Rendering runs in parallel across all CPU cores.
- `stickman/engine.py` holds the canvas, palette and easing, and `stickman/cast/` the characters and props. A story is a timeline, a camera, a scene function and a few sound cues.
- FFmpeg encodes the video, mixes the audio and masters the loudness.

## Assets and licences

| Part | Source | Licence |
|---|---|---|
| Engine, cast and stories | Original | MIT |
| Inter and Source Serif fonts | Bundled in `engine/stickman/fonts/` | SIL OFL 1.1 (licence files included) |
| Sound effects | Synthesised in code | MIT |
| Music and extra sound effects | Not included. Add your own to `assets/music` and `assets/sfx` | Yours |

The code and the Office Cast are yours to use, including in paid work. The Stickman Crafted name, character and films are
separate and aren't part of this repository. See [BRAND.md](BRAND.md).

## Controls

| Command (inside `engine/`) | What it does |
|---|---|
| `python -m stickman render stories/missed_calls.py --preview` | Fast half-resolution check |
| `python -m stickman render stories/missed_calls.py` | Full 1080 × 1920 video with mastered audio |
| `... --frames 5.9 22.6 --sheet` | Stills and a contact sheet instead of a video |
| `python -m stickman qa renders/missed_calls.mp4` | Loudness, true peak, first frame and final hold |
| `python -m stickman cast-sheet` | The character sheet |

To render any example to a video on your own machine, use [innocrafted-render](https://github.com/Augustbuilds/innocrafted-render): `node render.mjs ../stickman-faces --list`.

## Use the skill

Give your coding assistant [SKILL.md](SKILL.md) when starting a story. To use it in a chat, copy an example's JSON
and replace the title and scene with your idea.

## Examples

| Example | JSON prompt | Story source | Preview |
|---|---|---|---|
| Missed Calls | [missed-calls.json](examples/missed-calls/missed-calls.json) | [missed_calls.py](engine/stories/missed_calls.py) | [video](examples/missed-calls/preview.mp4) |
| Build the Machine | [build-the-machine.json](examples/build-the-machine/build-the-machine.json) | [build_machine_v2b.py](engine/stories/build_machine_v2b.py) | [video](examples/build-the-machine/preview.mp4) |
| Office Lunch Time | [office-lunch-time.json](examples/office-lunch-time/office-lunch-time.json) | [story_standup_v4.py](examples/office-lunch-time/source/README.md) (reference) | [video](examples/office-lunch-time/preview.mp4) |

## Make your own short

1. Set up the renderer with the commands under [The renderer](#the-renderer).
2. Copy [`engine/stories/_template.py`](engine/stories/_template.py) and rename it.
3. Change the timeline, the scene and the captions to tell your story.
4. Render a fast check with `--preview`, then render it in full.

Not a coder? Give this repository's link and your story idea to an AI assistant that can run code.

## The renderer

[`engine/`](engine/README.md) holds the renderer, the Office Cast and its props, a story template, a QA report and a
one-command audio master. You need Python 3.11+ and ffmpeg:

```bash
cd engine
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m stickman render stories/missed_calls.py --out renders/
```

Built with Grok. [MIT licence](LICENSE); the bundled Inter and Source Serif fonts are under the
[SIL Open Font License](engine/stickman/fonts/OFL-Inter.txt).
