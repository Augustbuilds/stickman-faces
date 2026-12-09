"""Caption helpers: the top hook/step captions and the thick word-by-word ending caption.

caps  = [(t0, t1, lines), ...]  where lines = [[(text, color), ...], ...]  (one inner list per line; color WHITE or AMBER)
words = [[(word, highlight 0/1), ...], ...]  one inner list per line of the ending caption (highlight 1 = amber key word)
A caption starting at t0 == 0 is fully visible on frame 0 (no fade-in), later ones rise in. Letters start ~240 px from the top.
"""
import math
import skia
from .engine import C, fill, stroke, eio, eout, prog, W, AMBER, WHITE, TF, TF_SERIF

TOP = 240            # y of the caption block's top (phone safe zone)
SIZE = 72

def spring(u, f=2.2, d=5.0):
    return 1 - math.exp(-d * u) * math.cos(2 * math.pi * f * u) if u > 0 else 0.0

def cap_a(t, t0, t1):
    return (1.0 if t0 == 0 else eout(prog(t, t0, t0 + 0.4))) * (1 - eio(prog(t, t1 - 0.35, t1)))

def cap_alpha(t, caps, end_t0=None):
    a = 0
    for t0, t1, _ in caps:
        if t0 <= t < t1: a = max(a, cap_a(t, t0, t1))
    if end_t0 is not None and t >= end_t0: a = max(a, eout(prog(t, end_t0, end_t0 + 0.4)))
    return a

def top_shade(cv, t, caps, end_t0=None, h=480, h_end=560):
    """soft dark gradient behind the caption so it reads on any background"""
    a = cap_alpha(t, caps, end_t0)
    if a <= 0: return
    hh = h_end if (end_t0 is not None and t >= end_t0) else h
    g = skia.GradientShader.MakeLinear([(0, 0), (0, hh)], [C(0x000000, 0.72 * a), C(0x000000, 0.5 * a), C(0x000000, 0)], [0, 0.55, 1])
    cv.drawRect(skia.Rect(0, 0, W, hh), skia.Paint(Shader=g))

def top_caption(cv, t, caps, size=SIZE, top=TOP):
    for t0, t1, lines in caps:
        if not (t0 <= t < t1): continue
        a = cap_a(t, t0, t1); rise = 0 if t0 == 0 else 16 * (1 - eout(prog(t, t0, t0 + 0.4)))
        f = skia.Font(TF['semi'], size); asc = abs(f.getMetrics().fAscent) * 0.72
        y0 = top + asc + rise; gap = size * 1.2
        for i, parts in enumerate(lines):
            tw = sum(f.measureText(p) for p, _ in parts); x = W / 2 - tw / 2; y = y0 + i * gap
            for p, c in parts:
                cv.drawString(p, x, y, f, fill(C(0, 0.85 * a), blur=22))
                if c == AMBER: cv.drawString(p, x, y, f, fill(C(c, 0.5 * a), blur=18))
                cv.drawString(p, x, y, f, fill(C(c, a))); x += f.measureText(p)

def end_caption(cv, t, words, t0, word_dt=0.3, size=104, top=TOP):
    """thick serif ending caption, one word at a time (heavy stroke), highlighted words in amber. Hold the last frame ~2 s after it."""
    if t < t0: return
    f = skia.Font(TF_SERIF, size); sp = f.measureText(' ')
    k = 0; asc = abs(f.getMetrics().fAscent) * 0.70
    ycs = [top + asc + i * size * 1.12 for i in range(len(words))]
    for li, line in enumerate(words):
        tw = sum(f.measureText(w) for w, _ in line) + sp * (len(line) - 1); x = W / 2 - tw / 2
        for w, hi in line:
            tk = t0 + k * word_dt; k += 1
            u = eout(prog(t, tk, tk + 0.36)); ww = f.measureText(w)
            if u > 0:
                col = AMBER if hi else 0xFBF6EC; y = ycs[li] + 18 * (1 - u)
                cv.save(); cx = x + ww / 2; cv.translate(cx, y); s = 0.85 + 0.15 * spring(prog(t, tk, tk + 0.6), 1.5, 5); cv.scale(s, s); cv.translate(-cx, -y)
                cv.drawString(w, x, y, f, fill(C(0, 0.9 * u), blur=26))
                if hi: cv.drawString(w, x, y, f, fill(C(AMBER, 0.55 * u * (0.8 + 0.2 * math.sin(t * 3))), blur=22))
                cv.drawString(w, x, y, f, stroke(C(col, u), 4.5))
                cv.drawString(w, x, y, f, fill(C(col, u)))
                cv.restore()
            x += ww + sp

def end_time(words, t0, word_dt=0.3):
    """when the last ending word has fully appeared"""
    return t0 + (sum(len(l) for l in words) - 1) * word_dt + 0.6

def labels(cv, t, caps, end_words=None, end_t0=None, word_dt=0.3, size=SIZE, end_size=104, shade_h=480, shade_h_end=560):
    """shade + top captions + ending caption, in one call (use as your story's labels(cv, t))"""
    top_shade(cv, t, caps, end_t0 if end_words else None, shade_h, shade_h_end)
    top_caption(cv, t, caps, size)
    if end_words: end_caption(cv, t, end_words, end_t0, word_dt, end_size)
