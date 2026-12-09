"""QA for a rendered video: size/duration, loudness (-16 LUFS target, true peak <= -1.5 dBTP), lit first frame, held last frame, contact sheet."""
import os, subprocess, json, io
import numpy as np
from PIL import Image, ImageDraw
from . import audio as A

def _frame(path, t, size=None):
    vf = ['-vf', f'scale={size[0]}:{size[1]}'] if size else []
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t):.3f}', '-i', path, '-frames:v', '1'] + vf + ['-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
    return Image.open(io.BytesIO(raw)).convert('RGB')

def probe(path):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path], capture_output=True, text=True).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video'); has_a = any(s['codec_type'] == 'audio' for s in j['streams'])
    return dict(width=v['width'], height=v['height'], duration=float(j['format']['duration']), audio=has_a)

def contact_sheet(path, out, n=12, cols=6, tw=270):
    d = probe(path)['duration']; th = int(tw * 16 / 9) if probe(path)['height'] > probe(path)['width'] else int(tw * 9 / 16)
    ts = [d * (i + 0.5) / n for i in range(n)]; rows = (n + cols - 1) // cols
    sh = Image.new('RGB', (tw * cols, (th + 24) * rows), (20, 20, 24)); dr = ImageDraw.Draw(sh)
    for i, t in enumerate(ts):
        x, y = (i % cols) * tw, (i // cols) * (th + 24); sh.paste(_frame(path, t, (tw, th)), (x, y + 24)); dr.text((x + 6, y + 6), f'{t:.2f}s', fill=(230, 230, 230))
    sh.save(out); return out

def check(path, sheet=None, lufs=-16.0, tp_max=-1.5, quiet=False):
    """prints a PASS/WARN report; returns True when everything passes"""
    info = probe(path); ok = True; lines = []
    def row(name, good, msg):
        nonlocal ok; ok &= good; lines.append(f"  [{'PASS' if good else 'WARN'}] {name}: {msg}")
    row('format', (info['width'], info['height']) in ((1080, 1920), (540, 960)), f"{info['width']}x{info['height']}, {info['duration']:.2f}s")
    if info['audio']:
        m = A.measure(path)
        silent = not (m['lufs'] == m['lufs'])
        if silent: lines.append('  [INFO] audio: silent (no music/sfx) - loudness not measured')
        else:
            row('loudness', abs(m['lufs'] - lufs) <= 1.0, f"{m['lufs']:.1f} LUFS (target {lufs:g} +/- 1), LRA {m['lra']:.1f}")
            row('true peak', m['true_peak'] <= tp_max, f"{m['true_peak']:.1f} dBTP (limit {tp_max:g})")
    else: lines.append('  [INFO] no audio track')
    f0 = np.asarray(_frame(path, 0.0).convert('L'), float).mean()
    row('first frame lit', f0 > 15, f'mean luma {f0:.0f} (the scene must be visible on frame 0, no fade-in from black)')
    d = info['duration']; a = np.asarray(_frame(path, d - 2.0), float); b = np.asarray(_frame(path, d - 0.08), float)
    row('final hold', np.abs(a - b).mean() < 3.0, f'last 2 s mean change {np.abs(a - b).mean():.2f} (<3 = held, no drift or fade)')
    fl = np.asarray(_frame(path, d - 0.08).convert('L'), float).mean()
    row('no fade to black', fl > 15, f'last frame mean luma {fl:.0f}')
    if sheet: contact_sheet(path, sheet); lines.append(f'  contact sheet: {sheet}')
    if not quiet: print(f'QA {path}'); print('\n'.join(lines)); print('  => ' + ('all checks passed' if ok else 'review the warnings above'))
    return ok
