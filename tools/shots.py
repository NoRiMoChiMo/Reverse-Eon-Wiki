"""Turn DevShots screenshots into wiki images: WebP, with numbered callouts on window shots.

Run from the wiki root:  python tools/shots.py <mod>/run/screenshots
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path('docs/assets/shots')
GOLD, INK = (232, 168, 64), (24, 20, 16)

# shot name -> (folder, file, callouts as (n, x, y) on the 854x480 frame)
SHOTS = {
    'dev_wiki_lilya_bay': ('lilya', 'bay', [
        (1, 557, 42), (2, 744, 42), (3, 108, 107), (4, 108, 165), (5, 305, 167), (6, 500, 167),
        (7, 744, 167), (8, 108, 432)]),
    'dev_wiki_lilya_charts': ('lilya', 'charts', [(1, 108, 105), (2, 108, 170), (3, 522, 162), (4, 744, 172), (5, 108, 432)]),
    'dev_wiki_critter_panel': ('carbunclew', 'panel', [
        (1, 330, 40), (2, 200, 83), (3, 400, 125), (4, 368, 215), (5, 345, 297), (6, 222, 330),
        (7, 467, 410), (8, 560, 88)]),
    'dev_wiki_broom_hover': ('broom', 'hover', []),
    'dev_wiki_broom_flight': ('broom', 'flight', [(1, 148, 215), (2, 136, 272), (3, 717, 239), (4, 470, 25), (5, 193, 387), (6, 652, 375)]),
    'dev_wiki_broom_window': ('broom', 'window', [(1, 620, 123), (2, 620, 170), (3, 620, 240)]),
}

# infobox pictures: a crop of an in-world shot, (left, top, right, bottom) on the 854x480 frame
CROPS = {
    'dev_wiki_lilya_world': ('lilya', 'infobox', (310, 110, 540, 400)),
    'dev_wiki_critter_world': ('carbunclew', 'infobox', (270, 150, 580, 380)),
    'dev_wiki_broom_world': ('broom', 'infobox', (230, 90, 620, 330)),
}


def callout(img, n, x, y, scale):
    d = ImageDraw.Draw(img)
    r = 11 * scale
    x, y = x * scale, y * scale
    d.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2), fill=INK)
    d.ellipse((x - r, y - r, x + r, y + r), fill=GOLD)
    font = ImageFont.load_default(size=int(15 * scale))
    d.text((x, y + 1), str(n), fill=INK, font=font, anchor='mm')


def main(src):
    src = Path(src)
    for name, (folder, file, marks) in SHOTS.items():
        f = src / f'{name}.png'
        if not f.exists():
            print('missing', f)
            continue
        img = Image.open(f).convert('RGB')
        scale = img.width // 854 or 1
        for n, x, y in marks:
            callout(img, n, x, y, scale)
        out = OUT / folder / f'{file}.webp'
        out.parent.mkdir(parents=True, exist_ok=True)
        img.save(out, 'WEBP', quality=88, method=6)
        print(out, img.size, out.stat().st_size // 1024, 'KB')
    for name, (folder, file, box) in CROPS.items():
        f = src / f'{name}.png'
        if not f.exists():
            continue
        img = Image.open(f).convert('RGB')
        k = img.width / 854
        img = img.crop(tuple(int(v * k) for v in box))
        out = OUT / folder / f'{file}.webp'
        img.save(out, 'WEBP', quality=90, method=6)
        print(out, img.size)


if __name__ == '__main__':
    main(sys.argv[1])
