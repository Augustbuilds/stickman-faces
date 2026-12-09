"""Build the machine (v2b): a lively office. Vertical 1080x1920, no voice, SFX-led.
Boss in a glass corner office; four different workers type, keystrokes become coins that ride belts and a glass tube
into his cabin. A big gift dangles down: inside, a tiny cupcake on a spring. Star eyes, jumps. A geyser of coins buries
the boss. The hero (only one with the beating heart) follows his own coin, has a wide-eyed realization, and that night
builds a tiny machine on his desk: a first failure (gear pops off, smoke), then its first coin lands in his own hand.

Render:  python -m stickman render stories/build_machine_v2b.py --out renders/
Music (optional): assets/music/build.* ; sfx (optional): assets/sfx/*  (see the README files there)."""
import math, random, os
import numpy as np, skia
from stickman import engine as E, audio as A, text as T
from stickman.engine import W, H, FPS, AMBER, WHITE, GREY, INK, C, clamp, lerp, prog, eio, eout, ein, stroke, fill, poly, radial, heartbeat
from stickman.cast.office_cast import *

DUR = 26.4

# ---------------- cast placement for this story (same seats as the default office) ----------------
CH = {a: seat(a) for a in ('hero', 'A', 'B', 'C', 'boss')}
COIN_R, COIN_R_CAB = 18, 16                                      # v2b: bigger coins so they read at the wide shots

# ---------------- timeline ----------------
T_BTN = 5.75
T_DROP0, T_DROP1 = 6.1, 7.15
T_SHAKE, T_OPEN = 7.4, 7.85
JUMP = dict(A=7.98, B=8.1, C=8.2, hero=8.03)
T_SIT = 9.35
T_FRENZY = 9.6
T_GEY0, T_GEY1 = 9.9, 12.6
T_HCOIN = 11.15
T_HSTOP = 11.3
T_WIDE = 11.5
PULSES = [11.78, 13.95]
T_DET = 13.7
T_NIGHT0, T_NIGHT1 = 14.3, 15.8
T_REEL = (14.5, 15.4)
T_LAMP = 15.45
T_STAND = 15.65
T_MON = (15.8, 16.2)
T_BODY = (16.2, 16.6)
T_TAPS = [16.8, 17.1]
T_GEAR = (17.3, 17.65)
T_LEVA = (17.75, 18.0)
T_PULL1 = 18.2
T_FAIL = 18.55
T_FRUST = (18.75, 19.45)
T_FIX = (19.55, 20.0)
T_TAP2 = 20.1
T_PULL2 = 20.4
T_POP = 21.0
T_CATCH = 21.4
T_MORE = [23.05]
END_T0 = 22.05
WORD_DT = 0.30
END_WORDS = [[("Don't", 0), ('just', 0), ('feed', 0)], [('the', 0), ('machine.', 0)], [('Build', 0), ('your', 0), ('own.', 1)]]
def night(t): return eio(prog(t, T_NIGHT0, T_NIGHT1))

# ---------------- camera ----------------
CAM = [(0.0, 540, 1010, 1.07), (6.0, 540, 1000, 1.0), (9.7, 540, 1000, 1.0), (10.4, 560, 730, 1.36), (10.85, 560, 725, 1.38),
       (11.4, 335, 1335, 1.95), (12.0, 335, 1328, 2.02), (12.6, 650, 700, 1.5), (13.35, 650, 700, 1.53), (13.8, 320, 1325, 2.05),
       (14.35, 320, 1322, 2.08), (15.2, 540, 1000, 1.0), (15.65, 540, 1000, 1.0), (16.7, 395, 1418, 1.95), (23.8, 398, 1412, 2.02), (DUR, 398, 1412, 2.02)]
def cam(t):
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(CAM, CAM[1:]):
        if t < t1:
            u = eio(prog(t, t0, t1)); z = math.exp(lerp(math.log(z0), math.log(z1), u))
            dr = 1 - prog(t, 23.0, 23.8)
            return lerp(x0, x1, u) + 2 * dr * math.sin(t * 0.6), lerp(y0, y1, u) + 2 * dr * math.sin(t * 0.45 + 1), z
    return CAM[-1][1], CAM[-1][2], CAM[-1][3]

# ---------------- coins on the line ----------------
def belt_speed(t):
    v = lerp(380.0, 1300.0, eio(prog(t, T_FRENZY, T_FRENZY + 0.4)))
    return v * (1 - eio(prog(t, 13.9, 14.8)))
_TS = np.arange(-12, DUR + 1, 1 / 240)
_V = np.array([belt_speed(t) for t in _TS]); _S = np.concatenate([[0], np.cumsum(_V[:-1]) / 240])
def Sx(t): return float(np.interp(t, _TS, _S))
def S_inv(s): return float(np.interp(s, _S, _TS))
HOP, ARC = 0.42, 0.6

class Coin:
    __slots__ = ('ts', 'K', 'B', 'L1', 'L2', 'L', 'tx', 'tgt', 'hl', 'spin', 'row')
COINS = []
def _mk(ts, c, hl=False, seed=0):
    k = Coin(); r = random.Random(seed); k.ts = ts; k.K = screen_top(c); k.row = 1 if c['D'] == D1 else 2
    by = BELT1 if k.row == 1 else BELT2
    k.B = (k.K[0] + 20, by - 17); k.L1 = TUBE_C - k.B[0]; k.L2 = k.B[1] - TUBE_TOP
    k.L = k.L1 + k.L2 + (TUBE_C - SPOUT[0])
    k.tx = S_inv(Sx(ts + HOP) + k.L); k.tgt = r.uniform(-1, 1); k.hl = hl; k.spin = r.uniform(0, 6.28)
    return k
def spawn_times(seed, stop, day_dt, fr_dt):
    r = random.Random(seed); out = []; t = -8.0 + r.uniform(0, 0.6)
    while t < stop:
        if t < 6.4 or t > T_FRENZY + 0.1: out.append(t)
        t += (day_dt if t < T_FRENZY else fr_dt) * r.uniform(0.7, 1.3)
    return out
for i, (nm, dd, fd) in enumerate((('A', 0.9, 0.16), ('B', 0.65, 0.13), ('C', 1.0, 0.18))):
    for k, ts in enumerate(spawn_times(10 + i, 13.85, dd, fd)): COINS.append(_mk(ts, CH[nm], seed=i * 999 + k))
for k, ts in enumerate(spawn_times(40, 10.95, 0.75, 0.14)): COINS.append(_mk(ts, CH['hero'], seed=7000 + k))
HERO_COIN = _mk(T_HCOIN, CH['hero'], hl=True, seed=5); COINS.append(HERO_COIN)
LANDINGS = sorted(k.tx + ARC for k in COINS)

def pile_geo(t):
    g = eout(prog(t, T_GEY0, 11.9))
    h = lerp(lerp(95, 140, prog(t, 0, T_GEY0)), 300, g); base = lerp(BD, CAB[3], eio(prog(t, T_GEY0, T_GEY0 + 0.8)))
    cx = lerp(720, 650, g); return h, base, cx
def bellf(u): return 0.5 + 0.5 * math.cos(math.pi * clamp(abs(u), 0, 1))
def pile_y(x, t):
    h, base, cx = pile_geo(t); return base - h * bellf((x - cx) / (1.4 * h))

def coin_pos(k, t):
    if t < k.ts: return None
    if t < k.ts + HOP:
        u = (t - k.ts) / HOP
        return lerp(k.K[0], k.B[0], u), lerp(k.K[1], k.B[1], 1 - (1 - u) ** 2) - 50 * math.sin(math.pi * u), 'hop'
    if t < k.tx:
        d = Sx(t) - Sx(k.ts + HOP)
        if d < k.L1: return k.B[0] + d, k.B[1], 'belt'
        if d < k.L1 + k.L2: return TUBE_C, k.B[1] - (d - k.L1), 'tube'
        return TUBE_C - (d - k.L1 - k.L2), TUBE_TOP, 'tube'
    if t < k.tx + ARC:
        u = (t - k.tx) / ARC; h, base, cx = pile_geo(t); tx = cx + k.tgt * 0.35 * 1.4 * h
        return lerp(SPOUT[0], tx, u), lerp(SPOUT[1], pile_y(tx, t) + 4, u * u) - 60 * math.sin(math.pi * u), 'arc'
    return None

_gr = random.Random(5); GEYSER = []
_t = T_GEY0
while _t < T_GEY1:
    GEYSER.append((_t, _gr.uniform(-720, -260), _gr.uniform(-520, -120), _gr.uniform(0, 6.28)))
    _t += _gr.uniform(0.012, 0.03) * (1 if _t < 12.0 else 2.2)

# ---------------- gift ----------------
GX = 540
def gift_y(t):
    if t < T_DROP0: return None
    u = prog(t, T_DROP0, T_DROP1); y = lerp(760, 1238, spring(u * 1.25, 1.4, 4.5) if u < 1 else 1 + 0 * u)
    if u >= 1: y = 1238 + 14 * math.exp(-3.5 * (t - T_DROP1)) * math.sin(8 * (t - T_DROP1))
    if t > T_REEL[0]: y = lerp(y, 700, ein(prog(t, T_REEL[0], T_REEL[1])))
    return y
def draw_gift(cv, t):
    y = gift_y(t)
    if y is None: return
    sway = 4 * math.sin(t * 2.3) * math.exp(-0.4 * max(0, t - T_DROP1))
    shake = 5 * math.sin(t * 70) * bump(t, T_SHAKE, T_OPEN - T_SHAKE) if t < T_OPEN else 0
    cv.drawLine(GX, CAB[3], GX + sway * 0.3, y - 175, stroke(C(0xC9C4BA), 3))
    cv.save(); cv.translate(GX + sway * 0.3, y - 175); cv.rotate(sway + shake * 0.6); cv.translate(-GX, -(y - 175))
    hook = (GX, y - 175)
    cv.drawCircle(*hook, 7, stroke(C(STEEL_HI), 3))
    W_, H_ = 170, 118; x0, x1, y0 = GX - W_ / 2, GX + W_ / 2, y - H_
    cv.drawLine(*hook, x0 + 6, y0, stroke(C(0xC9C4BA), 2)); cv.drawLine(*hook, x1 - 6, y0, stroke(C(0xC9C4BA), 2))
    sq = 0.06 * bump(t, T_OPEN - 0.12, 0.3)
    cv.save(); cv.translate(GX, y); cv.scale(1 + sq, 1 - sq); cv.translate(-GX, -y)
    # cupcake on a spring (behind the front face)
    if t > T_OPEN:
        hs = 95 * spring((t - T_OPEN) * 1.1, 1.8, 3.2)
        sp = skia.Path(); sp.moveTo(GX, y0 + 10)
        for k in range(1, 9): sp.lineTo(GX + (12 if k % 2 else -12), y0 + 10 - hs * k / 8)
        cv.drawPath(sp, stroke(C(STEEL_HI), 3))
        cy = y0 + 10 - hs; wob = 6 * math.sin((t - T_OPEN) * 9) * math.exp(-1.5 * (t - T_OPEN))
        cv.save(); cv.translate(GX, cy); cv.rotate(wob)
        cv.drawPath(poly([(-17, -18), (17, -18), (12, 4), (-12, 4)]), fill(C(0xE8E2D6)))
        for k in range(4): cv.drawLine(-12 + k * 8, -16, -9 + k * 7, 2, stroke(C(0xB9B2A4), 1.6))
        cv.drawOval(skia.Rect(-20, -34, 20, -14), fill(C(0xFF8FB0))); cv.drawOval(skia.Rect(-13, -44, 13, -26), fill(C(0xFFA9C2)))
        cv.drawCircle(0, -47, 6, fill(C(0xFF4D5E))); cv.drawLine(0, -53, 4, -60, stroke(C(0x5BD06E), 2))
        cv.restore()
    # box body
    cv.drawRect(skia.Rect(x0, y0, x1, y), fill(C(0x9B5DE5)))
    cv.drawRect(skia.Rect(x1 - 26, y0, x1, y), fill(C(0x7A3FC4)))
    cv.drawRect(skia.Rect(GX - 13, y0, GX + 13, y), fill(C(AMBER)))
    cv.drawRect(skia.Rect(x0, y0 + 46, x1, y0 + 70), fill(C(AMBER)))
    cv.drawRect(skia.Rect(x0, y0, x1, y), stroke(C(0x5A2A99), 2.5))
    # lid
    ou = prog(t, T_OPEN, T_OPEN + 1.1)
    lx = GX + 170 * ou; ly = y0 - 520 * ou + 900 * ou * ou; lr = 260 * ou
    if ou < 1:
        cv.save(); cv.translate(lx, ly); cv.rotate(lr)
        cv.drawRect(skia.Rect(-W_ / 2 - 8, -30, W_ / 2 + 8, 0), fill(C(0xAE78F0))); cv.drawRect(skia.Rect(-13, -30, 13, 0), fill(C(AMBER)))
        cv.drawRect(skia.Rect(-W_ / 2 - 8, -30, W_ / 2 + 8, 0), stroke(C(0x5A2A99), 2.5))
        for sd in (-1, 1):
            b = skia.Path(); b.moveTo(0, -30); b.cubicTo(sd * 20, -70, sd * 52, -52, sd * 6, -32)
            cv.drawPath(b, fill(C(0xFFC25A))); cv.drawPath(b, stroke(C(0xC98A18), 2))
        cv.drawCircle(0, -32, 8, fill(C(0xFFB547))); cv.restore()
    cv.restore(); cv.restore()
    confetti(cv, GX, y0, t)

_cf = random.Random(9)
CONF = [(_cf.uniform(-1, 1), _cf.uniform(0.4, 1.0), [AMBER, 0xF2F0EB, 0x6CC4FF, 0xFF8FB0, 0x5BD06E][k % 5], _cf.uniform(0, 6.28), _cf.uniform(0.7, 1.3)) for k in range(70)]
def confetti(cv, x, y, t):
    dt = t - T_OPEN
    if dt < 0 or dt > 2.6: return
    a = 1 - prog(dt, 1.8, 2.6)
    for vx, vy, col, ph, sz in CONF:
        px = x + vx * 420 * dt * (1 - 0.25 * dt); py = y - vy * 700 * dt + 520 * dt * dt
        cv.save(); cv.translate(px, py); cv.rotate(ph * 57 + dt * 500 * sz)
        cv.drawRect(skia.Rect(-6 * sz, -3 * sz, 6 * sz, 3 * sz), fill(C(col, a))); cv.restore()

def worker_state(nm, t):
    c = CH[nm]; s = c['s']; x = c['x']; hip = c['seat']; S = dict(x=x, hip=hip)
    ph = c['ph']; gaze = (0.55, 0.25); face = dict(EX['tired']); slump = 0.9; tilt = 0.0; htilt = 0.0
    rate = dict(A=2.1, B=3.3, C=1.9)[nm]; amp = 1.0; pL = pR = None; hL = hR = None; legs = 'sit'; sq = 0.0
    gyb = gift_y(t)
    gift_pt = (GX, (gyb - 60) if gyb else 900)
    tj = JUMP[nm]
    if t < 6.3:
        hl, hr = type_hands(c, t, rate, amp, ph); hL, hR = hl, hr
        htilt = 4 * noise1(t * 0.7, ph)
        if nm == 'A':
            face = dict(EX['exhausted'])
            if 2.5 < t < 3.5: face = dict(EX['yawn']); htilt = -8 * bump(t, 2.5, 1.0); hL = (x - 20 * s, c['D'] - 120 * s * bump(t, 2.5, 1.0) - 4 * s)
        elif nm == 'B':
            face = dict(EX['tired']); face['sweat'] = 0.7; slump = 0.6
            if 3.6 < t < 5.0: face = dict(EX['focused']); S['lean'] = 7 * bump(t, 3.6, 1.4); slump = 0.3
        else:
            face = dict(EX['tired']); slump = 0.8; hL = None; pL = 'mug'; S['steam'] = 1.0
            hL = (x - 62 * s, c['D'] - 22 * s)
            for t0 in (1.5, 4.4):
                if t0 < t < t0 + 1.0:
                    k = bump(t, t0, 1.0); hc = head_c(c, hip)
                    hL = (lerp(x - 62 * s, hc[0] - 14 * s, k), lerp(c['D'] - 22 * s, hc[1] + 40 * s, k)); S['mug_ang'] = -25 * k
                    htilt = -6 * k
                    if k > 0.5: face = dict(EX['sip'])
            hR = type_hands(c, t, rate, amp, ph)[1]
    elif t < T_OPEN - 0.05:
        k = eout(prog(t, 6.3 + 0.1 * ph, 6.8 + 0.1 * ph))
        hl, hr = type_hands(c, t, rate, amp * (1 - k), ph); hL, hR = hl, hr
        gaze = look_at(c, head_c(c, hip), gift_pt); slump = lerp(0.9, 0.2, k)
        face = dict(EX['curious'] if nm == 'B' else (EX['look'] if nm == 'A' else EX['hopeful']))
        if nm == 'C': pL = 'mug'; hL = (x - 62 * s, c['D'] - 60 * s * k - 22 * s); S['steam'] = 1.0
        htilt = -5 * k
    elif t < T_SIT:
        dy, sq, air = jump_curve(t, tj, s)
        up = eio(prog(t, tj, tj + 0.18)) * (1 - eio(prog(t, T_SIT - 0.3, T_SIT)))
        hip = lerp(c['seat'], c['stand'], up) + dy
        S['hip'] = hip; G = geom(c, dict(S, slump=0))
        hl, hr = cheer_hands(c, G, t, tj, air, s)
        bl = eio(prog(t, T_OPEN, tj + 0.1)) * (1 - eio(prog(t, T_SIT - 0.35, T_SIT)))
        rest = type_hands(c, t, rate, 0, ph)
        hL = (lerp(rest[0][0], hl[0], bl), lerp(rest[0][1], hl[1], bl)); hR = (lerp(rest[1][0], hr[0], bl), lerp(rest[1][1], hr[1], bl))
        face = dict(EX['star']); slump = 0; gaze = look_at(c, head_c(c, hip), gift_pt)
        legs = 'tuck' if air else 'sit'; htilt = 6 * math.sin((t - tj) * 7)
        if nm == 'C':
            pL = 'mug'; S['mug_ang'] = 25 * math.sin((t - tj) * 9)
        if nm == 'A': S['hdy'] = -4
    elif t < 14.0:
        k = prog(t, T_SIT, T_FRENZY)
        r2 = dict(A=7.5, B=9.0, C=7.0)[nm]
        hl, hr = type_hands(c, t, r2 if t > T_FRENZY else rate, 1.5, ph); hL, hR = hl, hr
        face = dict(EX['star']); face['sweat'] = 1.0; slump = -0.2
        S['lean'] = 4 * math.sin(t * 5 + ph); htilt = 5 * math.sin(t * 6.5 + ph); S['hdy'] = 3 * math.sin(t * 13 + ph)
        if nm == 'C': pL = None
        if t > 13.55: face = dict(EX['tired']); slump = lerp(-0.2, 0.9, prog(t, 13.55, 14.0))
    else:
        out = dict(A=14.35, B=14.55, C=14.7)[nm]
        face = dict(EX['tired']); slump = 0.9
        hl, hr = type_hands(c, t, rate, 0.0, ph); hL, hR = hl, hr
        if nm == 'A' and t < out + 0.7:
            k = bump(t, 14.0, 0.9); face = dict(EX['yawn']) if k > 0.3 else face
            G = geom(c, dict(S, slump=0)); hL = (lerp(hl[0], G['top'][0] - 40 * s, k), lerp(hl[1], G['top'][1] - 140 * s, k))
            hR = (lerp(hr[0], G['top'][0] + 40 * s, k), lerp(hr[1], G['top'][1] - 140 * s, k))
        if nm == 'C' and t < out + 0.4: pL = 'mug'; hL = (x - 62 * s, c['D'] - 22 * s)
        ts = out + (0.6 if nm == 'A' else 0.2)
        if t > ts:
            u = prog(t, ts, ts + 0.35)
            hip = lerp(c['seat'], c['stand'], eout(u)) + 8 * s * bump(t, ts - 0.1, 0.2)
            hL = hR = None; slump = 0.6
            if t > ts + 0.35:
                tt = t - ts - 0.35; d = -1 if nm == 'A' else 1
                x = x + d * (230 * tt + 60 * tt * tt); S['wph'] = tt * 9
                hip = c['stand'] - 7 * s * abs(math.sin(tt * 9)); legs = 'walk'; S['look'] = 0.6 * d
                gaze = (d * 0.8, 0.1)
                if nm == 'C': pL = 'mug'; hL = (x - 40 * s, hip - 60 * s)
                sq = 0.03 * math.sin(tt * 18)
            else:
                legs = 'stand'
    S.update(hip=hip, x=x, face=face, slump=slump, gaze=gaze, htilt=htilt, hL=hL, hR=hR, pL=pL, pR=pR, legs=legs, sq=sq)
    return S

def hero_state(t):
    c = CH['hero']; s = c['s']; x = c['x']; hip = c['seat']; S = dict(x=x, hip=hip)
    face = dict(EX['tired']); face['sweat'] = 0.6; slump = 0.85; gaze = (0.55, 0.25); htilt = 0.0
    hL = hR = None; pL = pR = None; legs = 'sit'; sq = 0.0; flare = 0.0; lean = 0.0
    gyb = gift_y(t); gift_pt = (GX, (gyb - 60) if gyb else 900)
    pulse = sum(math.exp(-((t - p) / 0.18) ** 2) for p in PULSES)
    if t < 6.3:
        hL, hR = type_hands(c, t, 2.7, 1.0, c['ph']); htilt = 3 * noise1(t * 0.8, 2)
        if 3.0 < t < 4.2: face['eye'] = 'tired'; face['open'] = 0.7; htilt += -6 * bump(t, 3.0, 1.2)
    elif t < T_OPEN - 0.05:
        k = eout(prog(t, 6.35, 6.85)); hL, hR = type_hands(c, t, 2.7, 1 - k, c['ph'])
        gaze = look_at(c, head_c(c, hip), gift_pt); face = dict(EX['look']); slump = lerp(0.85, 0.2, k); htilt = -5 * k
    elif t < T_SIT:
        tj = JUMP['hero']; dy, sq, air = jump_curve(t, tj, s)
        up = eio(prog(t, tj, tj + 0.18)) * (1 - eio(prog(t, T_SIT - 0.3, T_SIT)))
        hip = lerp(c['seat'], c['stand'], up) + dy; S['hip'] = hip; G = geom(c, dict(S, slump=0))
        hl, hr = cheer_hands(c, G, t, tj, air, s); rest = type_hands(c, t, 2.7, 0, c['ph'])
        bl = eio(prog(t, T_OPEN, tj + 0.1)) * (1 - eio(prog(t, T_SIT - 0.35, T_SIT)))
        hL = (lerp(rest[0][0], hl[0], bl), lerp(rest[0][1], hl[1], bl)); hR = (lerp(rest[1][0], hr[0], bl), lerp(rest[1][1], hr[1], bl))
        face = dict(EX['star']); slump = 0; gaze = look_at(c, head_c(c, hip), gift_pt); legs = 'tuck' if air else 'sit'
        htilt = 6 * math.sin((t - tj) * 7.5)
    elif t < T_HSTOP:
        hL, hR = type_hands(c, t, 8.2, 1.5, c['ph']); face = dict(EX['star']); face['sweat'] = 1.0; slump = -0.2
        lean = 4 * math.sin(t * 5.5); htilt = 5 * math.sin(t * 6.1); S['hdy'] = 3 * math.sin(t * 12)
        if t > T_HCOIN + 0.05: face = dict(EX['look']); gaze = coin_gaze(t)
    elif t < T_DET - 0.15:
        k = eout(prog(t, T_HSTOP, T_HSTOP + 0.35)); rest = type_hands(c, t, 0, 0, c['ph'])
        hL = (rest[0][0] - 10 * s * k, rest[0][1] - 40 * s * k); hR = (rest[1][0] + 10 * s * k, rest[1][1] - 40 * s * k)
        face = dict(EX['look'] if t < T_WIDE else EX['wide']); gaze = coin_gaze(t); slump = -0.1
        htilt = -6 * prog(t, T_HSTOP, 12.0); S['hdy'] = -4 * k
        if t > 12.8: face = dict(EX['wide']); gaze = (0.5, -0.9)
    elif t < T_NIGHT0 + 1.0:
        rest = type_hands(c, t, 0, 0, c['ph'])
        k = eout(prog(t, T_DET - 0.15, T_DET + 0.3))
        hL = (rest[0][0] - 6 * s, rest[0][1] - 30 * s * (1 - k)); hR = (rest[1][0] + 6 * s, rest[1][1] - 30 * s * (1 - k))
        face = dict(EX['determined']); slump = -0.25; gaze = (0.15, -0.3) if t < 14.5 else (0.7, -0.4)
        S['hdy'] = -3
    else:
        face = dict(EX['determined']); slump = -0.2
        rest = type_hands(c, t, 0, 0, c['ph']); hL, hR = rest
        if t < T_STAND:
            k = bump(t, T_LAMP - 0.3, 0.6); hL = (lerp(rest[0][0], x - 112 * s, k), lerp(rest[0][1], c['D'] - 115 * s, k)); gaze = (-0.6, -0.2) if k > 0.1 else (0.4, -0.5)
        else:
            u = prog(t, T_STAND, T_STAND + 0.3)
            hip = lerp(c['seat'], c['stand'], eout(u)) + 10 * s * bump(t, T_STAND - 0.12, 0.24); legs = 'stand'
            G = geom(c, dict(x=x, hip=hip)); top = G['top']
            mt = MON_TOP
            if t < T_MON[1] + 0.05:
                k = prog(t, T_MON[0] - 0.15, T_MON[0]); k2 = prog(t, T_MON[0], T_MON[1])
                tgtL = (mt[0] - 40 * s, mt[1] + 50 * s + 160 * s * eio(k2)); tgtR = (mt[0] + 30 * s, mt[1] + 50 * s + 160 * s * eio(k2))
                hL = (lerp(rest[0][0], tgtL[0], k), lerp(rest[0][1], tgtL[1], k)); hR = (lerp(rest[1][0], tgtR[0], k), lerp(rest[1][1], tgtR[1], k))
                gaze = (0.6, 0.5); lean = 6 * k
            elif t < T_BODY[1] + 0.1:
                k2 = eout(prog(t, T_BODY[0], T_BODY[1]))
                hL = (MX - 52, D1 + 60 - 120 * k2); hR = (MX + 52, D1 + 60 - 120 * k2); gaze = (0.5, 0.6); lean = 8
                if t > T_BODY[1]: hL = (MX - 52, D1 - 60); hR = (MX + 52, D1 - 60)
            elif t < T_TAPS[-1] + 0.25:
                pR = 'hammer'; hL = (MX - 50, D1 - 55); lean = 9; gaze = (0.6, 0.5)
                hr0 = (MX + 10, D1 - 175)
                hR = hr0; S['ham'] = -40
                for ts in T_TAPS:
                    if ts - 0.18 < t < ts + 0.15:
                        if t < ts: k = ein(prog(t, ts - 0.18, ts)); hR = (MX + 10, lerp(D1 - 175, D1 - 140, k)); S['ham'] = lerp(-40, -100, k)
                        else: k = eout(prog(t, ts, ts + 0.15)); hR = (MX + 10, lerp(D1 - 140, D1 - 175, k)); S['ham'] = lerp(-100, -40, k)
                face = dict(EX['focused'])
            elif t < T_LEVA[1] + 0.1:
                k = eout(prog(t, T_GEAR[0], T_GEAR[1]))
                if t < T_GEAR[1]:
                    pR = 'gear'; hR = (lerp(x + 60 * s, GEAR_C[0] + 4, k), lerp(D1 + 20, GEAR_C[1] + 10, k)); hL = (MX - 50, D1 - 55)
                else:
                    k3 = eout(prog(t, T_LEVA[0], T_LEVA[1])); hR = (MX + 40, D1 - 40)
                    hL = (lerp(MX - 50, LEVER_REST[0], k3), lerp(D1 - 55, LEVER_REST[1], k3))
                face = dict(EX['focused']); lean = 8; gaze = (0.6, 0.5)
            elif t < T_FAIL:
                k = ein(prog(t, T_PULL1 - 0.1, T_PULL1 + 0.12)); hL = lever_knob(t); hR = (MX + 40, D1 - 40)
                face = dict(EX['hopeful']); lean = 6; gaze = (0.6, 0.5)
            elif t < T_FRUST[0]:
                k = eout(prog(t, T_FAIL, T_FAIL + 0.2)); face = dict(EX['surprised']); lean = -6 * k
                hL = (top[0] - 70 * s, top[1] - 20 * s); hR = (top[0] + 70 * s, top[1] - 30 * s); gaze = (0.6, -0.4)
                sq = -0.06 * bump(t, T_FAIL, 0.25)
            elif t < T_FRUST[1]:
                G2 = geom(c, dict(x=x, hip=hip, slump=0)); hc = G2['hc']; R = G2['R']
                face = dict(EX['frustrated']); jig = 4 * math.sin(t * 22)
                hL = (hc[0] - R * 0.95 + jig, hc[1] - R * 0.3); hR = (hc[0] + R * 0.95 - jig, hc[1] - R * 0.3)
                htilt = 8 * math.sin(t * 9); lean = -4; gaze = (0.5, 0.5); S['look'] = 0.0
            elif t < T_TAP2 + 0.2:
                k = prog(t, T_FIX[0], T_FIX[1]); face = dict(EX['determined']); lean = 8; gaze = (0.7, 0.6)
                if t < T_FIX[0] + 0.2: hR = (lerp(top[0] + 50 * s, GEAR_FLOOR[0], prog(t, T_FIX[0] - 0.1, T_FIX[0] + 0.2)), lerp(top[1], GEAR_FLOOR[1] - 6, prog(t, T_FIX[0] - 0.1, T_FIX[0] + 0.2)))
                elif t < T_FIX[1]: kk = eio(prog(t, T_FIX[0] + 0.2, T_FIX[1])); hR = (lerp(GEAR_FLOOR[0], GEAR_C[0] + 4, kk), lerp(GEAR_FLOOR[1] - 6, GEAR_C[1] + 10, kk)); pR = 'gear'
                else:
                    kk = bump(t, T_TAP2 - 0.1, 0.25); hR = (GEAR_C[0] + 6, GEAR_C[1] - 30 * s * (1 - kk))
                hL = (MX - 50, D1 - 55)
            elif t < T_POP:
                hL = lever_knob(t); hR = (MX + 40, D1 - 40); lean = 5
                face = dict(EX['hopeful']) if t < T_PULL2 + 0.15 else dict(EX['wide']); gaze = (0.6, 0.4)
                if t > T_PULL2 + 0.25: hL = (lerp(lever_knob(t)[0], top[0] - 20 * s, prog(t, T_PULL2 + 0.25, T_PULL2 + 0.5)), lerp(lever_knob(t)[1], top[1] + 60 * s, prog(t, T_PULL2 + 0.25, T_PULL2 + 0.5)))
                face['sweat'] = 0.6
            else:
                k = eout(prog(t, T_POP, T_CATCH - 0.05)); hL = (top[0] - 30 * s, top[1] + 70 * s)
                hR = (lerp(MX + 40, CATCH[0], k), lerp(D1 - 40, CATCH[1], k))
                cp = machine_coin_pos(t)
                gaze = look_at(c, geom(c, dict(x=x, hip=hip))['hc'], cp) if cp else (0.3, -0.6)
                face = dict(EX['wide'])
                if t >= T_CATCH:
                    pR = 'coin'; S['cglow'] = 0.9 - 0.4 * prog(t, T_CATCH, T_CATCH + 1)
                    dy, sq2, air = jump_curve(t, T_CATCH + 0.05, s * 0.55); hip += dy; sq = sq2 * 0.8
                    face = dict(EX['joyful']); flare = math.exp(-((t - T_CATCH - 0.2) / 0.4) ** 2)
                    hR = (CATCH[0] + 4 * math.sin(t * 3), CATCH[1] + dy + 3 * math.sin(t * 2))
                    hL = (lerp(top[0] - 30 * s, top[0] - 75 * s, eout(prog(t, T_CATCH, T_CATCH + 0.3))), lerp(top[1] + 70 * s, top[1] - 60 * s, eout(prog(t, T_CATCH, T_CATCH + 0.3))))
                    if t > T_CATCH + 1.0:
                        face = dict(EX['smile']); gaze = (0.5, -0.6) if t < 22.6 else (0.0, 0.1); S['look'] = 0.0 if t > 22.6 else 0.3
                        hL = (lerp(top[0] - 75 * s, top[0] - 30 * s, eio(prog(t, T_CATCH + 1.0, T_CATCH + 1.5))), lerp(top[1] - 60 * s, top[1] + 75 * s, eio(prog(t, T_CATCH + 1.0, T_CATCH + 1.5))))
            S['ham'] = S.get('ham', 0)
    S.update(hip=hip, x=x, face=face, slump=slump, gaze=gaze, htilt=htilt, hL=hL, hR=hR, pL=pL, pR=pR, legs=legs, sq=sq,
             flare=flare, pulse=pulse, lean=lean + S.get('lean', 0))
    return S

def coin_gaze(t):
    cp = coin_pos(HERO_COIN, t); hc = head_c(CH['hero'], CH['hero']['seat'])
    if cp is None: return (0.5, -0.9)
    return look_at(CH['hero'], hc, cp, 1.2)

def boss_state(t):
    c = CH['boss']; s = c['s']; x = c['x']; hip = c['seat']; S = dict(x=x, hip=hip)
    face = dict(EX['smug']); slump = 0.0; gaze = (0.2, 0.3); htilt = 0.0; lean = -3
    G = geom(c, dict(x=x, hip=hip)); top = G['top']
    tap = 4 * s * math.sin(t * 9)
    hL = (top[0] - 8 * s, top[1] + 44 * s + tap); hR = (top[0] + 8 * s, top[1] + 44 * s - tap)
    S['hdy'] = 2 * math.sin(t * 1.7)
    if T_BTN - 0.5 < t < T_BTN + 0.5:
        k = bump(t, T_BTN - 0.5, 1.0); hR = (lerp(hR[0], BTN[0], k), lerp(hR[1], BTN[1] - 6 + 8 * bump(t, T_BTN - 0.06, 0.12), k)); lean = lerp(-3, 8, k)
        gaze = (0.6, 0.5)
    if 6.2 < t < T_GEY0:
        gaze = look_at(c, G['hc'], (GX, gift_y(t) or 900)); chk = bump(t, 8.0, 1.2)
        if chk > 0.2: face = dict(EX['laugh']); face['mo'] = 0.6; S['hdy'] = 4 * math.sin(t * 20) * chk
    if T_GEY0 <= t < T_NIGHT0:
        k = eout(prog(t, T_GEY0, T_GEY0 + 0.4)); face = dict(EX['laugh'])
        bounce = 6 * s * math.sin(t * 15)
        hL = (lerp(hL[0], top[0] - 70 * s, k), lerp(hL[1], top[1] - 110 * s + bounce, k)); hR = (lerp(hR[0], top[0] + 70 * s, k), lerp(hR[1], top[1] - 110 * s - bounce, k))
        htilt = 7 * math.sin(t * 6); S['hdy'] = 4 * math.sin(t * 15); lean = 3 * math.sin(t * 4)
    if t >= T_NIGHT0:
        k = eio(prog(t, T_NIGHT0, T_NIGHT0 + 1.2)); face = dict(EX['sleep']) if k > 0.5 else dict(EX['laugh'])
        hL = (lerp(top[0] - 70 * s, top[0] - 60 * s, k), lerp(top[1] - 110 * s, top[1] + 30 * s, k)); hR = (lerp(top[0] + 70 * s, top[0] + 60 * s, k), lerp(top[1] - 110 * s, top[1] + 30 * s, k))
        htilt = 14 * k + 2 * math.sin(t * 1.3); slump = 0.6 * k; S['hdy'] = 2 * math.sin(t * 1.5)
    S.update(face=face, slump=slump, gaze=gaze, htilt=htilt, hL=hL, hR=hR, lean=lean, legs='sit')
    return S

# ---------------- the tiny machine (on the hero's desk) ----------------
MX = CH['hero']['x'] + 108
GEAR_C = (MX - 6, D1 - 50)
LEVER_PIV = (MX - 52, D1 - 64)
LEVER_REST = (LEVER_PIV[0] - 22, LEVER_PIV[1] - 52)
LEVER_PULL = (LEVER_PIV[0] - 50, LEVER_PIV[1] + 10)
SPOUT_M = (MX + 32, D1 - 140)
CATCH = (MX - 40, D1 - 285)
GEAR_FLOOR = (MX + 92, D1 - 12)
TRAY = (MX + 92, D1 - 4)
BTN = (640, BD - 4)
MON_TOP = (CH['hero']['x'] + 132 * S1, D1 - 142 * S1)
def lever_knob(t):
    for tp in (T_PULL1, T_PULL2):
        if tp - 0.1 <= t < tp + 0.6:
            k = ein(prog(t, tp - 0.1, tp + 0.1)) * (1 - eio(prog(t, tp + 0.35, tp + 0.6)))
            return (lerp(LEVER_REST[0], LEVER_PULL[0], k), lerp(LEVER_REST[1], LEVER_PULL[1], k))
    return LEVER_REST
def gear_state(t):
    """→ (x, y, angle, attached?) or None"""
    if t < T_GEAR[1]: return None
    if t < T_FAIL: return GEAR_C[0], GEAR_C[1], (t - T_PULL1) * 600 if t > T_PULL1 else 0, True
    if t < T_FIX[0] + 0.2:
        u = t - T_FAIL
        if u < 0.55:
            p = u / 0.55; x = lerp(GEAR_C[0], GEAR_FLOOR[0], p); y = lerp(GEAR_C[1], GEAR_FLOOR[1], p) - 170 * math.sin(math.pi * p)
        else:
            q = u - 0.55; x = GEAR_FLOOR[0] + 6 * math.sin(q * 20) * math.exp(-4 * q); y = GEAR_FLOOR[1] - 30 * abs(math.sin(q * 9)) * math.exp(-5 * q)
        return x, y, u * 700, False
    if t < T_FIX[1]: return None          # in his hand
    run = prog(t, T_PULL2 + 0.1, T_PULL2 + 0.4)
    return GEAR_C[0], GEAR_C[1], (t - T_PULL2) * 520 * run if t > T_PULL2 else 0, True

def machine(cv, t):
    if t < T_BODY[0]: return
    ab = prog(t, T_BODY[0], T_BODY[1]); y_off = (1 - eout(ab)) * 140
    running = prog(t, T_PULL2 + 0.1, T_PULL2 + 0.35)
    rattle = (2.5 * math.sin(t * 70) * bump(t, T_PULL1 + 0.05, T_FAIL - T_PULL1)) + (1.6 * math.sin(t * 55) * running * (1 - prog(t, T_POP + 0.3, T_POP + 0.7)))
    cv.save(); cv.translate(rattle, y_off)
    sq = 0.08 * bump(t, T_BODY[1] - 0.05, 0.22) + 0.06 * sum(bump(t, ts, 0.16) for ts in T_TAPS)
    cv.translate(MX, D1); cv.scale(1 + sq, 1 - sq); cv.translate(-MX, -D1)
    if t > T_BODY[1]: radial(cv, MX, D1 - 60, 200, AMBER, 0.08 + 0.12 * running)
    body = skia.Rect(MX - 58, D1 - 102, MX + 58, D1 - 4)
    cv.drawRoundRect(body, 16, 16, fill(C(STEEL))); cv.drawRoundRect(body, 16, 16, stroke(C(STEEL_HI), 3.5))
    for k in range(3): cv.drawCircle(MX + 42, D1 - 82 + k * 13, 3, fill(C(STEEL_HI)))
    cv.drawRect(skia.Rect(MX + 20, D1 - 138, MX + 44, D1 - 100), fill(C(STEEL))); cv.drawRect(skia.Rect(MX + 20, D1 - 138, MX + 44, D1 - 100), stroke(C(STEEL_HI), 3))
    cv.drawRoundRect(skia.Rect(MX + 12, D1 - 148, MX + 52, D1 - 136), 4, 4, fill(C(STEEL_HI)))
    lit = running * (0.6 + 0.4 * math.sin(t * 10)) if t < T_POP else (0.7 + 0.2 * math.sin(t * 2.5) if t > T_POP else 0)
    cv.drawCircle(MX - 36, D1 - 112, 11, fill(C(0x6A5A3A if lit < 0.1 else AMBER)))
    if lit > 0: radial(cv, MX - 36, D1 - 112, 40, AMBER, 0.7 * lit)
    cv.drawCircle(MX - 36, D1 - 112, 11, stroke(C(STEEL_HI), 2.5))
    cv.restore()
    # lever (attached from T_LEVA)
    if t > T_LEVA[0]:
        k = eout(prog(t, T_LEVA[0], T_LEVA[1])); kn = lever_knob(t)
        cv.drawLine(*LEVER_PIV, lerp(LEVER_PIV[0], kn[0], k), lerp(LEVER_PIV[1], kn[1], k), stroke(C(STEEL_HI), 7))
        cv.drawCircle(*LEVER_PIV, 7, fill(C(STEEL_HI))); cv.drawCircle(lerp(LEVER_PIV[0], kn[0], k), lerp(LEVER_PIV[1], kn[1], k), 11, fill(C(0xE8E2D6)))
    g = gear_state(t)
    if g: gear(cv, g[0] + (rattle if g[3] else 0), g[1], 28, g[2])
    # smoke + sparks at the failure
    dt = t - T_FAIL
    if 0 <= dt < 1.4:
        for k in range(9):
            r = random.Random(k); a = math.radians(r.uniform(-150, -30)); sp = r.uniform(40, 110)
            px = MX + math.cos(a) * sp * dt * 1.4; py = D1 - 110 + math.sin(a) * sp * dt * 1.4 - 40 * dt
            rr = (18 + 30 * dt) * r.uniform(0.7, 1.2)
            cv.drawCircle(px, py, rr, fill(C(0x8A8F99, 0.55 * (1 - dt / 1.4)), blur=4))
    for ts in T_TAPS + [T_TAP2, T_FAIL]:
        dt = t - ts
        if 0 <= dt < 0.4:
            a = 1 - dt / 0.4; x0, y0 = (MX + 10, D1 - 104) if ts != T_FAIL else GEAR_C
            radial(cv, x0, y0, 55, AMBER, 0.5 * a)
            for k in range(8):
                r = random.Random(int(ts * 10) + k); vx, vy = r.uniform(-1, 1), r.uniform(0.3, 1)
                px, py = x0 + vx * 180 * dt, y0 - vy * 240 * dt + 600 * dt * dt
                cv.drawLine(px, py, px - vx * 12, py + vy * 12, stroke(C(0xFFE2A8, a), 3))
    # tray + extra coins
    if t > T_PULL2:
        cv.drawPath(poly([(TRAY[0] - 30, TRAY[1] - 16), (TRAY[0] - 22, TRAY[1]), (TRAY[0] + 22, TRAY[1]), (TRAY[0] + 30, TRAY[1] - 16)], False), stroke(C(STEEL_HI), 4))
    for i, tm in enumerate(T_MORE):
        if tm <= t < tm + 0.6:
            u = (t - tm) / 0.6; draw_coin(cv, lerp(SPOUT_M[0], TRAY[0], u), lerp(SPOUT_M[1], TRAY[1] - 14, u) - 110 * math.sin(math.pi * u), t, i, 13)
        elif t >= tm + 0.6:
            cv.drawOval(skia.Rect(TRAY[0] - 15, TRAY[1] - 16 - 7 * i, TRAY[0] + 15, TRAY[1] - 6 - 7 * i), fill(C(GOLD)))
            cv.drawOval(skia.Rect(TRAY[0] - 15, TRAY[1] - 16 - 7 * i, TRAY[0] + 15, TRAY[1] - 6 - 7 * i), stroke(C(GOLD_DK), 2))
    # steam puffs while running
    if T_PULL2 + 0.1 < t < T_POP + 0.5:
        for k in range(3):
            ph = ((t - T_PULL2) * 1.6 + k / 3) % 1
            cv.drawCircle(SPOUT_M[0] + 6 * math.sin(k + t * 3), SPOUT_M[1] - 10 - 70 * ph, 8 + 12 * ph, fill(C(0xC9CED8, 0.4 * (1 - ph)), blur=3))

def machine_coin_pos(t):
    if T_POP <= t < T_CATCH:
        u = prog(t, T_POP, T_CATCH)
        return (lerp(SPOUT_M[0], CATCH[0], u), lerp(SPOUT_M[1], CATCH[1] - 16, u) - 120 * math.sin(math.pi * u))
    return None

# ---------------- pile + cabin ----------------
_pr = random.Random(13)
PILE_COINS = [(_pr.uniform(-1, 1), _pr.uniform(0.02, 0.95), _pr.uniform(9, 14), _pr.random()) for _ in range(260)]
def pile(cv, t):
    h, base, cx = pile_geo(t); hw = 1.4 * h
    p = skia.Path(); first = True
    for i in range(121):
        x = cx - hw + 2 * hw * i / 120; y = pile_y(x, t) + (3 * math.sin(x * 0.13) if 0.08 < i / 120 < 0.92 else 0)
        p.moveTo(x, y) if first else p.lineTo(x, y); first = False
    p.lineTo(cx + hw, base); p.lineTo(cx - hw, base); p.close()
    g = skia.GradientShader.MakeLinear([(0, base - h), (0, base)], [C(0xFFD25A), C(0xC98A18)])
    radial(cv, cx, base - h * 0.4, hw * 1.1, AMBER, 0.18)
    cv.drawPath(p, skia.Paint(AntiAlias=True, Shader=g))
    cv.save(); cv.clipPath(p, doAntiAlias=True)
    for u, v, r, sh in PILE_COINS:
        x = cx + u * hw * 0.98; top = pile_y(x, t); y = base - v * (base - top) * 1.02 + 4
        col = GOLD_HI if sh > 0.8 else (0xE8A520 if sh > 0.4 else 0xF5BE3A)
        cv.drawOval(skia.Rect(x - r, y - r * 0.55, x + r, y + r * 0.55), fill(C(col))); cv.drawOval(skia.Rect(x - r, y - r * 0.55, x + r, y + r * 0.55), stroke(C(GOLD_DK, 0.8), 1.6))
    cv.restore(); cv.drawPath(p, stroke(C(0xFFE7A0, 0.7), 2.0))
    for k in range(5):
        ph = (t * 0.7 + k * 0.37) % 1.0; uu = (k * 0.41 + 0.1) % 1 * 1.6 - 0.8
        x = cx + uu * hw * 0.8; y = pile_y(x, t) + 16; a = math.sin(math.pi * ph) ** 4
        cv.drawLine(x - 10, y, x + 10, y, stroke(C(0xFFFFFF, a), 2.2)); cv.drawLine(x, y - 10, x, y + 10, stroke(C(0xFFFFFF, a), 2.2))

def geyser(cv, t):
    for t0, vx, vy, sp in GEYSER:
        dt = t - t0
        if dt < 0 or dt > 1.8: continue
        x = SPOUT[0] + vx * dt; y = SPOUT[1] + vy * dt + 900 * dt * dt
        if vy + 1800 * dt > 0 and y > pile_y(x, t) + 4: continue
        draw_coin(cv, x, y, t, sp, 12)


def cabin(cv, t, n):
    b = CH['boss']; bs = boss_state(t)
    def over():
        if t > 8.0 and t < T_GEY0 + 0.6:
            f = skia.Font(E.TF['semi'], 40); a = bump(t, 8.0, 1.4)
            for k, (dx, dy) in enumerate(((-70, -40), (60, -70))):
                cv.drawString('ha', b['x'] + dx + 6 * math.sin(t * 9 + k), 600 + dy - 30 * prog(t, 8.0, 9.4), f, fill(C(WHITE, 0.8 * a)))
        if t > T_NIGHT0 + 1.0:
            for k in range(3):
                ph = ((t - T_NIGHT0) * 0.5 + k / 3) % 1
                cv.drawString('z', b['x'] + 50 + 30 * ph + k * 4, 610 - 80 * ph, skia.Font(E.TF['semi'], 26 + 16 * ph), fill(C(WHITE, 0.8 * math.sin(math.pi * ph))))
    def pile_and_coins():
        pile(cv, t)
    def after():
        for k in COINS:
            if k.tx <= t < k.tx + ARC:
                cp = coin_pos(k, t)
                if cp: draw_coin(cv, cp[0], cp[1], t, k.spin, COIN_R_CAB, glow=0.9 if k.hl else 0)
        geyser(cv, t); over()
    draw_cabin(cv, t, b, bs, pile=pile_and_coins, over=after, arms_over_pile=(t >= T_GEY0), press=bump(t, T_BTN - 0.06, 0.15))

def tube(cv, t):
    def coins():
        for k in COINS:
            cp = coin_pos(k, t)
            if cp and cp[2] == 'tube': draw_coin(cv, cp[0], cp[1], t, k.spin, COIN_R, glow=1.0 if k.hl else 0)
    tube_structure(cv, coins)

def belt(cv, t, row, x0):
    belt_structure(cv, row, x0, Sx(t))
    for k in COINS:
        if k.row != row: continue
        cp = coin_pos(k, t)
        if cp and cp[2] in ('hop', 'belt'): draw_coin(cv, cp[0], cp[1], t, k.spin, COIN_R, glow=1.0 if k.hl else 0, a=1 - prog(t, 14.6, 15.3))

def desk_set(cv, nm, t, n):
    c = CH[nm]; k = c['key']
    if k == 'pip':
        on = 1 - prog(t, T_NIGHT0 + 0.8, T_NIGHT0 + 0.9)
        lift = 170 * c['s'] * eio(prog(t, T_MON[0], T_MON[1])); al = 1 - prog(t, T_MON[1] - 0.1, T_MON[1])
        desk_station(cv, c, t, on=on, lift=lift, mon_alpha=al, lamp_on=prog(t, T_LAMP, T_LAMP + 0.08))
    else:
        on = 1 - prog(t, dict(zip=14.9, urvi=14.75, barley=14.9)[k], dict(zip=15.0, urvi=14.85, barley=15.0)[k])
        desk_station(cv, c, t, on=on)

def chars_row(cv, names, t, n, states):
    draw_row(cv, [CH[nm] for nm in names], [states[nm] for nm in names], t, desk_fn=lambda c: desk_set(cv, [k for k in names if CH[k] is c][0], t, n),
             between=(lambda: machine(cv, t)) if 'hero' in names else None)

def scene(cv, t):
    n = night(t)
    backwall(cv, t, n)
    clock(cv, 92, 330, 50, t, spin=1080 * eio(prog(t, T_NIGHT0, T_NIGHT1)))
    cabin(cv, t, n)
    neon_sign(cv, t, n)
    states = {nm: worker_state(nm, t) for nm in ('A', 'B', 'C')}; states['hero'] = hero_state(t)
    cooler(cv, 70, FL2, 0.95, t)
    belt(cv, t, 2, screen_top(CH['A'])[0] + 10)
    chars_row(cv, ['A', 'B'], t, n, states)
    draw_gift(cv, t)
    belt(cv, t, 1, screen_top(CH['hero'])[0] + 10)
    floor_line(cv)
    chars_row(cv, ['hero', 'C'], t, n, states)
    front_props(cv, t)
    tube(cv, t)
    if n < 1: radial(cv, 540, 1200, 900, 0xFFD9A0, 0.06 * (1 - n))
    if n > 0: night_light(cv, n, prog(t, T_LAMP, T_LAMP + 0.08), CH['hero']['x'] + 40, D1 - 60, t)

# ---------------- captions ----------------
CAPS = [
    (0.0, 5.6, [[('Who gets rich', WHITE)], [('from your ', WHITE), ('work', AMBER), ('?', WHITE)]]),
    (11.25, 13.9, [[('He follows ', WHITE), ('his', AMBER), (' coin.', WHITE)]]),
    (16.35, 21.3, [[('That night, he', WHITE)], [('starts ', WHITE), ('small', AMBER), ('.', WHITE)]]),
]
def labels(cv, t):
    T.labels(cv, t, CAPS, END_WORDS, END_T0, WORD_DT, end_size=100, shade_h_end=640)

# ---------------- audio ----------------
def audio(a):
    """sound cues: synthesized clicks/clinks/claps + named sfx (your files or the built-in synth) + optional music 'build'"""
    n, tvec, play, SR = a.n, a.t, a.play, A.SR
    click, clink, clap = A.click, A.clink, A.clap
    clicks = [click(k) for k in range(12)]; clinks = [clink(k) for k in range(12)]; claps = [clap(k) for k in range(10)]
    r = random.Random(3)
    # typing: each worker keeps its own rhythm (taps between coin hops)
    for c in COINS:
        if 0 <= c.ts < DUR:
            fr = c.ts > T_FRENZY; g = 0.09 if fr else 0.14
            for j in range(1 if fr else 3):
                a.place(r.choice(clicks), c.ts - j * r.uniform(0.12, 0.25), g * r.uniform(0.5, 1.0))
            a.place(r.choice(clinks), c.ts + 0.05, 0.03 if fr else 0.05)
    last = -9
    for tl in LANDINGS:
        if 0 <= tl < DUR and tl - last > 0.1:
            a.place(r.choice(clinks), tl, 0.08 * r.uniform(0.6, 1.0)); last = tl
    for t0, *_ in GEYSER:
        if r.random() < 0.3: a.place(r.choice(clinks), t0 + 0.5, 0.045 * r.uniform(0.5, 1.0))
    # conveyor hum
    hum = 0.5 * np.sin(2 * np.pi * 58 * tvec) + 0.3 * np.sin(2 * np.pi * 116 * tvec)
    nz = np.convolve(np.random.default_rng(7).standard_normal(n), np.ones(60) / 60, 'same') * 3
    sp = np.interp(tvec, _TS, _V) / 1300
    a.sfx += (hum + nz) * 0.035 * np.clip(0.35 + sp, 0, 1.2) * (sp > 0.01)
    # boss button + the gift
    play('tap', T_BTN, 0.35); a.place(click(50), T_BTN, 0.3)
    play('whoosh', T_DROP0 + 0.35, 0.45); play('thud', T_DROP1 - 0.25, 0.3)
    for k in range(5): play('tap', T_SHAKE + 0.08 + k * 0.08, 0.18)
    play('thud', T_OPEN, 0.5); a.place(A.pop_snd(1), T_OPEN, 0.3); play('chime', T_OPEN + 0.02, 0.8)
    a.place(A.boing(), T_OPEN + 0.05, 0.22)
    for k in range(80):
        tk = r.uniform(T_OPEN + 0.15, T_SIT - 0.1); a.place(r.choice(claps), tk, 0.13 * r.uniform(0.5, 1.0))
    for nm, tj in JUMP.items():
        play('thud', tj + 0.6, 0.18); play('thud', tj + 1.07, 0.1)
    # geyser + boss laugh beat
    play('boom', T_GEY0 + 0.05, 0.45); play('whoosh', T_GEY0 - 0.2, 0.35)
    # realization
    play('whoosh', 10.95, 0.35)
    for p in PULSES:
        play('thud', p, 0.65); play('thud', p + 0.2, 0.4)
    play('boom', T_WIDE + 0.05, 0.35)
    play('whoosh', 12.05, 0.3); play('whoosh', 13.4, 0.3)
    a.place(clinks[4], HERO_COIN.tx + ARC, 0.18); play('chime', HERO_COIN.tx + ARC, 0.25)
    # night: clock time-lapse ticks, lamp click
    play('whoosh', T_NIGHT0, 0.3)
    for k in range(18): a.place(click(60 + k % 5), T_NIGHT0 + 0.1 + k * 0.08, 0.10)
    a.place(click(77), T_LAMP, 0.35); play('tap', T_LAMP, 0.15)
    # build
    play('thud', T_BODY[1], 0.3)
    for ts in T_TAPS: play('tap', ts, 0.7); a.place(clinks[(int(ts * 10)) % 12], ts + 0.01, 0.08)
    a.place(clinks[6], T_GEAR[1], 0.12); play('tap', T_LEVA[1], 0.3)
    a.place(click(88), T_PULL1, 0.4)
    a.place(A.rattle(T_FAIL - T_PULL1, 3), T_PULL1 + 0.05, 0.12)
    play('thud', T_FAIL, 0.7); a.place(A.pop_snd(9), T_FAIL, 0.35)
    for k, dt in enumerate((0.55, 0.72, 0.84)): play('tap', T_FAIL + dt, 0.35 - 0.08 * k); a.place(clinks[k], T_FAIL + dt, 0.07)
    a.place(clinks[8], T_FIX[1], 0.1); play('tap', T_TAP2, 0.55)
    a.place(click(89), T_PULL2, 0.4)
    a.place(A.whir(T_POP - T_PULL2, 120, 420), T_PULL2 + 0.05, 0.16)
    a.place(A.pop_snd(5), T_POP, 0.25); a.place(clinks[1], T_POP + 0.02, 0.14)
    play('chime', T_CATCH, 1.0); a.place(clinks[2], T_CATCH, 0.16); play('thud', T_CATCH + 0.62, 0.15)
    m2 = tvec > T_POP + 0.3
    a.sfx[m2] += 0.012 * np.sin(2 * np.pi * 110 * tvec[m2]) * np.clip((tvec[m2] - T_POP - 0.3) / 0.5, 0, 1)
    for tm in T_MORE: a.place(A.pop_snd(int(tm)), tm, 0.1); a.place(clinks[int(tm) % 12], tm + 0.6, 0.12)
    k = 0
    for line in END_WORDS:
        for w, hi in line:
            play('tap', END_T0 + k * WORD_DT, 0.5 if hi else 0.25); k += 1
    play('chime', END_T0 + (k - 1) * WORD_DT + 0.05, 0.35)
    # music: one optional track under everything (dips under the realization, swells at the first coin)
    mm = a.music_raw('build', 0.0)
    env = np.clip(tvec / 0.25, 0, 1) * np.clip((DUR - tvec) / 2.5, 0.3, 1)
    dip = 1 - 0.75 * np.clip((tvec - 11.0) / 0.3, 0, 1) * np.clip(1 - (tvec - 13.8) / 1.2, 0, 1)
    dip2 = 1 - 0.4 * np.clip((tvec - T_FAIL) / 0.1, 0, 1) * np.clip(1 - (tvec - T_FRUST[1]) / 0.6, 0, 1)
    swell = 1 + 0.35 * np.clip((tvec - T_CATCH) / 0.5, 0, 1)
    return mm * (env * dip * dip2 * swell)[:, None]
