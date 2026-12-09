"""office_cast: the recurring cast + office set (pure Skia drawing, no story logic).

Characters: pip (hero, the only heart), barley, zip, urvi, gilt (the boss).  See README.md for the API.
Everything is drawn in world pixels (1080x1920 portrait canvas); place things with x / floor_y / scale and move the camera
with draw_office(cam=(cx, cy, zoom)) or your own cv.translate/scale."""
import math, random, os
import numpy as np, skia
from .. import engine as E
from ..engine import W, H, FPS, AMBER, WHITE, GREY, INK, C, clamp, lerp, prog, eio, eout, ein, stroke, fill, poly, radial, heartbeat, heart_path
GOLD, GOLD_DK, GOLD_HI = 0xFFC63A, 0xA8700C, 0xFFF0B8
HAIR, HAIR_RIM = 0x24242B, 0x55555F
WOOD, WOOD_HI, WOOD_FR, WOOD_DK = 0x8A6A4E, 0xB08A66, 0x4E3B2C, 0x3E2E22
STEEL, STEEL_HI = 0x3A404C, 0x9AA3B4
SWEAT = 0x7CCBFF
# ---------------- layout (world coords of the default office; the camera moves over it) ----------------
FL1, D1, S1 = 1840, 1580, 1.15        # front row floor / desk top / scale
FL2, D2, S2 = 1368, 1160, 0.92        # back row
CAB = (110, 440, 970, 880)            # boss glass cabin
BD, SB = 790, 0.95                    # boss desk top, boss scale
BELT1, BELT2 = 1272, 905
TUBE_X0, TUBE_X1, TUBE_C = 1006, 1064, 1035
TUBE_TOP = 600
SPOUT = (962, 612)
BTN = (640, BD - 4)                   # the boss's red button

# ---------------- helpers ----------------
def trk(keys, t, ease=eio):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t < t1:
            u = ease(prog(t, t0, t1))
            if a is None or b is None: return b if u > 0.5 else a
            if isinstance(a, tuple): return tuple(lerp(p, q, u) for p, q in zip(a, b))
            return lerp(a, b, u)
    return keys[-1][1]
def spring(u, f=2.2, d=5.0):
    return 1 - math.exp(-d * u) * math.cos(2 * math.pi * f * u) if u > 0 else 0.0
def bump(t, t0, dur):            # 0→1→0 smooth
    u = prog(t, t0, t0 + dur); return math.sin(math.pi * u) ** 2
def noise1(t, seed):
    return (math.sin(t * 1.7 + seed) + 0.6 * math.sin(t * 2.9 + seed * 2.1) + 0.3 * math.sin(t * 5.3 + seed * 0.7)) / 1.9
def rot(p, c, deg):
    a = math.radians(deg); dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + dx * math.cos(a) - dy * math.sin(a), c[1] + dx * math.sin(a) + dy * math.cos(a))

def wline(cv, pts, w, col=WHITE, a=1.0, glow=True):
    p = poly(pts, False)
    if glow: cv.drawPath(p, stroke(C(col, 0.16 * a), w * 2.1, blur=8))
    cv.drawPath(p, stroke(C(col, a), w))

# ---------------- faces ----------------
def F(eye='open', open=1.0, brow_y=0.0, brow_tilt=0.0, brow_r=0.0, mouth='smile', smile=0.15, mw=1.0, mo=0.6, blush=0.0, sweat=0.0):
    return dict(eye=eye, open=open, brow_y=brow_y, brow_tilt=brow_tilt, brow_r=brow_r, mouth=mouth, smile=smile, mw=mw, mo=mo, blush=blush, sweat=sweat)
EX = dict(
    neutral=F(),
    tired=F(eye='tired', brow_tilt=0.7, brow_y=2, mouth='wavy', smile=-0.2, mw=0.8),
    exhausted=F(eye='tired', brow_tilt=1.0, brow_y=3, mouth='frown', smile=-0.5, mw=0.7, sweat=1.0),
    yawn=F(eye='closed', brow_tilt=0.4, mouth='o', mo=1.6),
    sip=F(eye='closed', brow_tilt=-0.2, mouth='smile', smile=0.3, mw=0.6),
    focused=F(eye='angry', open=0.8, brow_tilt=-0.6, mouth='line', smile=-0.05, mw=0.7),
    look=F(eye='open', open=1.1, brow_y=-3, brow_tilt=0.2, mouth='smile', smile=0.0, mw=0.6),
    curious=F(eye='open', open=1.2, brow_y=-6, mouth='o', mo=0.6),
    star=F(eye='star', brow_y=-7, mouth='grin', mo=1.0, mw=1.1, blush=0.6),
    joyful=F(eye='happy', brow_y=-5, mouth='grin', mo=1.0, mw=1.15, blush=0.8),
    smug=F(eye='open', brow_y=-1, brow_tilt=-0.3, brow_r=-5, mouth='smirk', mw=1.0),
    laugh=F(eye='happy', brow_y=-6, brow_r=-2, mouth='grin', mo=1.2, mw=1.2),
    wide=F(eye='wide', brow_y=-9, brow_tilt=0.3, mouth='o', mo=0.55),
    determined=F(eye='angry', open=0.95, brow_y=1, brow_tilt=-1.1, mouth='line', smile=-0.1, mw=0.75),
    frustrated=F(eye='angry', open=0.85, brow_y=2, brow_tilt=-1.5, mouth='grit', sweat=1.0, blush=0.0),
    hopeful=F(eye='open', open=1.1, brow_y=-4, brow_tilt=0.5, mouth='smile', smile=0.45, mw=0.8),
    surprised=F(eye='wide', brow_y=-10, mouth='o', mo=1.0),
    sleep=F(eye='closed', brow_tilt=0.2, mouth='o', mo=0.4),
    smile=F(eye='open', open=1.0, brow_y=-3, mouth='smile', smile=0.8, mw=1.0, blush=0.4),
)

def star_path(cx, cy, r, rot_deg=0.0, inner=0.45):
    p = skia.Path()
    for i in range(10):
        a = math.radians(rot_deg - 90 + i * 36); rr = r if i % 2 == 0 else r * inner
        q = (cx + rr * math.cos(a), cy + rr * math.sin(a)); p.moveTo(*q) if i == 0 else p.lineTo(*q)
    p.close(); return p

def drop_path(x, y, r):
    p = skia.Path(); p.moveTo(x, y - r * 1.9)
    p.cubicTo(x + r * 0.4, y - r * 1.1, x + r, y - r * 0.5, x + r, y)
    p.arcTo(skia.Rect(x - r, y - r, x + r, y + r), 0, 180, False)
    p.cubicTo(x - r, y - r * 0.5, x - r * 0.4, y - r * 1.1, x, y - r * 1.9); p.close(); return p

def blink(t, ph):
    u = (t + ph) % 3.9
    return 1 - math.exp(-((u - 0.1) / 0.055) ** 2)

def draw_hair(cv, style, u):
    hp = fill(C(HAIR)); rim = stroke(C(HAIR_RIM), 1.6 * u)
    head = skia.Path(); head.addCircle(0, 0, 51 * u)
    def cap(y0, wav=4.0, side=0.0):
        p = skia.Path(); p.moveTo(-60 * u, -70 * u)
        for i in range(25):
            x = -55 * u + i * 110 * u / 24
            p.lineTo(x, (y0 + wav * math.sin(i * 1.3) + side * (x / u) / 50) * u)
        p.lineTo(60 * u, -70 * u); p.close()
        return skia.Op(p, head, skia.PathOp.kIntersect_PathOp)
    if style == 'hero':
        c = cap(-24, 3.0, 8)
        cv.drawPath(c, hp); cv.drawPath(c, rim)
        t = skia.Path(); t.moveTo(-6 * u, -48 * u); t.cubicTo(-2 * u, -66 * u, 14 * u, -72 * u, 22 * u, -62 * u)
        t.cubicTo(12 * u, -64 * u, 6 * u, -58 * u, 6 * u, -48 * u); t.close()
        cv.drawPath(t, hp); cv.drawPath(t, rim)
    elif style == 'spiky':
        for k, (a, L) in enumerate([(-160, 16), (-138, 22), (-115, 26), (-90, 24), (-66, 26), (-42, 20), (-20, 15)]):
            q = math.radians(a); q1, q2 = math.radians(a - 11), math.radians(a + 11)
            sp = poly([(46 * u * math.cos(q1), 46 * u * math.sin(q1)), ((50 + L) * u * math.cos(q), (50 + L) * u * math.sin(q)),
                       (46 * u * math.cos(q2), 46 * u * math.sin(q2))])
            cv.drawPath(sp, hp); cv.drawPath(sp, rim)
        c = cap(-22, 5.0); cv.drawPath(c, hp); cv.drawPath(c, rim)
    elif style == 'bun':
        cv.drawCircle(8 * u, -56 * u, 18 * u, hp); cv.drawCircle(8 * u, -56 * u, 18 * u, rim)
        c = cap(-14, 2.0, -18); cv.drawPath(c, hp); cv.drawPath(c, rim)
        cv.drawRoundRect(skia.Rect(-4 * u, -46 * u, 20 * u, -38 * u), 3 * u, 3 * u, fill(C(0xFF8FB0)))
    elif style == 'slick':
        c = cap(-27, 1.0, 6); cv.drawPath(c, hp); cv.drawPath(c, rim)
        cv.drawLine(-14 * u, -46 * u, -6 * u, -30 * u, stroke(C(0x6A6A75), 2 * u))
        cv.drawLine(10 * u, -44 * u, 26 * u, -36 * u, stroke(C(0x8A8A95, 0.7), 2.5 * u))
    elif style == 'bald':
        for s in (-1, 1):
            cv.drawOval(skia.Rect(s * 50 * u - 7 * u, -16 * u, s * 50 * u + 7 * u, 6 * u), hp)

def draw_face(cv, F_, u, t, ph, gaze=(0, 0), look=0.0, glasses=None, beard=False):
    ink = C(INK); lx = look * 7 * u; b = blink(t, ph)
    gx, gy = gaze[0] * 3.2 * u, gaze[1] * 3.2 * u
    if beard:
        cv.save(); hc = skia.Path(); hc.addCircle(0, 0, 51 * u); cv.clipPath(hc, doAntiAlias=True)
        bp = skia.Path(); bp.moveTo(-60 * u, 4 * u); bp.quadTo(0, 16 * u, 60 * u, 4 * u); bp.lineTo(60 * u, 60 * u); bp.lineTo(-60 * u, 60 * u); bp.close()
        cv.drawPath(bp, fill(C(HAIR))); cv.restore()
        cv.drawOval(skia.Rect(lx - 15 * u, 13 * u, lx + 15 * u, 33 * u), fill(C(WHITE)))
    eye = F_['eye']
    for s in (-1, 1):
        ex = lx + s * 16 * u; ey = -3 * u
        if glasses == 'sun' and F_.get('gl_dy', 0) < 6:
            pass
        elif eye in ('open', 'tired', 'angry'):
            h = 13 * u * F_['open'] * b; w = 9 * u
            if h < 2 * u: cv.drawLine(ex - 4 * u, ey, ex + 4 * u, ey, stroke(ink, 2.6 * u))
            else:
                cv.drawOval(skia.Rect(ex - w / 2 + gx, ey - h / 2 + gy, ex + w / 2 + gx, ey + h / 2 + gy), fill(ink))
                cv.drawCircle(ex + gx + 1.6 * u, ey + gy - h * 0.22, 1.5 * u, fill(C(0xFFFFFF, 0.9)))
                if eye == 'tired':
                    cv.drawRect(skia.Rect(ex - 7 * u, ey - 10 * u, ex + 7 * u, ey + 0.5 * u), fill(C(WHITE)))
                    cv.drawLine(ex - s * 6 * u, ey - 0.5 * u, ex + s * 6 * u, ey + 1.5 * u, stroke(ink, 2.6 * u))
                    p = skia.Path(); p.moveTo(ex - 5 * u, ey + 9 * u); p.quadTo(ex, ey + 12 * u, ex + 5 * u, ey + 9 * u)
                    cv.drawPath(p, stroke(C(0x9A968E), 1.8 * u))
                if eye == 'angry':
                    lid = poly([(ex - s * 7 * u, ey - 1 * u), (ex + s * 7 * u, ey - 8 * u), (ex + s * 7 * u, ey - 12 * u), (ex - s * 7 * u, ey - 12 * u)])
                    cv.drawPath(lid, fill(C(WHITE)))
                    cv.drawLine(ex - s * 6 * u, ey - 1.5 * u, ex + s * 6 * u, ey - 7 * u, stroke(ink, 2.8 * u))
        elif eye == 'wide':
            r = 11.5 * u
            cv.drawCircle(ex, ey, r, fill(C(0xFFFFFF))); cv.drawCircle(ex, ey, r, stroke(ink, 2.4 * u))
            pr = 4.2 * u * (0.85 + 0.15 * b)
            cv.drawCircle(ex + gx * 1.4, ey + gy * 1.4, pr, fill(ink)); cv.drawCircle(ex + gx * 1.4 + 1.2 * u, ey + gy * 1.4 - 1.4 * u, 1.2 * u, fill(C(0xFFFFFF)))
        elif eye == 'star':
            r = 14 * u * (1 + 0.12 * math.sin(t * 14 + s))
            p = star_path(ex, ey, r, t * 40 * s)
            cv.drawPath(p, fill(C(AMBER, 0.45), blur=6 * u)); cv.drawPath(p, fill(C(GOLD))); cv.drawPath(p, stroke(ink, 2.0 * u))
        elif eye == 'happy':
            p = skia.Path(); p.moveTo(ex - 7 * u, ey + 3 * u); p.quadTo(ex, ey - 8 * u, ex + 7 * u, ey + 3 * u)
            cv.drawPath(p, stroke(ink, 3.2 * u))
        elif eye == 'closed':
            p = skia.Path(); p.moveTo(ex - 7 * u, ey); p.quadTo(ex, ey + 5 * u, ex + 7 * u, ey)
            cv.drawPath(p, stroke(ink, 2.8 * u))
        # brows
        by = -19 * u + F_['brow_y'] * u + (F_['brow_r'] * u if s > 0 else 0)
        bt = F_['brow_tilt']; inner, outer = ex - s * 5 * u, ex + s * 7 * u
        if glasses == 'sun': by -= 4 * u
        cv.drawLine(inner, by - bt * 4 * u, outer, by + bt * 2 * u, stroke(ink, 3.2 * u))
    if glasses == 'round':
        for s in (-1, 1): cv.drawCircle(lx + s * 16 * u, -3 * u, 12.5 * u, stroke(ink, 2.6 * u))
        cv.drawLine(lx - 4 * u, -4 * u, lx + 4 * u, -4 * u, stroke(ink, 2.4 * u))
    elif glasses == 'square':
        for s in (-1, 1): cv.drawRoundRect(skia.Rect(lx + s * 16 * u - 12 * u, -12 * u, lx + s * 16 * u + 12 * u, 6 * u), 4 * u, 4 * u, stroke(ink, 2.6 * u))
        cv.drawLine(lx - 4 * u, -5 * u, lx + 4 * u, -5 * u, stroke(ink, 2.4 * u))
    elif glasses == 'sun':
        cv.save(); cv.translate(0, F_.get('gl_dy', 0) * u)
        for s in (-1, 1):
            r = skia.Rect(lx + s * 17 * u - 15 * u, -13 * u, lx + s * 17 * u + 15 * u, 7 * u)
            cv.drawRoundRect(r, 7 * u, 7 * u, fill(C(0x0B0C10))); cv.drawRoundRect(r, 7 * u, 7 * u, stroke(C(0x3A3D47), 1.6 * u))
            cv.drawLine(lx + s * 17 * u - 8 * u, -8 * u, lx + s * 17 * u - 2 * u, -11 * u, stroke(C(0xFFFFFF, 0.75), 2.2 * u))
        cv.drawLine(lx - 3 * u, -6 * u, lx + 3 * u, -6 * u, stroke(C(0x0B0C10), 3 * u))
        cv.restore()
    # mouth
    mx, my = lx * 1.1, 22 * u; m = F_['mouth']; mw = 10 * u * F_['mw']
    if m == 'smile' or m == 'frown' or m == 'line':
        p = skia.Path(); p.moveTo(mx - mw, my); p.quadTo(mx, my + F_['smile'] * 12 * u, mx + mw, my); cv.drawPath(p, stroke(ink, 2.9 * u))
    elif m == 'wavy':
        p = skia.Path(); p.moveTo(mx - mw, my)
        for i in range(1, 9): p.lineTo(mx - mw + 2 * mw * i / 8, my + 1.6 * u * math.sin(i * 1.6) - F_['smile'] * 2 * u)
        cv.drawPath(p, stroke(ink, 2.6 * u))
    elif m == 'grin':
        w_ = 15 * u * F_['mw']; d = 16 * u * F_['mo']
        p = skia.Path(); p.moveTo(mx - w_, my - 3 * u); p.lineTo(mx + w_, my - 3 * u)
        p.cubicTo(mx + w_ * 0.95, my + d * 1.2, mx - w_ * 0.95, my + d * 1.2, mx - w_, my - 3 * u); p.close()
        cv.drawPath(p, fill(ink)); cv.save(); cv.clipPath(p, doAntiAlias=True)
        cv.drawCircle(mx, my + d * 1.05, w_ * 0.6, fill(C(0xFF6F86)))
        cv.drawRect(skia.Rect(mx - w_, my - 4 * u, mx + w_, my + 1.2 * u), fill(C(0xFFFFFF))); cv.restore()
    elif m == 'o':
        rx, ry = 6.5 * u * (0.7 + 0.3 * F_['mo']), 8 * u * F_['mo']
        cv.drawOval(skia.Rect(mx - rx, my - ry * 0.6, mx + rx, my + ry * 1.2), fill(ink))
    elif m == 'grit':
        r = skia.Rect(mx - 14 * u, my - 6 * u, mx + 14 * u, my + 8 * u)
        cv.drawRoundRect(r, 5 * u, 5 * u, fill(C(0xFFFFFF))); cv.drawRoundRect(r, 5 * u, 5 * u, stroke(ink, 2.6 * u))
        cv.drawLine(mx - 13 * u, my + 1 * u, mx + 13 * u, my + 1 * u, stroke(ink, 1.8 * u))
        for k in (-7, 0, 7): cv.drawLine(mx + k * u, my - 5 * u, mx + k * u, my + 7 * u, stroke(ink, 1.6 * u))
    elif m == 'smirk':
        p = skia.Path(); p.moveTo(mx - 13 * u, my + 1 * u); p.quadTo(mx + 2 * u, my + 9 * u, mx + 15 * u, my - 6 * u)
        cv.drawPath(p, stroke(ink, 3.0 * u)); cv.drawLine(mx + 15 * u, my - 6 * u, mx + 18 * u, my - 3 * u, stroke(ink, 2.4 * u))
    if F_['blush'] > 0:
        for s in (-1, 1): cv.drawOval(skia.Rect(lx + s * 28 * u - 7 * u, 8 * u, lx + s * 28 * u + 7 * u, 15 * u), fill(C(0xFF8C9A, 0.55 * F_['blush']), blur=2 * u))
    if F_['sweat'] > 0:
        for k in range(2):
            ph2 = (t * 0.9 + k * 0.5 + ph) % 1.0
            x = (40 + 6 * k) * u * (1 if k == 0 else -1); y = (-30 + 46 * ph2) * u
            a = F_['sweat'] * math.sin(math.pi * ph2)
            p = drop_path(x, y, 5 * u); cv.drawPath(p, fill(C(SWEAT, a))); cv.drawPath(p, stroke(C(0x2E7FB8, a), 1.4 * u))


# ---------------- the cast (defined once) ----------------
CAST = dict(
    pip=dict(name='Pip', tag="the heart of the office: curious, stubborn, quietly building",
             spec=dict(torso=118, R=58, lw=11, sw=9, body='stick', hair='hero', ph=0.3, hero=True, ua=60, fa=58)),
    barley=dict(name='Barley', tag="round, bearded, runs on coffee; the cheerful one",
                spec=dict(torso=108, R=56, lw=11, sw=22, body='round', belly=(46, 60), hair='bald', beard=True, ph=1.9, ua=54, fa=52, mug=True)),
    zip=dict(name='Zip', tag="tall and spiky, always tired, secretly the funniest",
             spec=dict(torso=136, R=52, lw=9, sw=7, body='stick', hair='spiky', glasses='round', tie=0x4A78FF, ph=2.7, ua=62, fa=60)),
    urvi=dict(name='Urvi', tag="short, sharp-eyed, scarf and bun; squints at everything",
              spec=dict(torso=94, R=61, lw=11, sw=9, body='stick', hair='bun', glasses='square', tie=None, ph=0.9, ua=52, fa=50, scarf=0x3FBF8A)),
    gilt=dict(name='Mr. Gilt', tag="the smug boss: sunglasses, red tie, a mountain of coins",
              spec=dict(torso=112, R=58, lw=11, sw=30, body='suit', hair='slick', glasses='sun', tie=0xE23B3B, ph=1.3, ua=58, fa=56)),
)
NAMES = {k: v['name'] for k, v in CAST.items()}
ALIAS = dict(hero='pip', A='zip', B='urvi', C='barley', boss='gilt',      # v2 story keys
             mina='urvi')                                    # former name, kept so old stories still render
DESK_H = 226                                                              # desk-top height above floor, in scale units
TYPE_RATE = dict(pip=2.7, barley=1.9, zip=2.1, urvi=3.3, gilt=2.0)       # per-character typing speed (Hz), never synced
NOTES = dict(zip=[0xFFD54A], urvi=[0xFF8FB0, 0xFFD54A], barley=None, pip=[0xFFD54A], gilt=None)

def place(name, x, floor_y, scale=1.0, desk_y=None):
    """a placed character dict: x centre, floor_y ground line, scale 1.0 = ~290px tall standing"""
    key = ALIAS.get(name, name); c = dict(CAST[key]['spec']); s = scale
    D = desk_y if desk_y is not None else floor_y - DESK_H * s
    c.update(x=x, s=s, floor=floor_y, key=key, D=D, seat=D + 25 * s)
    c['stand'] = D + 4 * s if abs((floor_y - D) / s - DESK_H) < 1 else floor_y - 222 * s
    return c

OFFICE_SEATS = dict(pip=(300, FL1, S1, D1), barley=(790, FL1, S1, D1), zip=(290, FL2, S2, D2), urvi=(790, FL2, S2, D2), gilt=(470, CAB[3], SB, BD))
def seat(name):
    key = ALIAS.get(name, name); x, fl, s, D = OFFICE_SEATS[key]; return place(key, x, fl, s, desk_y=D)

def geom(c, S):
    s = c['s']; x = S['x']; hip = S['hip']; lean = S.get('lean', 0.0); slump = S.get('slump', 0.0)
    a = math.radians(lean); up = (math.sin(a), -math.cos(a))
    T = c['torso'] * s * (1 - 0.08 * slump)
    top = (x + up[0] * T, hip + up[1] * T + 6 * s * slump)
    R = c['R'] * s; nk = 10 * s
    hc = (top[0] + up[0] * (nk + R) + S.get('hdx', 0) * s, top[1] + up[1] * (nk + R) + 9 * s * slump + S.get('hdy', 0) * s)
    sw = c['sw'] * s
    shL = (top[0] - sw * math.cos(a), top[1] - sw * math.sin(a) + 3 * s * slump)
    shR = (top[0] + sw * math.cos(a), top[1] + sw * math.sin(a) + 3 * s * slump)
    return dict(s=s, x=x, hip=(x, hip), top=top, hc=hc, R=R, shL=shL, shR=shR, tilt=lean + S.get('tilt', 0.0))

def ik(sh, tg, a, b, side):
    dx, dy = tg[0] - sh[0], tg[1] - sh[1]; d = math.hypot(dx, dy)
    if d > (a + b) * 0.995:
        k = (a + b) * 0.995 / d; tg = (sh[0] + dx * k, sh[1] + dy * k); d = (a + b) * 0.995
    d = max(d, 1e-3); th = math.atan2(dy, dx)
    ca = clamp((a * a + d * d - b * b) / (2 * a * d), -1, 1); al = math.acos(ca)
    e1 = (sh[0] + a * math.cos(th + al), sh[1] + a * math.sin(th + al))
    e2 = (sh[0] + a * math.cos(th - al), sh[1] + a * math.sin(th - al))
    e = e1 if (e1[0] - e2[0]) * side > 0 else e2
    return e, tg

def squash_xf(cv, c, S, G):
    sq = S.get('sq', 0.0)
    if sq:
        bx, by = G['x'], S['hip'] + 30 * c['s']
        cv.translate(bx, by); cv.scale(1 + sq, 1 - sq); cv.translate(-bx, -by)

def chair(cv, c, x):
    s = c['s']; hip = c['seat']
    cv.drawRoundRect(skia.Rect(x - 56 * s, hip - 128 * s, x + 56 * s, hip + 4 * s), 20 * s, 20 * s, fill(C(0x2A2D35)))
    cv.drawRoundRect(skia.Rect(x - 56 * s, hip - 128 * s, x + 56 * s, hip + 4 * s), 20 * s, 20 * s, stroke(C(0x4A4F5C), 2.5 * s))
    cv.drawRoundRect(skia.Rect(x - 44 * s, hip - 116 * s, x + 44 * s, hip - 106 * s), 5 * s, 5 * s, fill(C(0x3A3E48)))

def draw_body(cv, c, S, G, t):
    s = c['s']; lw = c['lw'] * s; x = G['x']; hip = G['hip']; top = G['top']
    cv.save(); squash_xf(cv, c, S, G)
    # legs (mostly hidden by the desk)
    legs = S.get('legs', 'sit'); fl = c['floor']
    for k, side in enumerate((-1, 1)):
        hx = hip[0] + side * 8 * s
        if legs == 'walk':
            ph = S.get('wph', 0) + k * math.pi; sx_ = 26 * s * math.sin(ph)
            knee = (hx + sx_ * 0.6, (hip[1] + fl) / 2 - 6 * s * max(0, math.cos(ph)))
            wline(cv, [(hx, hip[1]), knee, (hx + sx_, fl - 4)], lw)
        elif legs == 'stand':
            wline(cv, [(hx, hip[1]), (hx + side * 10 * s, fl - 4)], lw)
        elif legs == 'tuck':
            wline(cv, [(hx, hip[1]), (hx + side * 22 * s, hip[1] + 50 * s), (hx + side * 10 * s, hip[1] + 90 * s)], lw)
        else:
            wline(cv, [(hx, hip[1]), (hx + side * 12 * s, hip[1] + 70 * s), (hx + side * 14 * s, fl - 4)], lw)
    # torso
    if c['body'] == 'round':
        bc = (lerp(hip[0], top[0], 0.45), lerp(hip[1], top[1], 0.45)); bw, bh = c['belly'][0] * s, c['belly'][1] * s
        cv.save(); cv.translate(*bc); cv.rotate(G['tilt'] * 0.5)
        r = skia.Rect(-bw, -bh, bw, bh)
        cv.drawOval(r.makeOutset(8 * s, 8 * s), fill(C(WHITE, 0.16), blur=8)); cv.drawOval(r, fill(C(WHITE)))
        cv.restore(); wline(cv, [top, (lerp(hip[0], top[0], 0.85), lerp(hip[1], top[1], 0.85))], lw)
    elif c['body'] == 'suit':
        a = math.radians(G['tilt'] * 0.5)
        P = [(top[0] - 36 * s, top[1] + 4 * s), (top[0] + 36 * s, top[1] + 4 * s), (hip[0] + 32 * s, hip[1] + 16 * s), (hip[0] - 32 * s, hip[1] + 16 * s)]
        pp = poly(P); cv.drawPath(pp, fill(C(0x1B1D25))); cv.drawPath(pp, stroke(C(0x5A5E6C), 2.4 * s))
        v = poly([(top[0] - 14 * s, top[1] + 4 * s), (top[0] + 14 * s, top[1] + 4 * s), (top[0], top[1] + 54 * s)]); cv.drawPath(v, fill(C(WHITE)))
        tie = poly([(top[0], top[1] + 8 * s), (top[0] + 6 * s, top[1] + 16 * s), (top[0] + 4 * s, top[1] + 46 * s), (top[0], top[1] + 54 * s), (top[0] - 4 * s, top[1] + 46 * s), (top[0] - 6 * s, top[1] + 16 * s)])
        cv.drawPath(tie, fill(C(c['tie'])))
        for sd in (-1, 1): cv.drawLine(top[0] + sd * 14 * s, top[1] + 4 * s, top[0] + sd * 4 * s, top[1] + 60 * s, stroke(C(0x5A5E6C), 2 * s))
        cv.drawCircle(top[0] + 22 * s, top[1] + 26 * s, 3 * s, fill(C(AMBER)))
    else:
        wline(cv, [hip, top], lw)
    # neck + head
    wline(cv, [top, (lerp(top[0], G['hc'][0], 0.6), lerp(top[1], G['hc'][1], 0.6))], lw)
    if c.get('tie') and c['body'] == 'stick':
        tx, ty = top
        tie = poly([(tx, ty + 4 * s), (tx + 7 * s, ty + 12 * s), (tx + 4 * s, ty + 42 * s), (tx, ty + 50 * s), (tx - 4 * s, ty + 42 * s), (tx - 7 * s, ty + 12 * s)])
        cv.drawPath(tie, fill(C(c['tie'])))
    if c.get('scarf'):
        tx, ty = top; cv.drawRoundRect(skia.Rect(tx - 16 * s, ty - 4 * s, tx + 16 * s, ty + 8 * s), 6 * s, 6 * s, fill(C(c['scarf'])))
        cv.drawPath(poly([(tx + 6 * s, ty + 4 * s), (tx + 14 * s, ty + 30 * s), (tx + 2 * s, ty + 28 * s)]), fill(C(c['scarf'])))
    hc = G['hc']; R = G['R']; u = R / 50
    cv.drawCircle(*hc, R + 6 * s, fill(C(WHITE, 0.16), blur=8))
    cv.save(); cv.translate(*hc); cv.rotate(G['tilt'] * 0.6 + S.get('htilt', 0))
    if c['hair'] == 'bun': draw_hair(cv, 'bun_back', u)
    cv.drawCircle(0, 0, R, fill(C(WHITE)))
    draw_hair(cv, c['hair'], u)
    draw_face(cv, S['face'], u, t, c['ph'], S.get('gaze', (0, 0)), S.get('look', 0.0), c.get('glasses'), c.get('beard', False))
    cv.restore()
    cv.restore()

def hands(c, S, G):
    s = c['s']; out = {}
    for side, key in ((-1, 'L'), (1, 'R')):
        sh = G['shL'] if side < 0 else G['shR']
        tg = S.get('h' + key)
        if tg is None: tg = (sh[0] + side * 16 * s, sh[1] + 100 * s)
        e, h = ik(sh, tg, c['ua'] * s, c['fa'] * s, side); out[key] = (sh, e, h)
    return out

def draw_arms(cv, c, S, G, t):
    s = c['s']; lw = c['lw'] * s
    cv.save(); squash_xf(cv, c, S, G)
    HN = hands(c, S, G)
    for key in ('L', 'R'):
        sh, e, h = HN[key]
        if c['body'] == 'suit':
            p = poly([sh, e, h], False)
            cv.drawPath(p, stroke(C(0x5A5E6C), lw * 1.75)); cv.drawPath(p, stroke(C(0x1B1D25), lw * 1.45))
            cv.drawCircle(*h, 9 * s, fill(C(WHITE)))
        else:
            wline(cv, [sh, e, h], lw); cv.drawCircle(*h, 7.5 * s, fill(C(WHITE)))
        prop = S.get('p' + key)
        if prop: draw_prop(cv, prop, h, s, t, S)
    if c.get('hero'):
        hero_heart(cv, G, t, S.get('flare', 0.0), S.get('pulse', 0.0), S.get('hb_t'), S.get('hb_dim', 0.0))
    cv.restore()
    return HN

PROP_DRAWERS = {}          # name -> fn(cv, hand_xy, scale, t, S); extra hand props (office_props registers phone, sheet, jacket...)
def draw_prop(cv, prop, h, s, t, S):
    if prop in PROP_DRAWERS: PROP_DRAWERS[prop](cv, h, s, t, S); return
    x, y = h
    if prop == 'mug' or prop == 'mug_splash':
        cv.save(); cv.translate(x, y); cv.rotate(S.get('mug_ang', 0))
        r = skia.Rect(-13 * s, -20 * s, 13 * s, 10 * s)
        cv.drawRoundRect(r, 4 * s, 4 * s, fill(C(0x5AA0FF))); cv.drawRoundRect(r, 4 * s, 4 * s, stroke(C(0x2E6FC0), 2 * s))
        cv.drawOval(skia.Rect(13 * s - 4 * s, -14 * s, 13 * s + 10 * s, 2 * s), stroke(C(0x5AA0FF), 4 * s))
        cv.drawRect(skia.Rect(-10 * s, -18 * s, 10 * s, -14 * s), fill(C(0x6B4226)))
        cv.restore()
        if S.get('steam', 0) > 0:
            for k in range(2):
                ph = (t * 0.6 + k * 0.5) % 1
                p = skia.Path(); p.moveTo(x - 5 * s + k * 10 * s, y - 26 * s - 40 * s * ph)
                p.quadTo(x + 6 * s * math.sin(t * 3 + k), y - 40 * s - 40 * s * ph, x - 2 * s + k * 10 * s, y - 56 * s - 40 * s * ph)
                cv.drawPath(p, stroke(C(0xFFFFFF, 0.35 * S['steam'] * math.sin(math.pi * ph)), 3 * s))
    elif prop == 'hammer':
        a = math.radians(S.get('ham', 0)); d = (math.sin(a), -math.cos(a))
        end = (x + d[0] * 62 * s, y + d[1] * 62 * s)
        cv.drawLine(x - d[0] * 8 * s, y - d[1] * 8 * s, *end, stroke(C(0xB08A66), 7 * s))
        cv.save(); cv.translate(*end); cv.rotate(math.degrees(a))
        cv.drawRoundRect(skia.Rect(-24 * s, -11 * s, 24 * s, 11 * s), 3 * s, 3 * s, fill(C(STEEL_HI)))
        cv.drawRoundRect(skia.Rect(-24 * s, -11 * s, 24 * s, 11 * s), 3 * s, 3 * s, stroke(C(STEEL), 2 * s)); cv.restore()
    elif prop == 'gear':
        gear(cv, x + 4 * s, y - 6 * s, 24, t * 0)
    elif prop == 'coin':
        draw_coin(cv, x, y - 14 * s, t, 0, 17, glow=S.get('cglow', 0.6), flip=False)
    elif prop == 'lampcord':
        pass

HEART_PX = 29.0
def hero_heart(cv, G, t, flare=0.0, pulse=0.0, hb_t=None, dim=0.0):
    """hb_t: your own heartbeat clock (integrate a rate to slow/speed it); dim: 0 normal, >0 fainter/greyer, <0 brighter"""
    hb = heartbeat(t if hb_t is None else hb_t)
    if dim: return _heart_dim(cv, G, hb, flare, pulse, dim)
    cx, cy = lerp(G['top'][0], G['hip'][0], 0.27), lerp(G['top'][1], G['hip'][1], 0.27)
    w = (HEART_PX + 4.0 * hb) * (1 + 0.22 * flare + 0.45 * pulse)
    radial(cv, cx, cy, w * (1.3 + 0.35 * hb) + 30 * flare + 38 * pulse, 0xFF2D4B, (0.3 + 0.3 * hb + 0.35 * flare + 0.4 * pulse))
    if pulse > 0.02:
        cv.drawCircle(cx, cy, w * (0.8 + 3.0 * (1 - pulse)), stroke(C(0xFF6A80, 0.7 * pulse), 4))
    p = heart_path(cx, cy, w); cv.drawPath(p, fill(C(0xFF2D4B))); cv.drawPath(p, stroke(C(0x96101E, 0.9), max(0.5, w * 0.07)))
    cv.drawCircle(cx - w * 0.2, cy - w * 0.24, w * 0.09, fill(C(0xFFD3DA, 0.85)))

def _heart_dim(cv, G, hb, flare, pulse, dim):
    cx, cy = lerp(G['top'][0], G['hip'][0], 0.27), lerp(G['top'][1], G['hip'][1], 0.27)
    d = clamp(dim, -1, 1); dd = max(0.0, d); br = max(0.0, -d)
    w = (HEART_PX + 4.0 * hb * (1 - 0.6 * dd) + 3 * br * hb) * (1 + 0.22 * flare + 0.45 * pulse) * (1 - 0.14 * dd)
    radial(cv, cx, cy, w * (1.3 + 0.35 * hb) * (1 + 0.6 * br) + 30 * flare + 38 * pulse, 0xFF2D4B,
           (0.3 + 0.3 * hb + 0.35 * flare + 0.4 * pulse) * (1 - 0.8 * dd) * (1 + 0.8 * br))
    if pulse > 0.02: cv.drawCircle(cx, cy, w * (0.8 + 3.0 * (1 - pulse)), stroke(C(0xFF6A80, 0.7 * pulse), 4))
    p = heart_path(cx, cy, w)
    col = lerp_col(0xFF2D4B, 0x8A4A55, dd) if dd else lerp_col(0xFF2D4B, 0xFF5A70, br)
    cv.drawPath(p, fill(C(col))); cv.drawPath(p, stroke(C(lerp_col(0x96101E, 0x4A2A30, dd)), max(0.5, w * 0.07)))
    cv.drawCircle(cx - w * 0.2, cy - w * 0.24, w * 0.09, fill(C(0xFFD3DA, 0.85 * (1 - 0.6 * dd))))

# ---------------- props / set ----------------
def draw_coin(cv, x, y, t, spin=0.0, r=11.0, a=1.0, glow=0.0, flip=True):
    if a <= 0: return
    sx = abs(math.cos(t * 9 + spin)) * 0.75 + 0.25 if flip else 1.0
    if glow > 0: radial(cv, x, y, r * 4.5, AMBER, 0.55 * glow * a)
    rect = skia.Rect(x - r * sx, y - r, x + r * sx, y + r)
    cv.drawOval(rect, fill(C(GOLD, a))); cv.drawOval(rect, stroke(C(GOLD_DK, a), max(1.5, r * 0.2)))
    if sx > 0.5: cv.drawOval(skia.Rect(x - r * sx * 0.55, y - r * 0.55, x + r * sx * 0.55, y + r * 0.55), stroke(C(0xE59A12, 0.8 * a), max(1.2, r * 0.14)))
    cv.drawCircle(x - r * sx * 0.35, y - r * 0.4, r * 0.18, fill(C(GOLD_HI, 0.9 * a)))

def gear(cv, x, y, r, ang, col=AMBER):
    cv.save(); cv.translate(x, y); cv.rotate(ang)
    p = skia.Path(); n = 10
    for i in range(n):
        a0 = i * 360 / n
        for da, rr in ((0, r), (9, r), (14, r * 0.74), (31, r * 0.74), (36, r)):
            q = math.radians(a0 + da); pt = (rr * math.cos(q), rr * math.sin(q))
            p.moveTo(*pt) if (i == 0 and da == 0) else p.lineTo(*pt)
    p.close(); cv.drawPath(p, fill(C(col))); cv.drawPath(p, stroke(C(0x9A6A10), 2))
    cv.drawCircle(0, 0, r * 0.3, fill(C(STEEL))); cv.restore()

def desk(cv, x, top, s, floor, hw=172):
    hw *= s
    cv.drawRect(skia.Rect(x - hw + 8 * s, top + 18 * s, x + hw - 8 * s, floor), fill(C(WOOD_FR)))
    cv.drawRect(skia.Rect(x - hw + 26 * s, top + 34 * s, x + hw - 26 * s, floor - 8 * s), fill(C(WOOD_DK)))
    cv.drawRoundRect(skia.Rect(x + hw - 90 * s, top + 44 * s, x + hw - 34 * s, top + 54 * s), 3 * s, 3 * s, fill(C(0x6E5642)))
    cv.drawPath(poly([(x - hw + 14 * s, top - 14 * s), (x + hw - 14 * s, top - 14 * s), (x + hw, top + 12 * s), (x - hw, top + 12 * s)]), fill(C(WOOD)))
    cv.drawRect(skia.Rect(x - hw, top + 12 * s, x + hw, top + 20 * s), fill(C(WOOD_HI)))

def keyboard(cv, x, top, s):
    cv.drawPath(poly([(x - 56 * s, top - 8 * s), (x + 56 * s, top - 8 * s), (x + 62 * s, top + 7 * s), (x - 62 * s, top + 7 * s)]), fill(C(0x23262E)))
    for row in range(3):
        y = top - 5 * s + row * 4.5 * s
        for k in range(12):
            kx = x - 52 * s + k * 9.2 * s - row * 0.0
            cv.drawRect(skia.Rect(kx, y, kx + 6.5 * s, y + 2.8 * s), fill(C(0x5C6270)))

def monitor(cv, mx, top, s, on=1.0, notes=None, lift=0.0, alpha=1.0):
    if alpha <= 0: return
    cv.save(); cv.translate(0, lift)
    cv.drawOval(skia.Rect(mx - 24 * s, top - 6 * s, mx + 24 * s, top + 4 * s), fill(C(0x2A2D35)))
    cv.drawRect(skia.Rect(mx - 5 * s, top - 50 * s, mx + 5 * s, top - 2 * s), fill(C(0x2A2D35)))
    P = [(mx - 58 * s, top - 132 * s), (mx + 52 * s, top - 142 * s), (mx + 52 * s, top - 48 * s), (mx - 58 * s, top - 44 * s)]
    cv.drawPath(poly(P), fill(C(0x1A1C22))); cv.drawPath(poly(P), stroke(C(0x4A4F5C), 2 * s))
    I = [(P[0][0] + 7 * s, P[0][1] + 7 * s), (P[1][0] - 7 * s, P[1][1] + 7 * s), (P[2][0] - 7 * s, P[2][1] - 7 * s), (P[3][0] + 7 * s, P[3][1] - 7 * s)]
    cv.drawPath(poly(I), fill(C(lerp(0x15, 0x1E, 1) and 0x1E2A40 if on > 0 else 0x0E1016)))
    if on > 0:
        cv.drawPath(poly(I), fill(C(0x8FB8FF, 0.35 * on)))
        for k in range(5):
            y = I[0][1] + 12 * s + k * 13 * s; L = (40 + 30 * ((k * 37) % 3)) * s
            cv.drawLine(I[0][0] + 8 * s, y, I[0][0] + 8 * s + L, y - 1.2 * s, stroke(C(0xDDE8FF, 0.6 * on), 3 * s))
        radial(cv, mx, top - 90 * s, 120 * s, 0x8FB8FF, 0.12 * on)
    if notes:
        for k, col in enumerate(notes):
            cv.save(); cv.translate(P[1][0] - 6 * s - k * 16 * s, P[1][1] + 2 * s + k * 3 * s); cv.rotate(8 - 12 * k)
            cv.drawRect(skia.Rect(-8 * s, -8 * s, 8 * s, 8 * s), fill(C(col))); cv.restore()
    cv.restore()

def screen_top(c):
    s = c['s']; mx = c['x'] + 132 * s
    return (mx - 2 * s, c['D'] - 142 * s)

def lamp(cv, x, top, s, on):
    cv.drawOval(skia.Rect(x - 22 * s, top - 6 * s, x + 22 * s, top + 4 * s), fill(C(0x3A3E48)))
    wline(cv, [(x, top - 2 * s), (x - 10 * s, top - 70 * s), (x + 30 * s, top - 110 * s)], 5 * s, 0x5A5F6C, glow=False)
    sh = poly([(x + 18 * s, top - 128 * s), (x + 50 * s, top - 112 * s), (x + 56 * s, top - 82 * s), (x + 14 * s, top - 100 * s)])
    cv.drawPath(sh, fill(C(0x3A6B5A))); cv.drawPath(sh, stroke(C(0x5A8F7C), 2 * s))
    if on > 0:
        radial(cv, x + 40 * s, top - 90 * s, 40 * s, 0xFFE2A8, 0.9 * on)
        cv.save(); cv.drawPath(poly([(x + 20 * s, top - 96 * s), (x + 56 * s, top - 84 * s), (x + 180 * s, top + 10 * s), (x - 20 * s, top + 10 * s)]),
                               fill(C(0xFFD9A0, 0.10 * on), blur=12 * s)); cv.restore()

def plant(cv, x, floor, s, t, big=True):
    cv.drawPath(poly([(x - 34 * s, floor - 70 * s), (x + 34 * s, floor - 70 * s), (x + 26 * s, floor), (x - 26 * s, floor)]), fill(C(0xB0603A)))
    cv.drawRect(skia.Rect(x - 37 * s, floor - 78 * s, x + 37 * s, floor - 66 * s), fill(C(0xC87A4E)))
    for k, (a, L) in enumerate([(-38, 150), (-18, 190), (2, 210), (20, 180), (40, 140), (-55, 110), (58, 105)]):
        sway = 3 * math.sin(t * 1.1 + k)
        q = math.radians(a + sway); base = (x, floor - 74 * s); tip = (x + L * s * math.sin(q), floor - 74 * s - L * s * math.cos(q))
        mid = (lerp(base[0], tip[0], 0.5) + 16 * s * math.cos(q), lerp(base[1], tip[1], 0.5))
        p = skia.Path(); p.moveTo(*base); p.quadTo(mid[0] + 20 * s, mid[1], *tip); p.quadTo(mid[0] - 22 * s, mid[1] + 8 * s, *base); p.close()
        cv.drawPath(p, fill(C(0x2E9E48))); cv.drawPath(p, stroke(C(0x5BD06E, 0.8), 2 * s))

def cooler(cv, x, floor, s, t):
    cv.drawRoundRect(skia.Rect(x - 42 * s, floor - 190 * s, x + 42 * s, floor), 8 * s, 8 * s, fill(C(0xD8D4CC)))
    cv.drawRect(skia.Rect(x - 42 * s, floor - 140 * s, x + 42 * s, floor - 134 * s), fill(C(0xA9A59C)))
    cv.drawRect(skia.Rect(x - 12 * s, floor - 170 * s, x + 12 * s, floor - 160 * s), fill(C(0x5AA0FF)))
    b = skia.Rect(x - 36 * s, floor - 300 * s, x + 36 * s, floor - 192 * s)
    cv.drawRoundRect(b, 22 * s, 22 * s, fill(C(0x5AB4FF, 0.55))); cv.drawRoundRect(b, 22 * s, 22 * s, stroke(C(0xA8DAFF, 0.8), 2.5 * s))
    for k in range(3):
        ph = (t * 0.35 + k * 0.33) % 1
        cv.drawCircle(x - 10 * s + k * 10 * s, floor - 200 * s - 90 * s * ph, (3 + k) * s, stroke(C(0xFFFFFF, 0.6 * (1 - ph)), 1.6 * s))

def clock(cv, x, y, r, t, spin=0.0):
    cv.drawCircle(x, y, r + 6, fill(C(0x2A2D35))); cv.drawCircle(x, y, r, fill(C(0xEDE8DE)))
    for k in range(12):
        q = math.radians(k * 30); r0 = r * (0.78 if k % 3 == 0 else 0.86)
        cv.drawLine(x + r0 * math.sin(q), y - r0 * math.cos(q), x + r * 0.93 * math.sin(q), y - r * 0.93 * math.cos(q), stroke(C(INK), 3.5 if k % 3 == 0 else 2))
    mA = math.radians(200 + t * 6 + spin); hA = math.radians(120 + t * 0.5 + spin / 12)
    cv.drawLine(x, y, x + r * 0.5 * math.sin(hA), y - r * 0.5 * math.cos(hA), stroke(C(INK), 5))
    cv.drawLine(x, y, x + r * 0.78 * math.sin(mA), y - r * 0.78 * math.cos(mA), stroke(C(INK), 3.5))
    cv.drawCircle(x, y, 4, fill(C(0xE23B3B)))

_cr = random.Random(31)
BLDG = []
x_ = -20
while x_ < 1100:
    w_ = _cr.uniform(70, 150); h_ = _cr.uniform(180, 520); BLDG.append((x_, w_, h_, _cr.random())); x_ += w_ + _cr.uniform(-10, 12)
WINS = [(bx + 10 + i * 18, 880 - bh + 14 + j * 24, r) for bx, bw, bh, r in BLDG for i in range(int((bw - 16) / 18)) for j in range(int((bh - 20) / 24))]
_wr = random.Random(8); WINS = [(x, y, _wr.random()) for x, y, _ in WINS]
_sr = random.Random(21)
STARS = [(_sr.uniform(0, 1080), _sr.uniform(40, 400), _sr.uniform(0.8, 2.0), _sr.uniform(0, 6.28)) for _ in range(40)]
def backwall(cv, t, n):
    # sky + city through floor-to-ceiling windows
    sky = skia.GradientShader.MakeLinear([(0, 0), (0, 880)], [C(lerp_col(0x151B2A, 0x070A14, n)), C(lerp_col(0x2A3550, 0x111832, n))])
    cv.drawRect(skia.Rect(-200, -200, 1280, 880), skia.Paint(Shader=sky))
    for x, y, r, ph in STARS:
        cv.drawCircle(x, y, r, fill(C(0xDDE6FF, n * (0.4 + 0.3 * math.sin(t * 1.3 + ph)))))
    if n > 0:
        radial(cv, 860, 180, 150, 0xCFDCFF, 0.10 * n); cv.drawCircle(860, 180, 40, fill(C(0xE9EEFF, n)))
        cv.drawCircle(878, 168, 36, fill(C(lerp_col(0x151B2A, 0x070A14, n), n)))
    for bx, bw, bh, r in BLDG:
        cv.drawRect(skia.Rect(bx, 880 - bh, bx + bw, 880), fill(C(0x1A2030 if r > 0.5 else 0x202739)))
    for x, y, r in WINS:
        on_day = r > 0.82; on_night = r > 0.45
        a = (0.22 if on_day else 0) * (1 - n) + (0.85 if on_night else 0) * n
        if a > 0.01: cv.drawRect(skia.Rect(x, y, x + 9, y + 12), fill(C(0xFFC96B if r > 0.6 else 0xDDE6FF, a)))
    # window mullions
    for mx in (0, 270, 540, 810, 1080):
        cv.drawRect(skia.Rect(mx - 9, -200, mx + 9, 880), fill(C(0x0D0E12)))
    cv.drawRect(skia.Rect(-200, 268, 1280, 280), fill(C(0x0D0E12)))
    # lower wall
    cv.drawRect(skia.Rect(-200, 880, 1280, 2100), fill(C(0x17181E)))
    cv.drawRect(skia.Rect(-200, 880, 1280, 896), fill(C(0x22242C)))
    for k in range(6): cv.drawLine(-200, 1000 + k * 140, 1280, 1000 + k * 140, stroke(C(0x1C1D24), 2))

def lerp_col(a, b, u):
    return (int(lerp((a >> 16) & 255, (b >> 16) & 255, u)) << 16) | (int(lerp((a >> 8) & 255, (b >> 8) & 255, u)) << 8) | int(lerp(a & 255, b & 255, u))

def safe(cv, x, y, w, h):
    cv.drawRoundRect(skia.Rect(x, y, x + w, y + h), 8, 8, fill(C(0x4A505C))); cv.drawRoundRect(skia.Rect(x, y, x + w, y + h), 8, 8, stroke(C(0x8C95A6), 2.5))
    cx, cy = x + w * 0.5, y + h * 0.45
    cv.drawCircle(cx, cy, 22, fill(C(0x2A2E36))); cv.drawCircle(cx, cy, 22, stroke(C(AMBER), 3))
    for k in range(8):
        q = math.radians(k * 45); cv.drawLine(cx + 14 * math.cos(q), cy + 14 * math.sin(q), cx + 20 * math.cos(q), cy + 20 * math.sin(q), stroke(C(AMBER), 2))
    cv.drawRect(skia.Rect(x + w - 16, y + h * 0.3, x + w - 9, y + h * 0.62), fill(C(0x8C95A6)))

def neon_sign(cv, t, n):
    f = skia.Font(E.TF['semi'], 46); txt = 'BOSS'; w = f.measureText(txt); x = 540 - w / 2; y = 545
    fl = 0.92 + 0.08 * math.sin(t * 23) * (1 if (t % 4.0) < 0.3 else 0)
    cv.drawRoundRect(skia.Rect(x - 22, y - 46, x + w + 22, y + 14), 10, 10, stroke(C(AMBER, 0.35 * fl), 3))
    cv.drawString(txt, x, y, f, fill(C(AMBER, 0.7 * fl), blur=12)); cv.drawString(txt, x, y, f, fill(C(0xFFE2A8, fl)))

# ---------------- character acting ----------------
def type_hands(c, t, rate, amp, ph, one_hand=False):
    s = c['s']; x = c['x']; ky = c['D'] - 4 * s
    out = []
    for side, k in ((-1, 0), (1, 1)):
        w = math.sin(2 * math.pi * rate * t + ph + k * 2.3 + 0.8 * noise1(t * 2, ph + k))
        press = 9 * s * amp * max(0.0, w)
        jit = 8 * s * noise1(t * 1.3, ph * 3 + k)
        out.append((x + side * 30 * s + jit, ky - press))
    return out
def look_at(c, G_hc, target, k=1.0):
    dx, dy = target[0] - G_hc[0], target[1] - G_hc[1]; d = math.hypot(dx, dy) + 1e-6
    return (clamp(dx / d * k, -1, 1), clamp(dy / d * k, -1, 1))

def head_c(c, hip):
    s = c['s']; return (c['x'], hip - c['torso'] * s - 10 * s - c['R'] * s)

def jump_curve(t, t0, s):
    """→ (dy, sq, air) cheer jump with anticipation, two hops, landing squash"""
    u = t - t0
    if u < 0: return 0, 0, 0
    if u < 0.16: k = eout(u / 0.16); return 10 * s * k, 0.09 * k, 0
    if u < 0.56:
        p = (u - 0.16) / 0.4; return -100 * s * 4 * p * (1 - p), -0.10 * (1 - 2 * p) if p < 0.5 else 0.06 * (2 * p - 1) * -1, 1
    if u < 0.72: p = (u - 0.56) / 0.16; return 12 * s * math.sin(math.pi * p), 0.14 * math.sin(math.pi * p), 0
    if u < 1.02: p = (u - 0.72) / 0.3; return -48 * s * 4 * p * (1 - p), -0.05 * (1 - 2 * p), 1
    if u < 1.16: p = (u - 1.02) / 0.14; return 6 * s * math.sin(math.pi * p), 0.08 * math.sin(math.pi * p), 0
    return 0, 0, 0

def cheer_hands(c, G, t, t0, air, s):
    pump = math.sin((t - t0) * 9) * 14 * s
    hl = (G['top'][0] - 62 * s, G['top'][1] - 118 * s + pump)
    hr = (G['top'][0] + 62 * s, G['top'][1] - 118 * s - pump)
    return hl, hr


# ---------------- motion helpers (series defaults, see README) ----------------
def anticipate(u, back=0.18, depth=0.12):
    """0..1 progress with a small wind-up dip before the move (u<back) then an eased follow-through"""
    if u < back: return -depth * math.sin(math.pi * u / back * 0.5) ** 1
    return -depth + (1 + depth) * eio((u - back) / (1 - back))
def follow_through(t, t0, f=1.8, d=3.5):
    """damped overshoot after an impact at t0 (0 before)"""
    u = t - t0
    return 0.0 if u < 0 else math.exp(-d * u) * math.sin(2 * math.pi * f * u)
def squash_stretch(cv, cx, cy, sq):
    """scale about (cx, cy): sq>0 squashes (wider, shorter), sq<0 stretches"""
    cv.translate(cx, cy); cv.scale(1 + sq, 1 - sq); cv.translate(-cx, -cy)
def phase_of(name): return CAST[ALIAS.get(name, name)]['spec']['ph']
def typing_rate(name): return TYPE_RATE[ALIAS.get(name, name)]

def face_of(expr):
    return dict(EX[expr]) if isinstance(expr, str) else dict(expr)

def pose_state(c, pose='stand', t=0.0, expr='neutral', t0=0.0, gaze=(0.0, 0.0)):
    """pose state dict for a placed character. pose: 'stand' | 'sit' | 'type' | 'sip' | 'cheer' | 'hands_head' | dict of overrides
    (cheer: t0 = jump start time, uses crouch, two hops, landing squash)"""
    s = c['s']; x = c['x']; S = dict(x=x, hip=c['seat'], face=face_of(expr), slump=0.0, gaze=gaze, htilt=0.0, hL=None, hR=None,
                                      pL=None, pR=None, legs='sit', sq=0.0, lean=0.0)
    over = pose if isinstance(pose, dict) else {}
    pn = 'sit' if isinstance(pose, dict) else pose
    if pn == 'stand': S.update(hip=c['stand'], legs='stand')
    elif pn in ('type', 'sip'):
        rate = typing_rate(c['key']); S['slump'] = 0.6
        hl, hr = type_hands(c, t, rate, 1.0, c['ph']); S['hL'], S['hR'] = hl, hr
        S['htilt'] = 3 * noise1(t * 0.8, c['ph'])
        if c.get('mug'):
            S['pL'] = 'mug'; S['hL'] = (x - 62 * s, c['D'] - 22 * s); S['steam'] = 1.0
            if pn == 'sip': S['hL'] = (x - 14 * s, c['D'] - 150 * s); S['mug_ang'] = -25
    elif pn == 'cheer':
        dy, sq, air = jump_curve(t, t0, s); S.update(hip=c['stand'] + dy, legs='tuck' if air else 'stand', sq=sq)
        G = geom(c, dict(x=x, hip=S['hip'])); S['hL'], S['hR'] = cheer_hands(c, G, t, t0, air, s)
        S['htilt'] = 6 * math.sin((t - t0) * 7.5)
    elif pn == 'hands_head':
        S.update(hip=c['stand'], legs='stand'); G = geom(c, dict(x=x, hip=S['hip'])); hc, R = G['hc'], G['R']
        S['hL'] = (hc[0] - R * 0.95, hc[1] - R * 0.3); S['hR'] = (hc[0] + R * 0.95, hc[1] - R * 0.3)
    S.update(over); return S

def draw_head(cv, name, cx, cy, size, expr='neutral', t=0.0, tilt=0.0, gaze=(0.0, 0.0), look=0.0):
    """just the head (hair, face, glasses, beard) centred at cx, cy; size = head radius in px"""
    key = ALIAS.get(name, name); c = place(key, 0, 0, size / CAST[key]['spec']['R']); u = size / 50
    cv.save(); cv.translate(cx, cy); cv.rotate(tilt)
    cv.drawCircle(0, 0, size + 6 * c['s'], fill(C(WHITE, 0.16), blur=8))
    cv.drawCircle(0, 0, size, fill(C(WHITE)))
    draw_hair(cv, c['hair'], u)
    draw_face(cv, face_of(expr), u, t, c['ph'], gaze, look, c.get('glasses'), c.get('beard', False))
    cv.restore()

def draw_character(cv, name, x, floor_y, scale=1.0, expr='neutral', pose='stand', t=0.0, t0=0.0, desk=False, with_chair=False,
                   gaze=(0.0, 0.0), flip=False):
    """draw one cast member. x = centre, floor_y = ground line. Seated poses sit at the default desk height; stand/cheer stand on floor_y.
    desk/with_chair add the furniture; flip mirrors left-right."""
    c = place(name, x, floor_y, scale); S = pose_state(c, pose, t, expr, t0, gaze); G = geom(c, S)
    if flip: cv.save(); cv.translate(x, 0); cv.scale(-1, 1); cv.translate(-x, 0)
    if with_chair: chair(cv, c, x)
    draw_body(cv, c, S, G, t)
    if desk: desk_station(cv, c, t)
    draw_arms(cv, c, S, G, t)
    if flip: cv.restore()
    return c, S, G

def desk_station(cv, c, t=0.0, on=1.0, monitor_on=True, lift=0.0, mon_alpha=1.0, lamp_on=None):
    """desk + keyboard + monitor (+ lamp when lamp_on is not None) + the character's own desk props"""
    key = c['key']; s = c['s']; x = c['x']; D = c['D']
    desk(cv, x, D, s, c['floor']); keyboard(cv, x, D, s)
    if monitor_on: monitor(cv, x + 132 * s, D, s, on, NOTES.get(key), lift, mon_alpha)
    if lamp_on is not None: lamp(cv, x - 128 * s, D, s, lamp_on)
    if key == 'zip':
        for k in range(4): cv.drawRect(skia.Rect(x - 150 * s + k, D - 18 * s - k * 6 * s, x - 90 * s + k, D - 12 * s - k * 6 * s), fill(C(0xE8E4DA)))
    if key == 'urvi': plant(cv, x - 125 * s, D - 2, 0.3, t)
    if key == 'barley':
        cv.drawRoundRect(skia.Rect(x - 160 * s, D - 24 * s, x - 100 * s, D - 4 * s), 4, 4, fill(C(0xFF8FB0)))
        cv.drawCircle(x - 130 * s, D - 28 * s, 13 * s, stroke(C(0xE8A520), 7 * s))

def draw_row(cv, cs, Ss, t, desk_fn=None, between=None):
    """a row of seated characters: chairs, bodies, desks (desk_fn(c)), then between() (e.g. a gadget), then arms"""
    for c in cs: chair(cv, c, c['x'])
    Gs = []
    for c, S in zip(cs, Ss):
        G = geom(c, S); Gs.append(G); draw_body(cv, c, S, G, t)
    for c in cs: (desk_fn or (lambda cc: desk_station(cv, cc, t)))(c)
    if between: between()
    for c, S, G in zip(cs, Ss, Gs): draw_arms(cv, c, S, G, t)

# ---------------- office set pieces ----------------
def draw_cabin(cv, t, boss=None, S=None, pile=None, over=None, arms_over_pile=False, press=0.0):
    """the boss's glass cabin: back wall, safe, plant, chair, boss (optional), desk, red button, then glass.
    hooks: pile() draws inside the glass after the boss; over() on top (still inside); arms_over_pile puts the boss's arms above pile()."""
    x0, y0, x1, y1 = CAB
    cv.save(); cv.clipRect(skia.Rect(x0, y0, x1, y1))
    cv.drawRect(skia.Rect(x0, y0, x1, y1), fill(C(0x10131C, 0.35)))
    cv.drawRect(skia.Rect(x0, y1 - 40, x1, y1), fill(C(0x2A2420)))
    safe(cv, 150, 735, 110, 145); plant(cv, 925, y1, 0.62, t)
    b = boss or seat('gilt'); bs = S; G = geom(b, bs) if bs else None
    cv.drawRoundRect(skia.Rect(b['x'] - 78, b['seat'] - 175, b['x'] + 78, b['seat'] + 10), 30, 30, fill(C(0x5A2E26)))
    cv.drawRoundRect(skia.Rect(b['x'] - 78, b['seat'] - 175, b['x'] + 78, b['seat'] + 10), 30, 30, stroke(C(0x7A4436), 3))
    for k in range(3):
        for j in range(2): cv.drawCircle(b['x'] - 40 + k * 40, b['seat'] - 140 + j * 50, 3.5, fill(C(0x3A1E18)))
    if bs: draw_body(cv, b, bs, G, t)
    cv.drawRect(skia.Rect(250, BD + 14, 830, y1), fill(C(0x2E211A))); cv.drawRect(skia.Rect(270, BD + 28, 810, y1 - 6), fill(C(0x261B15)))
    cv.drawPath(poly([(262, BD - 12), (818, BD - 12), (830, BD + 10), (250, BD + 10)]), fill(C(0x4A3628))); cv.drawRect(skia.Rect(250, BD + 10, 830, BD + 16), fill(C(0x6A4E3A)))
    cv.drawOval(skia.Rect(BTN[0] - 18, BTN[1] - 4, BTN[0] + 18, BTN[1] + 6), fill(C(0x3A3E48)))
    cv.drawOval(skia.Rect(BTN[0] - 11, BTN[1] - 12 + 4 * press, BTN[0] + 11, BTN[1] + 4 * press), fill(C(0xE23B3B)))
    if bs and not arms_over_pile: draw_arms(cv, b, bs, G, t)
    if pile: pile()
    if bs and arms_over_pile: draw_arms(cv, b, bs, G, t)
    if over: over()
    cv.restore()
    cv.drawRect(skia.Rect(x0, y0, x1, y1), fill(C(0x9FC7FF, 0.05)))
    for k in range(4):
        sx = x0 + 120 + k * 230
        cv.drawPath(poly([(sx, y0), (sx + 60, y0), (sx - 80, y1), (sx - 140, y1)]), fill(C(0xFFFFFF, 0.035)))
    for mx in (x0, 400, 680, x1): cv.drawRect(skia.Rect(mx - 5, y0, mx + 5, y1), fill(C(0x5A606E)))
    cv.drawRect(skia.Rect(x0 - 5, y0 - 8, x1 + 5, y0 + 6), fill(C(0x5A606E))); cv.drawRect(skia.Rect(x0 - 5, y1 - 4, x1 + 5, y1 + 10), fill(C(0x5A606E)))
    cv.drawRect(skia.Rect(500, y1 - 2, 580, y1 + 12), fill(C(0x3A3E48)))

def belt_structure(cv, row, x0, scroll=0.0):
    """ceiling belt for row 1 (front) or 2 (back); scroll = belt travel in px (drives the cleats)"""
    y = BELT1 if row == 1 else BELT2
    for hx in range(int(x0) + 60, TUBE_X0, 180): cv.drawLine(hx, y + 6, hx, y + 44, stroke(C(0x3A3D47), 4))
    cv.drawRoundRect(skia.Rect(x0, y, TUBE_X1, y + 12), 6, 6, fill(C(0x2E313A)))
    cv.drawLine(x0 + 4, y + 1, TUBE_X1, y + 1, stroke(C(STEEL_HI, 0.6), 2))
    off = scroll % 34
    for k in range(int((TUBE_X1 - x0) / 34) + 1):
        dx = x0 + 6 + (k * 34 + off) % (TUBE_X1 - x0 - 6)
        cv.drawLine(dx, y + 5, dx + 12, y + 5, stroke(C(0x5C6270), 2.4))

def tube_structure(cv, coins=None):
    """glass tube up to the cabin; coins() draws the contents between the glass and the rails"""
    cv.drawRect(skia.Rect(TUBE_X0, TUBE_TOP - 22, TUBE_X1, BELT1 + 14), fill(C(0x9FC7FF, 0.08)))
    cv.drawRect(skia.Rect(CAB[2] - 6, TUBE_TOP - 22, TUBE_X1, TUBE_TOP + 22), fill(C(0x9FC7FF, 0.08)))
    if coins: coins()
    for x in (TUBE_X0, TUBE_X1): cv.drawLine(x, TUBE_TOP + (22 if x == TUBE_X0 else -22), x, BELT1 + 14, stroke(C(0xB8D6FF, 0.6), 3))
    cv.drawLine(CAB[2] - 6, TUBE_TOP - 22, TUBE_X1, TUBE_TOP - 22, stroke(C(0xB8D6FF, 0.6), 3))
    cv.drawLine(CAB[2] - 6, TUBE_TOP + 22, TUBE_X0, TUBE_TOP + 22, stroke(C(0xB8D6FF, 0.6), 3))
    for y in range(TUBE_TOP + 80, BELT1, 160): cv.drawRect(skia.Rect(TUBE_X0 - 4, y, TUBE_X1 + 4, y + 8), fill(C(0x5A606E)))

def floor_line(cv):
    """front floor + the thin ground line"""
    cv.drawRect(skia.Rect(-200, FL1, 1280, 2200), fill(C(0x101115)))
    sh = skia.GradientShader.MakeLinear([(0, 0), (1080, 0)], [C(GREY, 0.15), C(GREY, 0.6), C(GREY, 0.6), C(GREY, 0.15)], [0, 0.1, 0.9, 1])
    cv.drawLine(-200, FL1 + 1, 1280, FL1 + 1, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2.2, Shader=sh))

def front_props(cv, t):
    plant(cv, 40, FL1, 1.0, t)
    cv.drawPath(poly([(510, FL1 - 70), (570, FL1 - 70), (562, FL1), (518, FL1)]), fill(C(0x3A3E48)))
    for k in range(3): cv.drawCircle(525 + k * 15, FL1 - 74 - (k % 2) * 6, 9, fill(C(0xE8E4DA)))

def night_light(cv, n, lamp_k=1.0, lx=340, ly=1520, t=0.0):
    """dim the room at night, with a warm pool around the hero's desk lamp"""
    if n <= 0: return
    sh = skia.GradientShader.MakeRadial((lx, ly), 560, [C(0x03050C, 0.55 * n * (1 - 0.92 * lamp_k)), C(0x03050C, 0.55 * n * (1 - 0.5 * lamp_k)), C(0x03050C, 0.55 * n)], [0, 0.55, 1])
    cv.drawRect(skia.Rect(-400, -400, 1500, 2400), skia.Paint(Shader=sh))
    neon_sign(cv, t, n)
    if lamp_k > 0: radial(cv, lx + 60, ly + 10, 360, 0xFFD9A0, 0.10 * lamp_k)

def draw_office(cv, mode='day', cam=None, t=0.0, cast=None, pose='type', belts=False, tube=False):
    """the whole static office. mode 'day' | 'night' (or a 0..1 float for a fade). cam = (cx, cy, zoom) or None (identity).
    cast = list of names (or dict name->dict(pose=, expr=)) to seat at their default desks."""
    n = {'day': 0.0, 'night': 1.0}[mode] if isinstance(mode, str) else float(mode)
    cast = cast or []; cd = cast if isinstance(cast, dict) else {k: {} for k in cast}
    def st(k):
        o = cd[k]; c = seat(k); return c, pose_state(c, o.get('pose', pose), t, o.get('expr', 'smile' if (n > 0.5 and k == 'pip') else 'neutral'))
    if cam:
        cx, cy, z = cam; cv.save(); cv.translate(W / 2, H / 2); cv.scale(z, z); cv.translate(-cx, -cy)
    backwall(cv, t, n); clock(cv, 92, 330, 50, t)
    if 'gilt' in cd:
        bc, bS = st('gilt'); draw_cabin(cv, t, bc, bS)
    else: draw_cabin(cv, t)
    neon_sign(cv, t, n); cooler(cv, 70, FL2, 0.95, t)
    def lamp_for(c): return n if c['key'] == 'pip' else None
    def row(keys):
        items = [st(k) for k in keys if k in cd]
        full = [seat(k) for k in keys]
        for c in full:
            if c['key'] not in cd: chair(cv, c, c['x'])
        draw_row(cv, [c for c, _ in items], [S for _, S in items], t,
                 desk_fn=lambda c: desk_station(cv, c, t, on=1 - 0.9 * n, lamp_on=lamp_for(c)))
        for c in full:
            if c['key'] not in cd: desk_station(cv, c, t, on=1 - 0.9 * n, lamp_on=lamp_for(c))
    if belts: belt_structure(cv, 2, screen_top(seat('zip'))[0] + 10)
    row(['zip', 'urvi'])
    if belts: belt_structure(cv, 1, screen_top(seat('pip'))[0] + 10)
    floor_line(cv); row(['pip', 'barley']); front_props(cv, t)
    if tube: tube_structure(cv)
    if n < 1: radial(cv, 540, 1200, 900, 0xFFD9A0, 0.06 * (1 - n))
    night_light(cv, n, 1.0 if n > 0 else 0.0, seat('pip')['x'] + 40, D1 - 60, t)
    if cam: cv.restore()
