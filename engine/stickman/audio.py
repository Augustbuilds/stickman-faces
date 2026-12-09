"""Audio: synthesized sound kit, optional sfx/music files, mixing, and loudness mastering (loudnorm, two-pass).

Bring-your-own audio is optional. Everything degrades gracefully:
  * sfx name (boom, thud, tap, chime, whoosh): <assets>/sfx/<name>.(wav|mp3|m4a|ogg|flac) if present, else a built-in synth
  * music: <assets>/music/<name>.(m4a|mp3|wav|ogg|flac) if present, else silence for that track
  * the code-made sounds below (click, clink, clap, thump, pop_snd, boing, whir, rattle, tone, noise, flick, buzz) need no files
<assets> is $STICKMAN_ASSETS, `--assets DIR`, or ./assets next to the stickman package.
"""
import os, sys, re, json, subprocess, shutil, wave
import numpy as np

SR = 44100
EXTS = ('.wav', '.mp3', '.m4a', '.ogg', '.flac')

def assets_dir():
    return os.environ.get('STICKMAN_ASSETS') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets')

def need_ffmpeg():
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        sys.exit('stickman needs ffmpeg (and ffprobe) on your PATH: https://ffmpeg.org/download.html')

def _find(kind, name):
    for ext in EXTS:
        p = os.path.join(assets_dir(), kind, name + ext)
        if os.path.exists(p): return p
    return None

_warned = set()
def _warn(msg):
    if msg not in _warned: _warned.add(msg); print('[audio]', msg, file=sys.stderr)

def _decode(path, ch, start=0.0, length=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start)] + (['-t', str(length)] if length else []) + ['-i', path, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).astype(np.float64)

# ---------------- code-made sounds (no files needed) ----------------
def click(seed):
    r = np.random.default_rng(seed); n = int(0.018 * SR); tt = np.arange(n) / SR
    x = r.standard_normal(n); x = np.diff(np.concatenate([[0], x])); x *= np.exp(-tt / 0.0022)
    body = np.sin(2 * np.pi * r.uniform(1400, 2200) * tt) * np.exp(-tt / 0.004) * 0.5
    s = x + body; return s / np.abs(s).max()
def clink(seed, dur=0.22):
    r = np.random.default_rng(seed); n = int(dur * SR); tt = np.arange(n) / SR; s = np.zeros(n)
    for f, a, d in ((r.uniform(2900, 3300), 1.0, 0.07), (r.uniform(4300, 4700), 0.6, 0.05), (r.uniform(6100, 6600), 0.35, 0.035), (r.uniform(1800, 2000), 0.25, 0.09)):
        s += a * np.sin(2 * np.pi * f * tt + r.uniform(0, 6)) * np.exp(-tt / d)
    s[:40] *= np.linspace(0, 1, 40); return s / np.abs(s).max()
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
_rng = np.random.default_rng(11)
def tone(f0, f1, dur, dec=None, harm=0.3):
    m = int(dur * SR); tt = np.arange(m) / SR; f = f0 + (f1 - f0) * tt / dur; ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + harm * np.sin(2 * ph); env = np.exp(-tt / dec) if dec else np.clip(tt / 0.01, 0, 1) * np.clip((dur - tt) / 0.03, 0, 1)
    s *= env; return s / np.abs(s).max()
def noise(dur, lp=8, hp=False):
    m = int(dur * SR); x = _rng.standard_normal(m); x = np.convolve(x, np.ones(lp) / lp, 'same')
    if hp: x = x - np.convolve(x, np.ones(30) / 30, 'same')
    return x / np.abs(x).max()
def flick(seed=0):
    """paper flick"""
    s = noise(0.09, 3, True); tt = np.arange(len(s)) / SR; return s * np.exp(-tt / 0.025)
def buzz(dur):
    """phone vibration burst"""
    m = int(dur * SR); tt = np.arange(m) / SR
    s = np.sign(np.sin(2 * np.pi * 165 * tt)) * 0.6 + np.sin(2 * np.pi * 330 * tt) * 0.4
    s = np.convolve(s, np.ones(12) / 12, 'same'); s *= np.clip(tt / 0.02, 0, 1) * np.clip((dur - tt) / 0.03, 0, 1); return s / np.abs(s).max()

# ---------------- named sfx: file if present, else synth ----------------
# name: (length s, offset s: where the sound's peak lands inside the sample, loudness match)
SFX_SPEC = dict(
    boom=(3.0, 0.24, 0.55),      # deep boom: the breakthrough moment
    thud=(1.3, 0.20, 0.45),      # softer body hit: medium moments
    tap=(0.30, 0.015, 1.3),      # single wood knock: small hits
    chime=(1.2, 0.0, 0.22),      # sparkle on top of a boom
    whoosh=(1.6, 0.30, 0.5),     # rise into a moment
)
def _synth_sfx(name):
    tt = lambda d: np.arange(int(d * SR)) / SR
    if name == 'boom':
        t = tt(2.4); s = np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-t / 0.15)) / SR) * np.exp(-t / 0.7)
        s += 0.5 * noise(2.4, 40) * np.exp(-t / 0.25); s = np.concatenate([np.zeros(int(0.24 * SR)), s])
    elif name == 'thud':
        t = tt(0.9); s = np.sin(2 * np.pi * np.cumsum(55 + 50 * np.exp(-t / 0.05)) / SR) * np.exp(-t / 0.18)
        s += 0.25 * noise(0.9, 30) * np.exp(-t / 0.04); s = np.concatenate([np.zeros(int(0.20 * SR)), s])
    elif name == 'tap':
        t = tt(0.25); s = np.sin(2 * np.pi * 820 * t) * np.exp(-t / 0.018) + 0.6 * noise(0.25, 2, True) * np.exp(-t / 0.006)
        s = np.concatenate([np.zeros(int(0.015 * SR)), s])
    elif name == 'chime':
        t = tt(1.2); s = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((1568, 1, 0.5), (2349, 0.5, 0.35), (3136, 0.3, 0.25), (1175, 0.4, 0.6)))
    else:   # whoosh
        t = tt(1.6); x = noise(1.6, 18) * (np.exp(-((t - 0.3) / 0.22) ** 2) * (t < 0.3) + np.exp(-((t - 0.3) / 0.45) ** 2) * (t >= 0.3)); s = x
    s = s / max(1e-9, np.abs(s).max()); return s
_SFX = {}
def sfx(name):
    """mono sample for a named sfx: your file from <assets>/sfx if there is one, else the built-in synth"""
    if name in _SFX: return _SFX[name]
    ln, early, _ = SFX_SPEC[name]; p = _find('sfx', name); sig = None
    if p:
        a = _decode(p, 1, 0.0, ln)
        if len(a):
            n = len(a); fi = min(n, int(0.004 * SR)); fo = max(1, int(n * 0.35)); a = a.copy()
            a[:fi] *= np.linspace(0, 1, fi); a[-fo:] *= np.linspace(1, 0, fo) ** 2; sig = a / max(1e-9, np.abs(a).max())
    if sig is None: sig = _synth_sfx(name)
    _SFX[name] = sig; return sig

# ---------------- mixer ----------------
def place(buf, sig, at, gain):
    if sig is None: return
    i = int(at * SR)
    if i < 0: sig = sig[-i:]; i = 0
    if i >= len(buf): return
    j = min(len(buf), i + len(sig)); buf[i:j] += gain * sig[:j - i]

class Mix:
    """what a story's audio(a) receives. a.dur seconds long.
        a.play('thud', at, gain)         named sfx (file or synth), peak lands on `at`
        a.place(click(3), at, gain)      any mono array (the code-made sounds above)
        a.music('glow', start, t0, t1, fin, fout)   a music track faded in over t0..t1 (silence if the file is missing)
        a.music_raw(name, start, t0)     same without fades (shape it yourself with a.t, a.env_*)
    """
    def __init__(self, dur):
        self.dur = dur; self.n = int(SR * dur); self.t = np.arange(self.n) / SR
        self.sfx = np.zeros(self.n); self.tracks = []; self.music_gain = 0.3
    def place(self, sig, at, gain=1.0): place(self.sfx, sig, at, gain)
    def play(self, name, at, gain=1.0):
        _, early, g = SFX_SPEC[name]; place(self.sfx, sfx(name), at - early, gain * g)
    def music_raw(self, name, start=0.0, t0=0.0, t1=None):
        out = np.zeros((self.n, 2)); p = _find('music', name)
        if not p: _warn(f"music '{name}' not found in {os.path.join(assets_dir(), 'music')} (rendering without it)"); return out
        t1 = self.dur if t1 is None else t1
        mu = _decode(p, 2, start, t1 - t0 + 1).reshape(-1, 2); i0 = int(t0 * SR); m = min(len(mu), self.n - i0)
        if m > 0: out[i0:i0 + m] = mu[:m]
        return out
    def music(self, name, start, t0, t1, fin=0.6, fout=0.6):
        out = self.music_raw(name, start, t0, t1)
        env = np.clip((self.t - t0) / fin, 0, 1) * np.clip((t1 - self.t) / fout, 0, 1) if t0 > 0 else np.clip((t1 - self.t) / fout, 0, 1)
        return out * env[:, None]
    def finish(self, music, path, music_gain=None):
        """music: stereo array (sum of your tracks) or None. Writes a 16-bit wav (unmastered)."""
        mg = self.music_gain if music_gain is None else music_gain
        mm = (music * mg) if music is not None else np.zeros((self.n, 2))
        sf = np.stack([self.sfx, np.roll(self.sfx, int(SR * 0.006))], 1)
        mixd = mm + sf; mixd /= max(1e-9, np.abs(mixd).max()) / 0.8
        with wave.open(path, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mixd * 32767).astype(np.int16).tobytes())
        return float(np.abs(mixd).max())

# ---------------- mastering + measurement ----------------
def loudnorm(src, dst, lufs=-16.0, tp=-3.0, lra=11.0):
    """two-pass linear loudnorm to `lufs` integrated, true peak <= tp dBTP (default leaves headroom under the -1.5 dBTP limit)"""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', src, '-af', f'loudnorm=I={lufs}:TP={tp}:LRA={lra}:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    if j['input_i'] in ('-inf', 'inf') or float(j['input_i']) < -69:          # silent track: nothing to normalise
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-ar', '48000', dst], check=True); return
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA={lra}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,"
          f"alimiter=limit={10 ** (tp / 20):.3f}:attack=2:release=40:level=0")           # safety net: AAC encoding adds ~0.5 dB of overshoot
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-af', af, '-ar', '48000', dst], check=True)

def measure(path):
    """integrated loudness (LUFS), loudness range (LU) and true peak (dBTP) of a media file's audio"""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    s = r[r.rindex('Summary'):] if 'Summary' in r else ''
    g = lambda pat: float(re.search(pat, s).group(1)) if re.search(pat, s) else float('nan')
    return dict(lufs=g(r'I:\s+(-?[\d.]+) LUFS'), lra=g(r'LRA:\s+(-?[\d.]+) LU'), true_peak=g(r'Peak:\s+(-?[\d.]+) dBFS'))
