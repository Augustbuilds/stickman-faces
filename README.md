# Stickman Faces

An [innocrafted codes](https://github.com/Augustian24/innocrafted-codes) design skill by [@Augustbuilds](https://x.com/Augustbuilds).

Vertical stick-figure shorts with a recurring office cast, expressive faces and sound-led timing, rendered in Python and Skia.

![The Office Cast: Pip, Barley, Zip, Urvi and Mr. Gilt](engine/docs/cast_sheet.png)

## Use the skill

Give your coding assistant [SKILL.md](SKILL.md) when starting a story. To use it in a chat, copy an example's JSON
and replace the title and scene with your idea.

## Examples

| Example | JSON prompt | Story source | Preview |
|---|---|---|---|
| Missed Calls | [missed-calls.json](examples/missed-calls/missed-calls.json) | [missed_calls.py](engine/stories/missed_calls.py) | [video](examples/missed-calls/preview.mp4) |
| Build the Machine | [build-the-machine.json](examples/build-the-machine/build-the-machine.json) | [build_machine_v2b.py](engine/stories/build_machine_v2b.py) | [video](examples/build-the-machine/preview.mp4) |

## The renderer

[`engine/`](engine/README.md) holds the renderer, the Office Cast and its props, a story template, a QA report and a
one-command audio master. You need Python 3.11+ and ffmpeg:

```bash
cd skills/stickman-faces/engine
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m stickman render stories/missed_calls.py --out renders/
```

Built with Grok. [MIT licence](LICENSE); the bundled Inter and Source Serif fonts are under the
[SIL Open Font License](engine/stickman/fonts/OFL-Inter.txt).
