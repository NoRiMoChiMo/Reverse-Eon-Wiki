"""Turn the DevShots `wikiall` screenshots (1708x960) into wiki images.

Run from the wiki root:  python tools/shots_all.py <mod>/run/screenshots

- every `dev_wa_<id>_world.png`  -> shots/<id>/infobox.webp  (a crop around the subject)
- every islander dialogue          -> shots/<id>/talk.webp     (whole frame, numbered)
- every window                     -> shots/<id>/<name>.webp   (cropped to the window, numbered)

Callouts are (n, x, y) in the cropped picture's own pixels, before it is scaled down.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path('docs/assets/shots')
GOLD, INK = (232, 168, 64), (24, 20, 16)
MAX_W = 1280

ISLANDERS = ['vertin', 'sonetto', 'matilda', 'druvis', 'regulus', 'lilya', 'sotheby', 'newbabel']

# The dialogue overlay is the same for every islander.
TALK = [(1, 350, 560), (2, 1100, 700), (3, 820, 835), (4, 1340, 835), (5, 820, 887), (6, 1340, 887),
        (7, 1250, 527)]

# shot -> (folder, file, crop: 'auto' | 'full' | box, callouts)
WINDOWS = {
    'vertin_screen': ('vertin', 'tunings', 'full', [
        (1, 1190, 42), (2, 1330, 135), (3, 1560, 245), (4, 1250, 335), (5, 1580, 610), (6, 620, 500),
        (7, 560, 905), (8, 1300, 897)]),
    'sonetto_screen': ('sonetto', 'arcanist', 'auto', [
        (1, 250, 160), (2, 460, 240), (3, 310, 320), (4, 440, 465), (5, 180, 640), (6, 820, 110),
        (7, 1110, 165), (8, 1000, 642)]),
    'matilda_screen': ('matilda', 'codex', 'auto', [
        (1, 40, 110), (2, 740, 100), (3, 740, 177), (4, 840, 236), (5, 560, 282), (6, 500, 385),
        (7, 290, 437), (8, 290, 590), (9, 760, 635)]),
    'druvis_screen': ('druvis', 'garden', 'auto', [
        (1, 250, 113), (2, 320, 330), (3, 640, 190), (4, 725, 345), (5, 528, 405), (6, 100, 500),
        (7, 690, 50)]),
    'regulus_screen': ('regulus', 'radio', 'auto', [
        (1, 480, 28), (2, 200, 125), (3, 190, 300), (4, 440, 200), (5, 420, 280), (6, 630, 300),
        (7, 240, 380), (8, 580, 555), (9, 350, 620), (10, 580, 62)]),
    'sotheby_screen': ('sotheby', 'counter', 'auto', [
        (1, 300, 125), (2, 300, 215), (3, 350, 318), (4, 500, 190), (5, 420, 540), (6, 600, 540)]),
    'newbabel_screen': ('newbabel', 'lodge', 'auto', [
        (1, 307, 130), (2, 250, 188), (3, 800, 188), (4, 480, 668), (5, 850, 57)]),
}

# Infobox crops, as fractions of the frame; the default suits most subjects.
CROP_DEFAULT = (.28, .06, .72, .84)
CROP = {
    'ac_02': (.12, .2, .88, .8),
    'mountain_ghost': (.25, 0, .75, .84),
}


def auto_box(img):
    """The window: the bright area over the dimmed world, above the hotbar."""
    lum = np.asarray(img).astype(int).mean(2)
    h, w = lum.shape
    m = lum > 75
    m[int(h * .89):, :] = False
    m[:, :int(w * .04)] = False
    rows = np.where(m.sum(1) > w * .03)[0]
    cols = np.where(m.sum(0) > h * .03)[0]
    return (max(0, cols.min() - 6), max(0, rows.min() - 6), min(w, cols.max() + 7), min(h, rows.max() + 7))


def callout(img, n, x, y):
    d = ImageDraw.Draw(img)
    r = 20
    d.ellipse((x - r - 3, y - r - 3, x + r + 3, y + r + 3), fill=INK)
    d.ellipse((x - r, y - r, x + r, y + r), fill=GOLD)
    d.text((x, y + 1), str(n), fill=INK, font=ImageFont.load_default(size=26), anchor='mm')


def save(img, folder, file, max_w=MAX_W, q=88):
    if img.width > max_w:
        img = img.resize((max_w, round(img.height * max_w / img.width)), Image.LANCZOS)
    out = OUT / folder / f'{file}.webp'
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, 'WEBP', quality=q, method=6)
    print(out, img.size, out.stat().st_size // 1024, 'KB')


def main(src):
    src = Path(src)
    for f in sorted(src.glob('dev_wa_*_world.png')):
        sid = f.name[7:-10]
        if sid.startswith('block_'):
            continue
        img = Image.open(f).convert('RGB')
        fx = CROP.get(sid, CROP_DEFAULT)
        img = img.crop(tuple(int(v * (img.width if i % 2 == 0 else img.height)) for i, v in enumerate(fx)))
        save(img, sid, 'infobox', max_w=560, q=90)
    for sid in ISLANDERS:
        f = src / f'dev_wa_{sid}_ui.png'
        if f.exists():
            img = Image.open(f).convert('RGB')
            for c in TALK:
                callout(img, *c)
            save(img, sid, 'talk')
    for name, (folder, file, crop, marks) in WINDOWS.items():
        f = src / f'dev_wa_{name}.png'
        if not f.exists():
            print('missing', f)
            continue
        img = Image.open(f).convert('RGB')
        if crop == 'auto':
            img = img.crop(auto_box(img))
        elif crop != 'full':
            img = img.crop(crop)
        for c in marks:
            callout(img, *c)
        save(img, folder, file)


if __name__ == '__main__':
    main(sys.argv[1])
