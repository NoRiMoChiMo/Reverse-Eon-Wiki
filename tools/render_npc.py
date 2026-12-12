"""Render an islander's 3D model (GeckoLib .geo.json + texture + animations) for the wiki.

Run from the wiki root:  python tools/render_npc.py <mod root> <islander> [<islander> ...]

Writes docs/assets/shots/<islander>/model/:
  turnaround.webp  five sides (three-quarter, front, three-quarter, side, back), transparent
  idle / walk / jog / cheer / wave / stretch.webp   poses, on the gallery's dark ground
  face_<name>.webp                                  the head, close

A pose is layers of the game's own animations, each at a time: later layers replace the channels
they set (as GeckoLib's controllers do), e.g. idle, then a face, then the blink with the eyes open.

Conventions follow the mod's tools/render_geo.py, which was checked against the game: X and Z
rotations negated (GeckoLib's mirror in X), X then Y then Z on a vertex, a bone's position added
after its rotation. Lighting is Minecraft's entity lighting (two lights and an ambient).
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

BG = (26, 26, 30)
SS = 3                      # supersampling
OUT = Path(os.environ.get('RN_OUT', 'docs/assets/shots'))


def _num(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0          # molang: not evaluated


def _vec(e):
    if isinstance(e, dict):
        e = e.get('post', e.get('pre', e.get('vector', [0, 0, 0])))
    if not isinstance(e, list):
        e = [e, e, e]
    return [_num(x) for x in e]


def sample(ch, t, length, loop):
    """A channel at t: linear between keys; a bare vector is constant."""
    if isinstance(ch, list) or not isinstance(ch, dict) or not ch:
        return _vec(ch)
    if 'vector' in ch or 'post' in ch:
        return _vec(ch)
    if loop and length:
        t = t % length
    keys = sorted((float(k), v) for k, v in ch.items())
    if t <= keys[0][0]:
        return _vec(keys[0][1])
    if t >= keys[-1][0]:
        return _vec(keys[-1][1])
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            a, b = _vec(a), _vec(b)
            f = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            return [a[i] + (b[i] - a[i]) * f for i in range(3)]


def rot_matrix(rx, ry, rz):
    """A vertex meets X first, then Y, then Z."""
    rx, ry, rz = (math.radians(v) for v in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Z @ Y @ X


class Model:
    def __init__(self, mod, name):
        a = Path(mod) / 'src/main/resources/assets/reverseeon'
        geo = json.load(open(a / f'geo/entity/{name}_npc.geo.json', encoding='utf-8'))['minecraft:geometry'][0]
        self.anims = json.load(open(a / f'animations/entity/{name}_npc.animation.json', encoding='utf-8'))['animations']
        self.prefix = f'animation.{name}_npc.'
        tex = Image.open(a / f'textures/entity/{name}_npc.png').convert('RGBA')
        self.tex = np.asarray(tex).astype(np.float32)
        self.th, self.tw = self.tex.shape[:2]
        d = geo.get('description', {})
        self.us = self.tw / float(d.get('texture_width') or self.tw)
        self.vs = self.th / float(d.get('texture_height') or self.th)
        self.bones = {b['name']: b for b in geo['bones']}
        self.order = [b['name'] for b in geo['bones']]

    def pose(self, layers):
        """layers: [(anim, t)] -> {bone: [rot, pos, scale]} (animation values only)."""
        out = {}
        for name, t in layers:
            an = self.anims[self.prefix + name]
            length, loop = float(an.get('animation_length', 0) or 0), an.get('loop') in (True, 'loop')
            for b, ch in an.get('bones', {}).items():
                cur = out.setdefault(b, [[0, 0, 0], [0, 0, 0], [1, 1, 1]])
                for i, key in enumerate(('rotation', 'position', 'scale')):
                    if key in ch:
                        cur[i] = sample(ch[key], t, length, loop)
        return out

    def world(self, b, posed, cache):
        """(M, o): a point p of bone b goes to M @ p + o."""
        if b in cache:
            return cache[b]
        bone = self.bones[b]
        piv = np.array(bone.get('pivot', [0, 0, 0]), float)
        rest = bone.get('rotation') or [0, 0, 0]
        r, p, s = posed.get(b, [[0, 0, 0], [0, 0, 0], [1, 1, 1]])
        R = rot_matrix(-(rest[0] + r[0]), rest[1] + r[1], -(rest[2] + r[2]))
        M = R @ np.diag(s)
        o = piv - M @ piv + np.array(p, float)
        par = bone.get('parent')
        if par and par in self.bones:
            PM, Po = self.world(par, posed, cache)
            M, o = PM @ M, PM @ o + Po
        cache[b] = (M, o)
        return M, o

    def quads(self, layers, tears=False):
        posed = self.pose(layers)
        cache = {}
        out = []
        for b in self.order:
            if b.startswith('cry_') and not tears:
                continue
            bone = self.bones[b]
            if not bone.get('cubes'):
                continue
            M, o = self.world(b, posed, cache)
            if abs(np.linalg.det(M)) < 1e-6:
                continue
            see = b.startswith('see_') or b.startswith('cry_')
            for c in bone['cubes']:
                inf = c.get('inflate', 0)
                lo = np.array(c['origin'], float) - inf
                hi = np.array(c['origin'], float) + np.array(c['size'], float) + inf
                CM, co = np.eye(3), np.zeros(3)
                if c.get('rotation'):
                    cp = np.array(c.get('pivot', [0, 0, 0]), float)
                    rx, ry, rz = c['rotation']
                    CM = rot_matrix(-rx, ry, -rz)
                    co = cp - CM @ cp
                for fname, idx in FACES.items():
                    uvr = face_uv(c, fname)
                    if uvr is None:
                        continue
                    pts = []
                    for ix, iy, iz in idx:
                        q = np.array([hi[0] if ix else lo[0], hi[1] if iy else lo[1], hi[2] if iz else lo[2]])
                        pts.append(M @ (CM @ q + co) + o)
                    out.append((np.array(pts), uvr, see, b))
        return out


FACES = {
    'up':    [(0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)],
    'down':  [(0, 0, 1), (1, 0, 1), (1, 0, 0), (0, 0, 0)],
    'north': [(1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0)],
    'south': [(0, 1, 1), (1, 1, 1), (1, 0, 1), (0, 0, 1)],
    'west':  [(0, 1, 0), (0, 1, 1), (0, 0, 1), (0, 0, 0)],
    'east':  [(1, 1, 1), (1, 1, 0), (1, 0, 0), (1, 0, 1)],
}


def face_uv(c, fname):
    uv = c.get('uv')
    if isinstance(uv, dict):
        if fname not in uv:
            return None
        ux, uy = uv[fname]['uv']
        uw, uh = uv[fname]['uv_size']
        if fname == 'down':
            uy, uh = uy + uh, -uh
        return ux, uy, uw, uh
    if isinstance(uv, list):
        W, H, D = c['size']
        U, V = uv
        return {'up': (U + D, V, W, D), 'down': (U + D + W, V, W, D), 'east': (U, V + D, D, H),
                'north': (U + D, V + D, W, H), 'west': (U + D + W, V + D, D, H),
                'south': (U + 2 * D + W, V + D, W, H)}[fname]
    return None


L0 = np.array([0.2, 1.0, -0.7]); L0 /= np.linalg.norm(L0)
L1 = np.array([-0.2, 1.0, 0.7]); L1 /= np.linalg.norm(L1)


def render(model, layers, yaw, pitch=-8.0, scale=14.0, tears=False, frame=None):
    """An RGBA image; frame=(x0, y0, x1, y1) in model units picks the window, else the whole figure."""
    qs = model.quads(layers, tears)
    V = rot_matrix(pitch, 0, 0) @ rot_matrix(0, yaw, 0)
    proj = [(V @ q[0].T).T for q in qs]
    allp = np.concatenate(proj)
    if frame is None:
        x0, x1 = allp[:, 0].min() - 1, allp[:, 0].max() + 1
        y0, y1 = allp[:, 1].min() - 1, allp[:, 1].max() + 1
    else:
        x0, y0, x1, y1 = frame
    k = scale * SS
    W, H = int((x1 - x0) * k) + 1, int((y1 - y0) * k) + 1
    col = np.zeros((H, W, 4), np.float32)
    zb = np.full((H, W), 1e9, np.float32)
    later = []
    for (wp, uvr, see, _b), P in zip(qs, proj):
        n = np.cross(wp[1] - wp[0], wp[3] - wp[0])
        nn = np.linalg.norm(n)
        if nn < 1e-9:
            continue
        n = n / nn
        light = min(1.0, 0.4 + 0.6 * (max(0, n @ L0) + max(0, n @ L1)))
        item = (P, uvr, light, see)
        if see:
            later.append(item)
        else:
            draw(col, zb, item, x0, y1, k, model)
    for item in later:
        draw(col, zb, item, x0, y1, k, model)
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), 'RGBA')
    return img.resize((max(1, W // SS), max(1, H // SS)), Image.LANCZOS)


def draw(col, zb, item, x0, y1, k, model):
    P, (ux, uy, uw, uh), light, see = item
    sx = (P[:, 0] - x0) * k
    sy = (y1 - P[:, 1]) * k
    H, W = zb.shape
    bx0, bx1 = max(0, int(sx.min())), min(W - 1, int(math.ceil(sx.max())))
    by0, by1 = max(0, int(sy.min())), min(H - 1, int(math.ceil(sy.max())))
    if bx1 < bx0 or by1 < by0:
        return
    ex, ey = sx[1] - sx[0], sy[1] - sy[0]
    fx, fy = sx[3] - sx[0], sy[3] - sy[0]
    det = ex * fy - ey * fx
    if abs(det) < 1e-9:
        return
    yy, xx = np.mgrid[by0:by1 + 1, bx0:bx1 + 1]
    rx, ry = xx + 0.5 - sx[0], yy + 0.5 - sy[0]
    u = (rx * fy - ry * fx) / det
    v = (ex * ry - ey * rx) / det
    m = (u >= 0) & (v >= 0) & (u <= 1) & (v <= 1)
    if not m.any():
        return
    z = P[0, 2] + u * (P[1, 2] - P[0, 2]) + v * (P[3, 2] - P[0, 2])
    tx = np.clip(((ux + u * uw) * model.us).astype(int), 0, model.tw - 1)
    ty = np.clip(((uy + v * uh) * model.vs).astype(int), 0, model.th - 1)
    texel = model.tex[ty, tx]
    m &= texel[..., 3] > 0
    zsub = zb[by0:by1 + 1, bx0:bx1 + 1]
    m &= z < zsub - 1e-4
    if not m.any():
        return
    csub = col[by0:by1 + 1, bx0:bx1 + 1]
    rgb = texel[..., :3] * light
    if see:
        a = (texel[..., 3:4] / 255.0) * 0.55
        csub[m, :3] = csub[m, :3] * (1 - a[m]) + rgb[m] * a[m]
        csub[m, 3] = np.maximum(csub[m, 3], 255 * a[m, 0])
    else:
        csub[m, :3] = rgb[m]
        csub[m, 3] = 255
        zsub[m] = z[m]


def on_bg(img):
    bg = Image.new('RGBA', img.size, BG + (255,))
    bg.alpha_composite(img)
    return bg.convert('RGB')


def pad(img, px, bg=None):
    out = Image.new('RGBA', (img.width + 2 * px, img.height + 2 * px), (bg + (255,)) if bg else (0, 0, 0, 0))
    out.alpha_composite(img, (px, px))
    return out


def row(imgs, gap):
    h = max(i.height for i in imgs)
    out = Image.new('RGBA', (sum(i.width for i in imgs) + gap * (len(imgs) - 1), h), (0, 0, 0, 0))
    x = 0
    for i in imgs:
        out.alpha_composite(i, (x, h - i.height))
        x += i.width + gap
    return out


POSE_H = 540                # a pose picture's height, as Regulus's


def save(img, path, rgb=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if rgb and img.height > POSE_H and not path.name.startswith('face_'):
        img = img.resize((round(img.width * POSE_H / img.height), POSE_H), Image.LANCZOS)
    if rgb:
        img = img.convert('RGB')
    img.save(path, 'WEBP', quality=90, method=6)
    print(path, img.size, path.stat().st_size // 1024, 'KB')


STILL = [('idle', 0.0), ('face_neutral', 0.5), ('blink', 0.0)]
FACE_NAMES = ['happy', 'delight', 'smug', 'think', 'awe', 'shock', 'sad', 'cry', 'angry', 'shy', 'nervous', 'hurt']
# gesture -> (time, yaw): a moment where the gesture reads
GESTURES = {'cheer': (1.0, 25), 'wave': (1.0, 25), 'stretch': (2.0, 25)}


def head_frame(model, layers, yaw, pitch):
    """A square window round the head (the 'head' bone's cubes) in view space."""
    V = rot_matrix(pitch, 0, 0) @ rot_matrix(0, yaw, 0)

    def under_head(b):
        while b:
            if b == 'head':
                return True
            b = model.bones[b].get('parent')
        return False
    # the face bone's own cubes, the head block (not its hair or hat, which differ too much between islanders)
    pts = np.concatenate([(V @ q[0].T).T for q in model.quads(layers) if q[3] == 'face'])
    x0, x1 = pts[:, 0].min(), pts[:, 0].max()
    y0, y1 = pts[:, 1].min(), pts[:, 1].max()
    h = max(x1 - x0, y1 - y0) * 0.95
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + h * 0.08
    return (cx - h, cy - h, cx + h, cy + h)


def islander(mod, name):
    m = Model(mod, name)
    base = OUT / name / 'model'
    # five sides; yaw 0 is her face
    sides = [render(m, STILL, y, -6) for y in (-35, 0, 35, 90, 180)]
    t = row(sides, 40)
    save(t.resize((1800, round(t.height * 1800 / t.width)), Image.LANCZOS) if t.width > 1800 else t, base / 'turnaround.webp')
    # standing
    save(on_bg(pad(render(m, STILL, 25, -6), 24)), base / 'idle.webp', rgb=True)
    # walking and jogging: side, and three-quarter
    for g in ('walk', 'jog'):
        L = m.anims[m.prefix + g].get('animation_length', 1)
        lay = [('idle', 0.0), (g, float(L) * 0.25), ('face_neutral', 0.5), ('blink', 0.0)]
        save(on_bg(pad(row([render(m, lay, 90, -6), render(m, lay, 30, -6)], 30), 20)), base / f'{g}.webp', rgb=True)
    for g, (t, y) in GESTURES.items():
        lay = [('idle', 0.0), (g, t), ('blink', 0.0)]
        save(on_bg(pad(render(m, lay, y, -6), 24)), base / f'{g}.webp', rgb=True)
    for f in FACE_NAMES:
        lay = [('idle', 0.0), ('face_' + f, 1.5), ('blink', 0.0)]
        fr = head_frame(m, lay, 20, -4)
        img = render(m, lay, 20, -4, scale=20, frame=fr, tears=False)
        save(on_bg(img).resize((300, 300), Image.LANCZOS), base / f'face_{f}.webp', rgb=True)


if __name__ == '__main__':
    for n in sys.argv[2:]:
        islander(sys.argv[1], n)
