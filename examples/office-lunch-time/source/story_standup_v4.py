"""Standup v4 = v3 (act 1 untouched: same layouts, timing, palette, export) with a new act 2 and a new ending.
Act 1 the standup that never ends / Act 2 Pip has an idea: his eyes pop, his heart speeds up, he scribbles a sticky note ("We're all good. Lunch?"),
sneaks up and quietly slaps it on the board in front of Gilt's chart; Gilt, mid-word, notices and freezes / Act 3 Gilt reads it, grudging thumbs up,
everyone bolts, Gilt alone, Barley refills.  Meetings end. Lunch begins.  No product, no product UI.  Shared cast module imported as-is (no defaults changed)."""
import sys, os, math, random
sys.path.insert(0, '/workspace/stick/stick-engine'); sys.path.insert(0, '/workspace/stick/cast'); sys.path.insert(0, '/workspace/stick/work/heard')
import numpy as np, skia
import engine as E
from engine import W, H, C, fill, stroke, poly, radial, lerp, clamp, eio, eout, ein, prog, AMBER, WHITE
import office_cast as oc
from office_cast import place, geom, pose_state, draw_body, draw_arms, chair, F, EX, spring, bump, noise1, lerp_col
import office_props as op
import story as h2                       # Heard helpers: talk(), gface(), thumb/point/palm props
import story_v3c as v3                   # Heard v3c set pieces: wall, skyline, slab desk, bezel screen, palette
from story import talk, gface, text, font, ramp, pulse_at, nod, gesture, reach_to
oc.GLOW = 0.0; oc.EDGE = 2.0             # no halo; v3: a slightly stronger pure-black keyline (v2 / Heard v3c: 1.6, dark gray-blue)

# ======================= PALETTE (v3, Standup-local) =======================
# Nothing in office_cast / office_props / story_v3c is edited.  This story (a) installs a colour map in front of engine.C for this process only and
# (b) re-points the few v3c palette constants it reads.  PAL_OLD_NEW is the single before -> after table.
PAL_OLD_NEW = {
    # characters
    'WHITE (heads/limbs/eyes)':   (0xF2F0EB, 0xFFFFFF),     # true white
    'INK (eye ink, clock hands)': (0x0A0A0D, 0x000000),     # pure black
    'EDGE_COL (keyline)':         (0x15171C, 0x000000),     # pure black outline
    'HAIR':                       (0x24242B, 0x0B0C10),
    'suit (Gilt)':                (0x1B1D25, 0x0A0C14),
    'suit trim':                  (0x5A5E6C, 0x7480A8),
    # accents
    'AMBER (captions, tags, board)': (0xFFB547, 0xFFA814),  # stronger amber
    'window lights LIT':          (0xFFD9A0, 0xFFC44D),     # crisper, warmer
    # set
    'WALL1 (top)':                (0x2A303D, 0x1B2542),
    'WALL0 (bottom)':             (0x323949, 0x28345C),
    'FLOOR0':                     (0x2A2F3A, 0x1D2744),
    'FLOOR1':                     (0x22262F, 0x141B33),
    'baseboard':                  (0x474F60, 0x394D80),
    'window sill':                (0x454D5E, 0x394D80),
    'WOOD (desk top)':            (0x7B6352, 0xB47B44),     # warmer, brighter wood
    'WOOD_HI (desk edge)':        (0xB4916F, 0xE8B070),
    'WOOD_FRONT (desk face)':     (0x4C4038, 0x7F5230),
    'MULL (window frames)':       (0x1F232C, 0x0C1020),
    'skyline FAR':                (0x6378A0, 0x34549E),
    'skyline NEAR':               (0x394766, 0x15235A),
    # sky (evening -> sunset): top / bottom / sun
    'sky p0 top':    (0x40598A, 0x122F86), 'sky p0 bottom':  (0x8AA2C8, 0x3774DA), 'sun p0':  (0xFFF1D6, 0xFFF4DA),
    'sky p.5 top':   (0x5A69A0, 0x2A3A9A), 'sky p.5 bottom': (0xE6B38C, 0xF59B52), 'sun p.5': (0xFFE2A6, 0xFFE08C),
    'sky p1 top':    (0x4E4D8E, 0x2E2A8C), 'sky p1 bottom':  (0xF4996C, 0xF2733F), 'sun p1':  (0xFFB774, 0xFFAE40),
}
_FIXED = {  # other exact hexes the shared / story drawing code uses -> new values
    0x8A6A4E: 0xB47B44, 0xB08A66: 0xE8B070, 0x4E3B2C: 0x7F5230,          # office_cast wood constants
    0x6A5646: 0x9A6A3C, 0x9A7F66: 0xC89458, 0x2C313D: 0x141A30,          # back desk (story)
    0x8C96AC: 0xAFC0E8, 0x6E778C: 0x8294C4, 0x7A849A: 0x92A4D0, 0x3A3F4B: 0x1A2240,   # hallway + door frame
    0x5E4A3C: 0x7F5230, 0x8A6A50: 0xB47B44,                              # door leaf
    0xEDE8DE: 0xFAF7F0,                                                  # clock face
    0xE23B3B: 0xEB2F34,                                                  # Gilt's tie
}
_MAP = {v[0]: v[1] for v in PAL_OLD_NEW.values()}; _MAP.update(_FIXED)
_FINAL = set(_MAP.values()) | {0x6A4C9A, 0x2A1F5E, 0xFFD08A, 0xFFA860, 0x41588F, 0x4A6AA8}
NOTE_COLS = (0xFFE45C, 0xF0C93A, 0x1B2A78, 0xE9A24B, 0xD43A3A)     # v4: sticky-note yellow, its adhesive strip, marker ink, sandwich bread, toothpick flag (used as-is; lettuce green stays on the generic grade like the board scribbles)
_FINAL |= set(NOTE_COLS)
def _grade(h):
    """gentle generic grade for colours without an explicit entry: +14% saturation on chromatic mid-tones, deeper darks (contrast)"""
    r, g, b = (h >> 16) & 255, (h >> 8) & 255, h & 255; y = 0.2126 * r + 0.7152 * g + 0.0722 * b; mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn > 22 and 25 < y < 225: r, g, b = (y + (c - y) * 1.14 for c in (r, g, b))
    if y < 70: k = 0.84 + 0.16 * y / 70; r, g, b = r * k, g * k, b * k
    q = lambda v: int(max(0, min(255, round(v))))
    return (q(r) << 16) | (q(g) << 8) | q(b)
_C0 = E.C; _cache = {}
def C_pal(h, a=1.0):
    n = _cache.get(h)
    if n is None: n = _cache[h] = _MAP[h] if h in _MAP else (h if h in _FINAL else _grade(h))
    return _C0(n, a)
def install_palette():
    E.C = C_pal
    for m in list(sys.modules.values()):
        if getattr(m, 'C', None) is _C0: m.C = C_pal
# re-point the v3c palette constants this story reads at run time (v3c's own file is untouched)
v3.WALL1, v3.WALL0 = PAL_OLD_NEW['WALL1 (top)'][1], PAL_OLD_NEW['WALL0 (bottom)'][1]
v3.FLOOR0, v3.FLOOR1 = PAL_OLD_NEW['FLOOR0'][1], PAL_OLD_NEW['FLOOR1'][1]
v3.FAR, v3.NEAR, v3.LIT, v3.MULL = PAL_OLD_NEW['skyline FAR'][1], PAL_OLD_NEW['skyline NEAR'][1], PAL_OLD_NEW['window lights LIT'][1], PAL_OLD_NEW['MULL (window frames)'][1]
v3.WOOD, v3.WOOD_HI, v3.WOOD_FRONT = PAL_OLD_NEW['WOOD (desk top)'][1], PAL_OLD_NEW['WOOD_HI (desk edge)'][1], PAL_OLD_NEW['WOOD_FRONT (desk face)'][1]
oc.EDGE_COL = 0x000000
# ---------------- timeline ----------------
T_ZIP, T_BAR, T_URV, T_CLK, T_DUSK, T_PIP = 3.2, 5.6, 7.6, 9.1, 9.8, 10.6          # act 1: identical to v3
Z_SLIP, Z_JOLT, Z_RELAPSE = 4.55, 4.7, 5.3
B_LIFT, B_TIP, B_EMPTY, B_PEER, B_FLIP, B_DROP, B_SAD = 5.75, 6.05, 6.35, 6.55, 6.78, 6.92, 7.22
# act 2 (v4): Pip's idea -> sticky note -> the sneak -> Gilt freezes -> the note insert
P_IDEA, P_PAD, P_W0, P_W1, P_PEEL = 11.0, 11.5, 11.85, 12.75, 12.9                # eyes pop + heart races / pad up / scribbling / note peeled off
T_SN, T_SLAP, T_WI = 13.15, 14.15, 14.8                                           # sneak shot starts / the quiet slap / wide: Pip back in his seat
T_GN, G_LOOK, G_TAKE, T_INS = 15.55, 16.0, 16.2, 16.9                            # Gilt shot (still talking) / eyes slide to the note / FREEZE / insert on the note
T_GB = 18.4                                                                        # act 3: Gilt reads it
G_TURN = T_GB + 0.1; G_READ = (T_GB + 0.35, T_GB + 0.65, T_GB + 0.95); G_PAUSE, G_THUMB, G_LOCK = T_GB + 1.2, T_GB + 1.75, T_GB + 2.3
T_CHAIN = T_GB + 2.65
D3 = T_CHAIN - 19.9                                                                # act 3 onwards = v3 + D3
DUR = 29.85 + D3
T_COF = 24.65 + D3
# act 3 bolts: a medium per runner (crouch start times), Zip's scramble, then Gilt alone
T_RU, T_RP, T_RB, T_RZ, T_GA = [v + D3 for v in (20.3, 21.1, 21.9, 22.7, 24.05)]
RUN_C = dict(urvi=20.35 + D3, pip=21.15 + D3, barley=21.95 + D3)
Z_WAKE, Z_L1, Z_L2, Z_SCR, Z_RUN = [v + D3 for v in (22.95, 23.12, 23.35, 23.55, 23.75)]
C_JOY, C_GLANCE, C_ZWAKE, C_ZLOOK, C_ZIP, C_SHADES = 20.0 + D3, 99, 99, 99, 24.03 + D3, 24.25 + D3
K_MUG, K_POUR0, K_POUR1, K_SIP, K_AHH = [v + D3 for v in (24.8, 25.05, 25.95, 26.1, 26.7)]
END_T0, WORD_DT = 26.4 + D3, 0.3
END_WORDS = [[('Meetings', 0), ('end.', 0)], [('Lunch', 0), ('begins.', 1)]]
END_DONE = END_T0 + 3 * WORD_DT + 0.36
ACTS = [(0.0, T_PIP, 'Act 1: the standup that never ends'), (T_PIP, T_GB, 'Act 2: Pip has an idea'), (T_GB, DUR, 'Act 3: meetings end, lunch begins')]
# Pip's heartbeat clock: 1x until the idea, then the heart races (about 3.4x), then settles back
def _hb_table():
    n = int(40 * 40); dt = 1 / 40.0; tab = [0.0]; tt = 0.0
    for i in range(n):
        rate = 1.0 + 2.4 * eio(prog(tt, P_IDEA, P_IDEA + 0.9)) * (1 - eio(prog(tt, T_GN, T_INS + 0.6)) * 0.55)
        tab.append(tab[-1] + rate * dt); tt += dt
    return tab, dt
_HBT, _HBDT = _hb_table()
def HB(t):
    """heartbeat clock (hb_t): identity before the idea, then running fast; continuous so the speed-up is visible"""
    u = t / _HBDT; i = min(int(u), len(_HBT) - 2); f = u - i
    return _HBT[i] + (_HBT[i + 1] - _HBT[i]) * f
def hb_rate(t): return (HB(t + 0.01) - HB(t - 0.01)) / 0.02
def hb_beats(t0, t1):
    """real times of the heart's first beat in [t0, t1) (for the sound track)"""
    out = []; k = int(HB(t0) / 1.05)
    while True:
        k += 1; target = k * 1.05; tt = t0
        if HB(t1) < target: break
        lo, hi = t0, t1
        for _ in range(30):
            mid = (lo + hi) / 2
            if HB(mid) < target: lo = mid
            else: hi = mid
        out.append(hi)
    return out

# ---------------- time of day: window light and clock ----------------
def sky_p(t):
    return 0.12 * prog(t, 0, T_CLK) + 0.73 * eio(prog(t, T_CLK + 0.05, T_DUSK - 0.05)) + 0.15 * eio(prog(t, T_DUSK, T_PIP))
SKYK = [(0.0, 0x122F86, 0x3774DA, 0xFFF4DA), (0.5, 0x2A3A9A, 0xF59B52, 0xFFE08C), (1.0, 0x2E2A8C, 0xF2733F, 0xFFAE40)]      # v3 (v2: 0x40598A/0x8AA2C8/0xFFF1D6 ... )
def sky_cols(p):
    for a, b in zip(SKYK, SKYK[1:]):
        if p <= b[0]:
            u = (p - a[0]) / (b[0] - a[0]); return tuple(lerp_col(a[i], b[i], u) for i in (1, 2, 3))
    return SKYK[-1][1:]
_SK = {}
def window_t(cv, rect, seed, t, panes=3):
    x0, y0, x1, y1 = rect; base = y1; p = sky_p(t); top, bot, sun = sky_cols(p)
    if (seed, rect) not in _SK: _SK[(seed, rect)] = v3.skyline(seed, x0, x1, base)
    far, near, lit = _SK[(seed, rect)]
    cv.save(); cv.clipRect(skia.Rect(x0, y0, x1, y1))
    g = skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [C(top), C(bot)]); cv.drawRect(skia.Rect(x0, y0, x1, y1), skia.Paint(Shader=g))
    f0, f1 = {3: (0.5, 0.17), 2: (0.75, 0.25)}.get(panes, (0.5, 0.3))
    sx, sy = x0 + (x1 - x0) * lerp(f0, f1, p), lerp(y0 + 150, y1 - 190, p)
    cv.drawCircle(sx, sy, lerp(34, 50, p), fill(C(sun, 0.92)))
    for bx, bw, bh in far: cv.drawRect(skia.Rect(bx, base - bh - 40, bx + bw, base), fill(C(lerp_col(v3.FAR, 0x6A4C9A, p))))
    for bx, bw, bh in near: cv.drawRect(skia.Rect(bx, base - bh, bx + bw, base), fill(C(lerp_col(v3.NEAR, 0x2A1F5E, p))))
    for i, (lx, ly) in enumerate(lit):
        if (i * 0.618) % 1 < 0.45 + 0.55 * p: cv.drawRect(skia.Rect(lx, ly, lx + 12, ly + 16), fill(C(v3.LIT, 1.0)))
    cv.restore()
    for k in range(1, panes): xm = x0 + (x1 - x0) * k / panes; cv.drawRect(skia.Rect(xm - 5, y0, xm + 5, y1), fill(C(v3.MULL)))
    cv.drawRect(skia.Rect(x0 - 10, y0 - 10, x1 + 10, y1 + 10), stroke(C(v3.MULL), 12))
    cv.drawRect(skia.Rect(x0 - 24, y1 + 4, x1 + 24, y1 + 22), fill(C(0x454D5E)))
def warm(cv, x, y, r, t, a=0.07): radial(cv, x, y, r, lerp_col(0xFFD08A, 0xFFA860, sky_p(t)), a * 1.25)
def clock_spin(t): return 360 * 3.5 * eio(prog(t, T_CLK + 0.05, T_DUSK - 0.05))
def clock(cv, x, y, r, t):
    """the module clock (ticks only, no digits), drawn scaled so its strokes scale with it, plus solid motion arcs while it spins"""
    k = r / 50.0; sp = clock_spin(t)
    cv.save(); cv.translate(x, y); cv.scale(k, k); oc.clock(cv, 0, 0, 50, t, sp)
    vel = (clock_spin(t + 1 / 60) - clock_spin(t - 1 / 60)) * 30
    if vel > 200:
        a = min(1, vel / 2500); mA = 200 + t * 6 + sp
        for j, rr in enumerate((30, 36)):
            pth = skia.Path(); pth.addArc(skia.Rect(-rr, -rr, rr, rr), mA - 90 - 50 - j * 8, 42)
            cv.drawPath(pth, stroke(C(0x2A2D35, 0.35 * a), 1.6))
    cv.restore()

# ---------------- story-level props ----------------
def mug_prop(cv, h, s, t, S):
    """Barley's blue mug with a visible inside: empty (dark) .. full (coffee)"""
    x, y = h; lvl = S.get('mug_fill', 0.0)
    cv.save(); cv.translate(x, y); cv.rotate(S.get('mug_ang', 0))
    r = skia.Rect(-13 * s, -20 * s, 13 * s, 10 * s)
    cv.drawRoundRect(r, 4 * s, 4 * s, fill(C(0x5AA0FF))); cv.drawRoundRect(r, 4 * s, 4 * s, stroke(C(0x2E6FC0), 2 * s))
    cv.drawOval(skia.Rect(13 * s - 4 * s, -14 * s, 13 * s + 10 * s, 2 * s), stroke(C(0x5AA0FF), 4 * s))
    cv.drawRect(skia.Rect(-10 * s, -18 * s, 10 * s, -14 * s), fill(C(lerp_col(0x1E2A3E, 0x6B4226, lvl))))
    op_ = S.get('mug_open', 0.0)
    if op_ > 0:                                                  # the opening, tipped toward camera: dark = empty, brown = coffee
        e = skia.Rect(-13 * s, -20 * s - 6 * s * op_, 13 * s, -20 * s + 6 * s * op_)
        cv.drawOval(e, fill(C(0x5AA0FF))); cv.drawOval(e.makeInset(2.5 * s, 1.5 * s * op_), fill(C(lerp_col(0x17202F, 0x6B4226, lvl))))
        if lvl > 0.05: cv.drawOval(skia.Rect(-7 * s, -21 * s, -1 * s, -19.5 * s), fill(C(0xC58A5A, 0.8 * lvl)))
        cv.drawOval(e, stroke(C(0x2E6FC0), 2 * s))
    cv.restore()
    if S.get('steam', 0) > 0:
        for k in range(2):
            ph = (t * 0.6 + k * 0.5) % 1
            p = skia.Path(); p.moveTo(x - 5 * s + k * 10 * s, y - 26 * s - 40 * s * ph)
            p.quadTo(x + 6 * s * math.sin(t * 3 + k), y - 40 * s - 40 * s * ph, x - 2 * s + k * 10 * s, y - 56 * s - 40 * s * ph)
            cv.drawPath(p, stroke(C(0xFFFFFF, 0.45 * S['steam'] * math.sin(math.pi * ph)), 3 * s))
def pen_prop(cv, h, s, t, S):
    x, y = h; cv.drawLine(x + 5 * s, y + 6 * s, x - 8 * s, y - 12 * s, stroke(C(0x2A5BD7), 3.2 * s)); cv.drawCircle(x - 8 * s, y - 12 * s, 1.2 * s, fill(C(0x1A2A60)))
oc.PROP_DRAWERS.update(mug_e=mug_prop, pen=pen_prop)
PEN_OFF = (8, 12)                        # hand = pen tip + PEN_OFF * s

def zzz(cv, x, y, t, sc=1.0, a=1.0):
    f = font(30 * sc, 'semi')
    for k in range(3):
        ph = (t * 0.55 + k / 3) % 1; al = a * math.sin(math.pi * ph) ** 0.7
        if al <= 0.01: continue
        xx = x + 34 * sc * ph + 6 * sc * math.sin(ph * 7); yy = y - 95 * sc * ph; sz = (0.7 + 0.6 * ph)
        cv.save(); cv.translate(xx, yy); cv.scale(sz, sz)
        cv.drawString('z', 0, 0, f, stroke(C(0x2A2D35, al), 4 * sc)); cv.drawString('z', 0, 0, f, fill(C(WHITE, al)))
        cv.restore()
def poof(cv, x, y, t, t0, r=90, dirx=1.0, dur=0.5):
    """cartoon exit cloud + speed lines (solid shapes, no blur)"""
    u = (t - t0) / dur
    if not (0 <= u < 1): return
    e = eout(u); a = (1 - u) ** 1.2
    if u < 0.6:
        for j in range(4):
            yy = y - r * 0.45 + j * r * 0.3; L = r * (1.2 + 2.2 * e) * (0.7 + 0.3 * ((j * 7) % 3) / 2)
            xa = x + dirx * r * 0.35; cv.drawLine(xa, yy, xa + dirx * L, yy, stroke(C(0x2A2D35, 0.55 * (1 - u / 0.6)), 4))
    blobs = []
    for k in range(8):
        ang = k * 0.785 + 0.4; d = r * 0.6 * e; rr = r * (0.30 + 0.28 * e) * (1 - 0.4 * u) * (0.8 + 0.08 * ((k * 3) % 5))
        blobs.append((x + d * math.cos(ang), y + d * math.sin(ang) * 0.75, rr))
    for bx, by, rr in blobs: cv.drawCircle(bx, by, rr + 3, fill(C(0x2A2D35, 0.85 * a)))
    for bx, by, rr in blobs: cv.drawCircle(bx, by, rr, fill(C(0xF6F3EC, a)))
def launch(c, S, t, t0):
    """anticipation crouch, stretch up, gone at t0 (returns False once gone)"""
    if t >= t0: return False
    s = c['s']; ka = bump(t, t0 - 0.34, 0.24); ks = ramp(t, t0 - 0.11, t0, ein)
    S['sq'] = 0.10 * ka - 0.22 * ks; S['hip'] = S['hip'] + 10 * s * ka - 55 * s * ks
    if ks > 0.3: S['legs'] = 'stand'
    if ka > 0.3 or ks > 0: S['face'] = dict(S['face']); S['face']['eye'] = 'angry'; S['face']['mouth'] = 'grin'; S['face']['mo'] = 1.0
    return True
def chair_dx(c, t, t0): return 0 if t < t0 else 9 * c['s'] * math.sin((t - t0) * 24) * math.exp(-(t - t0) * 4)

# ---------------- whiteboard on the wall (scribbles = Gilt's chart, then Pip's sticky note) ----------------
_br = random.Random(12); SCRIB = []
for i in range(22):
    kind = _br.choice(('wave', 'box', 'arrow', 'loop', 'zig', 'circle'))
    SCRIB.append((kind, _br.uniform(26, 250), _br.uniform(30, 300), _br.choice((0x2A5BD7, 0xE24A4A, 0x2E9E5B, 0x2A2D35)), _br.random()))
def scribble(cv, kind, x, y, col, r):
    p = stroke(C(col, 0.9), 3.0); pth = skia.Path()
    if kind == 'wave':
        pth.moveTo(x, y)
        for j in range(8): pth.quadTo(x + j * 11 + 5, y + (-7 if j % 2 else 7), x + (j + 1) * 11, y)
    elif kind == 'box': pth.addRect(skia.Rect(x, y, x + 60, y + 34)); pth.moveTo(x, y); pth.lineTo(x + 60, y + 34)
    elif kind == 'arrow': pth.moveTo(x, y + 30); pth.quadTo(x + 40, y - 20, x + 80, y + 10); pth.moveTo(x + 80, y + 10); pth.lineTo(x + 66, y + 10); pth.moveTo(x + 80, y + 10); pth.lineTo(x + 76, y - 4)
    elif kind == 'loop':
        pth.moveTo(x, y)
        for j in range(5): pth.cubicTo(x + j * 16 + 18, y - 22, x + j * 16 - 4, y - 22, x + (j + 1) * 16, y)
    elif kind == 'zig': pth.moveTo(x, y + 30); [pth.lineTo(x + (j + 1) * 14, y + (0 if j % 2 else 30) + j * -3) for j in range(6)]
    else: pth.addOval(skia.Rect(x, y, x + 48, y + 40))
    cv.drawPath(pth, p)
NOTE_FONT = None
def note_font(sz):
    global NOTE_FONT
    if NOTE_FONT is None: NOTE_FONT = skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/sand-box/google/Kalam/Kalam-Bold.ttf')
    f = skia.Font(NOTE_FONT, sz); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
def ink(col, w, a=1.0): return skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, Color=C(col, a), StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
def _sandwich_paths():
    """tiny doodled club sandwich in 400x376 note units (centre origin): top slice, lettuce, cheese, bottom slice, toothpick flag"""
    top = skia.Path(); top.addRoundRect(skia.Rect(38, 18, 176, 52), 14, 14)
    lett = skia.Path(); lett.moveTo(30, 60)
    for j in range(7): lett.quadTo(30 + j * 22 + 11, 60 + (10 if j % 2 == 0 else -5), 30 + (j + 1) * 22, 60)
    ch = skia.Path(); ch.moveTo(44, 66); ch.lineTo(170, 66); ch.lineTo(158, 79); ch.lineTo(56, 79); ch.close()
    bot = skia.Path(); bot.addRoundRect(skia.Rect(38, 82, 176, 112), 12, 12)
    pick = skia.Path(); pick.moveTo(107, 20); pick.lineTo(107, -20)
    flag = skia.Path(); flag.moveTo(107, -20); flag.lineTo(107, -4); flag.lineTo(130, -12); flag.close()
    return top, lett, ch, bot, (pick, flag)
SAND = _sandwich_paths()
def note_face(cv, a=1.0, wr=1.0):
    """the note itself in a 400x376 design box centred on the origin (paper, adhesive strip, handwriting, sandwich); wr = how much of the writing is inked (0..1)"""
    cv.drawRect(skia.Rect(-196, -176, 212, 198), fill(C(0x000000, 0.30 * a), blur=7))                      # soft contact shadow
    cv.drawRect(skia.Rect(-200, -188, 200, 188), fill(C(0xFFE45C, a)))
    cv.drawRect(skia.Rect(-200, -188, 200, -150), fill(C(0xF0C93A, a)))                                      # adhesive strip
    cv.drawRect(skia.Rect(-200, -150, 200, -146), fill(C(0x000000, 0.10 * a)))
    cv.save(); cv.rotate(-2.2); u1 = clamp(wr * 2.2)
    cv.save(); cv.clipRect(skia.Rect(-210, -120, -210 + 420 * u1, -30))
    f = note_font(56); tw = f.measureText("We're all good."); cv.drawString("We're all good.", -tw / 2, -62, f, fill(C(0x1B2A78, a))); cv.restore()
    cv.restore()
    cv.save(); cv.rotate(1.6); u2 = clamp((wr - 0.45) * 2.4)
    cv.save(); cv.clipRect(skia.Rect(-210, 4, -210 + 420 * u2, 150))
    f = note_font(78); cv.drawString('Lunch?', -178, 100, f, fill(C(0x1B2A78, a))); cv.restore()
    cv.restore()
    u3 = clamp((wr - 0.7) * 3.4)
    if u3 > 0:
        top, lett, ch, bot, (pick, flag) = SAND
        cv.save(); cv.translate(40, 10); cv.rotate(2); cv.scale(0.88, 0.88)
        parts = [(bot, 0xE9A24B, 0x1B2A78, 4.2), (ch, 0xFFC93A, 0x1B2A78, 3.4), (lett, None, 0x2E9E5B, 5.0), (top, 0xE9A24B, 0x1B2A78, 4.2)]
        for k, (pp, fc, sc, wd) in enumerate(parts):
            if u3 < (k + 0.2) / 5.0: continue
            if fc: cv.drawPath(pp, fill(C(fc, 0.9 * a)))
            cv.drawPath(pp, ink(sc, wd, a))
        if u3 > 0.85:
            cv.drawPath(flag, fill(C(0xD43A3A, a))); cv.drawPath(flag, ink(0x1B2A78, 3.0, a)); cv.drawPath(pick, ink(0x1B2A78, 3.6, a))
        cv.restore()
def draw_note(cv, cx, cy, w, rot=0.0, a=1.0, wr=1.0, sq=1.0):
    """w = width in px of the 400-unit-wide note"""
    k = w / 400.0
    cv.save(); cv.translate(cx, cy); cv.rotate(rot); cv.scale(k * sq, k / sq); note_face(cv, a, wr); cv.restore()
NOTE_UNITS = (244.0, 262.0, 124.0)                         # centre x, y and width on the 360-unit board
NOTE_ROT = -4.0
def board(cv, rect, t, note=True, dim=0.0):
    """smart whiteboard, drawn in 360x360 local units scaled to rect: Gilt's chart (scribbles), then Pip's sticky note"""
    x0, y0, x1, y1 = rect; k = (x1 - x0) / 360.0
    cv.drawRoundRect(skia.Rect(x0 - 10 * k, y0 - 10 * k, x1 + 10 * k, y1 + 10 * k), 8 * k, 8 * k, fill(C(0x1B1E25)))
    cv.drawRoundRect(skia.Rect(x0 - 10 * k, y0 - 10 * k, x1 + 10 * k, y1 + 10 * k), 8 * k, 8 * k, stroke(C(0x505868), 2 * k))
    cv.save(); cv.translate(x0, y0); cv.scale(k, k); cv.clipRect(skia.Rect(0, 0, 360, 360))
    cv.drawRect(skia.Rect(0, 0, 360, 360), fill(C(0xF7F5EF)))
    n = 7 + int(15 * prog(t, 0.0, T_PIP))
    for kind, x, y, col, r in SCRIB[:n]: scribble(cv, kind, x, y, col, r)
    if dim > 0: cv.drawRect(skia.Rect(0, 0, 360, 360), fill(C(0xF7F5EF, dim)))
    if note and t >= T_SLAP:
        u = prog(t, T_SLAP, T_SLAP + 0.4); kp = spring(u, 1.5, 6); sq = 1 + 0.22 * (1 - kp) * (1 - eio(prog(t, T_SLAP, T_SLAP + 0.4)))
        nx, ny, nw = NOTE_UNITS; draw_note(cv, nx, ny, nw, NOTE_ROT, 1.0, 1.0, 1 + 0.16 * math.exp(-(t - T_SLAP) * 14) * math.cos((t - T_SLAP) * 40))
        if t < T_SLAP + 0.22:                                                       # impact ticks
            q = prog(t, T_SLAP, T_SLAP + 0.22)
            for j in range(6):
                ang = j * math.pi / 3 + 0.3; r0 = nw * (0.62 + 0.25 * q); r1 = r0 + 14 * (1 - q)
                cv.drawLine(nx + r0 * math.cos(ang), ny + r0 * math.sin(ang), nx + r1 * math.cos(ang), ny + r1 * math.sin(ang), stroke(C(0x2A2D35, 0.8 * (1 - q)), 3))
    cv.restore()

# ---------------- meeting room (wide) ----------------
DY = v3.DY; WIN_ROOM = v3.WIN_ROOM; WALL_BOT = v3.WALL_BOT
BACK_D, FRONT_D, S_BACK, S_FRONT = v3.BACK_D, v3.FRONT_D, v3.S_BACK, v3.S_FRONT
# v2 wide: bigger cast, centred group, board with a margin; three depth planes (back row, Gilt, front row)
WIN_ROOM = (600, 470, 1030, 940); WALL_BOT = 1250
BACK_D, FRONT_D, S_BACK, S_FRONT = 1080, 1480, 1.55, 2.0
BOARD = (72, 640, 400, 950)
CLOCK = (512, 700, 36)
GILT_FLOOR, S_GILT = 1560, 1.85
RM = dict(zip=place('zip', 732, BACK_D + 226 * S_BACK, S_BACK, desk_y=BACK_D), barley=place('barley', 922, BACK_D + 226 * S_BACK, S_BACK, desk_y=BACK_D),
          pip=place('pip', 660, FRONT_D + 226 * S_FRONT, S_FRONT, desk_y=FRONT_D), urvi=place('urvi', 868, FRONT_D + 226 * S_FRONT, S_FRONT, desk_y=FRONT_D),
          gilt=place('gilt', 458, GILT_FLOOR, S_GILT))
RM['gilt']['stand'] = GILT_FLOOR - 182 * S_GILT                     # shorter legs for the standing boss (local, like Urvi in Heard v3c)
LAPX = 785
def gilt_wide(t):
    c = RM['gilt']; s = c['s']; x = c['x']; S = pose_state(c, 'stand', t, 'neutral'); G = geom(c, S)
    rest = ((x - 40 * s, G['top'][1] + 112 * s), (x + 40 * s, G['top'][1] + 112 * s)); S['hL'], S['hR'] = rest
    reach = (c['ua'] + c['fa']) * s
    if t < T_CHAIN:
        S['face'] = gface(talk(t * 1.15, 1.0, 0.35), 0); S['gaze'] = (1, 0.12); S['hdy'] = 1.5 * math.sin(t * 7.3)
        base = t - (t % 2.4)
        a, kk = gesture(t, base + 0.25, base + 1.05)
        if a > 0 or kk > 0:                                   # points at the board
            sh = G['shL']; d = math.atan2(800 - sh[1], 236 - sh[0])
            reach_to(c, S, 'L', rest[0], (sh[0] + 6 * s, sh[1] + 60 * s), (sh[0] + 0.95 * reach * math.cos(d), sh[1] + 0.95 * reach * math.sin(d)), a, kk)
            if kk > 0.35: S['pL'] = 'point'; S['point_ang'] = math.degrees(d)
            S['gaze'] = (-1, -0.1) if kk > 0.3 else S['gaze']
        a, kk = gesture(t, base + 1.4, base + 2.15)
        if a > 0 or kk > 0:                                   # then an open palm to the team: "and another thing"
            sh = G['shR']; reach_to(c, S, 'R', rest[1], (sh[0] - 4 * s, sh[1] + 60 * s), (sh[0] + 0.72 * reach, sh[1] - 0.25 * reach), a, kk)
            if kk > 0.35: S['pR'] = 'palm'
    else:
        S['gaze'] = (1, 0.05); sh = G['shR']
        S['face'] = gface(F(eye='open', mouth='wavy', smile=0.05, mw=0.6, brow_y=1, brow_tilt=-0.4), 0)
        S['hR'] = (sh[0] + 50 * s + 1.5 * s * math.sin(t * 9) * (t < T_CHAIN + 0.5), sh[1] - 58 * s); S['pR'] = 'thumb2'
        if t >= C_GLANCE: S['gaze'] = (1, -0.35); S['face'] = gface(F(eye='open', mouth='line', smile=-0.05, mw=0.5, brow_y=-3, brow_tilt=0.6), 0)
        if t >= C_ZIP - 0.1: S['gaze'] = (1, 0.0)
        if t >= C_SHADES:
            gl = 13 * spring(prog(t, C_SHADES, C_SHADES + 0.6), 1.8, 5)
            S['face'] = gface(F(eye='wide', brow_y=-9, mouth='o', mo=0.7), gl); S['hdy'] = -4 * bump(t, C_SHADES, 0.4); S['gaze'] = (0.2, 0.1)
            kw = ramp(t, C_SHADES + 0.25, C_SHADES + 0.6, eout); S['thumb_ang'] = 75 * kw                     # the thumb wilts sideways
            S['hR'] = (S['hR'][0], S['hR'][1] + 22 * s * kw)
    return S
def zip_wide(t):
    c = RM['zip']; s = c['s']; x = c['x']; S = pose_state(c, {}, t, 'tired'); S['hL'] = (x - 50 * s, c['D'] - 4 * s); S['gaze'] = (-1, 0.35)
    asleep = t >= T_DUSK
    if t < T_DUSK: S['face'] = F(eye='tired', open=0.55 + 0.1 * math.sin(t * 1.3), brow_tilt=0.6, brow_y=2, mouth='wavy', smile=-0.1, mw=0.6); S['htilt'] = 9
    else: S['face'] = dict(EX['sleep']); S['htilt'] = 16; S['slump'] = 0.9; S['hdx'] = 3
    awake = t >= C_ZWAKE
    if awake:
        S['face'] = dict(EX['surprised']); S['htilt'] = 0; S['slump'] = 0; S['hdx'] = 0
        S['hdy'] = -8 * bump(t, C_ZWAKE, 0.25); S['sq'] = -0.07 * bump(t, C_ZWAKE, 0.25); S['hip'] = c['seat'] - 16 * s * bump(t, C_ZWAKE, 0.3); S['gaze'] = (0, 0)
        if t >= C_ZLOOK: S['gaze'] = (-1, 0.3) if t < C_ZLOOK + 0.28 else (1, 0.3); S['face'] = dict(EX['wide'])
        if t >= C_ZLOOK + 0.56: S['face'] = dict(h2.PANIC); S['gaze'] = (0, 0)
    G = geom(c, S); hc, R = G['hc'], G['R']
    S['hR'] = (hc[0] + R * 0.85, hc[1] + R * 0.6) if not awake else (x + 50 * s, c['D'] - 4 * s)
    return S, asleep and not awake
def barley_wide(t):
    c = RM['barley']; s = c['s']; x = c['x']; S = pose_state(c, {}, t, 'tired'); S['gaze'] = (-1, 0.3)
    S['pL'] = 'mug_e'; S['mug_ang'] = 0; S['hL'] = (x - 56 * s, c['D'] - 22 * s); S['hR'] = (x + 50 * s, c['D'] - 4 * s)
    if t >= T_DUSK:
        S['slump'] = 0.8; S['face'] = F(eye='tired', open=0.6, brow_tilt=0.9, mouth='frown', smile=-0.3, mw=0.6)
        G = geom(c, S); S['hR'] = (G['hc'][0] + G['R'] * 0.25, G['hc'][1] + G['R'] * 1.05)      # chin on fist
    if T_WI <= t < T_CHAIN: S['slump'] = 0; S['face'] = dict(EX['look']); S['gaze'] = (-1, -0.1)     # lifts his head: what is that on the board?
    if t >= T_CHAIN:
        S['slump'] = 0; S['face'] = dict(EX['look']); S['hR'] = (x + 50 * s, c['D'] - 4 * s); S['gaze'] = (-1, 0.4)
        if t >= C_JOY + 0.1: S['face'] = dict(EX['star'])
    return S
def pip_wide(t):
    c = RM['pip']; s = c['s']; x = c['x']; S = pose_state(c, {}, t, 'neutral'); S['gaze'] = (-1, 0.0)
    S['hL'] = (x - 50 * s, c['D'] - 4 * s); S['hR'] = (LAPX - 30 * s, c['D'] - 8 * s)
    S['face'] = F(eye='tired', open=0.8, brow_tilt=0.5, mouth='line', smile=0.0, mw=0.6); S['hdy'] = nod(t % 2.9, 1.0, 2, 3, 0.8)
    if t >= T_DUSK:
        S['slump'] = 0.7; S['face'] = F(eye='tired', open=0.6, brow_tilt=0.9, mouth='wavy', smile=-0.2, mw=0.6); S['hdy'] = 0
    if P_IDEA <= t < T_CHAIN:                                    # act 2 wide: back in his seat, innocent, whistling, heart racing
        S['slump'] = 0; S['hb_t'] = HB(t); S['gaze'] = (-1, -0.15 * (1 + math.sin(t * 5)))
        S['face'] = F(eye='open', open=1.0, brow_y=-3, brow_tilt=-0.15, mouth='o', mo=0.28 + 0.1 * math.sin(t * 9), mw=0.45, smile=0.1); S['hdy'] = 1.2 * math.sin(t * 9)
    if t >= T_CHAIN:
        S['slump'] = 0; S['face'] = dict(h2.HOPE)
        if t >= C_JOY: S['face'] = dict(EX['joyful']); S['pulse'] = 0.3 * bump(t, C_JOY, 0.4) + 0.22 * bump(t, C_JOY + 0.32, 0.4); S['flare'] = 0.0; S['hdy'] = nod(t, C_JOY, 2, 4, 0.6)
    return S
def urvi_wide(t):
    c = RM['urvi']; s = c['s']; x = c['x']; S = pose_state(c, {}, t, 'neutral'); S['gaze'] = (0.1, 0.9)
    S['face'] = F(eye='open', open=0.85, brow_y=1, brow_tilt=-0.3, mouth='smirk', smile=0.4, mw=0.8)
    S['hL'] = (x - 46 * s, c['D'] - 4 * s); S['hR'] = (x + 16 * s + 8 * s * math.cos(t * 9), c['D'] - 12 * s + 4 * s * math.sin(t * 13)); S['pR'] = 'pen'
    if T_WI <= t < T_CHAIN: S['gaze'] = (-1, -0.15); S['face'] = dict(EX['curious']); S['hR'] = (x + 40 * s, c['D'] - 4 * s); S['pR'] = None
    if t >= T_CHAIN:
        S['gaze'] = (-1, -0.15); S['face'] = dict(EX['curious']); S['hR'] = (x + 40 * s, c['D'] - 4 * s); S['pR'] = None
        if t >= C_JOY: S['face'] = dict(EX['surprised'])
    return S
def urvi_pad_wide(cv):
    c = RM['urvi']; s = c['s']; x = c['x']; D = c['D']
    cv.drawPath(poly([(x - 20 * s, D - 4 * s), (x + 48 * s, D - 6 * s), (x + 54 * s, D + 6 * s), (x - 26 * s, D + 8 * s)]), fill(C(0xF4F0E6)))
    for j in range(3): cv.drawLine(x - 12 * s + j * 4 * s, D - 1 * s + j * 2.5 * s, x + 36 * s, D - 2 * s + j * 2.5 * s, stroke(C(0x2A5BD7, 0.7), 1.2 * s))
def wall_b(cv, y1=1920, lift=0.0, x0=-600, x1=1700):
    g = skia.GradientShader.MakeLinear([(0, 0), (0, 1400)], [C(lerp_col(v3.WALL1, 0x41588F, lift)), C(lerp_col(v3.WALL0, 0x4A6AA8, lift))])
    cv.drawRect(skia.Rect(x0, -2000, x1, y1), skia.Paint(Shader=g))
GONE = T_RU                                        # in the wides after the bolts, every seat is empty
def room_set(cv, t):
    wall_b(cv, WALL_BOT, 0.08)
    g = skia.GradientShader.MakeLinear([(0, WALL_BOT), (0, 1920)], [C(v3.FLOOR0), C(v3.FLOOR1)]); cv.drawRect(skia.Rect(-600, WALL_BOT, 1700, 2800), skia.Paint(Shader=g))
    cv.drawRect(skia.Rect(-600, WALL_BOT - 8, 1700, WALL_BOT), fill(C(0x474F60)))
    window_t(cv, WIN_ROOM, 3, t, panes=2)
    board(cv, BOARD, t); clock(cv, CLOCK[0], CLOCK[1], CLOCK[2], t)
    warm(cv, 500, 1000, 420, t, 0.07)
    here = t < GONE
    zs, zip_sleep = zip_wide(t)
    S = dict(zip=zs, barley=barley_wide(t), pip=pip_wide(t), urvi=urvi_wide(t), gilt=gilt_wide(t))
    for k in ('zip', 'barley'): chair(cv, RM[k], RM[k]['x'] + (chair_dx(RM[k], t, T_GA) if k == 'zip' and not here else 0))
    Gb = {k: v3.person(cv, RM[k], S[k], t, True, False) for k in ('zip', 'barley') if here}
    cv.drawRect(skia.Rect(575, BACK_D + 14, 1090, 1560), fill(C(0x2C313D)))                     # back desk apron (hides legs)
    cv.drawRect(skia.Rect(575, BACK_D - 12, 1090, BACK_D + 12), fill(C(0x6A5646))); cv.drawRect(skia.Rect(575, BACK_D + 6, 1090, BACK_D + 14), fill(C(0x9A7F66)))
    for k in Gb: draw_arms(cv, RM[k], S[k], Gb[k], t)
    if zip_sleep and here: zzz(cv, Gb['zip']['hc'][0] + 50, Gb['zip']['hc'][1] - 70, t, 1.1)
    gc = RM['gilt']; sg = S['gilt']
    cv.drawOval(skia.Rect(gc['x'] - 115, GILT_FLOOR - 8, gc['x'] + 115, GILT_FLOOR + 10), fill(C(0x000000, 0.35)))
    v3.person(cv, gc, sg, t)
    oc.plant(cv, 170, 1760, 1.05, t)
    for k in ('pip', 'urvi'): chair(cv, RM[k], RM[k]['x'])
    Gf = {k: v3.person(cv, RM[k], S[k], t, True, False) for k in ('pip', 'urvi') if here}
    cv.drawRect(skia.Rect(525, FRONT_D + 12, 1090, 2100), fill(C(v3.WOOD_FRONT)))                # solid front desk
    cv.drawRect(skia.Rect(525, FRONT_D + 12, 1090, FRONT_D + 20), fill(C(0x000000, 0.25)))
    cv.drawRect(skia.Rect(525, FRONT_D - 16, 1090, FRONT_D + 10), fill(C(v3.WOOD))); cv.drawRect(skia.Rect(525, FRONT_D + 4, 1090, FRONT_D + 12), fill(C(v3.WOOD_HI)))
    op.draw_laptop(cv, LAPX, FRONT_D - 8, 0.95, 1.0, on=1.0, t=t)
    urvi_pad_wide(cv)
    for k in Gf: draw_arms(cv, RM[k], S[k], Gf[k], t)

# ---------------- close-up sets ----------------
DESK_Y = 1450; WIN_DESK = (40, 560, 1040, 1250)
def cu_back(cv, t, seed, kx=540):
    v3.wall(cv); window_t(cv, WIN_DESK, seed, t); warm(cv, kx, 1150, 520, t, 0.07)
ZC = place('zip', 540, 1900, 2.0, desk_y=DESK_Y)
def zip_cu_state(t):
    c = ZC; s = c['s']; x = c['x']; S = pose_state(c, {}, t, 'tired'); S['hL'] = (x - 64 * s, DESK_Y - 6 * s)
    G0 = geom(c, S); H0 = (G0['hc'][0] + G0['R'] * 0.86, G0['hc'][1] + G0['R'] * 0.62)          # his propped cheek, frame 1
    dr = ramp(t, T_ZIP + 0.15, Z_SLIP - 0.05)
    S['face'] = F(eye='tired', open=lerp(0.75, 0.12, dr), brow_tilt=0.6, brow_y=2, mouth='wavy', smile=-0.1, mw=0.6) if dr < 0.8 else dict(EX['sleep'])
    S['gaze'] = (0.1, 0.3); S['htilt'] = 12 - 5 * dr; S['hdx'] = -7 * dr; S['hdy'] = 5 * dr; S['slump'] = 0.4 * dr
    ks = ramp(t, Z_SLIP, Z_SLIP + 0.11, ein); kj = ramp(t, Z_JOLT, Z_JOLT + 0.1, eout); drop = ks * (1 - kj)
    S['hdx'] -= 26 * drop; S['hdy'] += 2 * drop; S['htilt'] -= 34 * drop; S['slump'] *= (1 - 0.6 * drop)         # v2: less vertical drop so the head never sinks onto the shoulders
    P1 = (x + 125 * s, H0[1] + 10 * s); P2 = (x + 74 * s, DESK_Y - 8 * s)   # v2: hand swings straight out, then down, so the forearm never crosses his face/chest
    if ks < 0.4: u = eout(ks / 0.4); S['hR'] = (lerp(H0[0], P1[0], u), lerp(H0[1], P1[1], u))
    else: u = ein((ks - 0.4) / 0.6); S['hR'] = (lerp(P1[0], P2[0], u), lerp(P1[1], P2[1], u))
    if t >= Z_JOLT:                                              # jolt awake: stretch, eyes wide, reaction hold
        S['face'] = dict(EX['surprised']); S['face']['sweat'] = 0.8; S['gaze'] = (0, 0); S['slump'] = 0
        S['hdx'] = 0; S['htilt'] = 0; S['hdy'] = -9 * bump(t, Z_JOLT, 0.28); S['sq'] = -0.06 * bump(t, Z_JOLT, 0.28)
        S['hip'] = c['seat'] - 14 * s * bump(t, Z_JOLT, 0.3)
        kr = ramp(t, Z_JOLT + 0.25, Z_JOLT + 0.45, eout); S['hR'] = (lerp(x + 74 * s, x + 66 * s, kr), lerp(DESK_Y - 8 * s, DESK_Y - 4 * s, kr))
        if t >= Z_JOLT + 0.32: S['gaze'] = (-0.7, 0.0) if t < Z_JOLT + 0.48 else ((0.7, 0.0) if t < Z_JOLT + 0.6 else (0, 0.1)); S['face'] = dict(EX['wide'])
    if t >= Z_RELAPSE:                                           # ...and the lids sink again
        kd = ramp(t, Z_RELAPSE, Z_RELAPSE + 0.3)
        S['face'] = F(eye='tired', open=lerp(1.0, 0.35, kd), brow_tilt=0.6, brow_y=2, mouth='wavy', smile=-0.1, mw=0.6); S['htilt'] = 8 * kd
        G = geom(c, S); hn = (G['hc'][0] + G['R'] * 0.86, G['hc'][1] + G['R'] * 0.62)
        S['hR'] = (lerp(x + 66 * s, hn[0], kd), lerp(DESK_Y - 4 * s, hn[1], kd))
    return S
def zip_cu(cv, t):
    cu_back(cv, t, 1); c = ZC; S = zip_cu_state(t); chair(cv, c, c['x'])
    G = geom(c, S); draw_body(cv, c, S, G, t); v3.slab_desk(cv, -700, 1800, DESK_Y, 2600)
    for k in range(5): cv.drawRect(skia.Rect(150 + k * 2, DESK_Y - 20 - k * 9, 290 + k * 2, DESK_Y - 12 - k * 9), fill(C(0xE8E4DA))); cv.drawRect(skia.Rect(150 + k * 2, DESK_Y - 20 - k * 9, 290 + k * 2, DESK_Y - 12 - k * 9), stroke(C(0xBDB7AA), 1.2))
    v3.keyboard(cv, c['x'], DESK_Y, c['s'] * 0.9)
    draw_arms(cv, c, S, G, t)
    if T_ZIP + 0.9 < t < Z_SLIP: zzz(cv, G['hc'][0] + 120, G['hc'][1] - 90, t, 1.6, ramp(t, T_ZIP + 0.9, T_ZIP + 1.2))
BC = place('barley', 540, 1900, 2.0, desk_y=DESK_Y)
def drop_pos(t):
    S = barley_cu_state(B_DROP + 0.12); x0, y0 = S['hL'][0], S['hL'][1] + 24 * BC['s']
    u = prog(t, B_DROP + 0.12, B_DROP + 0.4); return x0, lerp(y0, DESK_Y - 14, u * u), u
def barley_cu_state(t):
    c = BC; s = c['s']; x = c['x']; S = pose_state(c, {}, t, 'look'); S['hR'] = (x + 52 * s, DESK_Y - 6 * s); S['gaze'] = (0.2, 0.1)
    S['face'] = F(eye='open', open=1.0, brow_y=-2, mouth='smile', smile=0.35, mw=0.8)
    kt = ramp(t, B_TIP, B_TIP + 0.3)
    S['hdy'] = -6 * kt; S['htilt'] = 5 * kt
    G = geom(c, S); hc, R = G['hc'], G['R']
    rest = (x - 58 * s, DESK_Y - 26 * s); mouth = (x - 16 * s, hc[1] + 2 * s); high = (x - 8 * s, hc[1] - 14 * s)
    kl = ramp(t, B_LIFT, B_LIFT + 0.3, eout)
    pos = (lerp(rest[0], mouth[0], kl), lerp(rest[1], mouth[1], kl)); ang = -25 * kl
    pos = (lerp(pos[0], high[0], kt), lerp(pos[1], high[1], kt)); ang = lerp(ang, -118, kt)
    if t >= B_LIFT: S['face'] = dict(EX['sip'])
    if t >= B_TIP: S['face'] = F(eye='closed', brow_y=-3, mouth='o', mo=0.9, mw=0.8)
    if t >= B_EMPTY: S['face'] = F(eye='open', open=1.15, brow_y=-6, brow_tilt=0.5, mouth='o', mo=0.4, mw=0.6); S['gaze'] = (-0.3, -0.6)
    if t >= B_PEER:                                              # down to eye level, peers in, flips it, shakes it
        kp = ramp(t, B_PEER, B_PEER + 0.18, eout); peer = (x - 74 * s, hc[1] + 14 * s)
        pos = (lerp(pos[0], peer[0], kp), lerp(pos[1], peer[1], kp)); ang = lerp(ang, 0, kp); S['mug_open'] = kp
        S['hdy'] = -6 * (1 - kp); S['htilt'] = lerp(5, -8, kp); S['gaze'] = (-1, 0.1); S['face'] = F(eye='open', open=1.2, brow_y=-4, brow_tilt=0.8, mouth='line', smile=-0.1, mw=0.5)
        if t >= B_FLIP:
            kf = spring(prog(t, B_FLIP, B_FLIP + 0.25), 1.6, 6); ang = lerp(0, -180, kf); S['mug_open'] = 1 - 0.6 * min(1, kf)
            pos = (pos[0] + 6 * s * math.sin(t * 55) * (B_FLIP + 0.1 < t < B_DROP + 0.12), pos[1] - 10 * s * min(1, kf))
    if t >= B_DROP + 0.12: S['gaze'] = (-0.6, 0.3 + 0.6 * prog(t, B_DROP + 0.12, B_DROP + 0.4))
    if t >= B_SAD:                                               # deadpan to camera
        S['face'] = F(eye='tired', open=0.85, brow_y=1, brow_tilt=1.3, mouth='frown', smile=-0.45, mw=0.55); S['gaze'] = (0, 0.05)
        S['slump'] = 0.5 * ramp(t, B_SAD, B_SAD + 0.3); S['htilt'] = -8
    S['pL'] = 'mug_e'; S['mug_ang'] = ang; S['hL'] = pos
    return S
def barley_cu(cv, t):
    cu_back(cv, t, 2); c = BC; S = barley_cu_state(t); chair(cv, c, c['x'])
    G = geom(c, S); draw_body(cv, c, S, G, t); v3.slab_desk(cv, -700, 1800, DESK_Y, 2600)
    v3.keyboard(cv, c['x'] + 40, DESK_Y, c['s'] * 0.9)
    cv.drawRoundRect(skia.Rect(740, DESK_Y - 30, 900, DESK_Y - 6), 5, 5, fill(C(0xFF8FB0)))
    draw_arms(cv, c, S, G, t)
    if B_DROP + 0.12 <= t < B_DROP + 0.6:
        x, y, u = drop_pos(t)
        if u < 1: cv.drawPath(oc.drop_path(x, y, 13), fill(C(0x6B4226))); cv.drawPath(oc.drop_path(x, y, 13), stroke(C(0x2A2D35), 1.8))
        else:
            k = prog(t, B_DROP + 0.4, B_DROP + 0.6); cv.drawOval(skia.Rect(x - 6 - 14 * k, y + 6, x + 6 + 14 * k, y + 12), fill(C(0x6B4226, 1 - k)))
UC = place('urvi', 540, 1900, 2.0, desk_y=DESK_Y)
PAD_C, PAD_A, PAD_WH = (548, 1388), -5.0, (290, 200)
def _doodle_paths():
    P = []
    p = skia.Path(); p.addCircle(-80, -8, 28); P.append((p, 0x2A5BD7, 3.0))                          # mini Gilt
    p = skia.Path(); p.addRoundRect(skia.Rect(-102, -18, -84, -6), 3, 3); p.addRoundRect(skia.Rect(-76, -18, -58, -6), 3, 3); p.moveTo(-84, -14); p.lineTo(-76, -14); P.append((p, 0x1A1D24, 3.4))
    p = skia.Path(); p.moveTo(-104, -24); p.quadTo(-80, -50, -54, -26); P.append((p, 0x1A1D24, 3.0))
    p = skia.Path(); p.moveTo(-90, 6); p.quadTo(-80, 12, -70, 4); P.append((p, 0x2A5BD7, 2.6))
    p = skia.Path(); p.moveTo(-80, 20); p.lineTo(-80, 62); p.moveTo(-80, 34); p.lineTo(-100, 50); p.moveTo(-80, 34); p.lineTo(-58, 22); P.append((p, 0x2A5BD7, 3.0))
    p = skia.Path(); p.addOval(skia.Rect(-38, -82, 118, -18)); p.moveTo(-30, -34); p.lineTo(-56, -22); P.append((p, 0x2A5BD7, 3.0))   # speech bubble
    p = skia.Path(); x, y = -20, -52; p.moveTo(x, y)                                                     # blah loops that overflow the bubble
    pts = [(x + i * 9, y) for i in range(13)] + [(118 + 6 * math.sin(i), -40 + i * 9) for i in range(1, 8)] + [(110 - i * 10, 26 + 3 * math.sin(i)) for i in range(1, 12)]
    for (ax, ay), (bx, by) in zip([(x, y)] + pts[:-1], pts):
        mx, my = (ax + bx) / 2, (ay + by) / 2; nx, ny = -(by - ay), (bx - ax); L = math.hypot(nx, ny) or 1
        p.cubicTo(ax + nx / L * 9 + (bx - ax) * 0.9, ay + ny / L * 9 + (by - ay) * 0.9, mx + nx / L * 9 - (bx - ax) * 0.4, my + ny / L * 9 - (by - ay) * 0.4, bx, by)
    P.append((p, 0xE24A4A, 2.6))
    return [(pp, col, w, skia.PathMeasure(pp, False, 1.0).getLength()) for pp, col, w in P]
DOODLE = _doodle_paths(); DOODLE_L = sum(d[3] for d in DOODLE)
def doodle_prog(t): return 0.5 * eio(prog(t, T_URV + 0.05, 7.88)) + 0.5 * prog(t, 8.04, 8.2)
def pad_world(px, py):
    a = math.radians(PAD_A); return PAD_C[0] + px * math.cos(a) - py * math.sin(a), PAD_C[1] + px * math.sin(a) + py * math.cos(a)
def doodle_tip(pr):
    L = pr * DOODLE_L
    for pp, col, w, l in DOODLE:
        if L <= l:
            ok, pt, tg = (True,) + tuple(skia.PathMeasure(pp, False, 1.0).getPosTan(max(0.01, L))); return pad_world(pt.x(), pt.y())
        L -= l
    pp = DOODLE[-1][0]; ok, pt, tg = (True,) + tuple(skia.PathMeasure(pp, False, 1.0).getPosTan(DOODLE[-1][3] - 0.01)); return pad_world(pt.x(), pt.y())
def draw_pad(cv, t):
    w, h = PAD_WH; cv.save(); cv.translate(*PAD_C); cv.rotate(PAD_A)
    cv.drawRect(skia.Rect(-w / 2 + 6, -h / 2 + 8, w / 2 + 6, h / 2 + 8), fill(C(0x000000, 0.25)))
    cv.drawRect(skia.Rect(-w / 2, -h / 2, w / 2, h / 2), fill(C(0xF4F0E6))); cv.drawRect(skia.Rect(-w / 2, -h / 2, w / 2, h / 2), stroke(C(0xBDB7AA), 2))
    for j in range(7): cv.drawLine(-w / 2 + 10, -h / 2 + 30 + j * 25, w / 2 - 10, -h / 2 + 30 + j * 25, stroke(C(0x9FC0FF, 0.35), 1.2))
    L = doodle_prog(t) * DOODLE_L
    for pp, col, wd, l in DOODLE:
        if L <= 0: break
        pnt = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=wd, Color=C(col), StrokeCap=skia.Paint.kRound_Cap,
                         PathEffect=skia.DashPathEffect.Make([min(L, l) + 0.01, l + 50], 0))
        cv.drawPath(pp, pnt); L -= l
    cv.restore()
def urvi_cu_state(t):
    c = UC; s = c['s']; x = c['x']; S = pose_state(c, {}, t, 'neutral'); S['gaze'] = (0.1, 0.95)
    S['face'] = F(eye='open', open=0.85, brow_y=1, brow_tilt=-0.3, mouth='smirk', smile=0.45, mw=0.8); S['htilt'] = -4 + 2 * math.sin(t * 3)
    up = 7.88 <= t < 8.04
    if up: S['gaze'] = (-0.6, -0.55); S['face'] = F(eye='open', open=1.1, brow_y=-4, brow_tilt=0.3, mouth='line', smile=0.05, mw=0.5); S['htilt'] = 0
    tip = doodle_tip(doodle_prog(t)); S['hR'] = (tip[0] + PEN_OFF[0] * s, tip[1] + PEN_OFF[1] * s); S['pR'] = 'pen'
    S['hL'] = pad_world(-148, -62)
    if t >= 8.2:                                                 # pen off, admires her masterpiece (both arms clear the page)
        k = ramp(t, 8.2, 8.32, eout); lh = pad_world(-178, 50); S['hL'] = (lerp(S['hL'][0], lh[0], k), lerp(S['hL'][1], lh[1], k)); G = geom(UC, S); edge = (G['hc'][0] + G['R'] * 0.55 - 8 * s, G['hc'][1] + G['R'] * 1.02 + 12 * s)   # pen to her chin
        S['hR'] = (lerp(S['hR'][0], edge[0] + 6, k), lerp(S['hR'][1], edge[1], k))
        S['face'] = F(eye='happy', brow_y=-3, mouth='smile', smile=0.8, mw=0.85, blush=0.6); S['gaze'] = (0.2, 0.6); S['htilt'] = 6 * k
    return S
def urvi_cu(cv, t):
    cu_back(cv, t, 4); c = UC; S = urvi_cu_state(t); chair(cv, c, c['x'])
    G = geom(c, S); draw_body(cv, c, S, G, t); v3.slab_desk(cv, -700, 1800, DESK_Y, 2600)
    oc.plant(cv, 860, DESK_Y - 2, 0.6, t, big=False) if False else v3.succulent(cv, 880, DESK_Y, 1.9, t)
    if t < 8.2: draw_pad(cv, t); draw_arms(cv, c, S, G, t)
    else:                                                            # the hold: elbows tuck behind the page, the doodle reads clean (v4: cross-faded 8.2-8.44 instead of the v3 one-frame pop at 8.32)
        draw_arms(cv, c, S, G, t); draw_pad(cv, t)
        if t < 8.44:
            cv.saveLayerAlpha(None, int(255 * (1 - ramp(t, 8.2, 8.44)))); draw_arms(cv, c, S, G, t); cv.restore()
def clock_set(cv, t):
    v3.wall(cv); p = sky_p(t)
    lx = lerp(640, 60, prog(p, 0.12, 1.0)); col = lerp_col(0xFFF1C8, 0xFFB070, p)                    # window light sliding across the wall
    pth = poly([(lx, 520), (lx + 300, 520), (lx + 420, 1500), (lx + 120, 1500)]); cv.drawPath(pth, fill(C(col, 0.13 + 0.05 * p)))
    for k in (1,): cv.drawRect(skia.Rect(lx + 140, 520, lx + 156, 1500), fill(C(0x000000, 0.0)))
    cv.drawRect(skia.Rect(-600, 1560, 1700, 2600), fill(C(v3.FLOOR0)))
    cv.drawRect(skia.Rect(-600, 1552, 1700, 1560), fill(C(0x474F60)))
    clock(cv, 540, 1020, 250, t)

PC = place('pip', 540, 1300 + 226 * 1.2, 1.2, desk_y=1300)
PLAP = 640
def hb_clock(t, t0, t1, rate):
    if t < t0: return t
    d = min(t, t1) - t0; ex = (rate - 1) * d * d / (2 * (t1 - t0))
    if t > t1: ex += (rate - 1) * (t - t1)
    return t + ex
PADC = (664, 1222); PAD_W = 150; PAD_ROT = -5.0
def pad_pt(ux, uy, lift=0.0, rot=PAD_ROT, w=PAD_W):
    k = w / 400.0; a = math.radians(rot); x, y = ux * k, uy * k
    return PADC[0] + x * math.cos(a) - y * math.sin(a), PADC[1] + lift + x * math.sin(a) + y * math.cos(a)
def note_wr(t): return eio(prog(t, P_W0, P_W1))
def pen_units(wr):
    """where the pen tip is on the note (design units) while the writing is `wr` inked"""
    if wr < 0.45:
        u = clamp(wr * 2.2); return -200 + 420 * u - 10, -80 + 12 * math.sin(wr * 90)
    if wr < 0.7:
        u = clamp((wr - 0.45) * 2.4); return -210 + 420 * u - 20, 56 + 14 * math.sin(wr * 80)
    u = clamp((wr - 0.7) * 3.4); return -40 + 190 * u, 30 + 70 * abs(math.sin(u * 9))
def pip_cu_state(t):
    c = PC; s = c['s']; x = c['x']; S = pose_state(c, {}, t, 'neutral'); S['gaze'] = (-0.9, -0.1); S['slump'] = 0.5
    S['face'] = F(eye='tired', open=0.7, brow_tilt=0.6, mouth='line', smile=-0.05, mw=0.6)
    S['hb_t'] = HB(t)
    if t >= P_IDEA - 0.12:                                       # the idea: tiny dip, then the pop up
        S['hdy'] = 3 * bump(t, P_IDEA - 0.12, 0.12) - 9 * spring(prog(t, P_IDEA, P_IDEA + 0.5), 1.8, 5) * (1 - ramp(t, P_IDEA + 0.55, P_IDEA + 0.85))
        S['sq'] = -0.05 * bump(t, P_IDEA, 0.3); S['slump'] = 0.5 * (1 - ramp(t, P_IDEA, P_IDEA + 0.2))
    if t >= P_IDEA:                                              # EYES POP: very wide, brows up, a little shake, then they settle to big happy eyes
        k = bump(t, P_IDEA, 0.5)
        S['face'] = F(eye='wide', open=1.25 + 0.5 * k, brow_y=-9 - 3 * k, brow_tilt=0.2, mouth='o', mo=0.55, mw=0.7); S['gaze'] = (0, -0.2)
        S['hdx'] = 2.5 * math.sin(t * 60) * (t < P_IDEA + 0.3); pulse_at(S, t, P_IDEA + 0.02, 1.0)
    if t >= P_IDEA + 0.3: S['face'] = F(eye='open', open=1.2, brow_y=-7, brow_tilt=0.2, mouth='grin', mo=0.6, mw=0.9, blush=0.3); S['hdx'] = 0
    if t >= P_IDEA + 0.8: pulse_at(S, t, P_IDEA + 0.8, 0.45)
    pad_up = ramp(t, P_PAD, P_PAD + 0.28, eout)
    if t >= P_PAD: S['face'] = F(eye='open', open=0.95, brow_y=-3, brow_tilt=-0.3, mouth='smirk', smile=0.5, mw=0.8); S['gaze'] = (0.75, 0.6); S['lean'] = 3
    if t >= P_W1 + 0.02: S['gaze'] = (-1, 0.0); S['face'] = F(eye='angry', open=0.8, brow_y=0, brow_tilt=-0.9, mouth='smirk', smile=0.6, mw=0.85); S['lean'] = -2    # sly look toward Gilt
    S['hL'] = (600, 1291); S['hR'] = (646, 1289)
    wr = note_wr(t); peel = ramp(t, P_PEEL, P_PEEL + 0.22, eout)
    if t >= P_PAD:
        lift = 260 * (1 - pad_up)
        S['hL'] = pad_pt(-150, 140, lift)
        ux, uy = pen_units(wr); tip = pad_pt(ux, uy, lift)
        wob = (2.5 * math.sin(t * 35), 2 * math.sin(t * 29 + 1)) if P_W0 <= t < P_W1 else (0, 0)
        S['hR'] = (tip[0] + (PEN_OFF[0] + 4) * s + wob[0], tip[1] + (PEN_OFF[1]) * s + wob[1]); S['pR'] = 'pen'
        if t >= P_W1: S['hR'] = (lerp(S['hR'][0], 780, ramp(t, P_W1, P_W1 + 0.15)), lerp(S['hR'][1], 1230, ramp(t, P_W1, P_W1 + 0.15))); S['pR'] = None
        if t >= P_PEEL:                                          # pinch the note's corner and peel it off the pad
            cx, cy = pad_pt(150, -100, -70 * peel, PAD_ROT - 12 * peel); S['hR'] = (cx, cy); S['hL'] = pad_pt(-150, 140, 0)
    return S
def pip_cu(cv, t):
    v3.wall(cv); window_t(cv, (150, 900, 980, 1190), 5, t); warm(cv, 560, 1150, 420, t, 0.07)
    c = PC; S = pip_cu_state(t); chair(cv, c, c['x'])
    G = geom(c, S); draw_body(cv, c, S, G, t); v3.slab_desk(cv, -700, 1800, 1300, 2600)
    v3.mug(cv, 400, 1300, 1.2)
    if t >= P_PAD:
        lift = 260 * (1 - ramp(t, P_PAD, P_PAD + 0.28, eout)); wr = note_wr(t); peel = ramp(t, P_PEEL, P_PEEL + 0.22, eout)
        k = PAD_W / 400.0; cx, cy = PADC[0], PADC[1] + lift
        for j in (2, 1):                                         # the stack under the top sheet
            cv.save(); cv.translate(cx + j * 3, cy + j * 4); cv.rotate(PAD_ROT); cv.scale(k, k)
            cv.drawRect(skia.Rect(-200, -188, 200, 188), fill(C(0xF0C93A if j == 1 else 0xD9B02C))); cv.restore()
        if t < P_PEEL + 0.001: draw_note(cv, cx, cy, PAD_W, PAD_ROT, 1.0, wr)
        else:
            nx, ny = pad_pt(0, 0, -70 * peel, PAD_ROT - 12 * peel); draw_note(cv, nx, ny, PAD_W, PAD_ROT - 12 * peel, 1.0, 1.0)
    draw_arms(cv, c, S, G, t)
    if P_IDEA <= t < P_IDEA + 0.45:                              # the pop: short radial lines around the head
        q = prog(t, P_IDEA, P_IDEA + 0.45); hc, R = G['hc'], G['R']
        for j in range(8):
            ang = j * math.pi / 4 + 0.2; r0 = R * (1.35 + 0.5 * eout(q)); r1 = r0 + R * 0.45 * (1 - q)
            cv.drawLine(hc[0] + r0 * math.cos(ang), hc[1] + r0 * math.sin(ang), hc[0] + r1 * math.cos(ang), hc[1] + r1 * math.sin(ang), stroke(C(WHITE, 0.9 * (1 - q)), 4))

# ---------------- coffee corner (ending) ----------------
KB = place('barley', 642, 1900, 2.0)
KC_Y = 1450; SPOUT = (470, 1262)
def barley_k_state(t):
    c = KB; s = c['s']; x = c['x']; S = pose_state(c, 'stand', t, 'neutral'); G = geom(c, S)
    land = spring(prog(t, T_COF - 0.05, T_COF + 0.45), 1.6, 5)
    S['sq'] = 0.08 * (1 - land) * (t < T_COF + 0.45); S['face'] = dict(EX['star']); S['gaze'] = (-0.9, 0.5)
    chest = (x - 34 * s, G['top'][1] + 62 * s); spot = (SPOUT[0], 1398)
    km = ramp(t, T_COF + 0.05, K_MUG + 0.15, eout)
    pos = (lerp(chest[0], spot[0], km), lerp(chest[1], spot[1], km)); ang = 0
    S['mug_fill'] = ramp(t, K_POUR0 + 0.15, K_POUR1)
    if K_POUR0 <= t < K_SIP: S['face'] = F(eye='open', open=1.15, brow_y=-6, brow_tilt=0.4, mouth='grin', mo=0.5, mw=0.9, blush=0.3); S['hdy'] = 1.5 * math.sin(t * 16)
    if t >= K_SIP:
        G = geom(c, S); ks = ramp(t, K_SIP, K_SIP + 0.3, eout); mouth = (x - 14 * s, G['hc'][1] + 6 * s)
        pos = (lerp(spot[0], mouth[0], ks), lerp(spot[1], mouth[1], ks)); ang = -25 * ks; S['face'] = dict(EX['sip']); S['gaze'] = (0, 0)
        S['steam'] = ks
    if t >= K_AHH:
        G = geom(c, S); ka = ramp(t, K_AHH, K_AHH + 0.35, eout); mouth = (x - 14 * s, G['hc'][1] + 6 * s)
        pos = (lerp(mouth[0], chest[0], ka), lerp(mouth[1], chest[1], ka)); ang = -25 * (1 - ka)
        S['face'] = F(eye='happy', brow_y=-4, brow_tilt=0.4, mouth='smile', smile=0.9, mw=0.95, blush=0.7); S['htilt'] = 6 + 1.5 * math.sin(t * 1.7)
        S['sq'] = -0.03 * bump(t, K_AHH, 0.35); S['steam'] = 1.0; S['gaze'] = (0.1, 0.0)
    S['pL'] = 'mug_e'; S['mug_ang'] = ang; S['hL'] = pos; S['hR'] = (x + 64 * s, KC_Y - 10)
    return S
def machine(cv, t):
    cv.drawRoundRect(skia.Rect(262, 955, 520, 1005), 10, 10, fill(C(0x3A3F4B)))
    for k in range(9): cv.drawOval(skia.Rect(280 + k * 25, 965, 300 + k * 25, 985), fill(C(0x6B4226)))
    cv.drawRoundRect(skia.Rect(250, 995, 540, 1440), 18, 18, fill(C(0x2B2F38))); cv.drawRoundRect(skia.Rect(250, 995, 540, 1440), 18, 18, stroke(C(0x50566A), 3))
    cv.drawRoundRect(skia.Rect(275, 1030, 515, 1150), 10, 10, fill(C(0x1C2028)))
    brew = K_POUR0 - 0.15 <= t < K_POUR1 + 0.1
    for k in range(3):
        on = brew and k == 1 and int(t * 6) % 2 == 0
        cv.drawCircle(320 + k * 75, 1090, 17, fill(C(AMBER if (on or (k == 1 and t >= K_POUR1 + 0.1)) else 0x48506A)))
    cv.drawRoundRect(skia.Rect(400, 1215, 532, 1430), 10, 10, fill(C(0x15181E)))
    cv.drawRoundRect(skia.Rect(SPOUT[0] - 22, 1215, SPOUT[0] + 22, SPOUT[1]), 6, 6, fill(C(0x50566A)))
    cv.drawRoundRect(skia.Rect(395, 1420, 537, 1440), 4, 4, fill(C(0x50566A)))
    if K_POUR0 <= t < K_POUR1 + 0.08:
        w = 7 * ramp(t, K_POUR0, K_POUR0 + 0.08) * (1 - ramp(t, K_POUR1 - 0.05, K_POUR1 + 0.08))
        y0 = SPOUT[1] + (40 * ramp(t, K_POUR1 - 0.05, K_POUR1 + 0.08)); p = skia.Path(); p.moveTo(SPOUT[0], y0)
        p.quadTo(SPOUT[0] + 1.5 * math.sin(t * 40), (y0 + 1370) / 2, SPOUT[0], 1372)
        if w > 0.3: cv.drawPath(p, stroke(C(0x6B4226), w))
def coffee_set(cv, t):
    v3.wall(cv); window_t(cv, (610, 560, 1050, 1080), 6, t, panes=2); warm(cv, 600, 1150, 560, t, 0.08)
    c = KB; S = barley_k_state(t); G = geom(c, S)
    poof(cv, c['x'] + 120, G['hc'][1] + 40, t, T_COF - 0.2, 120, dirx=1.0, dur=0.45)     # the dust he arrived in, settling behind him
    machine(cv, t)
    draw_body(cv, c, S, G, t)
    v3.slab_desk(cv, -700, 1800, KC_Y, 2600)
    draw_arms(cv, c, S, G, t)

# ---------------- camera: one composition per shot, hard cuts ----------------
WIDE = (540, 960, 1.0)
def shot(t):
    for sh in SHOTS:
        if sh[0] <= t < sh[1]: return sh
    return SHOTS[-1]
def scene_set(t): return shot(t)[2]
def cam(t):
    t0, t1, _, keys, settle = shot(t)
    if t <= keys[0][0]: v = keys[0][1:]
    else:
        v = keys[-1][1:]
        for a, b in zip(keys, keys[1:]):
            if t < b[0]:
                u = prog(t, a[0], b[0]); u = u * u * (3 - 2 * u)
                v = (lerp(a[1], b[1], u), lerp(a[2], b[2], u), math.exp(lerp(math.log(a[3]), math.log(b[3]), u))); break
    cx, cy, z = v
    if settle: z *= 1 + 0.025 * (1 - eout(prog(t, t0, t0 + 0.45)))
    return cx, cy, z
def whip_blur(t): return 0.0
def scene(cv, t): SETS[scene_set(t)](cv, t)

# ---------------- captions (white + one amber key word), ending caption word by word ----------------
TF_SEMI = E.TF['semi']; TF_END = h2.TF_END
TITLE_TOP = 240; SIZE = 72; END_SIZE = 112
CAPS = [
    (0.0, 3.05, [[('The standup', WHITE)], [('that ', WHITE), ('never', AMBER), (' ends.', WHITE)]]),
    (10.75, T_GB - 0.05, [[('Pip has an ', WHITE), ('idea', AMBER), ('.', WHITE)]]),
    (T_GB + 0.2, G_LOCK - 0.1, [[('Standup, ', WHITE), ('done', AMBER), ('.', WHITE)]]),
]
def cap_a(t, t0, t1): return (1.0 if t0 == 0 else eout(prog(t, t0, t0 + 0.4))) * (1 - eio(prog(t, t1 - 0.35, t1)))
def cap_alpha(t):
    a = 0
    for t0, t1, _ in CAPS:
        if t0 <= t < t1: a = max(a, cap_a(t, t0, t1))
    if t >= END_T0: a = max(a, eout(prog(t, END_T0, END_T0 + 0.4)))
    return a
def top_shade(cv, t):
    a = cap_alpha(t)
    if a <= 0: return
    h = 560 if t >= END_T0 else 500
    g = skia.GradientShader.MakeLinear([(0, 0), (0, h)], [C(0x000000, 0.6 * a), C(0x000000, 0.4 * a), C(0x000000, 0)], [0, 0.55, 1])
    cv.drawRect(skia.Rect(0, 0, W, h), skia.Paint(Shader=g))
def top_caption(cv, t):
    for t0, t1, lines in CAPS:
        if not (t0 <= t < t1): continue
        a = cap_a(t, t0, t1); rise = 0 if t0 == 0 else 16 * (1 - eout(prog(t, t0, t0 + 0.4)))
        f = skia.Font(TF_SEMI, SIZE); asc = abs(f.getMetrics().fAscent) * 0.72
        y0 = TITLE_TOP + asc + rise; gap = SIZE * 1.2
        for i, parts in enumerate(lines):
            tw = sum(f.measureText(p) for p, _ in parts); x = W / 2 - tw / 2; y = y0 + i * gap
            for p, c in parts:
                cv.drawString(p, x, y, f, fill(C(0, 0.8 * a), blur=14))
                cv.drawString(p, x, y, f, fill(C(c, a))); x += f.measureText(p)
def end_caption(cv, t):
    if t < END_T0: return
    f = skia.Font(TF_END, END_SIZE); sp = f.measureText(' ')
    k = 0; asc = abs(f.getMetrics().fAscent) * 0.70
    ycs = [TITLE_TOP + asc + i * END_SIZE * 1.12 for i in range(3)]
    for li, words in enumerate(END_WORDS):
        tw = sum(f.measureText(w) for w, _ in words) + sp * (len(words) - 1); x = W / 2 - tw / 2
        for w, hi in words:
            tk = END_T0 + k * WORD_DT; k += 1
            u = eout(prog(t, tk, tk + 0.36)); ww = f.measureText(w)
            if u > 0:
                col = AMBER if hi else 0xFBF6EC; y = ycs[li] + 18 * (1 - u)
                cv.save(); cx = x + ww / 2; cv.translate(cx, y); s = 0.85 + 0.15 * spring(prog(t, tk, tk + 0.6), 1.5, 5); cv.scale(s, s); cv.translate(-cx, -y)
                cv.drawString(w, x, y, f, fill(C(0, 0.85 * u), blur=16))
                cv.drawString(w, x, y, f, stroke(C(col, u), 8.5 if hi else 4.5)); cv.drawString(w, x, y, f, fill(C(col, u)))
                cv.restore()
            x += ww + sp
def labels(cv, t):
    top_shade(cv, t); top_caption(cv, t); end_caption(cv, t)


# ================= v2: bolt mediums (crouch, run out the door at the frame edge, dust puff left behind) =================
R_D, R_S = 1200, 1.8
R_FL = R_D + 226 * R_S
DOOR = (835, 690, 1030)                                            # opening x0, top, x1 (jamb wall from x1 to the frame edge)
def run_place(name, x):
    c = place(name, x, R_FL, R_S, desk_y=R_D); c['stand'] = R_FL - 185 * R_S; return c
RC = dict(urvi=run_place('urvi', 400), pip=run_place('pip', 400), barley=run_place('barley', 400), zip=run_place('zip', 470))
RUN_SEED = dict(urvi=4, pip=5, barley=6, zip=7)
RUN_SHOT = dict(urvi=(T_RU, T_RP), pip=(T_RP, T_RB), barley=(T_RB, T_RZ), zip=(T_RZ, T_GA))
RUN_FACE = dict(urvi=EX['surprised'], pip=EX['joyful'], barley=EX['star'])
RUN_GO = dict(urvi=F(eye='happy', brow_y=-4, mouth='grin', mo=1.0, mw=1.0, blush=0.5), pip=EX['joyful'], barley=EX['laugh'])
def run_times(name):
    if name == 'zip': return Z_SCR, Z_RUN, Z_RUN + 0.3
    tc = RUN_C[name]; return tc, tc + 0.3, tc + 0.72           # crouch start, run start, gone
def pump(c, S, t, ph, up=False):
    s = c['s']; G = geom(c, S); hc, R_ = G['hc'], G['R']; a = math.sin(ph)
    if up:                                                         # panicked: arms flailing over the head
        S['hL'] = (hc[0] - R_ * 1.75 + 10 * s * a, hc[1] - R_ * 0.55 - 16 * s * math.cos(ph * 1.3))
        S['hR'] = (hc[0] + R_ * 1.75 - 10 * s * a, hc[1] - R_ * 0.55 + 16 * s * math.cos(ph * 1.3))
    else:
        S['hL'] = (G['shL'][0] - 34 * s, G['shL'][1] + 44 * s + 30 * s * a)
        S['hR'] = (G['shR'][0] + 34 * s, G['shR'][1] + 44 * s - 30 * s * a)
def run_x(name, t):
    c = RC[name]; _, t1, t2 = run_times(name); u = prog(t, t1, t2); return c['x'] + 900 * u ** 1.7
def run_state(name, t):
    c = RC[name]; s = c['s']; x0 = c['x']; tc, t1, t2 = run_times(name)
    S = pose_state(c, {}, t, 'neutral'); S['gaze'] = (-0.6, -0.1)
    S['hL'] = (x0 - 50 * s, R_D - 4 * s); S['hR'] = (x0 + 50 * s, R_D - 4 * s)
    if name == 'barley': S['pL'] = 'mug_e'; S['hL'] = (x0 - 56 * s, R_D - 22 * s)
    if name == 'zip': return zip_run_state(t)
    S['face'] = dict(RUN_FACE[name])
    if name == 'pip': S['hb_t'] = hb_clock(t, tc, tc + 0.3, 1.8)
    if t >= tc:                                                    # anticipation: sink, lean away from the door, arms back
        k = ramp(t, tc, tc + 0.2, eout)
        S['sq'] = 0.10 * k; S['hip'] = c['seat'] + 9 * s * k; S['lean'] = -7 * k; S['gaze'] = (1, 0.05)
        S['face'] = F(eye='angry', open=0.9, brow_y=0, brow_tilt=-1.2, mouth='grin', mo=0.6, mw=0.9)
        S['hL'] = (lerp(S['hL'][0], x0 - 62 * s, k), lerp(S['hL'][1], R_D - 30 * s, k)); S['hR'] = (lerp(S['hR'][0], x0 + 30 * s, k), lerp(S['hR'][1], R_D - 30 * s, k))
    if t >= t1 - 0.06:                                             # spring up, stretch, and go
        ks = ramp(t, t1 - 0.06, t1 + 0.04, eout)
        S['hip'] = lerp(c['seat'] + 9 * s, c['stand'], ks); S['legs'] = 'stand' if ks > 0.4 else 'sit'
        S['sq'] = 0.10 * (1 - ks) - 0.12 * bump(t, t1 - 0.06, 0.22); S['lean'] = lerp(-7, 14, ks); S['face'] = dict(RUN_GO[name])
    if t >= t1:
        S['x'] = run_x(name, t); S['legs'] = 'walk'; ph = (t - t1) * 2 * math.pi * 5.5; S['wph'] = ph
        S['hip'] = c['stand'] - 7 * s * abs(math.sin(ph)); S['lean'] = 14; S['gaze'] = (1, 0)
        if name == 'barley': S['sq'] = 0.03 * math.sin(ph * 2)
        pump(c, S, t, ph)
    return S
def zip_run_state(t):
    c = RC['zip']; s = c['s']; x0 = c['x']; S = pose_state(c, {}, t, 'sleep'); S['hL'] = (x0 - 50 * s, R_D - 4 * s)
    S['face'] = dict(EX['sleep']); S['htilt'] = 14; S['slump'] = 0.8; S['hdx'] = 3
    awake = t >= Z_WAKE
    if awake:
        S['face'] = dict(EX['surprised']); S['htilt'] = 0; S['slump'] = 0; S['hdx'] = 0; S['gaze'] = (0, 0)
        S['hdy'] = -9 * bump(t, Z_WAKE, 0.25); S['sq'] = -0.07 * bump(t, Z_WAKE, 0.25); S['hip'] = c['seat'] - 18 * s * bump(t, Z_WAKE, 0.3)
        if t >= Z_L1: S['gaze'] = (-1, 0.25); S['face'] = dict(EX['wide']); S['hdx'] = -4
        if t >= Z_L2: S['gaze'] = (1, 0.1); S['hdx'] = 4
    G = geom(c, S); hc, R_ = G['hc'], G['R']
    S['hR'] = (hc[0] + R_ * 0.85, hc[1] + R_ * 0.6) if not awake else (x0 + 50 * s, R_D - 4 * s)
    if t >= Z_SCR:                                                 # panic scramble: pops up, legs windmill on the spot, arms flail
        ks = ramp(t, Z_SCR, Z_SCR + 0.08, eout); f = dict(h2.PANIC); f['mouth'] = 'o'; f['mo'] = 1.1; S['face'] = f
        S['hip'] = lerp(c['seat'], c['stand'], ks); S['legs'] = 'walk' if ks > 0.5 else 'sit'; S['hdx'] = 0
        ph = (t - Z_SCR) * 2 * math.pi * 9; S['wph'] = ph; S['x'] = x0 + 5 * s * math.sin(t * 60) * (t < Z_RUN)
        S['lean'] = 4 * math.sin(t * 31) if t < Z_RUN else 17; S['gaze'] = (1, -0.1) if t < Z_RUN else (1, 0)
        S['hip'] -= 6 * s * abs(math.sin(ph))
        if t >= Z_RUN: S['x'] = run_x('zip', t)
        pump(c, S, t, ph, up=True)
    return S
def door(cv, t, t_gone):
    x0, top, x1 = DOOR
    cv.drawRect(skia.Rect(x0, top, x1, R_FL), fill(C(0x8C96AC)))                                     # lit hallway
    cv.drawRect(skia.Rect(x0, R_FL - 90, x1, R_FL), fill(C(0x6E778C))); cv.drawRect(skia.Rect(x0, top, x1, top + 40), fill(C(0x7A849A)))
    k = 0.0 if t < t_gone + 0.02 else spring(prog(t, t_gone + 0.02, t_gone + 0.32), 1.8, 6)      # slams shut after the exit
    w = lerp(46, x1 - x0, min(1.08, k))
    leaf = poly([(x1, top), (x1 - w, top + 14 * (1 - min(1, k))), (x1 - w, R_FL - 10 * (1 - min(1, k))), (x1, R_FL)])
    cv.drawRect(skia.Rect(x0 - 14, top - 14, x0, R_FL), fill(C(0x3A3F4B)))                    # near-side frame (behind the runner)
    return leaf, k
def jamb(cv, t, leaf, k):
    x0, top, x1 = DOOR
    cv.save(); cv.clipRect(skia.Rect(x1, -2000, 1800, R_FL)); wall_b(cv, R_FL, 0.12); cv.restore()
    cv.save(); cv.clipRect(skia.Rect(x0 - 40, -2000, x1 + 60, top)); wall_b(cv, R_FL, 0.12); cv.restore()
    cv.drawPath(leaf, fill(C(lerp_col(0x5E4A3C, 0x8A6A50, min(1, k))))); cv.drawPath(leaf, stroke(C(0x3A2E26), 3))
    if k > 0.6: cv.drawCircle(x0 + 40, (top + R_FL) / 2, 9, fill(C(0xD8B56A)))
    cv.drawRect(skia.Rect(x0 - 14, top - 14, x1 + 14, top), fill(C(0x3A3F4B))); cv.drawRect(skia.Rect(x1, top - 14, x1 + 14, R_FL), fill(C(0x3A3F4B)))
def foot_puffs(cv, name, t):
    _, t1, t2 = run_times(name)
    for j in range(8):
        tj = t1 + 0.04 + j * 0.05
        if tj > t2 or t < tj or run_x(name, tj) < RC[name]['x'] + 150 * R_S - 30: continue
        u = prog(t, tj, tj + 0.35)
        if u >= 1: continue
        xj = run_x(name, tj) - 20; r = 14 + 22 * eout(u)
        cv.drawCircle(xj, R_FL - 8 - 10 * u, r + 2.5, fill(C(0x2A2D35, 0.6 * (1 - u)))); cv.drawCircle(xj, R_FL - 8 - 10 * u, r, fill(C(0xF6F3EC, 0.9 * (1 - u))))
def run_set(cv, t, name):
    c = RC[name]; s = c['s']; tc, t1, t2 = run_times(name)
    wall_b(cv, R_FL, 0.12)
    g = skia.GradientShader.MakeLinear([(0, R_FL), (0, 1920)], [C(v3.FLOOR0), C(v3.FLOOR1)]); cv.drawRect(skia.Rect(-600, R_FL, 1700, 2800), skia.Paint(Shader=g))
    cv.drawRect(skia.Rect(-600, R_FL - 8, 1700, R_FL), fill(C(0x474F60)))
    window_t(cv, (60, 520, 660, 1010), RUN_SEED[name], t, panes=2); warm(cv, 450, 1050, 520, t, 0.07)
    leaf, k = door(cv, t, t2)
    S = run_state(name, t)
    chair(cv, c, c['x'] + chair_dx(c, t, t1))
    poof(cv, c['x'], c['seat'] - 70 * s, t, t1 - 0.02, 105, dirx=-1.0, dur=0.55)                       # the dust he leaves behind
    gone = t >= t2
    G = geom(c, S)
    if not gone: draw_body(cv, c, S, G, t)
    dx = c['x'] + 150 * s
    cv.drawRect(skia.Rect(-700, R_D + 14, dx, R_FL + 60), fill(C(v3.WOOD_FRONT))); cv.drawRect(skia.Rect(-700, R_D + 14, dx, R_D + 20), fill(C(0x000000, 0.25)))
    cv.drawRect(skia.Rect(-700, R_D - 16, dx, R_D + 10), fill(C(v3.WOOD))); cv.drawRect(skia.Rect(-700, R_D + 6, dx, R_D + 14), fill(C(v3.WOOD_HI)))
    if name == 'pip': op.draw_laptop(cv, c['x'] - 170, R_D, 1.0, 1.0, on=1.0, t=t)
    if name == 'urvi':
        x = c['x'] - 150
        cv.drawPath(poly([(x - 40, R_D - 6), (x + 70, R_D - 9), (x + 80, R_D + 8), (x - 50, R_D + 10)]), fill(C(0xF4F0E6)))
    if name == 'zip':
        for kk in range(4): cv.drawRect(skia.Rect(612 + kk * 2, R_D - 20 - kk * 9, 712 + kk * 2, R_D - 12 - kk * 9), fill(C(0xE8E4DA)))
    if not gone: draw_arms(cv, c, S, G, t)
    if name == 'zip' and t < Z_WAKE: zzz(cv, G['hc'][0] + 90, G['hc'][1] - 80, t, 1.4)
    if t >= t1:
        for j in range(3):                                                                              # speed lines behind the runner
            if t < t2 + 0.1:
                xr = run_x(name, t) - 120 * s; yy = G['hc'][1] + 60 * s + j * 70 * s; L = 160 * prog(t, t1, t1 + 0.2)
                cv.drawLine(xr - L, yy, xr, yy, stroke(C(0x2A2D35, 0.5 * (1 - prog(t, t2, t2 + 0.1))), 4))
    foot_puffs(cv, name, t)
    jamb(cv, t, leaf, k)

# ================= v2: Gilt reading (waist-up, board beside him, brighter wall) =================
GB2 = (60, 600, 530, 1070)
GC = place('gilt', 770, 1700 + 182 * 3.8, 3.8); GC['stand'] = 1700
PALM_REACH = 0.2
def gilt_cu_state(t):
    c = GC; s = c['s']; x = c['x']; S = pose_state(c, 'stand', t, 'neutral'); G = geom(c, S)
    hips = ((x - 50 * s, G['top'][1] + 98 * s), (x + 50 * s, G['top'][1] + 98 * s)); rest = ((x - 38 * s, G['top'][1] + 112 * s), (x + 38 * s, G['top'][1] + 112 * s))
    S['hL'], S['hR'] = rest; S['gaze'] = (1, 0.1); reach = (c['ua'] + c['fa']) * s
    tt = min(t, G_TAKE)                                          # the talking clock STOPS at the freeze (mouth, hand and head stay mid-word)
    S['face'] = gface(talk(tt * 1.15, 1.0, 0.35), 0); S['hdy'] = 1.5 * math.sin(tt * 7.3)
    base = tt - (tt % 1.9)
    a, kk = gesture(tt, base + 0.2, base + 1.2)
    sh = G['shR']; reach_to(c, S, 'R', rest[1], (sh[0], sh[1] + 60 * s), (sh[0] + PALM_REACH * reach, sh[1] - 0.12 * reach), a, kk)
    if kk > 0.35: S['pR'] = 'palm'
    if G_LOOK <= t < G_TAKE: S['hdx'] = -7 * eio(prog(t, G_LOOK, G_TAKE)); S['gaze'] = (lerp(1, -0.8, eio(prog(t, G_LOOK, G_TAKE))), lerp(0.1, 0.15, prog(t, G_LOOK, G_TAKE)))      # his eyes slide toward the board, still talking
    if t >= G_TAKE and t < T_GB:                                 # FREEZE, mid-word: eyes wide, brows up, mouth stuck open, hand stuck in the air
        f = dict(talk(G_TAKE * 1.15, 1.0, 0.35)); f.update(open=1.4, brow_y=-9, mo=0.62, mw=0.7)
        S['face'] = gface(f, 0); S['hdy'] = -5 * bump(t, G_TAKE, 0.12); S['sq'] = -0.03 * bump(t, G_TAKE, 0.12); S['gaze'] = (-0.85, 0.15)
        S['hdx'] = -16 * ramp(t, G_TAKE - 0.02, G_TAKE + 0.1, eout); S['htilt'] = -5 * ramp(t, G_TAKE - 0.02, G_TAKE + 0.1, eout)
    if t >= T_GB:                                                # (back from the insert) he has read it: now he reads it line by line, hands on hips
        S['pR'] = None; S['hdy'] = 0
        kt = ramp(t, G_TURN, G_TURN + 0.25, eout); i = sum(1 for g in G_READ if t >= g)
        S['gaze'] = (-1, -0.1 + 0.12 * i); S['lean'] = -4 * kt; S['htilt'] = -5 * kt
        S['hdy'] = 2.2 * i + nod(t, G_READ[max(0, i - 1)], 1, 2, 0.25) * (i > 0)
        S['face'] = gface(F(eye='open', brow_y=-1, brow_tilt=0.2, mouth='line', smile=-0.05, mw=0.55), 0)
        if t < G_TURN: S['face'] = gface(F(eye='open', brow_y=-7, mouth='o', mo=0.45, mw=0.7), 0); S['gaze'] = (-0.85, 0.15)
        S['hL'] = (lerp(rest[0][0], hips[0][0], kt), lerp(rest[0][1], hips[0][1], kt)); S['hR'] = (lerp(rest[1][0], hips[1][0], kt), lerp(rest[1][1], hips[1][1], kt))
    if t >= G_PAUSE:                                             # the pause: turns back, says nothing
        kp = ramp(t, G_PAUSE, G_PAUSE + 0.2, eout); S['gaze'] = (0.7, 0.05); S['lean'] = -4 * (1 - kp); S['htilt'] = lerp(-5, 3, kp); S['hdy'] = 6 * (1 - kp)
        S['face'] = gface(F(eye='open', brow_y=0, brow_tilt=0.9, brow_r=-4, mouth='line', smile=-0.12 + 0.06 * math.sin(t * 20) * (G_PAUSE + 0.25 < t < G_PAUSE + 0.45), mw=0.5), 0)
    if t >= G_THUMB - 0.15:                                      # grudging thumbs up: dips, creeps up, wobbles, locks
        sh = G['shR']; up = (sh[0] + 40 * s, sh[1] - 40 * s)
        ka = bump(t, G_THUMB - 0.15, 0.2); kr = ramp(t, G_THUMB, G_LOCK, eio)
        hx = lerp(hips[1][0], up[0], kr) + 3 * s * math.sin(t * 17) * (G_THUMB < t < G_LOCK); hy = lerp(hips[1][1], up[1], kr) + 10 * s * ka
        S['hR'] = (hx, hy); S['pR'] = 'thumb2' if kr > 0.25 else None; S['thumb_ang'] = lerp(-35, 0, ramp(t, G_THUMB + 0.2, G_LOCK + 0.1))
        S['face'] = gface(F(eye='open', brow_y=1, brow_tilt=-0.5, mouth='wavy', smile=0.08, mw=0.6), 0); S['htilt'] = 7; S['gaze'] = (-0.5, 0.2)
        if t >= G_LOCK: S['sq'] = 0.025 * bump(t, G_LOCK, 0.25); S['face'] = gface(F(eye='open', brow_y=0, brow_tilt=-0.6, mouth='smirk', smile=0.15, mw=0.6), 0); S['gaze'] = (0.6, 0.1)
    return S

# ---- the sneak: Pip tiptoes in from the left with the note, slaps it on the board beside Gilt's chart, tiptoes off.  Gilt keeps talking, back half turned.
PIP_S, PIP_FLOOR = 3.6, 2391
NOTE_W = NOTE_UNITS[2] * (GB2[2] - GB2[0]) / 360.0                                      # the note's width in this set's pixels
NOTE_C = (GB2[0] + NOTE_UNITS[0] * (GB2[2] - GB2[0]) / 360.0, GB2[1] + NOTE_UNITS[1] * (GB2[3] - GB2[1]) / 360.0)
X_SLAP = 100
def sneak_x(t):
    a = lerp(-230, X_SLAP, eout(prog(t, T_SN, T_SLAP - 0.2)))
    b = lerp(X_SLAP, -260, ein(prog(t, T_SLAP + 0.28, T_WI + 0.15)))
    return a if t < T_SLAP + 0.28 else b
def sneak_state(t):
    s = PIP_S; c = place('pip', sneak_x(t), PIP_FLOOR, s); c['stand'] = PIP_FLOOR - 182 * s
    S = pose_state(c, 'stand', t, 'neutral'); x = c['x']
    moving = (t < T_SLAP - 0.2) or (t > T_SLAP + 0.28)
    ph = 2 * math.pi * 2.6 * (t - T_SN) if t < T_SLAP - 0.2 else 2 * math.pi * 3.2 * (t - T_SLAP)
    if moving:
        S['legs'] = 'walk'; S['wph'] = ph; S['hip'] = c['stand'] + 20 * s - 6 * s * abs(math.sin(ph)); S['lean'] = 9; S['sq'] = 0.05
    else:
        S['hip'] = c['stand'] + 18 * s; S['legs'] = 'stand'; S['lean'] = 6; S['sq'] = 0.05
    S['hb_t'] = HB(t); S['gaze'] = (1, -0.1)
    S['face'] = F(eye='angry', open=0.9, brow_y=-1, brow_tilt=-0.8, mouth='smirk', smile=0.55, mw=0.8)
    G = geom(c, S); hc, R = G['hc'], G['R']
    carry = (G['shR'][0] + 46 * s, G['shR'][1] + 54 * s)
    ka = ramp(t, T_SLAP - 0.38, T_SLAP, ein) * (1 - ramp(t, T_SLAP + 0.18, T_SLAP + 0.5, eio))
    tgt = (NOTE_C[0] - 22 * s, NOTE_C[1] + 6 * s)
    S['hR'] = (lerp(carry[0], tgt[0], ka), lerp(carry[1], tgt[1], ka)); S['pR'] = 'palm' if ka > 0.5 else None
    S['hL'] = (hc[0] + R * 0.45, hc[1] + R * 1.1)                       # finger to the lips: shhh
    if ka > 0.4: S['gaze'] = (-0.3, 0.2); S['face'] = F(eye='angry', open=0.85, brow_y=0, brow_tilt=-0.9, mouth='grin', mo=0.3, mw=0.8)
    return c, S, ka
def notice_mark(cv, G, t):
    """the cartoon 'oh no': an exclamation mark pops over the head + jolt lines (he is frozen, so these are the only things that move)"""
    hc, R = G['hc'], G['R']; u = t - G_TAKE; sp = spring(prog(t, G_TAKE, G_TAKE + 0.35), 1.8, 5)
    x, y = hc[0] + R * 1.25, hc[1] - R * 0.95; k = 1.5 * sp
    cv.save(); cv.translate(x, y); cv.rotate(8); cv.scale(k, k)
    bar = skia.Path(); bar.moveTo(-17, -92); bar.lineTo(17, -92); bar.lineTo(10, -26); bar.lineTo(-10, -26); bar.close()
    cv.drawPath(bar, fill(C(AMBER))); cv.drawPath(bar, stroke(C(0x000000), 5)); cv.drawCircle(0, 0, 14, fill(C(AMBER))); cv.drawCircle(0, 0, 14, stroke(C(0x000000), 5)); cv.restore()
    for j in range(3):
        ang = math.radians(-70 - 28 * j); r0, r1 = R * 1.12, R * (1.12 + 0.22 * sp)
        cv.drawLine(hc[0] - R * 0.1 + r0 * math.cos(ang) * -1, hc[1] + r0 * math.sin(ang), hc[0] - R * 0.1 + r1 * math.cos(ang) * -1, hc[1] + r1 * math.sin(ang), stroke(C(WHITE, 0.9), 7))
def gilt_cu(cv, t):
    wall_b(cv, 2400, 0.3)
    warm(cv, 600, 1000, 700, t, 0.08)
    board(cv, GB2, t)
    c = GC; S = gilt_cu_state(t)
    cv.drawOval(skia.Rect(c['x'] - 300, 2380, c['x'] + 300, 2420), fill(C(0x000000, 0.35)))
    sneak = T_SN <= t < T_WI + 0.2
    if sneak:
        pc, ps, ka = sneak_state(t); G = geom(pc, ps)
        cv.drawOval(skia.Rect(pc['x'] - 230, PIP_FLOOR - 16, pc['x'] + 230, PIP_FLOOR + 22), fill(C(0x000000, 0.35)))
        draw_body(cv, pc, ps, G, t)
        if t < T_SLAP: draw_note(cv, ps['hR'][0] + 22 * pc['s'] * 0.4, ps['hR'][1] - 6 * pc['s'], NOTE_W, NOTE_ROT + 6 * math.sin(t * 9), 1.0, 1.0)
        draw_arms(cv, pc, ps, G, t)
    G = v3.person(cv, c, S, t)
    if G_TAKE <= t < T_GB: notice_mark(cv, G, t)

# ================= v4: the note, filling the frame (insert, so it reads on a phone) =================
NOTE_ZOOM = 7.0
def note_set(cv, t):
    k = 9.8; side = 360.0 * k
    wall_b(cv, 2400, 0.3)
    nx, ny, nw = NOTE_UNITS; x0 = 540 - 140 * k; y0 = 1040 - 120 * k
    board(cv, (x0, y0, x0 + side, y0 + side), t, note=False, dim=0.72)
    wob = 1.0 + 0.04 * math.exp(-(t - T_INS) * 9) * math.cos((t - T_INS) * 26)
    draw_note(cv, 540, 1040, 900 * wob, NOTE_ROT, 1.0, 1.0)

# ================= v2: clock (bigger, with a window edge, a credenza and a plant) =================
def clock_set(cv, t):
    wall_b(cv, 2400, 0.16); p = sky_p(t)
    window_t(cv, (900, 420, 1320, 1400), 8, t, panes=1)
    lx = lerp(640, 0, prog(p, 0.12, 1.0)); col = lerp_col(0xFFF1C8, 0xFFB070, p)
    cv.drawPath(poly([(lx, 420), (lx + 260, 420), (lx + 380, 1540), (lx + 120, 1540)]), fill(C(col, 0.06 + 0.04 * p)))
    clock(cv, 470, 960, 340, t)
    v3.slab_desk(cv, -700, 1800, 1560, 2600)
    oc.plant(cv, 140, 1546, 0.95, t); v3.mug(cv, 790, 1560, 1.6)
    for k in range(3): cv.drawRect(skia.Rect(560 + k * 3, 1542 - k * 12, 700 + k * 3, 1552 - k * 12), fill(C((0xE8E4DA, 0xD7E3F7, 0xF2D9C4)[k])))

SHOTS = [
    (0.0, T_ZIP, 'room', [(0.0, 535, 1060, 1.12), (T_ZIP, 535, 1060, 1.12)], False),
    (T_ZIP, T_BAR, 'zip', [(T_ZIP, 560, 1165, 1.8), (T_BAR, 560, 1165, 1.88)], True),
    (T_BAR, T_URV, 'barley', [(T_BAR, 505, 1185, 2.05), (T_URV, 500, 1180, 2.15)], True),
    (T_URV, T_CLK, 'urvi', [(T_URV, 545, 1200, 1.75), (T_CLK, 548, 1230, 1.86)], True),
    (T_CLK, T_DUSK, 'clock', [(T_CLK, 530, 1060, 1.12), (T_DUSK, 530, 1060, 1.16)], False),
    (T_DUSK, T_PIP, 'room', [(T_DUSK, 535, 1060, 1.12), (T_PIP, 535, 1060, 1.12)], False),
    (T_PIP, T_SN, 'pip', [(T_PIP, 555, 1080, 2.1), (P_IDEA, 555, 1080, 2.1), (T_SN, 565, 1085, 2.22)], True),
    (T_SN, T_WI, 'gilt', [(T_SN, 540, 1300, 0.82), (T_WI, 540, 1300, 0.88)], True),
    (T_WI, T_GN, 'room', [(T_WI, 535, 1060, 1.12), (T_GN, 535, 1060, 1.12)], False),
    (T_GN, T_INS, 'gilt', [(T_GN, 560, 1180, 0.95), (G_TAKE, 560, 1180, 0.95), (T_INS, 556, 1170, 1.03)], True),
    (T_INS, T_GB, 'note', [(T_INS, 540, 960, 1.0), (T_GB, 540, 960, 1.04)], False),
    (T_GB, T_CHAIN, 'gilt', [(T_GB, 560, 1180, 0.95), (T_CHAIN, 560, 1180, 0.95)], True),
    (T_CHAIN, T_RU, 'room', [(T_CHAIN, 535, 1060, 1.12), (T_RU, 535, 1060, 1.12)], False),
    (T_RU, T_RP, 'run_urvi', [(T_RU, 610, 1195, 1.6), (T_RP, 610, 1195, 1.6)], True),
    (T_RP, T_RB, 'run_pip', [(T_RP, 610, 1195, 1.6), (T_RB, 610, 1195, 1.6)], True),
    (T_RB, T_RZ, 'run_barley', [(T_RB, 610, 1195, 1.6), (T_RZ, 610, 1195, 1.6)], True),
    (T_RZ, T_GA, 'run_zip', [(T_RZ, 610, 1195, 1.6), (Z_SCR, 610, 1190, 1.64), (T_GA, 610, 1190, 1.64)], True),
    (T_GA, T_COF, 'room', [(T_GA, 535, 1060, 1.12), (T_COF, 535, 1060, 1.12)], False),
    (T_COF, 99, 'coffee', [(T_COF, 540, 1103, 1.5), (END_T0, 540, 1100, 1.54), (99, 540, 1100, 1.54)], True),
]
SETS = dict(room=room_set, zip=zip_cu, barley=barley_cu, urvi=urvi_cu, clock=clock_set, pip=pip_cu, note=note_set, gilt=gilt_cu, coffee=coffee_set,
            run_urvi=lambda cv, t: run_set(cv, t, 'urvi'), run_pip=lambda cv, t: run_set(cv, t, 'pip'),
            run_barley=lambda cv, t: run_set(cv, t, 'barley'), run_zip=lambda cv, t: run_set(cv, t, 'zip'))

install_palette()                           # last line: from here on every C() in every module goes through the Standup v3 palette map
