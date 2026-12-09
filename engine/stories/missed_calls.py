"""Missed Calls (Office Cast): busywork steals time from the people you love; let a bot take the work.
Built on stickman.cast.office_cast (cast + set) and office_props (phone, photo frame, paper, helper bot, jackets, laptop).

Render:  python -m stickman render stories/missed_calls.py --out renders/
Music (optional): assets/music/reflection.*, build.*, glow.* ; sfx (optional): assets/sfx/*  (see the README files there)."""
import math, random, os
import numpy as np, skia
from stickman import engine as E, audio as A, text as T
from stickman.engine import W, H, C, fill, stroke, poly, radial, lerp, clamp, eio, eout, ein, prog, AMBER, WHITE, GREY, heartbeat
from stickman.cast import office_cast as oc, office_props as op
from stickman.cast.office_cast import (seat, geom, pose_state, draw_body, draw_arms, chair, desk, keyboard, monitor, desk_station, draw_cabin, backwall,
                         clock, neon_sign, cooler, floor_line, front_props, tube_structure, belt_structure, night_light, screen_top, plant,
                         F, EX, spring, bump, noise1, follow_through, anticipate, jump_curve, cheer_hands, type_hands, typing_rate,
                         D1, D2, FL1, FL2, BD, CAB, BELT1, TUBE_C, TUBE_TOP, SPOUT, lerp_col)
DUR = 31.8
BOT_LABEL = 'Helper Bot'          # the only text on the laptop screen: put your own tool's name here

CH = {k: seat(k) for k in ('pip', 'barley', 'zip', 'urvi', 'gilt')}
P = CH['pip']; PS = P['s']; PX = P['x']
LAP_X, LAP_S = 438, 0.85
TOWER_X, PHOTO_X, PHONE_X = 152, 236, 362
def ramp(t, a, b, f=eio): return f(prog(t, a, b))
def seq(t, keys, f=eio):
    """piecewise ease between (t, v) keys"""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1: return lerp(v0, v1, f(prog(t, t0, t1)))
    return keys[-1][1]

# ---------------- faces ----------------
GUILT = F(eye='tired', open=0.95, brow_y=1, brow_tilt=1.4, mouth='wavy', smile=-0.35, mw=0.7, sweat=0.6)
SAD = F(eye='tired', open=0.7, brow_y=3, brow_tilt=1.5, mouth='frown', smile=-0.65, mw=0.6)
SQUEEZE = F(eye='closed', brow_y=3, brow_tilt=1.5, mouth='frown', smile=-0.5, mw=0.6)
SOFT = F(eye='tired', open=0.85, brow_y=-1, brow_tilt=1.0, mouth='smile', smile=0.35, mw=0.6, blush=0.5)
SQUINT = F(eye='angry', open=0.42, brow_y=3, brow_tilt=-0.9, mouth='line', smile=-0.2, mw=0.6)
GROAN = F(eye='closed', brow_tilt=1.2, brow_y=3, mouth='wavy', smile=-0.5, mw=0.9, sweat=1.0)
POUT = F(eye='angry', open=0.75, brow_y=2, brow_tilt=-1.3, mouth='frown', smile=-0.8, mw=0.6, blush=0.3)
def gface(base, gl): d = dict(EX[base]) if isinstance(base, str) else dict(base); d['gl_dy'] = gl; return d

# ---------------- timeline ----------------
T_PUSH, T_SLIDE, T_SUCK, T_TUBE, T_BELT, T_FALL, T_LAND = 0.5, 0.75, 1.25, 1.45, 1.9, 2.55, 2.85
T_BUZZ1, T_PICK, T_DECLINE = 4.6, 5.2, 7.5
T_BUZZ2, T_MISSED, T_SLUMP = 8.7, 9.6, 9.9
T_PHOTO, T_GLINT, T_DETER = 10.6, 11.4, 13.45
T_LID, T_TYPE, T_LABEL, T_POP = 14.2, 14.7, 15.25, 15.5
T_TORN0, T_TORN1 = 16.2, 17.0
T_ZIPHIT, T_GASP_B, T_GASP_M, T_SHADES, T_PEEL = 17.7, 17.25, 17.4, 18.6, 20.25
T_STAND, T_JGRAB, T_JON, T_CALL, T_CONN, T_EAR, T_WALK0, T_WALK1 = 20.4, 20.75, 21.15, 21.85, 22.4, 22.95, 23.6, 25.4
T_WINK = 25.45
HOPS = [('barley', 25.85, 26.3), ('zip', 26.4, 26.85), ('urvi', 26.95, 27.4)]
LAND = {k: t1 for k, _, t1 in HOPS}
END_T0, WORD_DT = 27.95, 0.3
END_WORDS = [[('Automate', 0), ('the', 0), ('work.', 0)], [('Not', 0), ('your', 0), ('life.', 1)]]

# heartbeat clock: integrate the rate so the beat slows and recovers smoothly
def hb_rate(t): return seq(t, [(7.6, 1.0), (8.6, 0.55), (13.4, 0.5), (14.3, 0.95), (22.35, 1.0), (22.6, 1.4)])
def hb_dim(t): return seq(t, [(7.6, 0.0), (8.6, 0.75), (10.6, 0.88), (13.4, 0.85), (14.2, 0.35), (15.7, 0.08), (22.35, 0.0), (22.6, -0.65)])
_HT = np.arange(0, DUR + 1, 1 / 600); _HB = np.concatenate([[0], np.cumsum([hb_rate(v) for v in _HT[:-1]]) / 600])
def hb_t(t): return float(np.interp(t, _HT, _HB))
_bph = np.linspace(0, 1.05, 2000); BEAT_OFF = [0.0, 0.2]
def beat_times(t0, t1):
    out = []
    k = int(hb_t(t0) / 1.05) - 1
    while True:
        for off, g in ((0.0, 1.0), (0.2, 0.6)):
            tt = float(np.interp(k * 1.05 + off, _HB, _HT))
            if tt > t1: return out
            if tt >= t0: out.append((tt, g))
        k += 1

def n_sky(t): return seq(t, [(0, 0.55), (12, 0.85), (25, 0.9)])
def n_room(t): return seq(t, [(0, 0.45), (10.4, 0.5), (11.2, 0.78), (13.4, 0.78), (14.4, 0.5), (24, 0.45)])

# ---------------- camera ----------------
CAM = [(0.0, 540, 1000, 1.0), (0.35, 540, 1000, 1.0), (1.2, 600, 760, 1.35), (1.65, 780, 960, 1.15), (2.4, 420, 1300, 1.3),
       (2.95, 300, 1450, 1.5), (3.35, 540, 1270, 1.08), (4.4, 540, 1265, 1.1), (5.0, 330, 1460, 1.8), (5.9, 352, 1478, 2.9),
       (7.5, 352, 1478, 3.0), (7.95, 322, 1470, 2.3), (8.6, 330, 1470, 2.4), (9.05, 352, 1474, 2.75), (9.85, 350, 1474, 2.8),
       (10.35, 310, 1470, 2.0), (10.9, 305, 1475, 2.05), (12.8, 246, 1528, 4.0), (13.45, 248, 1526, 4.1), (14.0, 330, 1445, 1.9),
       (15.3, 380, 1440, 1.8), (15.95, 330, 1405, 1.55), (16.8, 320, 1390, 1.45), (17.5, 540, 1080, 1.0), (18.3, 540, 1080, 1.0),
       (18.95, 480, 690, 2.1), (19.6, 490, 700, 2.15), (20.2, 450, 1200, 1.15), (20.7, 300, 1420, 1.6), (21.75, 315, 1420, 1.62),
       (22.3, 345, 1440, 2.5), (22.9, 335, 1430, 2.45), (23.35, 300, 1400, 1.75), (24.3, 200, 1440, 1.4), (25.2, 330, 1360, 1.4),
       (25.5, 440, 1360, 1.6), (26.2, 620, 1240, 1.12), (27.2, 560, 1150, 1.05), (27.95, 600, 900, 1.2), (DUR, 600, 900, 1.2)]
def cam(t):
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(CAM, CAM[1:]):
        if t < t1:
            u = eio(prog(t, t0, t1)); z = math.exp(lerp(math.log(z0), math.log(z1), u))
            dr = (1 - prog(t, 27.0, 27.95)) * 2.0 / z
            return lerp(x0, x1, u) + dr * math.sin(t * 0.6), lerp(y0, y1, u) + dr * math.sin(t * 0.45 + 1), z
    return CAM[-1][1], CAM[-1][2], CAM[-1][3]

# ---------------- paper brick + Pip's tower ----------------
def brick(t):
    """→ (layer, x, base_y, h, w) for Gilt's stack on its way to Pip"""
    if t < T_SUCK:
        x = lerp(605, 812, ramp(t, T_SLIDE, T_SUCK, lambda u: eio(u) ** 0.8)); return 'cabin', x, BD - 6, 128, 92
    if t < T_TUBE:
        u = prog(t, T_SUCK, T_TUBE); return 'chute', lerp(812, 1035, ein(u)), 790, lerp(128, 46, eout(u)), lerp(92, 150, eout(u))
    if t < T_BELT:
        u = ein(prog(t, T_TUBE, T_BELT - 0.05)); return 'tube', TUBE_C, lerp(830, BELT1 - 2, u), 96, 48
    if t < T_FALL:
        u = eio(prog(t, T_BELT, T_FALL)); return 'front', lerp(TUBE_C - 30, TOWER_X + 6, u), BELT1, lerp(70, 62, u), lerp(70, 96, u)
    if t < T_LAND:
        u = ein(prog(t, T_FALL, T_LAND)); return 'front', lerp(TOWER_X + 6, TOWER_X, u), lerp(BELT1, D1 - 2, u), 84, 80
    return None

N_PLANES = 24
_pr = random.Random(5)
PLANES = []
for i in range(N_PLANES):
    ts = 16.75 + 3.15 * (i / (N_PLANES - 1)) ** 0.95 + _pr.uniform(-0.05, 0.05)
    PLANES.append(dict(ts=ts, a=_pr.uniform(0, 6.28), p1=(_pr.uniform(260, 700), _pr.uniform(880, 1420)), p2=(_pr.uniform(820, 1160), _pr.uniform(1420, 1640)),
                       lx=470 + _pr.uniform(-250, 250), loop=(i % 7 == 3), sc=_pr.uniform(1.15, 1.45), d=_pr.uniform(1.0, 1.25)))
def spawned(t): return sum(clamp((t - p['ts']) / 0.25) for p in PLANES)
def landed_n(t): return sum(1 for p in PLANES if t > p['ts'] + 1.75 * p['d'])

def tower_h(t):
    if t < T_LAND: return 0.0
    h = 62 + 190 * spring(prog(t, T_LAND, T_LAND + 1.1), 1.6, 4.5)
    return h * (1 - 0.93 * spawned(t) / N_PLANES)
def tower_wob(t):
    w = 5.5 * follow_through(t, T_LAND + 0.15, 1.4, 2.0) + 0.5 * math.sin(t * 1.4)
    w += 3.0 * bump(t, T_TORN0, T_TORN1 - T_TORN0 + 0.4) * math.sin(t * 17)
    return w
def tower_sq(t):
    u = t - T_LAND; return 0.0 if u < 0 else 0.22 * math.exp(-9 * u) * math.cos(14 * u)

def bez(p0, p1, p2, p3, u):
    a = (1 - u) ** 3; b = 3 * (1 - u) ** 2 * u; c = 3 * (1 - u) * u * u; d = u ** 3
    return (a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1])
def mound_h(t): return 10 + 3.6 * landed_n(t) + 4 * sum(clamp((t - p['ts'] - 1.75 * p['d']) / 0.2) - (1 if t > p['ts'] + 1.75 * p['d'] + 0.2 else 0) for p in PLANES)
def mound_y(x, t):
    h = mound_h(t); u = clamp(abs(x - 520) / 330); return BD - 4 - h * (0.5 + 0.5 * math.cos(math.pi * u))
def plane_at(p, t):
    """→ (layer, x, y, fold) or None"""
    u = (t - p['ts']) / p['d']
    if u < 0: return None
    top = (TOWER_X + 10 * math.cos(p['a']), D1 - max(40, tower_h(p['ts'])) - 10)
    if u < 0.22:
        k = u / 0.22; a = p['a'] + 6 * k
        return 'front', top[0] + 50 * k * math.cos(a), top[1] - 70 * eout(k) + 14 * math.sin(a), k
    a0 = (top[0] + 50 * math.cos(p['a'] + 6), top[1] - 70 + 14 * math.sin(p['a'] + 6))
    if u < 1.0:
        k = eio((u - 0.22) / 0.78) * 0.6 + 0.4 * ((u - 0.22) / 0.78)
        x, y = bez(a0, p['p1'], p['p2'], (TUBE_C, 1340), k)
        if p['loop']:
            r = 70 * math.sin(math.pi * k); x += r * math.sin(k * 2 * math.pi * 1.0); y += -r * (1 - math.cos(k * 2 * math.pi)) * 0.6
        return 'front', x, y, 1
    if u < 1.3:
        k = ein((u - 1.0) / 0.3) * 0.7 + 0.3 * (u - 1.0) / 0.3; return 'tube', TUBE_C, lerp(1340, TUBE_TOP, k), 1
    if u < 1.75:
        k = eout((u - 1.3) / 0.45); ly = mound_y(p['lx'], t) - 8
        q0, q1, q2 = (TUBE_C, TUBE_TOP), (lerp(p['lx'], 960, 0.3), TUBE_TOP - 70), (p['lx'], ly)
        x = (1 - k) ** 2 * q0[0] + 2 * (1 - k) * k * q1[0] + k * k * q2[0]; y = (1 - k) ** 2 * q0[1] + 2 * (1 - k) * k * q1[1] + k * k * q2[1]
        return ('tube' if x > CAB[2] - 4 else 'cabin'), x, y, 1
    return 'rest', p['lx'], mound_y(p['lx'], t) - 6, 1
def plane_ang(p, t, pos):
    if pos[0] == 'rest': return (p['a'] * 30) % 60 - 30
    q = plane_at(p, t + 0.012)
    if q is None or q[0] == 'rest': return -150
    return math.degrees(math.atan2(q[2] - pos[2], q[1] - pos[1]))
def draw_planes(cv, t, layer):
    for p in PLANES:
        pos = plane_at(p, t)
        if pos is None or (pos[0] != layer and not (layer == 'cabin' and pos[0] == 'rest')): continue
        _, x, y, fold = pos; ang = plane_ang(p, t, pos)
        if pos[0] == 'front' and fold >= 1:
            q = plane_at(p, t - 0.05)
            if q and q[0] == 'front': cv.drawLine(q[1], q[2], x, y, stroke(C(0xFFFFFF, 0.18), 3))
        op.draw_paper_plane(cv, x, y, ang, p['sc'] * (0.9 if pos[0] == 'rest' else 1), fold)

# ---------------- the helper bot ----------------
BOT_SC = 1.5
def mon_top(k):
    c = CH[k]; x, y = screen_top(c); return x + 4, y - 30 * BOT_SC * 0.9
HOME = (LAP_X - 20, 1335)
def bot(t):
    """→ dict(x, y, sc, spin, squash, wink, wave, glow, look) or None"""
    b = dict(x=HOME[0], y=HOME[1] + 8 * math.sin(t * 3.1), sc=BOT_SC, spin=0.0, squash=0.03 * math.sin(t * 6.2), wink=0.0, wave=0.0, glow=1.0, look=(0, 0))
    if t < T_POP: return None
    if t < T_POP + 0.5:
        u = prog(t, T_POP, T_POP + 0.5); src = (LAP_X - 8, D1 - 56 * LAP_S)
        b.update(x=lerp(src[0], HOME[0], eout(u)), y=lerp(src[1], HOME[1], eout(u)) - 40 * math.sin(math.pi * u), sc=BOT_SC * spring(u, 1.3, 4.0),
                 spin=2 * eout(u), squash=-0.2 * (1 - u)); return b
    if t < T_TORN0:
        b.update(wave=bump(t, T_POP + 0.5, 0.7), look=(-1, 0.2)); return b
    top = D1 - max(60, tower_h(t))
    if t < T_TORN1 + 0.3:
        u = prog(t, T_TORN0, T_TORN1); k = eio(prog(t, T_TORN0, T_TORN0 + 0.2))
        a = 2 * math.pi * 4.5 * eio(u); cy = lerp(D1 - 40, top - 30, u)
        tx, ty = TOWER_X + 92 * math.cos(a), cy + 22 * math.sin(a)
        if t > T_TORN1: k2 = eio(prog(t, T_TORN1, T_TORN1 + 0.3)); tx, ty = lerp(TOWER_X + 92, TOWER_X + 70, k2), lerp(top - 30, top - 80, k2)
        b.update(x=lerp(HOME[0], tx, k), y=lerp(HOME[1], ty, k), spin=6 * u, squash=0.0, look=(-1, 0)); b['trail'] = k * (1 - prog(t, T_TORN1, T_TORN1 + 0.3)); return b
    if t < 19.95:
        fl = sum(math.exp(-((t - p['ts']) / 0.07) ** 2) for p in PLANES)
        b.update(x=TOWER_X + 70 + 6 * math.sin(t * 2.3), y=top - 80 + 6 * math.sin(t * 3.7), spin=0.0, squash=-0.12 * fl, wave=min(1, fl * 1.5), look=(1, -0.3)); return b
    if t < 20.5:
        u = eio(prog(t, 19.95, 20.5)); b.update(x=lerp(TOWER_X + 70, HOME[0], u), y=lerp(top - 80, HOME[1], u) - 50 * math.sin(math.pi * u), spin=u); return b
    if t < HOPS[0][1]:
        lk = (-1, 0) if t > T_WALK0 else (-0.5, 0.3)
        b.update(look=lk, wave=bump(t, 24.0, 1.0), wink=1.0 if T_WINK < t < T_WINK + 0.4 else 0.0)
        return b
    pts = [(HOME[0], HOME[1])] + [mon_top(k) for k, _, _ in HOPS]
    for i, (k, t0, t1) in enumerate(HOPS):
        nxt = HOPS[i + 1][1] if i + 1 < len(HOPS) else 99
        if t < t1:
            u = prog(t, t0, t1); a, c = pts[i], pts[i + 1]
            b.update(x=lerp(a[0], c[0], eio(u)), y=lerp(a[1], c[1], u) - 190 * 4 * u * (1 - u), squash=-0.15 * math.sin(math.pi * u), spin=0.0 if i != 1 else u)
            if u < 0.08: b['squash'] = 0.2
            return b
        if t < nxt:
            u = t - t1; b.update(x=pts[i + 1][0], y=pts[i + 1][1] + 3 * math.sin(t * 3.1), squash=0.25 * math.exp(-8 * u) * math.cos(16 * u), look=(0, 0.4),
                                 wink=1.0 if (i == 2 and 0.5 < u < 0.85) else 0.0, wave=bump(t, t1 + 0.1, 0.5)); return b
    return b
def draw_bot(cv, t):
    b = bot(t)
    if not b: return
    if b.get('trail', 0) > 0:
        for k in range(1, 7):
            q = bot(t - k * 0.02)
            if q: radial(cv, q['x'], q['y'], 40, AMBER, 0.25 * b['trail'] * (1 - k / 7))
        for k in range(3):
            p = skia.Path(); r = 110 + k * 16; cy = b['y'] - 10 + k * 10
            p.addArc(skia.Rect(TOWER_X - r, cy - 24 - k * 4, TOWER_X + r, cy + 24 + k * 4), (t * 900 + k * 120) % 360, 200)
            cv.drawPath(p, stroke(C(0xFFE2A8, 0.4 * b['trail']), 3))
    op.draw_helper_bot(cv, b['x'], b['y'], b['sc'], t, b['spin'], b['wink'], b['glow'], b['squash'], b['look'], b['wave'])

def swirl_sheets(cv, t):
    k = bump(t, T_TORN0, T_TORN1 - T_TORN0 + 0.3)
    if k <= 0: return
    for i in range(8):
        a = t * 11 + i * 0.8; r = 70 + 30 * math.sin(i * 1.7); cy = D1 - 60 - (i * 23 + t * 140) % 220
        op.draw_sheet(cv, TOWER_X + r * math.cos(a), cy + 18 * math.sin(a), (a * 60) % 360, 0.8, k)
def zip_sheet_pos(t):
    if t < T_ZIPHIT - 0.4 or t > T_PEEL: return None
    u = prog(t, T_ZIPHIT - 0.4, T_ZIPHIT); hc = geom(CH['zip'], zip_state(t))['hc']
    if u < 1:
        x = lerp(TOWER_X + 30, hc[0], eio(u)); y = lerp(D1 - 200, hc[1], u) - 160 * math.sin(math.pi * u); return x, y, 540 * u, 0.9
    return hc[0], hc[1] + 4, 8 + 4 * math.sin(t * 3), 1.65

# ---------------- characters ----------------
def phone_keys(S, t, screen, buzz=0.0, glow=1.0, thumb=None, press=0.0, sc=1.0, ang=0.0):
    S.update(pR='phone', ph_screen=screen, ph_buzz=buzz, ph_glow=glow, ph_thumb=thumb, ph_press=press, ph_sc=sc, ph_ang=ang)
def buzz_env(t, t0, t1):
    if not (t0 <= t < t1): return 0.0
    u = (t - t0) % 0.7; return 1.0 if u < 0.42 else 0.0
HOLD = (PHONE_X + 10, 1506)
def pip_state(t):
    c = P; s = PS; S = pose_state(c, {}, t, 'tired')
    S['hb_t'] = hb_t(t); S['hb_dim'] = hb_dim(t)
    # scribbling paperwork
    scrib = (PX + 26 * s + 10 * s * math.sin(t * 8.3) + 5 * s * math.sin(t * 13.1), c['D'] - 6 * s - 3 * s * abs(math.sin(t * 11)))
    S['hR'] = scrib; S['hL'] = (PX - 34 * s, c['D'] - 4 * s); S['slump'] = 0.5; S['gaze'] = (0.1, 0.7)
    S['htilt'] = 2 * noise1(t * 0.7, 1)
    if t < T_LAND: S['face'] = dict(EX['tired'])
    elif t < T_BUZZ1:
        k = t - T_LAND; S['face'] = dict(EX['wide'] if k < 0.45 else EX['exhausted']); S['gaze'] = (-0.8, -0.6)
        S['hdy'] = -8 * math.exp(-6 * k); S['sq'] = -0.04 * math.exp(-8 * k); S['hR'] = (PX + 40 * s, c['D'] - 30 * s * math.exp(-4 * k))
        if k > 0.6: S['face'] = dict(EX['exhausted']); S['slump'] = 0.9; S['hdy'] = 6
    if T_BUZZ1 <= t < T_PICK:
        S['face'] = dict(EX['look'] if t < T_BUZZ1 + 0.35 else SOFT); S['gaze'] = (0.6, 0.8); S['slump'] = 0.6; S['hdx'] = 4
        S['hR'] = (lerp(scrib[0], PHONE_X - 30, ramp(t, T_BUZZ1 + 0.2, T_PICK)), c['D'] - 4 * s)
    flat = (PHONE_X, c['D'] - 4)
    if T_PICK <= t < 14.05:
        k1 = ramp(t, T_PICK, T_PICK + 0.25); k2 = ramp(t, T_PICK + 0.25, T_PICK + 0.6)
        hx = lerp(lerp(PHONE_X - 30, flat[0], k1), HOLD[0], k2); hy = lerp(flat[1] + 30, HOLD[1], eout(k2))
        if t > T_PICK + 0.25:
            scr, buzz, thumb, press = 'incoming', buzz_env(t, T_BUZZ1, T_DECLINE + 0.05), None, 0.0
            if t < T_DECLINE + 0.08:
                # thumb hovers on answer, wants to, glances at the pile, slides to decline, hesitates, presses
                tk = [(5.85, (0.3, 1.5)), (6.15, (0.5, 0.62)), (6.5, (0.46, 0.55)), (6.62, (0.5, 0.6)), (6.95, (0.35, 0.9)), (7.2, (-0.42, 0.7)),
                      (7.38, (-0.5, 0.62)), (7.5, (-0.5, 0.6))]
                if t > 5.85:
                    tx = seq(t, [(a, b[0]) for a, b in tk]); ty = seq(t, [(a, b[1]) for a, b in tk])
                    if 7.2 < t < 7.45: tx += 0.04 * math.sin(t * 40)
                    thumb = (tx, ty); press = 0.35 * bump(t, 6.4, 0.25) + bump(t, 7.42, 0.2)
            elif t < T_BUZZ2: scr = 'off'
            elif t < T_MISSED: scr, buzz = 'incoming', buzz_env(t, T_BUZZ2, T_MISSED)
            else: scr = 'missed'
            glow = 1.0 if scr != 'off' else 0.0
            if scr == 'off': glow = 0.0
            phone_keys(S, t, scr, buzz, glow, thumb, press)
        else: S['pR'] = None
        S['hR'] = (hx, hy)
        S['face'] = dict(SOFT); S['gaze'] = (0.55, 0.15); S['slump'] = 0.4; S['hdx'] = 3
        if 6.65 < t < 7.05: S['face'] = dict(GUILT); S['gaze'] = (-0.9, -0.5); S['hdx'] = -3   # glance at the pile
        elif 7.05 <= t < T_DECLINE + 0.1: S['face'] = dict(GUILT); S['gaze'] = (0.55, 0.2)
        elif T_DECLINE + 0.1 <= t < T_BUZZ2: S['face'] = dict(SAD); S['gaze'] = (0.4, 0.4); S['slump'] = lerp(0.4, 0.8, ramp(t, 7.6, 8.6)); S['hdy'] = 4 * ramp(t, 7.6, 8.6)
        elif T_BUZZ2 <= t < T_MISSED + 0.1: S['face'] = dict(SQUEEZE); S['gaze'] = (-0.5, 0.3); S['hdx'] = -4; S['htilt'] = -6; S['slump'] = 0.8
        elif t >= T_MISSED + 0.1:
            S['face'] = dict(SAD); S['gaze'] = (0.5, 0.6)
            k = ramp(t, T_SLUMP, T_SLUMP + 0.7); S['slump'] = lerp(0.8, 1.5, k); S['hdy'] = lerp(4, 16, k); S['lean'] = -3 * k
            S['hR'] = (lerp(HOLD[0], HOLD[0] + 6, k), lerp(HOLD[1], c['D'] - 6, k))
            S['hL'] = (lerp(PX - 34 * s, PX - 20 * s, k), lerp(c['D'] - 4 * s, c['D'] - 2 * s, k))
        if t >= T_PHOTO:
            S['gaze'] = (-0.75, 0.7); S['hdx'] = -5 * ramp(t, T_PHOTO, T_PHOTO + 0.6); S['htilt'] = -5
            S['face'] = dict(SAD if t < 12.3 else SOFT)
            kh = ramp(t, 11.85, 12.4) * (1 - ramp(t, 13.0, 13.45))
            S['hL'] = (lerp(PX - 20 * s, PHOTO_X + 36, kh), lerp(c['D'] - 2 * s, c['D'] - 78, kh))
        if t >= T_DETER:
            k = prog(t, T_DETER, T_DETER + 0.55); a = anticipate(k, 0.25, 0.15)
            S['slump'] = lerp(1.5, 0.0, clamp(a, -0.2, 1.1)); S['hdy'] = lerp(16, -6, clamp(a, 0, 1.0)) + 6 * follow_through(t, T_DETER + 0.55, 1.6, 4) * -1
            S['hdx'] = 0; S['lean'] = 0; S['htilt'] = 0
            S['face'] = dict(EX['determined']); S['gaze'] = (0.3, 0.2)
            kd = ramp(t, 13.8, 14.05); S['hR'] = (lerp(HOLD[0] + 6, flat[0], kd), lerp(c['D'] - 6, flat[1], kd))
            S['sq'] = -0.03 * bump(t, T_DETER + 0.2, 0.5)
    if t >= 14.05:
        S['face'] = dict(EX['determined']); S['gaze'] = (0.6, 0.35); S['slump'] = 0.25; S['pR'] = None
        lid = (LAP_X - 30, c['D'] - 100 * LAP_S)
        k = ramp(t, 14.05, T_LID); S['hR'] = (lerp(flat[0], LAP_X - 20, k), lerp(flat[1], c['D'] - 14, k))
        if t >= T_LID: kk = ramp(t, T_LID, T_TYPE - 0.05); S['hR'] = (LAP_X - 20, lerp(c['D'] - 14, lid[1], eout(kk)))
        if t >= T_TYPE:
            r = 4.2
            for side, key, ph in ((-1, 'hL', 0.0), (1, 'hR', 2.1)):
                w = max(0, math.sin(2 * math.pi * r * t + ph)); S[key] = (LAP_X - 22 + side * 26, c['D'] - 8 - 10 * w)
            S['gaze'] = (0.7, 0.4); S['lean'] = 3
    if t >= T_POP - 0.05:
        k = t - T_POP
        S['face'] = dict(EX['wide'] if k < 0.4 else (EX['joyful'] if k < 1.2 else EX['star']))
        S['lean'] = -6 * math.exp(-3 * max(0, k)) ; S['hdy'] = -6 * math.exp(-4 * max(0, k))
        b = bot(t)
        if b: S['gaze'] = op_gaze(geom(c, S)['hc'], (b['x'], b['y']))
        if t > T_TORN0 + 0.2: S['hL'] = (PX - 40 * s, c['D'] - 4 * s); S['hR'] = (PX + 40 * s, c['D'] - 4 * s)
        if 18.4 < t < 19.6: S['face'] = dict(EX['laugh']); S['hdy'] = -3 * abs(math.sin(t * 12))
        if t > 19.6: S['face'] = dict(EX['joyful'])
    if t >= T_STAND:
        k = prog(t, T_STAND, T_STAND + 0.35); a = anticipate(k, 0.3, 0.12)
        S['hip'] = lerp(c['seat'], c['stand'], clamp(a, -0.15, 1)); S['legs'] = 'stand' if k > 0.3 else 'sit'
        S['slump'] = 0.0; S['lean'] = 0; S['face'] = dict(EX['determined'] if t < T_CALL else EX['hopeful']); S['gaze'] = (-0.6, 0.0)
        G = geom(c, S)
        S['hR'] = (PX + 30 * s, S['hip'] - 10 * s); S['hL'] = (PX - 30 * s, S['hip'] - 10 * s)
        if T_JGRAB - 0.25 <= t < T_JON + 0.45:
            kr = ramp(t, T_JGRAB - 0.25, T_JGRAB); back = (PX - 62 * s, c['seat'] - 120 * s)
            if t < T_JGRAB: S['hL'] = (lerp(PX - 30 * s, back[0], kr), lerp(S['hip'] - 10 * s, back[1], kr))
            else:
                ks = ramp(t, T_JGRAB, T_JON); sw = (G['shL'][0] - 30 * s, G['shL'][1] - 40 * s)
                S['hL'] = (lerp(back[0], sw[0], ks), lerp(back[1], sw[1], ks) - 30 * s * math.sin(math.pi * ks)); S['pL'] = 'jacket_hold' if t < T_JON else None
                S['jacket_col'] = op.JACKETS['pip']
                if t >= T_JON: kp = ramp(t, T_JON, T_JON + 0.45); S['hL'] = (lerp(sw[0], PX - 30 * s, kp), lerp(sw[1], S['hip'] - 10 * s, kp)); S['hR'] = (lerp(G['shR'][0] + 20 * s, PX + 30 * s, kp), lerp(G['shR'][1] - 20 * s, S['hip'] - 10 * s, kp))
            S['gaze'] = (-0.8, 0.3) if t < T_JON else (0, 0.4)
        if t >= T_CALL - 0.25:
            kr = ramp(t, T_CALL - 0.25, T_CALL); hold2 = (PHONE_X + 14, 1478)
            S['hR'] = (lerp(PX + 30 * s, flat[0], kr) if t < T_CALL else lerp(flat[0], hold2[0], ramp(t, T_CALL, T_CALL + 0.3)),
                       lerp(S['hip'] - 10 * s, flat[1], kr) if t < T_CALL else lerp(flat[1], hold2[1], eout(ramp(t, T_CALL, T_CALL + 0.3))))
            if t >= T_CALL:
                scr = 'calling' if t < T_CONN else 'connected'
                thumb = (0.0, seq(t, [(T_CALL + 0.3, 1.4), (T_CALL + 0.45, 0.68), (T_CALL + 0.6, 1.6)])) if t < T_CALL + 0.6 else None
                phone_keys(S, t, scr, 0.0, 1.0, thumb, bump(t, T_CALL + 0.42, 0.18))
                S['gaze'] = (0.55, 0.3); S['face'] = dict(EX['hopeful'] if t < T_CONN else EX['joyful'])
                S['pulse'] = 0.55 * math.exp(-((t - T_CONN - 0.1) / 0.18) ** 2) + 0.3 * math.exp(-((t - T_CONN - 0.9) / 0.2) ** 2)
                S['flare'] = 0.25 * ramp(t, T_CONN, T_CONN + 0.4)
            if t >= T_EAR:
                G = geom(c, S); hc, R = G['hc'], G['R']; ke = ramp(t, T_EAR, T_EAR + 0.35)
                S['hR'] = (lerp(hold2[0], hc[0] + R * 0.95, ke), lerp(hold2[1], hc[1] + R * 0.75, ke)); S['ph_sc'] = lerp(1.0, 0.8, ke); S['ph_ang'] = 12 * ke
                S['face'] = dict(EX['laugh'] if t < 24.6 else EX['smile']); S['htilt'] = 9 * ke + 4 * math.sin(t * 9) * bump(t, T_EAR + 0.2, 1.0); S['gaze'] = (-0.3, 0)
                S['hdy'] = -4 * abs(math.sin(t * 11)) * bump(t, T_EAR + 0.2, 1.0)
    if t >= T_WALK0:
        u = prog(t, T_WALK0, T_WALK1); d = (lerp(0, 1, u) ** 1.15) * 520
        S['x'] = PX - d; S['legs'] = 'walk'; S['wph'] = d / (38 * s) ; bob = abs(math.sin(S['wph']))
        S['hip'] = c['stand'] - 14 * s * bob; S['sq'] = 0.04 * (1 - bob) - 0.02
        G = geom(c, S); hc, R = G['hc'], G['R']
        S['hR'] = (hc[0] + R * 0.95, hc[1] + R * 0.75); S['hL'] = (S['x'] - 28 * s + 20 * s * math.sin(S['wph']), S['hip'] - 16 * s)
        S['face'] = dict(EX['laugh'] if (t % 1.6) < 0.8 else EX['smile']); S['htilt'] = 9 + 4 * math.sin(t * 7)
    return S
def op_gaze(hc, tg):
    dx, dy = tg[0] - hc[0], tg[1] - hc[1]; d = math.hypot(dx, dy) + 1e-6; return (clamp(dx / d * 1.1), clamp(dy / d * 1.1))

def jacket_k(name, t):
    if name == 'pip': return ramp(t, T_JON, T_JON + 0.45, eout)
    t0 = dict(barley=27.35, zip=27.7, urvi=28.1)[name]; return ramp(t, t0, t0 + 0.35, eout)
WALK = dict(barley=(28.05, 29.55, 1300), zip=(28.35, 29.75, -170), urvi=(28.55, 29.85, 1260))

def worker_walk(name, c, S, t):
    t0, t1, x1 = WALK[name]
    if t < t0: return False
    s = c['s']; u = prog(t, t0, t1); d = (u ** 1.2) * (x1 - c['x'])
    S['x'] = c['x'] + d; S['legs'] = 'walk'; S['wph'] = abs(d) / (36 * s); bob = abs(math.sin(S['wph']))
    S['hip'] = c['stand'] - 10 * s * bob; S['face'] = dict(EX['joyful']); S['pL'] = None
    G = geom(c, S); sg = 1 if x1 > c['x'] else -1
    S['hL'] = (S['x'] - 26 * s + 18 * s * math.sin(S['wph']), S['hip'] - 12 * s); S['hR'] = (S['x'] + 26 * s - 18 * s * math.sin(S['wph']), S['hip'] - 12 * s)
    S['htilt'] = 5 * sg; return True
def cheer(name, c, S, t, t0):
    if t < t0 - 0.12: return False
    S2 = pose_state(c, 'cheer', t, 'star', t0); S.update({k: S2[k] for k in ('hip', 'legs', 'sq', 'hL', 'hR', 'htilt')}); S['pL'] = None; S['slump'] = 0
    S['face'] = dict(EX['star'] if t < t0 + 0.6 else EX['joyful'])
    if t < t0: S['face'] = dict(EX['surprised'])
    if t > t0 + 1.25:
        S['hip'] = c['stand']; S['legs'] = 'stand'; S['sq'] = 0; G = geom(c, S)
        S['hL'] = (G['shL'][0] - 14 * c['s'], G['shL'][1] + 90 * c['s']); S['hR'] = (G['shR'][0] + 14 * c['s'], G['shR'][1] + 90 * c['s'])
    return True

def barley_state(t):
    c = CH['barley']; s = c['s']
    S = pose_state(c, 'type', t, 'tired')
    if 3.2 <= t < 4.4:
        S = pose_state(c, 'sip', t, GROAN); k = bump(t, 3.2, 1.2); S['hdy'] = 8 * k; S['htilt'] = -8 * k; S['slump'] = 0.9; S['steam'] = 1.0
    if t >= T_GASP_B:
        k = t - T_GASP_B; G = geom(c, S); hc, R = G['hc'], G['R']
        S['face'] = dict(EX['surprised'] if k < 1.1 else EX['star']); S['lean'] = -5 * math.exp(-2 * k); S['slump'] = 0.2
        if k < 1.4: S['hR'] = (hc[0] + R * 0.85, hc[1] + R * 0.55); S['hdy'] = -6 * math.exp(-5 * k)
        S['gaze'] = (0.6, -0.8) if t < 18.4 else ((0.4, -0.9) if t < 20.3 else (-0.6, 0.1))
        if t > 20.4: S['face'] = dict(EX['joyful'])
    if cheer('barley', c, S, t, LAND['barley'] + 0.12):
        if worker_walk('barley', c, S, t): pass
    return S
def zip_state(t):
    c = CH['zip']; s = c['s']
    S = pose_state(c, 'type', t, 'exhausted')
    if 1.0 < t < 2.0: S['face'] = dict(EX['yawn']); S['hL'] = (c['x'] - 6 * s, c['D'] - 120 * s * bump(t, 1.0, 1.0)); S['hdy'] = -4 * bump(t, 1.0, 1.0)
    if 3.4 <= t < T_ZIPHIT:
        k = t - 3.4; drop = 1 - math.exp(-14 * k) * math.cos(18 * k) if k < 1 else 1
        S['hdy'] = 62 * clamp(drop, 0, 1.15); S['slump'] = 1.3; S['face'] = dict(EX['sleep']); S['lean'] = 4 * clamp(drop)
        S['hL'] = (c['x'] - 52 * s, c['D'] - 2 * s); S['hR'] = (c['x'] + 52 * s, c['D'] - 2 * s); S['sq'] = 0.06 * math.exp(-8 * k)
    if t >= T_ZIPHIT:
        k = t - T_ZIPHIT; G0 = geom(c, S)
        S['hdy'] = -14 * math.exp(-5 * k) * math.cos(9 * k); S['slump'] = 0.1; S['face'] = dict(EX['wide']); S['lean'] = -4 * math.exp(-3 * k)
        if k < 0.9: S['hL'] = (c['x'] - 70 * s, c['D'] - 150 * s + 20 * s * k); S['hR'] = (c['x'] + 70 * s, c['D'] - 150 * s + 20 * s * k)
        if T_PEEL - 0.3 <= t:
            G = geom(c, S); hc = G['hc']; kp = ramp(t, T_PEEL, T_PEEL + 0.35)
            S['hR'] = (lerp(hc[0] + 10 * s, hc[0] + 110 * s, kp), lerp(hc[1] + 10 * s, hc[1] + 60 * s, kp))
            if t >= T_PEEL: S['pR'] = 'sheet' if t < T_PEEL + 0.6 else None; S['sheet_ang'] = 20 * kp
            S['face'] = dict(EX['wide'] if t < T_PEEL + 0.5 else EX['star']); S['gaze'] = (0.7, -0.7)
    if cheer('zip', c, S, t, LAND['zip'] + 0.12): worker_walk('zip', c, S, t)
    return S
def urvi_state(t):
    c = CH['urvi']; s = c['s']
    S = pose_state(c, 'type', t, 'focused')
    if 3.5 <= t < 4.7:
        k = bump(t, 3.5, 1.2); S['face'] = dict(SQUINT); S['lean'] = -8 * k; S['hdx'] = -8 * k; S['gaze'] = (-0.8, 0.7); S['hdy'] = 4 * k
    if t >= T_GASP_M:
        k = t - T_GASP_M; G = geom(c, S); hc, R = G['hc'], G['R']
        S['face'] = dict(EX['surprised'] if k < 1.0 else EX['curious'] if k < 1.8 else EX['star']); S['lean'] = -4 * math.exp(-2 * k)
        if k < 1.2: S['hL'] = (hc[0] - R * 0.35, hc[1] + R * 0.95); S['hR'] = (hc[0] + R * 0.35, hc[1] + R * 0.95)
        S['gaze'] = (0.5, -0.9) if t < 20.3 else (-0.8, 0.5)
    if cheer('urvi', c, S, t, LAND['urvi'] + 0.12): worker_walk('urvi', c, S, t)
    return S
def gilt_state(t):
    c = CH['gilt']; s = c['s']; S = pose_state(c, {}, t, gface('smug', 0)); x = c['x']
    S['hR'] = (x + 90 * s, BD - 8); S['hL'] = (x - 90 * s, BD - 6); S['gaze'] = (0.4, 0.4)
    if T_PUSH <= t < 1.6:
        k = ramp(t, T_PUSH, T_SLIDE + 0.08); kb = ramp(t, 1.0, 1.6)
        S['hR'] = (lerp(lerp(x + 90 * s, 640, k), x + 90 * s, kb), BD - 26); S['lean'] = 7 * k * (1 - kb); S['gaze'] = (1, 0.2)
    if 1.6 <= t < 16.9:
        G = geom(c, S); hc, R = G['hc'], G['R']; k = ramp(t, 1.6, 2.0)
        S['lean'] = -5 * k; S['hL'] = (lerp(x - 90 * s, hc[0] - R * 1.0, k), lerp(BD - 6, hc[1] - R * 0.1, k)); S['hR'] = (lerp(x + 90 * s, hc[0] + R * 1.0, k), lerp(BD - 8, hc[1] - R * 0.1, k))
        if 3.2 < t < 4.4: S['face'] = gface('laugh', 0); S['hdy'] = -3 * abs(math.sin(t * 13))
    if t >= 16.9:
        S['face'] = gface('look', 0); S['gaze'] = (1, -0.3)
        if t >= T_SHADES:
            gl = 12 * spring(prog(t, T_SHADES, T_SHADES + 0.6), 1.8, 5)
            S['face'] = gface(F(eye='wide', brow_y=-10, mouth='o', mo=1.1), gl); S['gaze'] = (0.8, -0.6); S['hdy'] = -5 * bump(t, T_SHADES, 0.4)
        if t >= 20.3:
            S['face'] = gface(POUT, lerp(12, 8, ramp(t, 20.3, 20.8))); S['gaze'] = (-0.3, 0.2); S['htilt'] = -6
            G = geom(c, S); kc = ramp(t, 20.3, 20.8)
            S['hL'] = (lerp(x - 90 * s, G['top'][0] + 34 * s, kc), lerp(BD - 6, G['top'][1] + 52 * s, kc))
            S['hR'] = (lerp(x + 90 * s, G['top'][0] - 34 * s, kc), lerp(BD - 8, G['top'][1] + 58 * s, kc))
            S['hdy'] = 3 * math.sin(t * 1.3)
            if 25.8 < t < 28.6: S['gaze'] = (0.6, 0.9); S['face'] = gface(POUT, 8)       # watching them leave
            if t > 29.0: S['face'] = gface(F(eye='angry', open=0.7, brow_tilt=-1.3, brow_y=2, mouth='frown', smile=-0.9, mw=0.6, blush=0.5), 8); S['htilt'] = -9
    return S

# ---------------- set ----------------
def warm_horizon(cv, t):
    a = seq(t, [(0, 0.2), (12, 0.12), (23.6, 0.12), (25.5, 0.26)])
    g = skia.GradientShader.MakeLinear([(0, 420), (0, 880)], [C(0xFF8A4A, 0), C(0xFF8A4A, a)])
    cv.drawRect(skia.Rect(-200, 420, 1280, 880), skia.Paint(Shader=g))
def chute(cv):
    cv.drawRoundRect(skia.Rect(812, 742, TUBE_C + 22, 792), 10, 10, fill(C(0x2E313A))); cv.drawRoundRect(skia.Rect(812, 742, TUBE_C + 22, 792), 10, 10, stroke(C(oc.STEEL_HI, 0.5), 2))
    cv.drawPath(poly([(800, 732), (836, 742), (836, 792), (800, 802)]), fill(C(0x3A3E48)))
    for x in (870, 930): cv.drawRect(skia.Rect(x, 740, x + 8, 794), fill(C(0x5A606E)))
def mound(cv, t):
    h = mound_h(t)
    if h <= 11: return
    pth = skia.Path(); xs = np.linspace(190, 850, 40); pth.moveTo(190, BD + 4)
    for x in xs: pth.lineTo(x, mound_y(x, t))
    pth.lineTo(850, BD + 4); pth.close()
    cv.drawPath(pth, fill(C(0xE9E4D8))); cv.drawPath(pth, stroke(C(0xBDB7AA), 2))
    r = random.Random(3)
    for k in range(int(h * 1.2)):
        x = r.uniform(220, 820); y = lerp(mound_y(x, t), BD, r.uniform(0.1, 0.9))
        op.draw_paper_plane(cv, x, y, r.uniform(-40, 40), 0.9, 1, 0.8)
def cabin_pile(cv, t):
    b = brick(t)
    if b and b[0] == 'cabin': op.draw_paper_tower(cv, b[1], b[2], b[3], t, 0.6 * math.sin(t * 9) * ramp(t, T_SLIDE, T_SUCK), 0, seed=9, w=b[4])
    mound(cv, t); draw_planes(cv, t, 'cabin')

def pip_desk(cv, c, t):
    s = c['s']; D = c['D']
    desk(cv, c['x'], D, s, c['floor'])
    op.draw_sheet(cv, PX + 14 * s, D - 4, 86, 1.0); op.draw_sheet(cv, PX + 8 * s, D - 6, 94, 1.0)
    op.draw_laptop(cv, LAP_X, D, LAP_S, ramp(t, T_LID, T_TYPE - 0.05, eout), on=ramp(t, T_TYPE - 0.1, T_TYPE + 0.2),
                   label=BOT_LABEL if t >= T_LABEL else None, t=t, glow=bump(t, T_POP - 0.1, 0.9) + (0.4 if t > T_LABEL else 0), check=0)
    light = clamp(0.25 + ramp(t, T_PHOTO, T_GLINT + 0.3) - 0.6 * ramp(t, 13.6, 14.4))
    op.draw_photo_frame(cv, PHOTO_X, D - 2, 1.0, t, glint=prog(t, T_GLINT, T_GLINT + 1.0) if T_GLINT <= t < T_GLINT + 1.0 else -1, light=light)
    h = tower_h(t)
    if h > 0: op.draw_paper_tower(cv, TOWER_X, D - 2, h, t, tower_wob(t), tower_sq(t), seed=4, w=108)
    S = pip_state(t)
    if S.get('pR') != 'phone':
        on = (T_BUZZ1 <= t < T_PICK + 0.25)
        op.phone_flat(cv, PHONE_X, D - 2, 1.0, glow=1.0 if on else 0.0, buzz=buzz_env(t, T_BUZZ1, T_PICK + 0.25), t=t)
def worker_desk(cv, c, t, n):
    desk_station(cv, c, t, on=1 - 0.85 * n)
    k = c['key']
    if k == 'urvi':
        op.draw_paper_tower(cv, 664, c['D'] - 2, 64 + 4 * bump(t, 3.5, 0.6), t, 0.4 * math.sin(t), 0, seed=12, w=50)
    if k in LAND:
        kk = ramp(t, LAND[k], LAND[k] + 0.25)
        op.screen_check(cv, c['x'] + 132 * c['s'], c['D'], c['s'], kk)

def zzz(cv, t):
    if not (3.9 < t < T_ZIPHIT): return
    hc = geom(CH['zip'], zip_state(t))['hc']
    f = skia.Font(E.TF['semi'], 30)
    for k in range(3):
        ph = ((t - 3.9) * 0.6 + k / 3) % 1
        cv.drawString('z', hc[0] + 40 + 40 * ph, hc[1] - 30 - 70 * ph, f, fill(C(WHITE, 0.8 * math.sin(math.pi * ph))))

def draw_people_row(cv, names, t, desk_fn):
    cs = [CH[k] for k in names]; Ss = [STATES[k] for k in names]
    for c in cs:
        chair(cv, c, c['x'])
        if jacket_k(c['key'], t) <= 0 and not (c['key'] == 'pip' and t > T_JGRAB): op.draw_jacket_draped(cv, c)
    Gs = []
    for c, S in zip(cs, Ss):
        G = geom(c, S); Gs.append(G); draw_body(cv, c, S, G, t)
        jk = jacket_k(c['key'], t)
        if jk > 0: op.draw_jacket_worn(cv, c, G, k=jk)
    for c in cs: desk_fn(c)
    for c, S, G in zip(cs, Ss, Gs): draw_arms(cv, c, S, G, t)
STATES = {}
def scene(cv, t):
    STATES.update(pip=pip_state(t), barley=barley_state(t), zip=zip_state(t), urvi=urvi_state(t), gilt=gilt_state(t))
    n = n_room(t)
    backwall(cv, t, n_sky(t)); warm_horizon(cv, t)
    clock(cv, 92, 330, 50, t, spin=26 * t)
    draw_cabin(cv, t, CH['gilt'], STATES['gilt'], pile=lambda: cabin_pile(cv, t), arms_over_pile=True)
    neon_sign(cv, t, n); cooler(cv, 70, FL2, 0.95, t)
    draw_people_row(cv, ['zip', 'urvi'], t, lambda c: worker_desk(cv, c, t, n))
    zp = zip_sheet_pos(t)
    if zp and t >= T_ZIPHIT: op.draw_sheet(cv, zp[0], zp[1], zp[2], zp[3])
    zzz(cv, t)
    sc = ramp(t, T_BELT - 0.1, T_FALL) * 700
    belt_structure(cv, 1, 112, sc)
    floor_line(cv)
    draw_people_row(cv, ['pip', 'barley'], t, lambda c: pip_desk(cv, c, t) if c['key'] == 'pip' else worker_desk(cv, c, t, n))
    front_props(cv, t)
    chute(cv)
    def contents():
        b = brick(t)
        if b and b[0] == 'tube': op.draw_paper_tower(cv, b[1], b[2], b[3], t, 0, 0, seed=9, w=b[4])
        draw_planes(cv, t, 'tube')
    tube_structure(cv, contents)
    b = brick(t)
    if b and b[0] == 'chute':
        cv.save(); cv.clipRect(skia.Rect(780, 600, 836, 900)); op.draw_paper_tower(cv, b[1], b[2], b[3], t, 0, 0, seed=9, w=b[4]); cv.restore()
    night_light(cv, n, 1.0, PX + 40, D1 - 60, t)
    radial(cv, PX - 20, D1 - 40, 260, 0xFFD9A0, 0.06 + 0.06 * ramp(t, T_PHOTO, T_GLINT))
    if b and b[0] == 'front': op.draw_paper_tower(cv, b[1], b[2], b[3], t, 2 * math.sin(t * 20), 0, seed=9, w=b[4])
    swirl_sheets(cv, t)
    if zp and t < T_ZIPHIT: op.draw_sheet(cv, zp[0], zp[1], zp[2], zp[3])
    draw_planes(cv, t, 'front')
    draw_bot(cv, t)

# ---------------- captions ----------------
CAPS = [
    (0.0, 4.3, [[('How many ', WHITE), ('calls', AMBER), (' did', WHITE)], [('work make you miss?', WHITE)]]),
    (15.95, 19.7, [[('Let a bot take', WHITE)], [('the ', WHITE), ('work', AMBER), ('.', WHITE)]]),
]
def labels(cv, t):
    T.labels(cv, t, CAPS, END_WORDS, END_T0, WORD_DT, end_size=108, shade_h_end=560)

# ---------------- audio ----------------
def audio(a):
    """sound cues: code-made buzz/clicks/claps/flicks + named sfx (your files or the built-in synth) + optional music (reflection, build, glow)"""
    n, tvec, play, SR = a.n, a.t, a.play, A.SR
    click, clap, tone, noise, flick, buzz = A.click, A.clap, A.tone, A.noise, A.flick, A.buzz
    boing, pop_snd, whir = A.boing, A.pop_snd, A.whir
    r = random.Random(4)
    clicks = [click(k) for k in range(12)]; claps = [clap(k) for k in range(10)]
    # clock ticks in the quiet evening
    for k in range(9): a.place(clicks[k % 12], 0.15 + k * 0.5, 0.05)
    # the stack: push, slide, suck, tube, belt, thud
    play('tap', T_PUSH + 0.2, 0.25)
    a.place(noise(0.5, 20) * np.linspace(1, 0.3, int(0.5 * SR)), T_SLIDE, 0.05)
    play('whoosh', T_SUCK, 0.45); play('whoosh', T_TUBE + 0.1, 0.35)
    a.place(A.rattle(T_FALL - T_BELT, 2), T_BELT, 0.06)
    play('whoosh', T_FALL, 0.3); play('thud', T_LAND, 0.95); play('boom', T_LAND + 0.02, 0.35); a.place(boing(0.6), T_LAND + 0.08, 0.18)
    for k in range(6): a.place(flick(k), T_LAND + 0.05 + k * 0.04, 0.05)
    # reactions: groan (low wobble), faceplant thud, squint creak
    a.place(tone(140, 95, 0.7) * np.hanning(int(0.7 * SR)), 3.25, 0.12)
    play('thud', 3.47, 0.45); a.place(clicks[3], 3.47, 0.2)
    a.place(tone(900, 1300, 0.25) * np.hanning(int(0.25 * SR)), 3.6, 0.04)
    # phone buzz bursts
    for t0, t1 in ((T_BUZZ1, T_DECLINE + 0.05), (T_BUZZ2, T_MISSED)):
        tb = t0
        while tb < t1 - 0.05:
            a.place(buzz(min(0.42, t1 - tb)), tb, 0.13 if tb < T_PICK + 0.25 else 0.09); tb += 0.7
    a.place(clicks[7], T_DECLINE + 0.0, 0.35); a.place(tone(520, 300, 0.18, 0.08), T_DECLINE + 0.02, 0.08)
    a.place(tone(660, 660, 0.12, 0.06), T_MISSED, 0.08); a.place(tone(495, 495, 0.2, 0.09), T_MISSED + 0.14, 0.08)
    # heartbeat, tied to the dimming and the recovery
    for tb, g in beat_times(7.3, 14.6) + beat_times(21.9, 24.2):
        d = hb_dim(tb); gain = (0.55 if d >= 0 else 0.75) * (1 - 0.45 * max(0, d)) * g
        play('thud', tb, gain)
    # photo glint + quiet
    play('chime', T_GLINT + 0.3, 0.3)
    # determination, laptop
    play('whoosh', T_DETER + 0.1, 0.2); a.place(clicks[2], T_LID, 0.3); a.place(A.thump(90, 0.15), T_TYPE - 0.05, 0.12)
    for k in range(int((T_POP - T_TYPE) * 8.4)): a.place(r.choice(clicks), T_TYPE + k / 8.4 + r.uniform(-0.02, 0.02), 0.12 * r.uniform(0.6, 1))
    a.place(pop_snd(2), T_POP, 0.3); play('chime', T_POP + 0.05, 0.6); a.place(boing(0.5), T_POP + 0.12, 0.2)
    a.place(whir(0.5, 300, 900), T_POP, 0.07)
    # tornado
    w = noise(T_TORN1 - T_TORN0 + 0.4, 25); m = len(w); w *= np.sin(np.linspace(0, np.pi, m)) * (0.6 + 0.4 * np.sin(np.linspace(0, 40, m)))
    a.place(w, T_TORN0, 0.22); play('whoosh', T_TORN0, 0.4)
    for k in range(14): a.place(flick(k), T_TORN0 + k * 0.055, 0.07)
    # planes: fold flick + tiny whoosh each
    for p in PLANES:
        a.place(flick(int(p['ts'] * 100)), p['ts'], 0.08); a.place(tone(1500, 2300, 0.08, 0.03), p['ts'] + 0.05, 0.012)
        a.place(noise(0.25, 6, True) * np.hanning(int(0.25 * SR)), p['ts'] + 1.0 * p['d'], 0.035)
    # gasps (soft rising tones), zip slap, sunglasses slide whistle, zip peel
    a.place(tone(400, 700, 0.25) * np.hanning(int(0.25 * SR)), T_GASP_B, 0.05); a.place(tone(500, 850, 0.25) * np.hanning(int(0.25 * SR)), T_GASP_M, 0.045)
    a.place(flick(99), T_ZIPHIT, 0.35); play('tap', T_ZIPHIT, 0.4); a.place(boing(0.4), T_ZIPHIT + 0.05, 0.12)
    a.place(tone(1800, 500, 0.5) * np.hanning(int(0.5 * SR)), T_SHADES, 0.08)
    a.place(noise(0.25, 4, True) * np.linspace(1, 0, int(0.25 * SR)), T_PEEL, 0.08)
    # stand, jacket, call back
    play('whoosh', T_STAND, 0.15); play('whoosh', T_JGRAB + 0.1, 0.3); play('whoosh', T_JON, 0.25)
    a.place(clicks[5], T_CALL + 0.42, 0.25)
    for k in range(2): a.place(tone(440, 440, 0.35, 0.2, 0.1), T_CALL + 0.5 + k * 0.0, 0.03)
    play('chime', T_CONN, 0.8)
    # bouncy footsteps on the way out
    tw = T_WALK0
    while tw < T_WALK1:
        play('tap', tw, 0.22); u = (tw - T_WALK0) / (T_WALK1 - T_WALK0); tw += max(0.22, 0.36 - 0.12 * u)
    # wink + hops + cheers + jackets
    a.place(tone(1900, 2400, 0.18, 0.07), T_WINK, 0.1)
    for k, t0, t1 in HOPS:
        a.place(boing(0.45), t0, 0.16); play('tap', t1, 0.35); play('chime', t1 + 0.02, 0.25)
        for j in range(16): a.place(r.choice(claps), t1 + 0.25 + r.uniform(0, 1.1), 0.1 * r.uniform(0.5, 1))
    for nm in ('barley', 'zip', 'urvi'): play('whoosh', {'barley': 27.35, 'zip': 27.7, 'urvi': 28.1}[nm], 0.18)
    for nm, (t0, t1, x1) in WALK.items():
        tw = t0
        while tw < t1: play('tap', tw, 0.1); tw += 0.3
    k = 0
    for line in END_WORDS:
        for w_, hi in line: play('tap', END_T0 + k * WORD_DT, 0.5 if hi else 0.25); k += 1
    play('chime', END_T0 + (k - 1) * WORD_DT + 0.05, 0.4)
    # music: reflection (stillness under the photo) -> build (montage) -> glow (the call back); each optional
    mel = a.music('reflection', 5.0, 0.0, 15.75, 0.6, 0.7)
    quiet = 1 - 0.85 * np.clip((tvec - T_PHOTO) / 0.6, 0, 1) * np.clip(1 - (tvec - T_DETER) / 0.5, 0, 1)
    quiet *= 1 - 0.35 * np.clip((tvec - T_DECLINE) / 0.4, 0, 1) * np.clip(1 - (tvec - T_PHOTO) / 0.3, 0, 1)
    mel *= quiet[:, None]
    bld = a.music('build', 6.0, 15.35, 21.9, 0.5, 0.7)
    glw = a.music('glow', 6.0, 21.3, DUR, 0.6, 2.5)
    glw *= (1 + 0.25 * np.clip((tvec - T_CONN) / 0.4, 0, 1))[:, None]
    return mel * 1.0 + bld * 0.9 + glw * 0.9
