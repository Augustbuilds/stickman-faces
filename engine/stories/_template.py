"""Minimal story template: copy this file, rename it, edit. A story is a plain Python module.

    python -m stickman render stories/_template.py --out renders/ --preview          # quick half-res check
    python -m stickman render stories/_template.py --out renders/                    # full 1080x1920
    python -m stickman render stories/_template.py --frames 1 4 7.5 8.5 --sheet      # stills + contact sheet

What the renderer looks for (all optional except DUR and scene):
    DUR        length in seconds
    scene      scene(cv, t): draw the world at time t on a 1080x1920 canvas (cv is a skia.Canvas)
    cam        cam(t) -> (cx, cy, zoom): camera centre in world px and zoom. Push in on emotional beats.
    labels     labels(cv, t): captions, drawn in screen space on top of the scene
    audio      audio(a): add sound cues to the mixer `a`; return music (or None)
Rules of the house style: the scene is fully visible on frame 0 (no fade in from black), no fade to black at the end, the final
frame is held ~2 s, dark background, white characters, white captions with one amber key word, no numbers on screen.
"""
import math
import numpy as np
from stickman import engine as E, audio as A, text as T
from stickman.engine import AMBER, WHITE, prog, eio, eout, lerp
from stickman.cast import office_cast as oc

# ---------------------------------------------------------------- 1. timing
DUR = 10.0                       # total seconds (the last ~2 s are the held ending)
T_REACT = 3.6                    # Barley's reaction beat
T_NIGHT0, T_NIGHT1 = 4.0, 5.2    # the office fades from day to night
END_T0 = 6.0                     # when the ending caption starts typing in
WORD_DT = 0.3                    # seconds between ending words

# ---------------------------------------------------------------- 2. captions (see stickman/text.py)
# (t0, t1, lines); a line is a list of (text, color) pieces. A caption starting at 0 is visible on frame 0.
CAPS = [
    (0.0, 3.4, [[('What is your ', WHITE), ('story', AMBER), ('?', WHITE)]]),
    (4.2, 5.9, [[('Then the ', WHITE), ('night', AMBER), (' shift.', WHITE)]]),
]
# the ending: one list per line, (word, 1) marks the amber key word. Hold the final frame after it.
END_WORDS = [[('Make', 0), ('your', 0)], [('own', 0), ('short.', 1)]]

def labels(cv, t):
    T.labels(cv, t, CAPS, END_WORDS, END_T0, WORD_DT)

# ---------------------------------------------------------------- 3. camera
CAM = [(0.0, 540, 1000, 1.0),            # (time, centre x, centre y, zoom): wide on frame 0
       (3.0, 540, 1000, 1.0),
       (3.9, 330, 1450, 1.7),            # push in on Pip
       (5.6, 340, 1450, 1.75),
       (6.4, 540, 1000, 1.0),            # back out for the ending
       (DUR, 540, 1000, 1.0)]
def cam(t):
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(CAM, CAM[1:]):
        if t < t1:
            u = eio(prog(t, t0, t1))
            return lerp(x0, x1, u), lerp(y0, y1, u), math.exp(lerp(math.log(z0), math.log(z1), u))
    return CAM[-1][1:]

# ---------------------------------------------------------------- 4. the scene (cast usage)
def scene(cv, t):
    night = eio(prog(t, T_NIGHT0, T_NIGHT1))                   # 0 = day, 1 = night (any float works)
    # draw_office draws the whole set and seats the characters you list at their default desks:
    cast = {
        'pip':    dict(pose='type', expr='smile' if night > 0.5 else 'tired'),
        'barley': dict(pose='sip' if T_REACT < t < T_REACT + 1.0 else 'type', expr='joyful' if T_REACT < t < T_REACT + 1.0 else 'tired'),
        'zip':    dict(pose='type', expr='exhausted'),
        'urvi':   dict(pose='type', expr='focused'),
        'gilt':   dict(pose='sit', expr='smug'),
    }
    oc.draw_office(cv, night, t=t, cast=cast)
    # Want full control (custom poses, props in hands, hearts that dim)? Use the lower-level API, see README "The cast":
    #   c = oc.seat('pip'); S = oc.pose_state(c, 'type', t, 'tired'); S['pulse'] = 0.5; G = oc.geom(c, S)
    #   oc.draw_body(cv, c, S, G, t); oc.draw_arms(cv, c, S, G, t)

# ---------------------------------------------------------------- 5. audio cues
def audio(a):
    """a.play(name, at, gain): boom | thud | tap | chime | whoosh (your file in assets/sfx, else a built-in synth)
       a.place(array, at, gain): the code-made sounds in stickman.audio (click, clink, clap, boing, buzz, ...)
       return music (stereo array) or None. Files that do not exist are skipped, the render still works."""
    for k in range(10):                                         # keyboard clicks, never a perfect rhythm
        a.place(A.click(k), 0.4 + k * 0.31 + 0.03 * (k % 3), 0.12)
    a.play('thud', T_REACT, 0.5)                                # Barley's reaction
    a.play('whoosh', T_NIGHT0 - 0.1, 0.3)                       # the night fade
    a.play('chime', T_NIGHT1, 0.4)
    k = 0
    for line in END_WORDS:                                      # a tap per ending word, then a chime on the last
        for _ in line: a.play('tap', END_T0 + k * WORD_DT, 0.4); k += 1
    a.play('chime', END_T0 + (k - 1) * WORD_DT + 0.05, 0.4)
    # optional music: assets/music/calm.(m4a|mp3|wav|ogg|flac), starting 0 s into the file, faded over the whole short
    return a.music('calm', 0.0, 0.0, DUR, 0.6, 2.0)
