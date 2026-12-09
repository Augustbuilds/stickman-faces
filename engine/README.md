# stickmanfaces

A small Python + [Skia](https://skia.org) renderer for **vertical (1080x1920, 30 fps) stick-figure shorts** with a recurring character cast, a dressed office set, captions, and a one-command audio master (-16 LUFS). You write a story as a plain Python file (a timeline, a camera, a scene function, a few sound cues) and render it to an mp4.

![Missed Calls, a still from the example story](docs/sample.png)

*A still from `stories/missed_calls.py` (rendered at half resolution).*

**What's inside**

- `stickman/engine.py`: canvas, palette, easing, paint helpers, the beating heart (`heartbeat`, `heart_shape`), fonts, optional watermark
- `stickman/text.py`: top captions (white, one amber key word) and the thick word-by-word ending caption
- `stickman/audio.py`: code-synthesized sound kit, optional sfx/music files, mixer, two-pass loudnorm master, loudness measuring
- `stickman/render.py`, `stickman/qa.py`, `stickman/__main__.py`: render pipeline, QA report and contact sheet, the CLI
- `stickman/cast/office_cast.py`: **Pip, Barley, Zip, Urvi, Mr. Gilt**, both office sets (day and night) and every expression
- `stickman/cast/office_props.py`: phone, photo frame, paper tower and planes, helper bot, jackets, laptop
- `stories/`: `_template.py` (start here), `missed_calls.py`, `build_machine_v2b.py`

## Setup

You need **Python 3.11+** (tested on 3.13) and **ffmpeg** (with `ffprobe`) on your PATH. ffmpeg is required: it encodes the video, decodes your music and masters the audio.

```bash
git clone https://github.com/Augustian24/innocrafted-codes.git && cd innocrafted-codes/skills/stickman-faces/engine
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
ffmpeg -version                                          # must work
```

Everything below is run from the repo root. The pinned versions in `requirements.txt` are the ones the examples were built with (`skia-python`, `numpy`, `pillow`).

## Render

```bash
python -m stickman render stories/_template.py --out renders/ --preview     # half-res, fast: check timing and framing
python -m stickman render stories/missed_calls.py --out renders/            # full 1080x1920 + mastered audio
python -m stickman render stories/missed_calls.py --frames 5.9 22.6 --sheet # PNG stills (+ contact sheet) instead of a video
python -m stickman qa renders/missed_calls.mp4 --sheet renders/contact.png  # loudness / true peak / first frame / final hold
python -m stickman cast-sheet --out renders/office_cast_sheet.png           # the character sheet
```

| Flag (`render`) | Meaning |
|---|---|
| `--out DIR` | output folder (default `renders/`, git-ignored) |
| `--preview` | half resolution, fast encode (`<name>_preview.mp4`) |
| `--frames T [T ...]` | write PNG stills at these times (seconds) instead of a video; `--sheet` adds a contact sheet |
| `--watermark PATH` | optional corner mark, see below. Off by default |
| `--assets DIR` | folder with `music/` and `sfx/` (default `$STICKMAN_ASSETS`, else `./assets`) |
| `--no-audio` | silent video |
| `--social` | also write `<name>_x.mp4`, a lighter re-encode for uploading |
| `--qa` | run the QA report and write `<name>_contact.png` after rendering |
| `--lufs`, `--tp` | master target (default -16 LUFS, true-peak ceiling -3.0 dBTP, which leaves room for AAC overshoot) |
| `--workers N` | render processes (default: all cores) |

A 30 s story takes about 30 s on 8 cores. The QA report passes when loudness is within 1 LU of -16, true peak is <= -1.5 dBTP, frame 0 is lit (no fade-in from black), the end is held, and the last frame is not black.

## Write a story

Copy `stories/_template.py` (a short, commented story that shows all of this). A story is a module that defines:

| Name | Required | What |
|---|---|---|
| `DUR` | yes | length in seconds |
| `scene(cv, t)` | yes | draw the world at time `t` on a 1080x1920 `skia.Canvas` |
| `cam(t)` | no | `(cx, cy, zoom)`: camera centre in world px and zoom (default `(540, 960, 1)`). Push in on emotional beats |
| `labels(cv, t)` | no | captions in screen space, drawn over the scene. Use `stickman.text.labels(...)` |
| `audio(a)` | no | add cues to the mixer `a`; return a stereo music array (or `None`) |
| `VIGNETTE` | no | edge darkening 0..1 (default 0.45) |

**Captions** (`stickman/text.py`):

```python
CAPS = [(0.0, 4.3, [[('How many ', WHITE), ('calls', AMBER), (' did', WHITE)], [('work make you miss?', WHITE)]])]   # (t0, t1, lines)
END_WORDS = [[('Automate', 0), ('the', 0), ('work.', 0)], [('Not', 0), ('your', 0), ('life.', 1)]]                 # 1 = amber key word
def labels(cv, t): T.labels(cv, t, CAPS, END_WORDS, 27.95, 0.3)
```
A caption that starts at `0` is already on screen at frame 0. The ending types in word by word (heavy serif with a thick stroke); hold the last frame for about 2 s.

**Audio cues**: `a.play('thud', t, gain)` plays a named effect (`boom thud tap chime whoosh`; your file or a built-in synth), `a.place(A.click(3), t, gain)` places any code-made sound, `a.music('glow', start, t0, t1, fade_in, fade_out)` fades in an optional track. The renderer mixes, then masters to -16 LUFS.

**Drawing helpers** you will use constantly: `C(0xRRGGBB, alpha)`, `fill`, `stroke`, `poly`, `radial` (soft glow), the easings `eio eout ein`, `prog(t, a, b)` (0..1 progress), `lerp`, `clamp`, and `heart_shape` / `heartbeat` for a beating heart.

## The cast

Five recurring characters, all drawn from one definition (`oc.CAST`), placed on the office set. Import the modules, don't redraw them:

```python
from stickman.cast import office_cast as oc, office_props as op
```

![The Office Cast character sheet](docs/cast_sheet.png)

| key | name | look | personality |
|---|---|---|---|
| `pip` | **Pip** | white round head, cowlick, thin body, **the only beating heart** | curious, stubborn, quietly building |
| `barley` | **Barley** | bald, beard, round belly, blue mug | round, bearded, runs on coffee; the cheerful one |
| `zip` | **Zip** | tall, spiky hair, round glasses, blue tie | always tired, secretly the funniest |
| `urvi` | **Urvi** | short, hair bun, square glasses, green scarf | sharp-eyed; squints at everything |
| `gilt` | **Mr. Gilt** | slicked hair, sunglasses, suit, red tie | the smug boss with a mountain of coins |

(`oc.ALIAS` also accepts the legacy keys `hero A B C boss`, and `mina`, Urvi's former name, so older stories still work.) Only Pip gets the heart (drawn with `heart_shape` + `heartbeat`; `pulse` / `flare` params for beats, `hb_t` / `hb_dim` for a slowing, dimming or brightening heart).

**Expressions** (`oc.EX`, pass a name or your own dict made with `oc.F(...)`): `neutral tired exhausted yawn sip focused look curious star joyful smug laugh wide determined frustrated hopeful surprised sleep smile`. Sunglasses can slide down the nose with the face key `gl_dy`.

### API

| Call | What it does |
|---|---|
| `oc.draw_office(cv, mode, cam, t, cast, pose, belts, tube)` | the whole static set. `mode` = `'day'`, `'night'` or a 0..1 float; `cast` = list of names or `{name: dict(pose=, expr=)}` seated at their default desks; `cam=(cx, cy, zoom)` optional |
| `oc.draw_character(cv, name, x, floor_y, scale, expr, pose, t, t0, desk, with_chair, gaze, flip)` | one character. `pose`: `'stand' 'sit' 'type' 'sip' 'cheer' 'hands_head'` or a dict of state overrides (`cheer`: `t0` = jump start) |
| `oc.draw_head(cv, name, cx, cy, size, expr, t, tilt, gaze, look)` | just the head (size = radius px) |
| `oc.place(name, x, floor_y, scale, desk_y)` / `oc.seat(name)` | a placed character dict / the default office seat (`oc.OFFICE_SEATS`) |
| `oc.pose_state(c, pose, t, expr, t0, gaze)` | the pose state dict `S`: `x hip face slump lean htilt hdx hdy gaze look`, hand targets `hL hR` (IK), hand props `pL pR`, `legs` (`sit stand walk tuck`), `sq` squash, `pulse flare hb_t hb_dim` |
| `oc.geom`, `oc.chair`, `oc.draw_body`, `oc.draw_arms`, `oc.desk_station`, `oc.draw_row` | low-level drawing so you can interleave your own animation |
| `oc.backwall(cv,t,n)`, `clock`, `neon_sign`, `safe`, `cooler`, `plant`, `lamp`, `monitor`, `keyboard`, `desk` | set pieces |
| `oc.draw_cabin(cv, t, boss, S, pile, over, arms_over_pile, press)` | the boss's glass cabin |
| `oc.belt_structure`, `tube_structure`, `floor_line`, `front_props`, `night_light` | belts, glass tube, ground line, foreground, night dimming |
| `oc.anticipate`, `follow_through`, `squash_stretch`, `jump_curve`, `cheer_hands`, `type_hands`, `look_at`, `spring`, `bump`, `noise1` | motion helpers |
| `oc.PROP_DRAWERS` | register your own hand props (`name -> fn(cv, hand_xy, scale, t, S)`) |

**Props** (`stickman/cast/office_props.py`; importing it registers the hand props `phone`, `sheet`, `jacket_hold`):

| Call | What |
|---|---|
| `op.draw_phone(cv, x, y, sc, screen, name, t, buzz, glow, thumb, ang, press)` | screens `off incoming missed calling connected`; as a hand prop set `S['pR'] = 'phone'` plus `ph_screen, ph_buzz, ph_glow, ph_thumb, ph_press, ph_sc, ph_ang` |
| `op.phone_flat(...)` | phone lying on a desk |
| `op.draw_photo_frame(cv, x, base_y, sc, t, glint, light)` | framed kid drawing, with a light-streak glint |
| `op.draw_paper_tower(cv, x, base_y, h, t, wobble, sq, seed, w)` | teetering stack of sheets and folders |
| `op.draw_sheet`, `op.draw_paper_plane(cv, x, y, ang, sc, fold)` | `fold` 0 = flat sheet, 1 = paper plane |
| `op.draw_helper_bot(cv, x, y, sc, t, spin, wink, glow, squash, look, wave)` | the round amber helper bot |
| `op.draw_jacket_worn(cv, c, G, color, k)`, `draw_jacket_draped(cv, c)`, `op.JACKETS` | jackets (call `draw_jacket_worn` after `draw_body`, before `draw_arms`) |
| `op.draw_laptop(cv, x, D, s, open_k, on, label, t, glow)` | opening laptop; `label` text shows on its screen |
| `op.screen_check(cv, mx, D, s, k)` | amber "done" check over a monitor |

## Motion and style guidelines

1. **Anticipation**: crouch or lean back before every jump, grab, hit or lunge (~0.15 s), then the move.
2. **Follow-through**: overshoot and settle (heads, hands, lids, springs). Use `follow_through` / `spring`.
3. **Squash and stretch**: landings squash (~0.1-0.14), jumps stretch, tapped objects squash a few percent.
4. **Varied timing**: every character has its own phase offset and speed (`phase_of`, `typing_rate`: Pip 2.7 Hz, Barley 1.9, Zip 2.1, Urvi 3.3). Add noise (`noise1`) to hand targets. Never run identical synced loops; stagger reactions by 0.05-0.2 s.
5. **Proper cheer poses**: arms up and bent at the elbow (IK via `cheer_hands`), crouch, hop, hop, landing squash, body tilt. Never the stock stretched stick pose.
6. **Faces carry the acting**: tired, star eyes, wide-eyed realization, determined, frustrated, joyful. Blink at different rhythms per character.
7. **Push in on key emotional beats**: realization (wide eyes + heart pulse) and the payoff get a slow push to ~2x (ease in/out, 0.5-1 s moves); wide shots otherwise, with a tiny drift.
8. **Fill the frame**: dense set, no big empty dark areas; top caption in the phone safe zone (letters ~240 px from the top) over a soft top shade.
9. **Sound**: sfx-led, no voice, light music under it; master -16 LUFS with true peak <= -1.5 dBTP.
10. **Endings**: thick word-by-word caption (serif black ~100 px with a 4.5 px stroke, one amber key word), **hold the last frame ~2 s, no fade to black**. The scene is fully visible on frame 0.
11. **Look**: 1080x1920 at 30 fps, dark background, thin ground line, white stickmen, white text with amber highlight words. Only the hero has the heart. No numbers or amounts on screen.

## Audio: bring your own (optional)

No music or sound effects are bundled. Put your own files in:

```
assets/music/   calm.*  build.*  reflection.*  glow.*      (see assets/music/README.md)
assets/sfx/     boom.*  thud.*  tap.*  chime.*  whoosh.*    (see assets/sfx/README.md)
```
Extensions `.m4a .mp3 .wav .ogg .flac`. Point at another folder with `--assets DIR` or `STICKMAN_ASSETS`. **Nothing is required**: a missing sfx file falls back to a built-in synthesized sound, a missing music file is skipped (the render prints a one-line notice and carries on). Typing clicks, coin clinks, claps, boing, phone buzz, paper flicks, pops, whirs and rattles are synthesized in `stickman/audio.py`. Only use music and sounds you are allowed to use. The final mix is always mastered with two-pass `loudnorm` to -16 LUFS.

## Optional watermark

Off by default. `--watermark PATH` draws a corner mark bottom-right (box `--watermark-size`, default 110 px), 0.9 opacity, fading in after 1 s. `PATH` can be a png/jpg/webp image or a video with an alpha channel (mov/webm), which loops. No logo ships with this repo.

```bash
python -m stickman render stories/missed_calls.py --watermark my-logo.png --watermark-size 96
```

## Fonts

`stickman/fonts/` bundles Inter and Source Serif (both SIL OFL 1.1) with their license files; see `stickman/fonts/README.md`. If a font file is removed, Skia's default typeface is used instead.

## Notes on the examples

- `stories/missed_calls.py` shows the full toolkit: props in hands, a slowing and dimming heart (`hb_t`, `hb_dim`), close-ups, the paper-plane montage and the word-by-word ending. The text on the laptop screen is the `BOT_LABEL` constant at the top of the story: change it.
- `stories/build_machine_v2b.py` is the original office story: coins, belts, a glass tube, a gift, a geyser and a night build.

## License

MIT, see [LICENSE](../LICENSE). Fonts keep their own OFL licenses (`stickman/fonts/OFL-*.txt`).
