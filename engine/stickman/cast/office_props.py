"""office_props: reusable props for the Office Cast series (pure Skia, no story logic).
phone (incoming / missed / connected screens, thumb), photo frame (kid Pip + Mom drawing), paper tower, paper sheet,
paper plane (sheet->plane fold), helper bot (round amber bot with a pixel face), jackets (worn / draped / held),
laptop (opening lid, optional screen label). Importing this module registers the hand props 'phone', 'sheet',
'jacket_hold' with office_cast.draw_prop, so pose dicts can use S['pL'] = 'phone' etc."""
import math, random
import skia
from .. import engine as E
from . import office_cast as oc
from ..engine import C, fill, stroke, poly, radial, lerp, clamp, eout, eio, AMBER, WHITE, GREY, INK, heart_path

PAPER, PAPER_DK, MANILA, FOLDER_BLUE = 0xF2EEE4, 0xC9C4BA, 0xD9B26A, 0x6C9BD2
JACKETS = dict(pip=0xC9733C, barley=0x5B7F4A, zip=0x3E5C9A, urvi=0xB04A6A, gilt=0x1B1D25)
BOT_A, BOT_B, BOT_C = 0xFFE2A8, 0xFFB547, 0xE0861A

def _font(size, w='semi'): return skia.Font(E.TF[w], size)
def _ctext(cv, s, x, y, size, col, a=1.0, w='semi'):
    f = _font(size, w); cv.drawString(s, x - f.measureText(s) / 2, y, f, fill(C(col, a)))

# ---------------- phone ----------------
def handset(cv, x, y, r, col, ang=0.0):
    cv.save(); cv.translate(x, y); cv.rotate(ang)
    p = skia.Path(); p.addArc(skia.Rect(-r, -r, r, r), 200, 140)
    cv.drawPath(p, stroke(C(col), r * 0.55))
    for a in (200, 340):
        q = math.radians(a); cv.drawCircle(r * math.cos(q), r * math.sin(q), r * 0.42, fill(C(col)))
    cv.restore()

def draw_phone(cv, x, y, sc=1.0, screen='off', name='Mom', t=0.0, buzz=0.0, glow=0.0, thumb=None, ang=0.0, press=0.0):
    """phone centred at x, y (56x104 px at sc=1). screen: 'off' | 'incoming' | 'missed' | 'calling' | 'connected'.
    thumb: (u, v) in -1..1 phone coords or None; press 0..1 squashes the thumb onto the glass."""
    w, h = 28 * sc, 52 * sc
    cv.save(); cv.translate(x + buzz * 2.2 * sc * math.sin(t * 95), y); cv.rotate(ang + buzz * 2.5 * math.sin(t * 77))
    gcol = {'incoming': 0x9FC7FF, 'missed': 0xFF6A6A, 'calling': 0x9FE8B8, 'connected': 0x7CFFB0}.get(screen)
    if gcol and glow > 0: radial(cv, 0, 0, 150 * sc, gcol, 0.38 * glow)
    if buzz > 0:
        for k in range(2):
            ph = (t * 3 + k * 0.5) % 1
            for sd in (-1, 1):
                p = skia.Path(); p.addArc(skia.Rect(-w - 10 * sc - 16 * sc * ph, -h * 0.5, w + 10 * sc + 16 * sc * ph, h * 0.5), 90 * sd - 30 - (0 if sd > 0 else 180) + 180 * (sd < 0), 60)
                cv.drawPath(p, stroke(C(0xFFFFFF, 0.5 * buzz * (1 - ph)), 2.2 * sc))
    body = skia.Rect(-w, -h, w, h)
    cv.drawRoundRect(body, 10 * sc, 10 * sc, fill(C(0x14151B))); cv.drawRoundRect(body, 10 * sc, 10 * sc, stroke(C(0x6A707E), 2.2 * sc))
    sr = skia.Rect(-w + 3.5 * sc, -h + 7 * sc, w - 3.5 * sc, h - 7 * sc)
    if screen == 'off':
        cv.drawRoundRect(sr, 5 * sc, 5 * sc, fill(C(0x0A0B0F)))
        cv.drawPath(poly([(-w + 6 * sc, -h + 30 * sc), (-w + 22 * sc, -h + 10 * sc), (-w + 30 * sc, -h + 10 * sc), (-w + 6 * sc, -h + 42 * sc)]), fill(C(0xFFFFFF, 0.06)))
    else:
        top, bot = {'incoming': (0x22304C, 0x34507E), 'missed': (0x2A1C24, 0x3A2230), 'calling': (0x183828, 0x22503A), 'connected': (0x173A2A, 0x1F6A48)}[screen]
        g = skia.GradientShader.MakeLinear([(0, -h), (0, h)], [C(top), C(bot)])
        cv.drawRoundRect(sr, 5 * sc, 5 * sc, skia.Paint(AntiAlias=True, Shader=g))
        ay = -h * 0.42; ar = 12 * sc
        if screen in ('incoming', 'calling', 'connected'):
            for k in range(2):
                ph = (t * 1.2 + k * 0.5) % 1
                cv.drawCircle(0, ay, ar + 16 * sc * ph, stroke(C(0xFFFFFF, 0.35 * (1 - ph)), 1.6 * sc))
        cv.drawCircle(0, ay, ar, fill(C(0xFFE2E8))); cv.drawCircle(0, ay, ar, stroke(C(0xFFFFFF), 1.4 * sc))
        hp = heart_icon(0, ay + 1 * sc, 13 * sc); cv.drawPath(hp, fill(C(0xFF6F9A)))
        _ctext(cv, name, 0, -h * 0.02, 15 * sc, WHITE)
        if screen == 'incoming':
            _ctext(cv, 'calling', 0, h * 0.16, 7.5 * sc, 0xC9D6EE, 0.85, 'med')
            for sx, col, a in ((-1, 0xFF4D5E, 135), (1, 0x3DDC84, 0)):
                bx, by = sx * w * 0.5, h * 0.6
                cv.drawCircle(bx, by, 8.5 * sc, fill(C(col))); handset(cv, bx, by + 1 * sc, 4 * sc, WHITE, a)
        elif screen == 'missed':
            handset(cv, 0, h * 0.42, 7 * sc, 0xFF5A6A, 135)
            cv.drawLine(-2 * sc, h * 0.22, -8 * sc, h * 0.28, stroke(C(0xFF5A6A), 2 * sc)); cv.drawLine(-8 * sc, h * 0.28, -8 * sc, h * 0.22, stroke(C(0xFF5A6A), 2 * sc))
            _ctext(cv, 'missed call', 0, h * 0.18, 8 * sc, 0xFF8A94, 1.0, 'med')
            cv.drawCircle(w * 0.62, -h * 0.62, 4.5 * sc, fill(C(0xFF4D5E)))
        else:
            _ctext(cv, 'calling' if screen == 'calling' else 'connected', 0, h * 0.16, 7.5 * sc, 0xBFF5D4, 0.95, 'med')
            for k in range(7):
                hh = (3 + 9 * abs(math.sin(t * 7 + k * 1.3))) * sc * (1.0 if screen == 'connected' else 0.3)
                bx = (-12 + k * 4) * sc; cv.drawLine(bx, h * 0.36 - hh / 2, bx, h * 0.36 + hh / 2, stroke(C(0x7CFFB0), 2 * sc))
            cv.drawCircle(0, h * 0.68, 8 * sc, fill(C(0xFF4D5E))); handset(cv, 0, h * 0.68 + 1 * sc, 4 * sc, WHITE, 135)
    cv.drawRoundRect(skia.Rect(-7 * sc, -h + 2.5 * sc, 7 * sc, -h + 5 * sc), 1.2 * sc, 1.2 * sc, fill(C(0x2A2D35)))
    if thumb is not None:
        tx, ty = thumb[0] * w, thumb[1] * h; sq = 1 + 0.18 * press
        cv.drawOval(skia.Rect(tx - 9 * sc * sq, ty - 6 * sc, tx + 9 * sc * sq, ty + 22 * sc), fill(C(WHITE, 0.2), blur=5 * sc))
        cv.drawOval(skia.Rect(tx - 8 * sc * sq, ty - 5 * sc / sq, tx + 8 * sc * sq, ty + 22 * sc), fill(C(WHITE)))
        cv.drawOval(skia.Rect(tx - 8 * sc * sq, ty - 5 * sc / sq, tx + 8 * sc * sq, ty + 22 * sc), stroke(C(0xBDB8AE), 1.4 * sc))
        cv.drawOval(skia.Rect(tx - 4.5 * sc, ty - 3 * sc, tx + 4.5 * sc, ty + 4 * sc), stroke(C(0xD8D2C6), 1.2 * sc))
        if press > 0.05: cv.drawCircle(tx, ty, 6 * sc + 14 * sc * press, stroke(C(WHITE, 0.6 * (1 - press)), 2 * sc))
    cv.restore()

def heart_icon(cx, cy, w):
    k = w / 32; p = skia.Path()
    for i in range(64):
        q = i / 64 * 2 * math.pi; s = math.sin(q)
        x_ = cx + k * 16 * s ** 3; y_ = cy - k * (13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q)) - k * 2.5
        p.moveTo(x_, y_) if i == 0 else p.lineTo(x_, y_)
    p.close(); return p

def phone_flat(cv, x, y, sc=1.0, glow=0.0, buzz=0.0, t=0.0):
    """phone lying on a desk (seen from the front edge)"""
    dx = buzz * 2.5 * math.sin(t * 95)
    if glow > 0: radial(cv, x + dx, y - 4, 70 * sc, 0x9FC7FF, 0.5 * glow)
    cv.drawPath(poly([(x - 30 * sc + dx, y - 6 * sc), (x + 26 * sc + dx, y - 7 * sc), (x + 32 * sc + dx, y + 3 * sc), (x - 34 * sc + dx, y + 4 * sc)]), fill(C(0x14151B)))
    cv.drawPath(poly([(x - 26 * sc + dx, y - 5 * sc), (x + 23 * sc + dx, y - 6 * sc), (x + 27 * sc + dx, y + 1 * sc), (x - 29 * sc + dx, y + 2 * sc)]),
                fill(C(0x34507E if glow > 0 else 0x0A0B0F)))

def _phone_prop(cv, h, s, t, S):
    sc = S.get('ph_sc', 1.0)
    draw_phone(cv, h[0] + S.get('ph_dx', 0.0), h[1] - 34 * sc, sc, S.get('ph_screen', 'off'), S.get('ph_name', 'Mom'), t,
               S.get('ph_buzz', 0.0), S.get('ph_glow', 0.0), S.get('ph_thumb'), S.get('ph_ang', 0.0), S.get('ph_press', 0.0))

# ---------------- photo frame ----------------
def draw_photo_frame(cv, x, base_y, sc=1.0, t=0.0, glint=-1.0, light=0.0):
    """small standing frame; the photo is a kid's drawing of little Pip holding Mom's hand. glint 0..1 sweeps a light streak"""
    W_, H_ = 34 * sc, 40 * sc; cx, cy = x, base_y - H_ - 2 * sc
    cv.drawLine(cx + 10 * sc, cy + 10 * sc, cx + 20 * sc, base_y, stroke(C(0x5A3A22), 3 * sc))
    if light > 0: radial(cv, cx, cy, 120 * sc, 0xFFD9A0, 0.35 * light)
    fr = skia.Rect(cx - W_, cy - H_, cx + W_, cy + H_)
    cv.drawRoundRect(fr, 4 * sc, 4 * sc, fill(C(0x8A5A34))); cv.drawRoundRect(fr, 4 * sc, 4 * sc, stroke(C(0xB07A4A), 2 * sc))
    ph = skia.Rect(cx - W_ + 6 * sc, cy - H_ + 6 * sc, cx + W_ - 6 * sc, cy + H_ - 6 * sc)
    cv.drawRect(ph, fill(C(0xF6EBD6)))
    cv.save(); cv.clipRect(ph); u = sc
    ink = C(0x3A3A44); gy = cy + H_ - 13 * u
    cv.drawLine(ph.left(), gy, ph.right(), gy + 1 * u, stroke(C(0x6DBE6A), 2 * u))
    for k in range(4): cv.drawLine(ph.left() + 6 * u + k * 13 * u, gy, ph.left() + 8 * u + k * 13 * u, gy - 4 * u, stroke(C(0x6DBE6A), 1.4 * u))
    sx, sy = cx + 18 * u, cy - 22 * u
    cv.drawCircle(sx, sy, 5 * u, fill(C(0xFFC63A)))
    for k in range(8):
        q = math.radians(k * 45 + t * 10); cv.drawLine(sx + 7 * u * math.cos(q), sy + 7 * u * math.sin(q), sx + 10 * u * math.cos(q), sy + 10 * u * math.sin(q), stroke(C(0xFFC63A), 1.4 * u))
    # mom: taller, long hair, dress
    mx, mh = cx - 9 * u, gy
    cv.drawPath(poly([(mx - 7 * u, mh - 10 * u), (mx + 7 * u, mh - 10 * u), (mx + 2 * u, mh - 26 * u), (mx - 2 * u, mh - 26 * u)]), fill(C(0xE98AA8)))
    cv.drawLine(mx - 3 * u, mh - 10 * u, mx - 4 * u, mh, stroke(ink, 1.5 * u)); cv.drawLine(mx + 3 * u, mh - 10 * u, mx + 4 * u, mh, stroke(ink, 1.5 * u))
    cv.drawOval(skia.Rect(mx - 7.5 * u, mh - 40 * u, mx + 7.5 * u, mh - 22 * u), fill(C(0x4A3A30)))
    cv.drawCircle(mx, mh - 32 * u, 6 * u, fill(C(WHITE))); cv.drawCircle(mx, mh - 32 * u, 6 * u, stroke(ink, 1.2 * u))
    p = skia.Path(); p.moveTo(mx - 2.5 * u, mh - 30 * u); p.quadTo(mx, mh - 28 * u, mx + 2.5 * u, mh - 30 * u); cv.drawPath(p, stroke(ink, 1 * u))
    cv.drawCircle(mx - 2 * u, mh - 33 * u, 0.8 * u, fill(ink)); cv.drawCircle(mx + 2 * u, mh - 33 * u, 0.8 * u, fill(ink))
    # kid pip: small, cowlick
    kx = cx + 7 * u
    cv.drawLine(kx, mh - 8 * u, kx, mh - 15 * u, stroke(ink, 1.5 * u))
    cv.drawLine(kx, mh - 8 * u, kx - 2.5 * u, mh, stroke(ink, 1.5 * u)); cv.drawLine(kx, mh - 8 * u, kx + 2.5 * u, mh, stroke(ink, 1.5 * u))
    cv.drawLine(kx, mh - 14 * u, mx + 5 * u, mh - 19 * u, stroke(ink, 1.5 * u))      # holding hands
    cv.drawLine(kx, mh - 14 * u, kx + 5 * u, mh - 10 * u, stroke(ink, 1.5 * u))
    cv.drawCircle(kx, mh - 20 * u, 5 * u, fill(C(WHITE))); cv.drawCircle(kx, mh - 20 * u, 5 * u, stroke(ink, 1.2 * u))
    cl = skia.Path(); cl.moveTo(kx - 1 * u, mh - 25 * u); cl.quadTo(kx + 1 * u, mh - 30 * u, kx + 4 * u, mh - 28 * u); cv.drawPath(cl, stroke(ink, 1.2 * u))
    p = skia.Path(); p.moveTo(kx - 2 * u, mh - 18.5 * u); p.quadTo(kx, mh - 16.5 * u, kx + 2 * u, mh - 18.5 * u); cv.drawPath(p, stroke(ink, 1 * u))
    cv.drawCircle(kx - 1.6 * u, mh - 21 * u, 0.7 * u, fill(ink)); cv.drawCircle(kx + 1.6 * u, mh - 21 * u, 0.7 * u, fill(ink))
    if 0 <= glint <= 1:
        gx = ph.left() - 20 * u + (ph.width() + 40 * u) * glint
        cv.drawPath(poly([(gx, ph.top()), (gx + 9 * u, ph.top()), (gx - 9 * u, ph.bottom()), (gx - 18 * u, ph.bottom())]), fill(C(0xFFFFFF, 0.45)))
    cv.drawRect(ph, fill(C(0xFFFFFF, 0.04)))
    cv.restore()

# ---------------- paper ----------------
def draw_paper_tower(cv, x, base_y, h, t=0.0, wobble=0.0, sq=0.0, seed=1, w=112, alpha=1.0):
    """a teetering tower of papers and folders standing on base_y; wobble = sway (deg-ish), sq = squash"""
    if h <= 2: return
    r = random.Random(seed); y = base_y; layers = []
    while base_y - y < 2000:
        th = r.uniform(7, 13); kind = r.random(); layers.append((th, r.uniform(-7, 7), kind, r.uniform(0.86, 1.04))); y -= th
    cv.save(); cv.translate(x, base_y); cv.scale(1 + sq, 1 - sq)
    acc = 0.0
    for th, off, kind, ww in layers:
        if acc >= h: break
        th2 = min(th, h - acc); yy = -acc - th2; k = (acc / max(h, 1)) ** 1.6
        dx = off + wobble * 3.2 * k * (h / 100)
        col = MANILA if kind > 0.82 else (FOLDER_BLUE if kind > 0.74 else (PAPER if kind > 0.2 else 0xE4DFD3))
        rr = skia.Rect(dx - w / 2 * ww, yy, dx + w / 2 * ww, yy + th2)
        cv.drawRect(rr, fill(C(col, alpha))); cv.drawLine(rr.left(), yy + th2, rr.right(), yy + th2, stroke(C(0xA9A396, 0.9 * alpha), 1.2))
        if kind > 0.82: cv.drawRect(skia.Rect(dx + w / 2 * ww - 22, yy - 4, dx + w / 2 * ww - 6, yy + 1), fill(C(MANILA, alpha)))
        acc += th
    cv.restore()

def draw_sheet(cv, x, y, ang=0.0, sc=1.0, a=1.0):
    cv.save(); cv.translate(x, y); cv.rotate(ang)
    r = skia.Rect(-14 * sc, -18 * sc, 14 * sc, 18 * sc)
    cv.drawRect(r, fill(C(PAPER, a))); cv.drawRect(r, stroke(C(PAPER_DK, a), 1.2 * sc))
    for k in range(5): cv.drawLine(-9 * sc, -11 * sc + k * 6 * sc, (9 - 4 * (k % 2)) * sc, -11 * sc + k * 6 * sc, stroke(C(0x8A8F99, 0.8 * a), 1.3 * sc))
    cv.restore()

def _sheet_prop(cv, h, s, t, S):
    draw_sheet(cv, h[0] + 4 * s, h[1] - 16 * s, S.get('sheet_ang', -8), s * 1.1)

def draw_paper_plane(cv, x, y, ang=0.0, sc=1.0, fold=1.0, a=1.0):
    """fold 0 = flat sheet, 1 = folded plane pointing along ang (deg, 0 = right)"""
    S0 = [(12, -15), (-12, -15), (-12, 15), (12, 15)]
    P1 = [(20, 0), (-16, -11), (-10, 1), (-16, 9)]
    k = eio(clamp(fold)); pts = [(lerp(a_[0], b[0], k) * sc, lerp(a_[1], b[1], k) * sc) for a_, b in zip(S0, P1)]
    cv.save(); cv.translate(x, y); cv.rotate(ang * k)
    cv.drawPath(poly(pts), fill(C(PAPER, a))); cv.drawPath(poly(pts), stroke(C(PAPER_DK, a), 1.4 * sc))
    if k > 0.3:
        cv.drawPath(poly([pts[0], pts[2], pts[3]]), fill(C(0xD8D2C6, a * k)))
        cv.drawLine(*pts[0], *pts[2], stroke(C(0x9A958B, a * k), 1.3 * sc))
    cv.restore()

# ---------------- helper bot ----------------
def draw_helper_bot(cv, x, y, sc=1.0, t=0.0, spin=0.0, wink=0.0, glow=1.0, squash=0.0, look=(0.0, 0.0), wave=0.0, happy=1.0):
    """small round amber helper bot with a pixel face. spin in turns (0..n), wink 0..1, squash +/-, wave 0..1 waves the arms"""
    if sc <= 0.01: return
    R = 30 * sc
    if glow > 0:
        radial(cv, x, y, R * 3.2, AMBER, 0.28 * glow); radial(cv, x, y + R * 1.25, R * 1.4, 0xFFE2A8, 0.35 * glow, sy=0.35)
    cv.save(); cv.translate(x, y); cv.scale(1 + squash, 1 - squash)
    ph = spin * 2 * math.pi; cs, sn = math.cos(ph), math.sin(ph)
    for sd in (-1, 1):
        ax = sd * R * 0.98 * (abs(cs) * 0.7 + 0.3)
        a = math.radians(sd * (35 + 50 * wave * (0.5 + 0.5 * math.sin(t * 14 + sd))))
        ex, ey = ax + sd * 14 * sc * math.cos(a), 6 * sc - 14 * sc * math.sin(a) * 1.0
        cv.drawLine(ax, 4 * sc, ex, ey, stroke(C(BOT_A), 4.5 * sc)); cv.drawCircle(ex, ey, 4.2 * sc, fill(C(BOT_A)))
    sway = 6 * math.sin(t * 4)
    tip = (6 * sc * math.sin(t * 4), -R - 16 * sc)
    cv.drawLine(0, -R + 2 * sc, *tip, stroke(C(0xC98A18), 3 * sc))
    radial(cv, *tip, 12 * sc, 0xFFF0C8, 0.8); cv.drawCircle(*tip, 4.6 * sc, fill(C(0xFFF6DC)))
    g = skia.GradientShader.MakeRadial((-R * 0.35, -R * 0.4), R * 1.6, [C(BOT_A), C(BOT_B), C(BOT_C)], [0, 0.45, 1])
    cv.drawCircle(0, 0, R, skia.Paint(AntiAlias=True, Shader=g)); cv.drawCircle(0, 0, R, stroke(C(0xFFF0C8, 0.8), 2 * sc))
    cv.drawOval(skia.Rect(-R * 0.6, -R * 0.85, -R * 0.05, -R * 0.55), fill(C(0xFFFFFF, 0.45)))
    if cs > -0.2:
        fw = 21 * sc * max(0.15, cs); fx = R * 0.42 * sn
        face = skia.Rect(fx - fw, -12 * sc, fx + fw, 13 * sc)
        cv.drawRoundRect(face, 8 * sc, 8 * sc, fill(C(0x24170A))); cv.drawRoundRect(face, 8 * sc, 8 * sc, stroke(C(0x8A5A14), 1.5 * sc))
        px = 3.2 * sc; ecol = C(0xFFF3D6); k = max(0.15, cs)
        bl = 1 - math.exp(-(((t + 1.3) % 3.1 - 0.1) / 0.06) ** 2)
        for sd in (-1, 1):
            exx = fx + sd * 8 * sc * k + look[0] * 2 * sc; eyy = -3 * sc + look[1] * 2 * sc
            if sd > 0 and wink > 0.5:
                for i, dy in ((-1.5, 1), (-0.5, 0), (0.5, 0), (1.5, 1)): cv.drawRect(skia.Rect(exx + i * px * k - px * k * 0.6, eyy + dy * px * 1.1 - px * 0.6, exx + i * px * k + px * k * 0.6, eyy + dy * px * 1.1 + px * 0.6), fill(ecol))
            else:
                hh = 2.2 * px * bl
                cv.drawRect(skia.Rect(exx - px * k, eyy - hh / 2, exx + px * k, eyy + hh / 2), fill(ecol))
        for i, dy in ((-2, 0), (-1, 1), (0, 1.3), (1, 1), (2, 0)):
            mx = fx + i * px * 1.05 * k; my = 6 * sc + dy * px * 0.8 * happy
            cv.drawRect(skia.Rect(mx - px * k * 0.5, my, mx + px * k * 0.5, my + px * 0.9), fill(ecol))
        for sd in (-1, 1): cv.drawRect(skia.Rect(fx + sd * 14 * sc * k - 2 * sc, 2 * sc, fx + sd * 14 * sc * k + 2 * sc, 4.5 * sc), fill(C(0xFF8C5A, 0.8)))
    for sd in (-1, 1):
        cv.drawRoundRect(skia.Rect(sd * R - 4 * sc, -7 * sc, sd * R + 4 * sc, 7 * sc), 3 * sc, 3 * sc, fill(C(0xC98A18)))
    cv.restore()

# ---------------- jackets ----------------
def draw_jacket_worn(cv, c, G, color=None, k=1.0):
    """open jacket over the torso (panels from the shoulders, the chest stays open so Pip's heart shows)"""
    if k <= 0: return
    s = c['s']; col = color if color is not None else JACKETS.get(c['key'], 0x6A6A6A)
    top, hip = G['top'], G['hip']
    half = (c['belly'][0] + 10) * s if c['body'] == 'round' else 32 * s; inner = 17 * s
    dk = oc.lerp_col(col, 0x000000, 0.35); hi = oc.lerp_col(col, 0xFFFFFF, 0.25)
    for sd in (-1, 1):
        ys = lambda yy: top[1] + (yy - top[1]) * k
        P = [(top[0] + sd * inner * 0.7, top[1] + 1 * s), (top[0] + sd * half * 0.85, top[1] + 3 * s),
             (hip[0] + sd * (half + 4 * s), ys(hip[1] + 34 * s)), (hip[0] + sd * inner, ys(hip[1] + 34 * s))]
        cv.drawPath(poly(P), fill(C(col))); cv.drawPath(poly(P), stroke(C(dk), 2 * s))
        lap = poly([(top[0] + sd * inner * 0.7, top[1] + 1 * s), (top[0] + sd * (inner + 14 * s), top[1] + 4 * s), (top[0] + sd * inner, ys(top[1] + 48 * s))])
        cv.drawPath(lap, fill(C(hi)))
        py = ys(lerp(top[1], hip[1], 0.7)); cv.drawLine(top[0] + sd * (inner + 6 * s), py, top[0] + sd * (half - 2 * s), py, stroke(C(dk), 2 * s))

def draw_jacket_draped(cv, c, color=None):
    """jacket hung over the chair back"""
    s = c['s']; x = c['x']; y0 = c['seat'] - 132 * s; col = color if color is not None else JACKETS.get(c['key'], 0x6A6A6A)
    dk = oc.lerp_col(col, 0x000000, 0.35)
    cv.drawRoundRect(skia.Rect(x - 54 * s, y0 - 4 * s, x + 54 * s, y0 + 16 * s), 8 * s, 8 * s, fill(C(col)))
    p = poly([(x - 54 * s, y0 + 8 * s), (x - 30 * s, y0 + 8 * s), (x - 34 * s, y0 + 92 * s), (x - 60 * s, y0 + 88 * s)])
    cv.drawPath(p, fill(C(col))); cv.drawPath(p, stroke(C(dk), 2 * s))
    p2 = poly([(x + 40 * s, y0 + 8 * s), (x + 56 * s, y0 + 8 * s), (x + 62 * s, y0 + 70 * s), (x + 48 * s, y0 + 72 * s)])
    cv.drawPath(p2, fill(C(dk)))

def _jacket_hold(cv, h, s, t, S):
    col = S.get('jacket_col', 0xC9733C); x, y = h
    p = skia.Path(); p.moveTo(x - 8 * s, y); p.cubicTo(x - 40 * s, y + 10 * s, x - 34 * s, y + 70 * s, x - 10 * s, y + 80 * s)
    p.lineTo(x + 22 * s, y + 76 * s); p.cubicTo(x + 30 * s, y + 40 * s, x + 20 * s, y + 10 * s, x + 8 * s, y); p.close()
    cv.drawPath(p, fill(C(col))); cv.drawPath(p, stroke(C(oc.lerp_col(col, 0, 0.35)), 2 * s))

# ---------------- laptop ----------------
def draw_laptop(cv, x, D, s, open_k=1.0, on=0.0, label=None, t=0.0, glow=0.0, check=0.0):
    """laptop on a desk at x (desk top D). open_k 0 closed .. 1 open; the screen faces the sitter (seen in perspective)"""
    base = [(x - 66 * s, D - 10 * s), (x + 50 * s, D - 13 * s), (x + 60 * s, D + 4 * s), (x - 74 * s, D + 8 * s)]
    cv.drawPath(poly(base), fill(C(0x3A3E48))); cv.drawPath(poly(base), stroke(C(0x6A707E), 1.6 * s))
    for r_ in range(3):
        for k in range(10):
            kx = x - 58 * s + k * 10.5 * s + r_ * -2 * s; ky = D - 7 * s + r_ * 4.2 * s
            cv.drawRect(skia.Rect(kx, ky, kx + 7 * s, ky + 2.4 * s), fill(C(0x5C6270)))
    k = eout(clamp(open_k)); hx0, hy0, hx1, hy1 = x - 62 * s, D - 11 * s, x + 48 * s, D - 14 * s
    vx, vy = lerp(6 * s, -14 * s, k), lerp(16 * s, -104 * s, k)
    lid = [(hx0, hy0), (hx1, hy1), (hx1 + vx, hy1 + vy - 8 * s * k), (hx0 + vx, hy0 + vy)]
    if on > 0 or glow > 0: radial(cv, x - 4 * s, D - 60 * s * k, 150 * s, 0x9FC7FF if check <= 0 else AMBER, (0.12 * on + 0.3 * glow) * k)
    cv.drawPath(poly(lid), fill(C(0x2A2D35))); cv.drawPath(poly(lid), stroke(C(0x7A808E), 1.8 * s))
    if k > 0.35:
        inset = [(lid[0][0] + 6 * s, lid[0][1] - 5 * s * k), (lid[1][0] - 6 * s, lid[1][1] - 5 * s * k), (lid[2][0] - 6 * s, lid[2][1] + 6 * s), (lid[3][0] + 6 * s, lid[3][1] + 6 * s)]
        a = clamp((k - 0.35) / 0.4)
        cv.drawPath(poly(inset), fill(C(0x101420, a)))
        if on > 0:
            g = skia.GradientShader.MakeLinear([(0, inset[2][1]), (0, inset[0][1])], [C(0x2A3B66, on * a), C(0x1A2440, on * a)])
            cv.drawPath(poly(inset), skia.Paint(AntiAlias=True, Shader=g))
            cx_ = (inset[0][0] + inset[1][0] + inset[2][0] + inset[3][0]) / 4; cy_ = (inset[0][1] + inset[1][1] + inset[2][1] + inset[3][1]) / 4
            if label:
                radial(cv, cx_, cy_ - 8 * s, 34 * s, AMBER, 0.45 * on * a); cv.drawCircle(cx_, cy_ - 10 * s, 9 * s, fill(C(BOT_B, on * a)))
                cv.drawRect(skia.Rect(cx_ - 4 * s, cy_ - 12 * s, cx_ - 2 * s, cy_ - 8 * s), fill(C(0x24170A, on * a))); cv.drawRect(skia.Rect(cx_ + 2 * s, cy_ - 12 * s, cx_ + 4 * s, cy_ - 8 * s), fill(C(0x24170A, on * a)))
                _ctext(cv, label, cx_, cy_ + 16 * s, 13 * s, WHITE, on * a)
            else:
                for i in range(5): cv.drawLine(inset[3][0] + 10 * s, cy_ - 22 * s + i * 11 * s, inset[3][0] + (40 + 25 * (i % 3)) * s, cy_ - 23 * s + i * 11 * s, stroke(C(0xDDE8FF, 0.6 * on * a), 3 * s))
            if check > 0:
                cv.drawPath(poly(inset), fill(C(AMBER, 0.25 * check * a)))
                pc = poly([(cx_ - 14 * s, cy_), (cx_ - 4 * s, cy_ + 10 * s), (cx_ + 16 * s, cy_ - 12 * s)], False)
                cv.drawPath(pc, stroke(C(0xFFF0C8, check * a), 5 * s))

def screen_check(cv, mx, top, s, k):
    """amber 'done' glow + check mark over a desk monitor (monitor centre x, desk top)"""
    if k <= 0: return
    cx, cy = mx - 3 * s, top - 92 * s
    radial(cv, cx, cy, 110 * s, AMBER, 0.45 * k)
    pc = poly([(cx - 20 * s, cy), (cx - 6 * s, cy + 14 * s), (cx + 22 * s, cy - 16 * s)], False)
    cv.drawPath(pc, stroke(C(0xFFF0C8, k), 7 * s))

oc.PROP_DRAWERS.update(phone=_phone_prop, sheet=_sheet_prop, jacket_hold=_jacket_hold)
