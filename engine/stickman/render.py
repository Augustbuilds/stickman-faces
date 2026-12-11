"""Render pipeline: load a story file, draw frames (multiprocess), pipe them to ffmpeg, master the audio.

A story file is a plain Python module that defines:
    DUR            seconds (float)                                  required
    scene(cv, t)   draw the world at time t on a 1080x1920 canvas   required
    labels(cv, t)  captions drawn on top (not affected by cam)      optional
    cam(t)         -> (cx, cy, zoom) camera, default (540, 960, 1)  optional
    audio(a)       add sounds to the stickman.audio.Mix `a`; return the summed music array or None   optional
    VIGNETTE       0..1 edge darkening, default 0.45                optional
See stories/_template.py.
"""
import os, sys, subprocess, importlib.util, time
import numpy as np
import skia
from . import engine as E, audio as A
from .engine import W, H, FPS

# Colour: frames are full-range sRGB (rgb24). Convert explicitly to BT.709 limited-range YUV 4:2:0 and tag the stream, otherwise ffmpeg
# uses the BT.601 matrix, writes no tags and players show the video faded / with shifted hues.
_SETP = 'setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv'
COLOR_VF = ['-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p,' + _SETP]
COLOR_TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']

def load_story(path):
    path = os.path.abspath(path)
    if not os.path.exists(path): sys.exit(f'story not found: {path}')
    spec = importlib.util.spec_from_file_location('story_' + os.path.splitext(os.path.basename(path))[0], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for need in ('DUR', 'scene'):
        if not hasattr(m, need): sys.exit(f'{path}: a story must define {need}')
    m.__path__story = path; return m

# ---------------- frames ----------------
class Painter:
    """draws one frame of a story at scale `sc` (1 = 1080x1920, 0.5 = preview)"""
    def __init__(self, story, sc=1.0, watermark=None, wm_size=110):
        self.st = story; self.sc = sc; self.w, self.h = int(W * sc), int(H * sc)
        v = getattr(story, 'VIGNETTE', 0.45)
        self.vig = skia.GradientShader.MakeRadial((540, 980), 1250, [E.C(0, 0), E.C(0, 0), E.C(0, v)], [0, 0.6, 1]) if v else None
        self.wm = E.Watermark(watermark, wm_size) if watermark else None
    def draw(self, t, arr):
        st = self.st
        with skia.Surface(arr) as cv:
            cv.clear(skia.ColorSetRGB(*E.BG)); cv.scale(self.sc, self.sc)
            cx, cy, z = st.cam(t) if hasattr(st, 'cam') else (W / 2, H / 2, 1.0)
            cv.save(); cv.translate(W / 2, H / 2); cv.scale(z, z); cv.translate(-cx, -cy)
            st.scene(cv, t); cv.restore()
            if self.vig: cv.drawPaint(skia.Paint(Shader=self.vig))
            if hasattr(st, 'labels'): st.labels(cv, t)
            if self.wm: self.wm.draw(cv, t, W - 92, H - 92, 0.9 * E.prog(t, 1.0, 1.6))
        return arr
    def rgb(self, t):
        arr = np.zeros((self.h, self.w, 4), np.uint8); self.draw(t, arr); return np.ascontiguousarray(arr[:, :, :3])

_P = None
def _init(path, sc, wm, wm_size, assets):
    global _P
    if assets: os.environ['STICKMAN_ASSETS'] = assets
    _P = Painter(load_story(path), sc, wm, wm_size)
def _one(fi): return _P.rgb(fi / FPS).tobytes()

def render_stills(story_path, times, out_dir, preview=False, watermark=None, wm_size=110, sheet=False):
    """PNG of each time t (seconds) in out_dir; sheet=True also writes a contact sheet. Returns the file list."""
    from PIL import Image, ImageDraw
    os.makedirs(out_dir, exist_ok=True); st = load_story(story_path); P = Painter(st, 0.5 if preview else 1.0, watermark, wm_size)
    name = os.path.splitext(os.path.basename(story_path))[0]; files = []; ims = []
    for t in times:
        im = Image.fromarray(P.rgb(min(t, st.DUR))); p = os.path.join(out_dir, f'{name}_{t:06.2f}.png'); im.save(p); files.append(p); ims.append((t, im))
    if sheet and ims:
        tw = 270; th = int(tw * H / W); cols = min(8, len(ims)); rows = (len(ims) + cols - 1) // cols
        sh = Image.new('RGB', (tw * cols, (th + 24) * rows), (20, 20, 24)); d = ImageDraw.Draw(sh)
        for i, (t, im) in enumerate(ims):
            x, y = (i % cols) * tw, (i // cols) * (th + 24); sh.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 24)); d.text((x + 6, y + 6), f'{t:.2f}s', fill=(230, 230, 230))
        p = os.path.join(out_dir, f'{name}_sheet.png'); sh.save(p); files.append(p)
    return files

def render_video(story_path, out_dir, preview=False, watermark=None, wm_size=110, no_audio=False, assets=None, workers=None,
                 lufs=-16.0, tp=-3.0, social=False, log=print):
    """Render story_path to out_dir/<name>.mp4 (full) or out_dir/<name>_preview.mp4 (half-res, faster). Returns the path."""
    A.need_ffmpeg()
    if assets: os.environ['STICKMAN_ASSETS'] = assets
    st = load_story(story_path); name = os.path.splitext(os.path.basename(story_path))[0]
    os.makedirs(out_dir, exist_ok=True); sc = 0.5 if preview else 1.0
    out = os.path.join(out_dir, name + ('_preview' if preview else '') + '.mp4'); tmp = os.path.join(out_dir, f'.{name}_audio')
    wav2 = None
    if not no_audio:
        mix = A.Mix(st.DUR); music = st.audio(mix) if hasattr(st, 'audio') else None
        mix.finish(music, tmp + '_raw.wav'); wav2 = tmp + '_norm.wav'; A.loudnorm(tmp + '_raw.wav', wav2, lufs, tp)
    nfr = int(round(st.DUR * FPS)); w, h = int(W * sc), int(H * sc)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-']
    if wav2: cmd += ['-i', wav2]
    cmd += COLOR_VF + ['-c:v', 'libx264', '-preset', 'veryfast' if preview else 'slow', '-crf', '24' if preview else '16', '-pix_fmt', 'yuv420p'] + COLOR_TAGS
    if wav2: cmd += ['-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest']
    cmd += ['-movflags', '+faststart', out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE); t0 = time.time()
    from multiprocessing import Pool
    with Pool(workers or os.cpu_count() or 2, initializer=_init, initargs=(os.path.abspath(story_path), sc, watermark, wm_size, assets)) as pool:
        for fi, b in enumerate(pool.imap(_one, range(nfr), chunksize=4)):
            ff.stdin.write(b)
            if fi % 150 == 0: log(f'  {100 * fi // nfr}%')
    ff.stdin.close(); ff.wait()
    for p in (tmp + '_raw.wav', tmp + '_norm.wav'):
        if os.path.exists(p): os.remove(p)
    if ff.returncode: sys.exit('ffmpeg failed')
    log(f'rendered {out} ({nfr} frames, {time.time() - t0:.0f}s)')
    if social and not preview:
        x = os.path.join(out_dir, name + '_x.mp4')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', out, '-vf', 'format=yuv420p,' + _SETP, '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.1', '-preset', 'slow', '-crf', '19',
                        '-maxrate', '12M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', *COLOR_TAGS, '-r', '30', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', x], check=True)
        log(f'rendered {x} (social export)')
    return out
