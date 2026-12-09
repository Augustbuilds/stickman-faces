"""The Office Cast character sheet: python -m stickman cast-sheet --out renders/office_cast_sheet.png"""
import os
import numpy as np, skia
from PIL import Image
from .. import engine as E
from . import office_cast as oc
from ..engine import C, fill, stroke, AMBER, WHITE, GREY

SW, SH = 1500, 3330
CARD_H, CARD_GAP, TOP = 340, 24, 250
ORDER = ['pip', 'barley', 'zip', 'urvi', 'gilt']
EXPRS = dict(pip=['determined', 'wide', 'joyful', 'frustrated'], barley=['tired', 'sip', 'star', 'joyful'],
             zip=['exhausted', 'yawn', 'star', 'surprised'], urvi=['focused', 'curious', 'star', 'laugh'],
             gilt=['smug', 'laugh', 'sleep', 'frustrated'])
SERIF = E.TF_SERIF
INTER, INTER_S = E.TF['med'], E.TF['semi']

def text(cv, s, x, y, f, col, a=1.0):
    cv.drawString(s, x, y, f, fill(C(col, a)))

def office_thumb(mode, w):
    arr = np.zeros((1920, 1080, 4), np.uint8)
    with skia.Surface(arr) as cv:
        cv.clear(skia.ColorSetRGB(*E.BG))
        oc.draw_office(cv, mode, cast=ORDER, t=2.0)
    im = Image.fromarray(np.ascontiguousarray(arr[:, :, :3])); return im.resize((w, int(w * 1920 / 1080)), Image.LANCZOS)

def main(out='renders/office_cast_sheet.png'):
    arr = np.zeros((SH, SW, 4), np.uint8)
    with skia.Surface(arr) as cv:
        cv.clear(skia.ColorSetRGB(*E.BG))
        ft = skia.Font(SERIF, 92); x = 60
        text(cv, 'The Office ', x, 150, ft, 0xFBF6EC); x += ft.measureText('The Office ')
        cv.drawString('Cast', x, 150, ft, fill(C(AMBER, 0.5), blur=14)); text(cv, 'Cast', x, 150, ft, AMBER)
        text(cv, 'five recurring characters for the series  ·  only Pip has the beating heart', 62, 205, skia.Font(INTER, 28), GREY)
        for i, k in enumerate(ORDER):
            y0 = TOP + i * (CARD_H + CARD_GAP); spec = oc.CAST[k]; R = spec['spec']['R']
            cv.drawRoundRect(skia.Rect(60, y0, SW - 60, y0 + CARD_H), 26, 26, fill(C(0x14151B)))
            cv.drawRoundRect(skia.Rect(60, y0, SW - 60, y0 + CARD_H), 26, 26, stroke(C(0x2E3039), 2))
            cv.drawRoundRect(skia.Rect(60, y0 + 28, 70, y0 + CARD_H - 28), 5, 5, fill(C(AMBER)))
            fl = y0 + CARD_H - 34
            cv.drawLine(84, fl, 350, fl, stroke(C(GREY, 0.5), 2))
            oc.draw_character(cv, k, 205, fl, 0.62, expr='neutral', pose='sit', t=1.0, desk=True, with_chair=True)
            name = spec['name']; fn = skia.Font(SERIF, 66)
            text(cv, name, 380, y0 + 100, fn, 0xFBF6EC)
            cv.drawRoundRect(skia.Rect(380, y0 + 122, 380 + 70, y0 + 128), 3, 3, fill(C(AMBER)))
            tag = spec['tag']; ftag = skia.Font(INTER, 26); words = tag.split(' '); lines = ['']
            for w in words:
                if ftag.measureText(lines[-1] + ' ' + w) > 360 and lines[-1]: lines.append(w)
                else: lines[-1] = (lines[-1] + ' ' + w).strip()
            for j, ln in enumerate(lines): text(cv, ln, 380, y0 + 175 + j * 36, ftag, WHITE, 0.92)
            hs = R * 1.1
            for j, ex in enumerate(EXPRS[k]):
                cx = 880 + j * 165; cy = y0 + 150
                oc.draw_head(cv, k, cx, cy, hs, ex, t=1.3 + 0.37 * j)
                fe = skia.Font(INTER, 24); lab = ex.replace('_', ' '); tw = fe.measureText(lab)
                text(cv, lab, cx - tw / 2, y0 + CARD_H - 38, fe, AMBER if j == 0 else GREY, 1.0 if j == 0 else 0.9)
        y1 = TOP + 5 * (CARD_H + CARD_GAP) + 30
        text(cv, 'The office set', 62, y1 + 40, skia.Font(SERIF, 56), 0xFBF6EC)
        cv.drawRoundRect(skia.Rect(62, y1 + 58, 132, y1 + 64), 3, 3, fill(C(AMBER)))
        tw_ = 560; th = int(tw_ * 1920 / 1080)
        for j, (mode, lab) in enumerate((('day', 'day'), ('night', 'night'))):
            x = 80 + j * (tw_ + 80) + (SW - 160 - 2 * tw_ - 80) // 2
            text(cv, lab, x, y1 + 108, skia.Font(INTER_S, 30), AMBER)
    im = Image.fromarray(np.ascontiguousarray(arr[:, :, :3]))
    for j, mode in enumerate(('day', 'night')):
        x = 80 + j * (tw_ + 80) + (SW - 160 - 2 * tw_ - 80) // 2
        im.paste(office_thumb(mode, tw_), (x, y1 + 125))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); im.save(out); print(out, im.size)

if __name__ == '__main__': main()
