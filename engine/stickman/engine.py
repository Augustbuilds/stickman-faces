"""Core drawing kit: canvas size, palette, easing, paint helpers, the heartbeat and heart shape, fonts, optional watermark.

Everything draws in "world pixels" on a 1080x1920 canvas. The renderer scales that down for --preview.
"""
import math, os, subprocess
import numpy as np
import skia

# ---------------- canvas + palette ----------------
W, H, FPS = 1080, 1920, 30
AMBER, WHITE, GREY, INK = 0xFFB547, 0xF2F0EB, 0xA7A39B, 0x0A0A0D
BG = (10, 10, 13)
HEART_RED = 0xFF2D4B

def C(h, a=1.0):
    """0xRRGGBB + alpha 0..1 -> skia color"""
    a = max(0.0, min(1.0, a))
    return skia.ColorSetARGB(int(a * 255), (h >> 16) & 255, (h >> 8) & 255, h & 255)

# ---------------- math / easing ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def prog(t, a, b): return clamp((t - a) / (b - a))          # 0..1 progress of t between a and b
def eio(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x): return 1 - (1 - x) ** 3
def ein(x): return x ** 3
def pulse(t, a, b, fade=0.4):                                 # 0 -> 1 -> 0 window
    return eio(prog(t, a, a + fade)) * (1 - eio(prog(t, b - fade, b)))

# ---------------- paint helpers ----------------
def stroke(color, w, blur=0):
    p = skia.Paint(AntiAlias=True, Color=color, Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p

def fill(color, blur=0):
    p = skia.Paint(AntiAlias=True, Color=color)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p

def poly(pts, close=True):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    if close: p.close()
    return p

def radial(cv, x, y, r, color, a, sy=1.0):
    """soft radial glow"""
    g = skia.GradientShader.MakeRadial((x, y), r, [C(color, a), C(color, 0)])
    cv.save(); cv.translate(x, y); cv.scale(1, sy); cv.translate(-x, -y)
    cv.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Shader=g)); cv.restore()

# ---------------- the heart ----------------
def heartbeat(t):
    """0..1 'lub-dub' envelope, 1.05 s period"""
    u = t % 1.05
    return math.exp(-(u / 0.07) ** 2) + 0.6 * math.exp(-((u - 0.2) / 0.07) ** 2)

def heart_path(cx, cy, w):
    """heart outline centred near (cx, cy), w px wide"""
    k = w / 32; p = skia.Path()
    for i in range(96):
        q = i / 96 * 2 * math.pi; s = math.sin(q)
        x_ = cx + k * 16 * s ** 3
        y_ = cy - k * (13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q)) - k * 2.5
        p.moveTo(x_, y_) if i == 0 else p.lineTo(x_, y_)
    p.close(); return p

def heart_shape(cv, cx, cy, w, alpha=1.0, col=HEART_RED, edge=0x96101E):
    """filled heart with a dark edge and a small highlight"""
    p = heart_path(cx, cy, w)
    cv.drawPath(p, fill(C(col, alpha))); cv.drawPath(p, stroke(C(edge, 0.9 * alpha), max(0.5, w * 0.07)))
    cv.drawCircle(cx - w * 0.2, cy - w * 0.24, w * 0.09, fill(C(0xFFD3DA, 0.85 * alpha)))

# ---------------- fonts ----------------
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
def _face(fname):
    p = os.path.join(FD, fname)
    tf = skia.Typeface.MakeFromFile(p) if os.path.exists(p) else None
    return tf or skia.Typeface.MakeDefault()            # graceful fallback if a font file was removed
TF = dict(reg=_face('InterDisplay-Regular.otf'), med=_face('InterDisplay-Medium.otf'), semi=_face('InterDisplay-SemiBold.otf'),
          thin=_face('InterDisplay-ExtraLight.otf'), ui=_face('Inter-Medium.otf'))
TF_SERIF = _face('SourceSerifPro-Black.ttf')            # ending captions

# ---------------- optional watermark ----------------
class Watermark:
    """Optional corner mark. `path` may be an image (png/jpg/webp) or a video with alpha (mov/webm/gif).
    Off by default: the renderer only builds one when you pass --watermark PATH."""
    def __init__(self, path, size=110):
        self.size = size; self.frames = []
        if not path: return
        if not os.path.exists(path): raise FileNotFoundError(f'watermark not found: {path}')
        if path.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            img = skia.Image.open(path)
            if img is None: raise ValueError(f'cannot decode watermark image: {path}')
            self.frames = [img]; return
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={FPS},scale={size}:{size}', '-f', 'rawvideo',
                              '-pix_fmt', 'rgba', '-'], capture_output=True).stdout
        arr = np.frombuffer(raw, np.uint8).reshape(-1, size, size, 4)
        self.frames = [skia.Image.fromarray(np.ascontiguousarray(f), colorType=skia.kRGBA_8888_ColorType,
                                            alphaType=skia.kUnpremul_AlphaType) for f in arr]
    def draw(self, cv, t, cx=W - 92, cy=H - 92, a=0.9):
        """loops with time t; a = opacity (the renderer fades it in after 1 s)"""
        if not self.frames or a <= 0: return
        img = self.frames[int(t * FPS) % len(self.frames)]; s = self.size
        cv.drawImageRect(img, skia.Rect(cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2),
                         skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alpha=int(255 * clamp(a))))
