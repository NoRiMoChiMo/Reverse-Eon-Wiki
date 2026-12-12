"""Turn the DevShots `wikiall` screenshots (1708x960) into wiki images.

Run from the wiki root:  python tools/shots_all.py <mod>/run/screenshots

- every `dev_wa_<id>_world.png`  -> shots/<id>/infobox.webp  (a crop around the subject)
- every islander dialogue          -> shots/<id>/talk.webp     (whole frame, numbered)
- every window                     -> shots/<id>/<name>.webp   (cropped to the window, numbered)
- the `wiki` run's `dev_wiki_*`    -> Lilya's tabs, the critter panel, the Su-01вe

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
TALK = [(1, 500, 527), (2, 1100, 700), (3, 820, 818), (4, 1340, 818), (5, 820, 868), (6, 1340, 868),
        (7, 1250, 527)]

# shot -> (folder, file, crop: 'auto' | 'full' | box, callouts)
WINDOWS = {
    'vertin_screen': ('vertin', 'tunings', 'full', [
        (1, 1190, 42), (2, 1330, 135), (3, 1560, 245), (4, 1250, 335), (5, 1580, 610), (6, 620, 500),
        (7, 560, 905), (8, 1300, 897)]),
    'sonetto_screen': ('sonetto', 'arcanist', 'auto', [
        (1, 250, 165), (2, 300, 243), (3, 330, 320), (4, 445, 500), (5, 210, 655), (6, 820, 110),
        (7, 1108, 160), (8, 1000, 642)]),
    'matilda_screen': ('matilda', 'codex', 'auto', [
        (1, 60, 125), (2, 720, 100), (3, 740, 177), (4, 840, 236), (5, 565, 282), (6, 500, 385),
        (7, 290, 437), (8, 230, 565), (9, 775, 632)]),
    'druvis_screen': ('druvis', 'garden', 'auto', [
        (1, 250, 113), (2, 320, 330), (3, 640, 190), (4, 725, 345), (5, 528, 405), (6, 100, 500),
        (7, 690, 50)]),
    'regulus_screen': ('regulus', 'radio', 'auto', [
        (1, 480, 28), (2, 200, 125), (3, 190, 300), (4, 440, 200), (5, 420, 280), (6, 630, 300),
        (7, 240, 380), (8, 580, 555), (9, 350, 620), (10, 580, 62)]),
    'sotheby_screen': ('sotheby', 'counter', 'auto', [
        (1, 300, 125), (2, 300, 215), (3, 350, 318), (4, 500, 190), (5, 420, 540), (6, 600, 540)]),
    'newbabel_screen': ('newbabel', 'lodge', 'auto', [
        (1, 305, 130), (2, 215, 188), (3, 750, 188), (4, 480, 668), (5, 850, 57)]),
}

# The `wiki` run (dev_wiki_*): Lilya's tabs share one box, as the window is wider than auto finds.
LILYA_BOX = (400, 138, 1312, 818)
WIKI = {
    'lilya_bay': ('lilya', 'bay', LILYA_BOX, [
        (1, 235, 47), (2, 680, 47), (3, 173, 103), (4, 253, 218), (5, 568, 218), (6, 583, 298),
        (7, 870, 200), (8, 263, 613)]),
    'lilya_charts': ('lilya', 'charts', LILYA_BOX, [
        (1, 795, 158), (2, 415, 225), (3, 615, 240), (4, 880, 242), (5, 660, 615)]),
    'lilya_stores': ('lilya', 'stores', LILYA_BOX, [
        (1, 235, 47), (2, 680, 47), (3, 660, 127), (4, 340, 222), (5, 610, 240), (6, 885, 242),
        (7, 830, 614)]),
    'critter_panel': ('carbunclew', 'panel', 'auto', [
        (1, 530, 30), (2, 475, 92), (3, 575, 155), (4, 480, 222), (5, 480, 413), (6, 240, 462),
        (7, 225, 583), (8, 990, 35)]),
    'broom_window': ('broom', 'window', (585, 205, 1125, 750), [
        (1, 190, 35), (2, 150, 78), (3, 500, 38), (4, 300, 183), (5, 230, 278)]),
    'broom_flight': ('broom', 'flight', 'full', [
        (1, 655, 30), (2, 715, 480), (3, 580, 925), (4, 722, 862), (5, 853, 690), (6, 985, 862),
        (7, 1070, 866), (8, 90, 865)]),
    'broom_mount': ('broom', 'mount', 'full', []),
}
# Block and item windows from the full run, cropped and numbered for the item guides.
UI = {
    'block_blackjack_table_ui': ('casino', 'blackjack', 'auto', [
        (1, 430, 140), (2, 430, 380), (3, 180, 445), (4, 430, 445), (5, 680, 445), (6, 380, 556)]),
    'block_roulette_wheel_ui': ('casino', 'roulette', 'auto', [
        (1, 420, 60), (2, 720, 45), (3, 1030, 262), (4, 1025, 205), (5, 470, 430), (6, 660, 485),
        (7, 925, 385), (8, 380, 556)]),
    'block_fruit_machine_ui': ('casino', 'fruit_machine', 'auto', [
        (1, 610, 240), (2, 612, 470), (3, 35, 620), (4, 330, 620), (5, 540, 657)]),
    'block_calling_bell_ui': ('calling_bell', 'panel', (378, 150, 1328, 802), [
        (1, 25, 210), (2, 232, 330), (3, 745, 47), (4, 530, 50), (5, 795, 465)]),
    'block_gilded_annuity_ui': ('gilded_annuity', 'panel', 'auto', [
        (1, 585, 47), (2, 50, 150), (3, 280, 375), (4, 220, 520), (5, 22, 575)]),
    'block_quest_board_ui': ('quest_board', 'board', (388, 205, 1322, 745), [
        (1, 265, 150), (2, 195, 292), (3, 465, 128), (4, 660, 175), (5, 475, 292), (6, 470, 357),
        (7, 700, 445), (8, 330, 481), (9, 615, 52)]),
    'block_protection_dove_ui': ('dove', 'array', 'auto', [
        (1, 455, 50), (2, 505, 98), (3, 175, 158), (4, 440, 235), (5, 330, 428), (6, 595, 395)]),
    'item_critter_radar_ui': ('critter_radar', 'scope', 'auto', [
        (1, 240, 345), (2, 370, 460), (3, 110, 300), (4, 550, 97), (5, 910, 150), (6, 810, 38),
        (7, 545, 535), (8, 700, 582)]),
    'item_critter_whistle_ui': ('critter_whistle', 'dial', 'auto', [
        (1, 300, 150), (2, 120, 180), (3, 205, 330), (4, 620, 38), (5, 860, 107), (6, 390, 515),
        (7, 700, 550)]),
    'item_wishing_orb_ui': ('wishing_orb', 'wishes', 'auto', [
        (1, 580, 88), (2, 590, 215), (3, 470, 402), (4, 640, 608)]),
    'item_wrapped_keepsake_ui': ('keepsake', 'window', (582, 222, 1128, 735), [
        (1, 310, 138), (2, 470, 227), (3, 395, 458)]),
    'item_tome_of_the_eon_ui': ('tome', 'contents', 'auto', [
        (1, 500, 158), (2, 250, 218), (3, 620, 250), (4, 230, 380), (5, 1120, 90), (6, 1385, 250),
        (7, 1040, 605), (8, 1340, 722), (9, 1395, 330), (10, 1280, 55)]),
}

STILLS = {'broom_world': ('broom', 'infobox', (560, 160, 1420, 700))}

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
    for name, (folder, file, box) in STILLS.items():
        f = src / f'dev_wiki_{name}.png'
        if f.exists():
            save(Image.open(f).convert('RGB').crop(box), folder, file, max_w=560, q=90)
    jobs = [(f'dev_wa_{k}', v) for k, v in WINDOWS.items()] + [(f'dev_wiki_{k}', v) for k, v in WIKI.items()] \
        + [(f'dev_wa_{k}', v) for k, v in UI.items()]
    for name, (folder, file, crop, marks) in jobs:
        f = src / f'{name}.png'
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
