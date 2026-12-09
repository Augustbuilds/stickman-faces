"""python -m stickman render stories/_template.py --out renders/ [--preview] [--frames 1 2 3] [--watermark logo.png]"""
import argparse, os, sys

def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m stickman', description='Render stick-figure shorts (1080x1920, 30 fps).')
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('render', help='render a story file to mp4 (or stills with --frames)')
    r.add_argument('story', help='path to a story .py file, e.g. stories/_template.py')
    r.add_argument('--out', default='renders', help='output folder (default: renders/)')
    r.add_argument('--preview', action='store_true', help='half-res, fast encode')
    r.add_argument('--frames', type=float, nargs='+', metavar='T', help='only write PNG stills at these times (seconds)')
    r.add_argument('--sheet', action='store_true', help='with --frames: also write a contact sheet')
    r.add_argument('--watermark', metavar='PATH', help='optional corner mark: png/jpg image or a video with alpha (off by default)')
    r.add_argument('--watermark-size', type=int, default=110, help='watermark box in px (default 110)')
    r.add_argument('--assets', metavar='DIR', help='folder with music/ and sfx/ subfolders (default: $STICKMAN_ASSETS or ./assets)')
    r.add_argument('--no-audio', action='store_true', help='render a silent video')
    r.add_argument('--social', action='store_true', help='also write <name>_x.mp4 (smaller re-encode for social upload)')
    r.add_argument('--qa', action='store_true', help='run the QA report and write a contact sheet after rendering')
    r.add_argument('--workers', type=int, help='render processes (default: all cores)')
    r.add_argument('--lufs', type=float, default=-16.0, help='target loudness (default -16)')
    r.add_argument('--tp', type=float, default=-3.0, help='true-peak ceiling in dBTP for the master, leaves room for AAC overshoot (default -3.0)')
    q = sub.add_parser('qa', help='check a rendered mp4: loudness, true peak, first frame, final hold; optional contact sheet')
    q.add_argument('video'); q.add_argument('--sheet', metavar='PNG', help='write a contact sheet here')
    c = sub.add_parser('cast-sheet', help='render the Office Cast character sheet')
    c.add_argument('--out', default='renders/office_cast_sheet.png')
    a = ap.parse_args(argv)
    if a.cmd == 'render':
        from . import render as R
        if a.frames:
            for p in R.render_stills(a.story, a.frames, a.out, a.preview, a.watermark, a.watermark_size, a.sheet): print(p)
            return
        out = R.render_video(a.story, a.out, a.preview, a.watermark, a.watermark_size, a.no_audio, a.assets, a.workers, a.lufs, a.tp, a.social)
        if a.qa:
            from . import qa
            qa.check(out, os.path.splitext(out)[0] + '_contact.png', a.lufs)
    elif a.cmd == 'qa':
        from . import audio, qa
        audio.need_ffmpeg(); sys.exit(0 if qa.check(a.video, a.sheet) else 1)
    elif a.cmd == 'cast-sheet':
        from .cast import make_sheet
        make_sheet.main(a.out)

if __name__ == '__main__': main()
