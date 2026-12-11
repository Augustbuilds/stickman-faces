"""python render.py [--frames t ...] [--full] [--audio-only]"""
import sys, os, subprocess, json, wave, math, random
sys.path.insert(0, '/workspace/stick/stick-engine'); sys.path.insert(0, '/workspace/stick/cast'); sys.path.insert(0, '/workspace/stick/work/heard'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, skia
import engine as E
import color_export as CE
import story_standup_v4 as st
W, H, FPS = E.W, E.H, E.FPS
WORK = '/workspace/stick/work/standup'
REN = '/workspace/stick/renders'
VIG = skia.GradientShader.MakeRadial((540, 980), 1250, [E.C(0, 0), E.C(0, 0), E.C(0, 0.26)], [0, 0.62, 1])
LOGO = None
LOGO_SIZE = 170      # mov is 336 with a ~184px visible mark → ~91px visible
CX, CY = 540, 1250

def draw(t, arr):
    global LOGO
    if LOGO is None: LOGO = E.Logo(LOGO_SIZE)
    with skia.Surface(arr) as cv:
        cv.clear(skia.ColorSetRGB(*E.BG))
        cx, cy, z = st.cam(t)
        cv.save(); cv.translate(W / 2, H / 2); cv.scale(z, z); cv.translate(-cx, -cy)
        st.scene(cv, t); cv.restore()
    L = int(round(st.whip_blur(t)))
    if L >= 3:                                     # light vertical motion blur on the whip pan (scene only, not text/logo)
        a = arr.astype(np.float32); c = np.cumsum(np.pad(a, ((L // 2 + 1, L - L // 2), (0, 0), (0, 0)), mode='edge'), axis=0)
        arr[:] = np.clip((c[L:L + H] - c[:H]) / L, 0, 255).astype(np.uint8)
    with skia.Surface(arr) as cv:
        cv.drawPaint(skia.Paint(Shader=VIG))
        st.labels(cv, t)
        LOGO.draw(cv, t, W - 92, H - 92, LOGO_SIZE, 0.9 * E.prog(t, 1.0, 1.6))
    return arr

def render_one(fi):
    arr = np.zeros((H, W, 4), np.uint8); draw(fi / FPS, arr)
    return np.ascontiguousarray(arr[:, :, :3]).tobytes()

# ---------------- sound ----------------
SR = 44100
def place(buf, sig, at, gain):
    if sig is None: return
    i = int(at * SR)
    if i < 0: sig = sig[-i:]; i = 0
    if i >= len(buf): return
    j = min(len(buf), i + len(sig)); buf[i:j] += gain * sig[:j - i]

_rng = np.random.default_rng(7)
def click(seed):
    r = np.random.default_rng(seed); n = int(0.018 * SR); tt = np.arange(n) / SR
    x = r.standard_normal(n); x = np.diff(np.concatenate([[0], x]))          # bright
    x *= np.exp(-tt / 0.0022)
    body = np.sin(2 * np.pi * r.uniform(1400, 2200) * tt) * np.exp(-tt / 0.004) * 0.5
    s = x + body; return s / np.abs(s).max()
def clink(seed, dur=0.22):
    r = np.random.default_rng(seed); n = int(dur * SR); tt = np.arange(n) / SR
    s = np.zeros(n)
    for f, a, d in ((r.uniform(2900, 3300), 1.0, 0.07), (r.uniform(4300, 4700), 0.6, 0.05), (r.uniform(6100, 6600), 0.35, 0.035), (r.uniform(1800, 2000), 0.25, 0.09)):
        s += a * np.sin(2 * np.pi * f * tt + r.uniform(0, 6)) * np.exp(-tt / d)
    s[:40] *= np.linspace(0, 1, 40)
    return s / np.abs(s).max()
def clap(seed):
    r = np.random.default_rng(seed); n = int(0.06 * SR); tt = np.arange(n) / SR
    x = r.standard_normal(n); x = x - np.convolve(x, np.ones(6) / 6, 'same')
    env = np.exp(-tt / 0.012) + 0.6 * np.exp(-((tt - 0.008) / 0.004) ** 2)
    s = x * env; return s / np.abs(s).max()
def thump(f=52, dur=0.25):
    n = int(dur * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * (f + 30 * np.exp(-tt / 0.03)) * tt) * np.exp(-tt / 0.07); s[:60] *= np.linspace(0, 1, 60)
    return s / np.abs(s).max()
def pop_snd(seed):
    r = np.random.default_rng(seed); n = int(0.12 * SR); tt = np.arange(n) / SR
    s = r.standard_normal(n) * np.exp(-tt / 0.015) + np.sin(2 * np.pi * 300 * tt * (1 + 2 * tt)) * np.exp(-tt / 0.03)
    return s / np.abs(s).max()

def boing(dur=0.5):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 220 + 160 * np.sin(2 * np.pi * 9 * tt) * np.exp(-tt / 0.18)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.16); return s / np.abs(s).max()
def whir(dur, f0, f1):
    n = int(dur * SR); tt = np.arange(n) / SR; f = f0 + (f1 - f0) * (tt / dur) ** 1.3
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sign(np.sin(3 * ph))) * (0.7 + 0.3 * np.sin(2 * np.pi * 24 * tt))
    s *= np.clip(tt / 0.1, 0, 1) * np.clip((dur - tt) / 0.1, 0, 1); return s / np.abs(s).max()
def rattle(dur, seed=0):
    r = np.random.default_rng(seed); n = int(dur * SR); s = np.zeros(n)
    for k in range(int(dur * 28)):
        i = int(r.uniform(0, n - 800)); c = click(int(r.integers(0, 99))); s[i:i + len(c)] += c[:n - i] * r.uniform(0.4, 1)
    return s / np.abs(s).max()

def audio(path):
    """v4: audio regenerated for the new act 2 / act 3 timing (audio_standup_v4.py, music + sfx only)"""
    import audio_standup_v4 as A; A.audio(path)

def loudnorm(src, dst):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', src, '-af', 'loudnorm=I=-15.5:TP=-2.4:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    af = (f"loudnorm=I=-15.5:TP=-2.4:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.6:level=false:attack=2:release=60")
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-af', af, '-ar', '48000', dst], check=True)

def frames(ts, d, size=(540, 960)):
    from PIL import Image
    os.makedirs(d, exist_ok=True); arr = np.zeros((H, W, 4), np.uint8); out = []
    for v in ts:
        draw(v, arr); p = f'{d}/f_{v:05.2f}.png'
        im = Image.fromarray(np.ascontiguousarray(arr[:, :, :3]))
        (im if size is None else im.resize(size, Image.LANCZOS)).save(p); out.append(p)
    return out

LOSSLESS = f'{WORK}/standup_v4_lossless.mkv'
def encode(src, wav, dst, abr, vb='9.3M', mx='12M'):
    """two-pass x264 (slower, tune animation) from the RGB lossless master; BT.709 limited-range conversion + tags (stick-engine/color_export.py)"""
    CE.encode_master(src, wav, dst, abr, vb, mx, passlog=f'{WORK}/x264_{os.path.basename(dst)}')

if __name__ == '__main__':
    a = sys.argv
    if '--frames' in a:
        ts = [float(v) for v in a[a.index('--frames') + 1:] if not v.startswith('-')]
        ps = frames(ts, f'{WORK}/qa_v4', None if '--full' in a else (540, 960))
        if '--sheet' in a:
            from PIL import Image
            ims = [Image.open(p) for p in ps]; w, h = ims[0].size; cols = min(7, len(ims)); rows = (len(ims) + cols - 1) // cols
            sh = Image.new('RGB', (w * cols, h * rows)); [sh.paste(im, ((i % cols) * w, (i // cols) * h)) for i, im in enumerate(ims)]
            sh.save(f'{WORK}/qa_v4/sheet.png'); print('sheet')
        sys.exit()
    wav, wav2 = f'{WORK}/mix_v4.wav', f'{WORK}/norm_v4.wav'
    audio(wav); loudnorm(wav, wav2)
    if '--audio-only' in a: sys.exit()
    if '--encode-m' in a: encode(LOSSLESS, wav2, f'{REN}/standup_v4.mp4', '256k'); sys.exit()
    if '--encode-x' in a: encode(LOSSLESS, wav2, f'{REN}/standup_v4_x.mp4', '192k', '9.0M', '11.5M'); sys.exit()
    out = f'{REN}/' + (a[a.index('--out') + 1] if '--out' in a else "standup_v4") + '.mp4'; nfr = int(round(st.DUR * FPS))
    ff = subprocess.Popen(CE.lossless_cmd(LOSSLESS, W, H, FPS), stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(8) as pool:
        for fi, b in enumerate(pool.imap(render_one, range(nfr), chunksize=4)):
            ff.stdin.write(b)
            if fi % 150 == 0: print(f'{100 * fi // nfr}%', flush=True)
    ff.stdin.close(); ff.wait(); encode(LOSSLESS, wav2, out, '256k'); print('done', out)
