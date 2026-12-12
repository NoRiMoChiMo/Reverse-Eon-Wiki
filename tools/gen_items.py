"""Build the wiki's item pages from the mod's own files.

Usage:  python tools/gen_items.py <path to the mod repo>

Reads, from the mod:
  - the creative tab's sections (item/ModCreativeModeTabs.java), for which page an item goes on and its order
  - the item constants (ModItems.java, DepthBlocks.java) to turn MOD_ITEMS.X into an item id
  - lang/en_us.json for names, section titles and tooltip lines
  - the Tome's item descriptions (client/ui/CodexIndex.java, reg(...) calls)
  - item and block models, for each item's icon
  - data/reverseeon/recipes, for recipe grids

Writes docs/items/*.md and docs/assets/icons/*.png. Everything it writes is overwritten on the next run.
"""
import glob
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

from PIL import Image

MOD = sys.argv[1] if len(sys.argv) > 1 else "../reverse_eon"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAVA = os.path.join(MOD, "src/main/java/com/reverseeon/mod")
RES = os.path.join(MOD, "src/main/resources")
ASSETS = os.path.join(RES, "assets/reverseeon")
OUT = os.path.join(ROOT, "docs/items")
ICONS = os.path.join(ROOT, "docs/assets/icons")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


LANG = json.loads(read(os.path.join(ASSETS, "lang/en_us.json")))

# ── item constants → ids ─────────────────────────────────────────────────────
CONST = {}
for rel in ("item/ModItems.java", "depth/DepthBlocks.java"):
    src = read(os.path.join(JAVA, rel))
    owner = os.path.splitext(os.path.basename(rel))[0]
    for m in re.finditer(r'RegistryObject<Item>\s+([A-Z0-9_]+)\s*=\s*ITEMS\.register\(\s*"([a-z0-9_]+)"', src):
        CONST[f"{owner}.{m.group(1)}"] = m.group(2)
    for m in re.finditer(r'RegistryObject<Item>\s+([A-Z0-9_]+)\s*=\s*\w+\(\s*"([a-z0-9_]+)"', src):
        CONST.setdefault(f"{owner}.{m.group(1)}", m.group(2))


def const_id(token):
    token = token.replace("com.reverseeon.mod.depth.", "")
    return CONST.get(token)


# ── sections ────────────────────────────────────────────────────────────────
tabs = read(os.path.join(JAVA, "item/ModCreativeModeTabs.java"))
SECTIONS = []
for m in re.finditer(r'section\("([a-z_]+)",\s*([\w.]+),(.*?)\)(?=,\s*\n|\s*\n\s*\);)', tabs, re.S):
    key, body = m.group(1), m.group(3)
    body = re.sub(r"//[^\n]*", "", body)
    ids = [const_id(t) for t in re.findall(r"[\w.]+\.[A-Z0-9_]+", body)]
    SECTIONS.append((key, [i for i in ids if i]))

# Blocks in no section: the Depths', the inked ones, the Reverse Dimension's.
placed = {i for _, ids in SECTIONS for i in ids}
for key, rel in (("depth_blocks", "depth/DepthBlocks.java"), ("inked_blocks", "ink/InkedBlocks.java"),
                 ("reverse_dimension", "era/EraBlocks.java")):
    src = read(os.path.join(JAVA, rel))
    if key == "depth_blocks":  # the Mural Hall's own blocks stand with the Depths' (1.1.8)
        src += read(os.path.join(JAVA, "depth/HallBlocks.java"))
    ids = []
    for s in re.findall(r'"([a-z0-9_]+)"', src):
        for cand in (s, "inked_" + s):
            if (f"block.reverseeon.{cand}" in LANG or f"item.reverseeon.{cand}" in LANG) \
                    and cand not in placed and cand not in ids:
                ids.append(cand)
    SECTIONS.append((key, ids))
    placed.update(ids)

EXTRA_TITLES = {"depth_blocks": "Blocks of the Depth of Myth", "inked_blocks": "Inked Blocks",
                "reverse_dimension": "Reverse Dimension (London)"}
SKIP_SECTIONS = {"npc_eggs", "manus_eggs", "critter_eggs", "wild_eggs", "storm_eggs"}  # creatures have their own pages

PAGE_OF = {}
for key, ids in SECTIONS:
    for i in ids:
        PAGE_OF.setdefault(i, key)

# ── one page per item; minor variants share their base's page ─────────────────
# A family with no base block of its own gets a page named for the family.
FAMILY_PREFIX = {"door_": ("doors", "Doors"), "tinted_glass_": ("tinted_glass", "Tinted Glass"),
                 "curtain_glass_": ("curtain_glass", "Curtain Glass"), "asphalt_": ("asphalt", None)}
FAMILY_TITLE = {}
FAMILY = {}
for key, ids in SECTIONS:
    for i in ids:
        fam = i
        for suf in ("_stairs", "_slab", "_wall", "_pane"):
            if i.endswith(suf):
                base = i[:-len(suf)]
                fam = next((b for b in (base, base + "s") if b in PAGE_OF and PAGE_OF[b] == key), i)
        for pre, (fid, ftitle) in FAMILY_PREFIX.items():
            if i.startswith(pre):
                fam = fid
                if ftitle:
                    FAMILY_TITLE[fid] = ftitle
        FAMILY.setdefault(i, fam)


def title(key):
    return EXTRA_TITLES.get(key) or LANG.get(f"itemGroup.reverseeon.section.{key}", key.replace("_", " ").title())


def name(item_id):
    return LANG.get(f"item.reverseeon.{item_id}") or LANG.get(f"block.reverseeon.{item_id}") \
        or item_id.replace("_", " ").title()


# ── the Tome's descriptions ─────────────────────────────────────────────────
codex = read(os.path.join(JAVA, "client/ui/CodexIndex.java"))
TOME = {}
for m in re.finditer(r"reg\(\s*ModItems\.([A-Z0-9_]+)\s*,((?:\s*\"(?:[^\"\\]|\\.)*\"\s*,?)+)\)", codex):
    item_id = CONST.get(f"ModItems.{m.group(1)}")
    if item_id:
        TOME[item_id] = [bytes(s, "utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")
                         for s in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(2))]


def strip_codes(s):
    return re.sub(r"§.", "", s)


def unwrap(lines):
    """The Tome wraps its text for a narrow page. Join a line onto the one before when it carries on the same
    sentence (the one before ends mid-phrase and this one goes on in lower case); otherwise start a new line."""
    out = []
    for line in lines:
        if out and re.search(r"[a-z,;\-]$", out[-1]) and re.match(r"[a-z(]", line):
            out[-1] += " " + line
        elif out and re.search(r"[a-z,]$", out[-1]) and re.match(r"[a-zA-Z0-9]", line)                 and not re.match(r"[A-Z][a-z]+ ?(click|\+)", line):
            out[-1] += " " + line
        else:
            out.append(line)
    return out


def tome_text(lines):
    """Grey (§8) lines are the Tome's notes; the rest is its description."""
    main, notes = [], []
    for line in lines:
        (notes if line.startswith("§8") else main).append(strip_codes(line).strip())
    return unwrap(main), unwrap(notes)


JAVA_SRC = "".join(read(f) for f in glob.glob(os.path.join(JAVA, "**/*.java"), recursive=True))
# Keys the code builds from an item's id (key + ".lore" and so on) rather than naming in full.
BUILT_SUFFIXES = {s for s in ("lore", "passive", "tooltip") if f'".{s}"' in JAVA_SRC}


def shown_in_game(key):
    """The lang file keeps lines no code reads any more; only show what the game does."""
    if f'"{key}"' in JAVA_SRC:
        return True
    parts = key.split(".")
    return parts[-1] in BUILT_SUFFIXES or (parts[-1] == "desc" and parts[-2] in BUILT_SUFFIXES)


def tooltips(item_id):
    out = []
    for prefix in (f"item.reverseeon.{item_id}.", f"block.reverseeon.{item_id}."):
        for k, v in LANG.items():
            if k.startswith(prefix) and shown_in_game(k):
                v = re.sub(r"%(\d\$)?[sd]", "…", v).replace("%%", "%")
                out.append(strip_codes(v))
    return out


# ── icons ───────────────────────────────────────────────────────────────────
# Icons are drawn the way the game draws the item: a flat texture for a flat item, and a 3D render of the
# model for a block, a piece of furniture or anything the game draws from a GeckoLib model.
# Other mods' items (vanilla Minecraft, Iron's Spellbooks) are read from their jars, unpacked once into
# tools/.vanilla/<namespace>/.
CACHE = os.path.join(ROOT, "tools", ".render_cache")
OTHER = os.path.join(ROOT, "tools", ".vanilla")
TOOLS = os.path.join(MOD, "tools")
GRADLE = os.path.join(os.path.expanduser("~"), ".gradle", "caches", "forge_gradle")
JARS = {
    "minecraft": [os.path.join(GRADLE, "minecraft_repo", "versions", "1.20.1", "client-extra.jar")],
    "irons_spellbooks": glob.glob(os.path.join(MOD, "libs", "irons_spellbooks-*.jar")),
}


def unpack_jars():
    for ns, jars in JARS.items():
        dest = os.path.join(OTHER, ns)
        if os.path.isdir(dest) or not jars or not os.path.exists(jars[0]):
            continue
        with zipfile.ZipFile(jars[0]) as z:
            for f in z.namelist():
                for sub in ("models/", "textures/item/", "textures/block/", "textures/entity/chest/"):
                    pre = f"assets/{ns}/{sub}"
                    if f.startswith(pre) and not f.endswith("/"):
                        out = os.path.join(dest, f[len(f"assets/{ns}/"):])
                        os.makedirs(os.path.dirname(out), exist_ok=True)
                        with open(out, "wb") as fh:
                            fh.write(z.read(f))


unpack_jars()


def asset_root(ns):
    return ASSETS if ns == "reverseeon" else os.path.join(OTHER, ns)


def split(ref, ns="reverseeon"):
    return tuple(ref.split(":", 1)) if ":" in ref else (ns, ref)


def tex_path(ref, ns="reverseeon"):
    ns, path = split(ref, ns)
    p = os.path.join(asset_root(ns), "textures", path + ".png")
    return p if os.path.exists(p) else None


def model(ref, ns="reverseeon"):
    """A model and its namespace (a model's own references without one are in its namespace)."""
    ns, path = split(ref, ns)
    p = os.path.join(asset_root(ns), "models", path + ".json")
    return (json.loads(read(p)), ns) if os.path.exists(p) else (None, ns)


def resolve(ref, ns="reverseeon"):
    """Walk a model's parents as the game does: the first geometry found, every texture variable (a child's
    wins), and the parents' names. Returns (elements, {variable: png}, parents, tinted variables)."""
    texs, elements, parents, seen = {}, None, [], 0
    m, ns = model(ref, ns)
    while m is not None and seen < 8:
        seen += 1
        for k, v in m.get("textures", {}).items():
            if k not in texs:
                texs[k] = v if v.startswith("#") else (tex_path(v, ns) or "")
        if elements is None and m.get("elements"):
            elements = m["elements"]
        parent = m.get("parent")
        if not parent:
            break
        parents.append(parent)
        if parent.startswith("builtin/"):
            break
        m, ns = model(parent, ns)
    def deref(v, depth=0):
        while v.startswith("#") and depth < 8:
            v, depth = texs.get(v[1:], ""), depth + 1
        return v if v and not v.startswith("#") else None
    texs = {k: deref(v) for k, v in texs.items()}
    return elements, {k: v for k, v in texs.items() if v}, parents


def flat_texture(texs):
    for k in ("layer0", "all", "front", "side", "top", "texture", "particle"):
        if k in texs:
            return texs[k]
    return next(iter(texs.values()), None)


JAVA_SOURCES = [read(p) for p in glob.glob(os.path.join(JAVA, "**", "*.java"), recursive=True)]


def find_geo(item_id):
    """The GeckoLib model an item is drawn from, and its skin: the png at the matching path under textures/,
    or one of the usual places, whichever is the size the geo was painted for."""
    geos = sorted(glob.glob(os.path.join(ASSETS, "geo", "**", item_id + ".geo.json"), recursive=True),
                  key=lambda p: "item" not in p)
    if not geos:
        return None
    geo = geos[0]
    rel = os.path.relpath(geo, os.path.join(ASSETS, "geo"))[:-len(".geo.json")]
    try:
        d = json.loads(read(geo))["minecraft:geometry"][0]["description"]
        want = (d.get("texture_width"), d.get("texture_height"))
    except (KeyError, IndexError, ValueError):
        want = None
    # The model class that loads this geo names its skin; that is the surest answer.
    geo_ref = "geo/" + rel.replace(os.sep, "/") + ".geo.json"
    for src in JAVA_SOURCES:
        if geo_ref in src:
            for t in re.findall(r'"(textures/[^"]+\.png)"', src):
                p = os.path.join(ASSETS, t)
                if os.path.exists(p):
                    return geo, p
    cands = [os.path.join(ASSETS, "textures", rel + ".png")] + \
            [os.path.join(ASSETS, "textures", d, item_id + ".png") for d in ("entity", "block", "item")]
    cands = [c for c in cands if os.path.exists(c)]
    for c in cands:  # the size the geo was painted for, or a sharper copy of it
        w, h = Image.open(c).size
        if want and all(want) and w % want[0] == 0 and w // want[0] == h / want[1] and w > 16:
            return geo, c
    return (geo, cands[0]) if cands else None


GRASS = (124, 189, 107)  # the plains' grass colour, for faces the game tints by biome


def tinted(img):
    px, out = img.load(), img.copy()
    op = out.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            op[x, y] = (r * GRASS[0] // 255, g * GRASS[1] // 255, b * GRASS[2] // 255, a)
    return out


def default_uv(face, a, b):
    """The UVs the game uses when a face gives none: the face's own rectangle on the block."""
    x1, y1, z1 = a
    x2, y2, z2 = b
    return {"down": [x1, 16 - z2, x2, 16 - z1], "up": [x1, z1, x2, z2],
            "north": [16 - x2, 16 - y2, 16 - x1, 16 - y1], "south": [x1, 16 - y2, x2, 16 - y1],
            "west": [z1, 16 - y2, z2, 16 - y1], "east": [16 - z2, 16 - y2, 16 - z1, 16 - y1]}[face]


def finish_render(raw, out):
    """Key out the renderer's flat background, crop to the model, and square it at 128 px."""
    im = Image.open(raw).convert("RGBA")
    bg = im.getpixel((0, 0))
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][:3] == bg[:3]:
                px[x, y] = (0, 0, 0, 0)
    box = im.getbbox()
    if box:
        im = im.crop(box)
    side = max(im.size)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    sq.resize((128, 128), Image.LANCZOS).save(out)


def render(name, inputs, cmd, angles, out):
    key = hashlib.sha1(b"".join(open(p, "rb").read() for p in inputs) + " ".join(angles).encode()).hexdigest()
    cached = os.path.join(CACHE, f"{name}.{key[:12]}.png")
    if not os.path.exists(cached):
        raw = os.path.join(CACHE, name + ".raw.png")
        subprocess.run([sys.executable, os.path.join(TOOLS, cmd[0]), *cmd[1:], raw, *angles],
                       check=True, capture_output=True)
        finish_render(raw, cached)
    shutil.copyfile(cached, out)


def render_geo(name, geo, tex, out):
    render(name, [geo, tex], ["render_geo.py", geo, tex], ["35", "25"], out)


def render_elements(name, elements, texs, out):
    """Draw a JSON model. The renderer takes one texture, so the model's textures are stacked into one sheet,
    top to bottom, and each face's UVs moved onto its own band (UVs are in sixteenths of the whole sheet)."""
    elements = json.loads(json.dumps(elements))
    used = []
    for e in elements:
        for f in e.get("faces", {}).values():
            k = f.get("texture", "").lstrip("#")
            if k in texs and (k, "tintindex" in f) not in used:
                used.append((k, "tintindex" in f))
    if not used:
        return False
    size = max(Image.open(texs[k]).size[0] for k, _ in used)
    sheet = Image.new("RGBA", (size, size * len(used)), (0, 0, 0, 0))
    for i, (k, tint) in enumerate(used):
        im = Image.open(texs[k]).convert("RGBA")
        im = im.crop((0, 0, im.width, im.width)) if im.height > im.width else im  # an animated strip
        im = im.resize((size, size), Image.NEAREST)
        sheet.paste(tinted(im) if tint else im, (0, i * size))
    n = len(used)
    for e in elements:
        for fname, f in list(e.get("faces", {}).items()):
            k = (f.get("texture", "").lstrip("#"), "tintindex" in f)
            if k not in used:
                del e["faces"][fname]
                continue
            band = used.index(k)
            u1, v1, u2, v2 = f.get("uv") or default_uv(fname, e["from"], e["to"])
            f["uv"] = [u1, (band * 16 + v1) / n, u2, (band * 16 + v2) / n]
    # The renderer frames 26 units; scale a bigger model down about the block's centre to fit.
    lo = [min(e["from"][i] for e in elements) for i in range(3)]
    hi = [max(e["to"][i] for e in elements) for i in range(3)]
    k = min(1.0, 20.0 / max(max(h - l for l, h in zip(lo, hi)), 1e-6))
    mid = [(l + h) / 2 for l, h in zip(lo, hi)]
    fit = lambda p: [8 + (p[i] - mid[i]) * k for i in range(3)]
    for e in elements:
        e["from"], e["to"] = fit(e["from"]), fit(e["to"])
        if e.get("rotation"):
            e["rotation"] = dict(e["rotation"], origin=fit(e["rotation"].get("origin", [8, 8, 8])))
    sheet_path = os.path.join(CACHE, name + ".sheet.png")
    model_path = os.path.join(CACHE, name + ".model.json")
    sheet.save(sheet_path)
    with open(model_path, "w", encoding="utf-8") as fh:
        json.dump({"elements": elements}, fh)
    # this renderer's pitch is inverted: a negative pitch looks from above, as the inventory does
    render(name, [model_path, sheet_path], ["render_model.py", model_path, sheet_path], ["35", "-25"], out)
    return True


def save_flat(src, out, tint=False):
    im = Image.open(src).convert("RGBA")
    if im.height > im.width and im.height % im.width == 0:
        im = im.crop((0, 0, im.width, im.width))  # an animated strip: its first frame
    (tinted(im) if tint else im).save(out)


# Chests are drawn by code in the game, not by a model: this is the shape that code draws (the base, the lid
# and the latch), on the chest's own skin.
CHESTS = {"chest": "normal", "trapped_chest": "trapped", "ender_chest": "ender"}
CHEST_GEO = os.path.join(CACHE, "chest.geo.json")
os.makedirs(CACHE, exist_ok=True)
with open(CHEST_GEO, "w", encoding="utf-8") as fh:
    json.dump({"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.chest", "texture_width": 64, "texture_height": 64},
        "bones": [{"name": "root", "pivot": [0, 7, 0], "cubes": [
            {"origin": [-7, 0, -7], "size": [14, 10, 14], "uv": [0, 19]},
            {"origin": [-7, 9, -7], "size": [14, 5, 14], "uv": [0, 0]},
            {"origin": [-1, 7, 7], "size": [2, 4, 1], "uv": [0, 0]}]}]}]}, fh)


def draw_icon(ref, out):
    """Draw one item's icon as the game would. False if there is nothing to draw it from."""
    os.makedirs(CACHE, exist_ok=True)
    ns, iid = split(ref)
    name = iid if ns == "reverseeon" else f"{ns}__{iid}"
    if ns == "minecraft" and iid in CHESTS:
        skin = os.path.join(OTHER, "minecraft", "textures", "entity", "chest", CHESTS[iid] + ".png")
        if os.path.exists(skin):
            render(name, [CHEST_GEO, skin], ["render_geo.py", CHEST_GEO, skin], ["215", "-25"], out)
            return True
    elements, texs, parents = resolve(f"item/{iid}", ns)
    if ns == "minecraft" and iid.startswith("leather_") and "layer0" in texs:
        # dyeable leather: the undyed brown under its uncoloured overlay
        base = Image.open(texs["layer0"]).convert("RGBA")
        px = base.load()
        for y in range(base.height):
            for x in range(base.width):
                r, g, b, a = px[x, y]
                px[x, y] = (r * 160 // 255, g * 101 // 255, b * 64 // 255, a)
        if "layer1" in texs:
            over = Image.open(texs["layer1"]).convert("RGBA")
            base.alpha_composite(over)
        base.save(out)
        return True
    if not parents and not elements and not texs:          # no item model at all: try the block's
        elements, texs, parents = resolve(f"block/{iid}", ns)
    if "builtin/entity" in parents or (ns == "reverseeon" and not parents and not elements):
        found = find_geo(iid) if ns == "reverseeon" else None
        if found:
            render_geo(name, *found, out)
            return True
    if elements and render_elements(name, elements, texs, out):
        return True
    src = flat_texture(texs) or (tex_path(f"item/{iid}", ns) if ns == "reverseeon" else None)
    if not src:
        return False
    save_flat(src, out, tint=ns == "minecraft" and iid in ("fern", "grass", "tall_grass", "vine", "lily_pad"))
    return True


os.makedirs(ICONS, exist_ok=True)
for old in glob.glob(os.path.join(ICONS, "*.png")):
    os.remove(old)
HAS_ICON, NO_ICON = set(), set()


def ensure_icon(ref):
    """Make sure an item's icon exists; True if it does. A bare id is one of this mod's items, which keep
    plain file names; another mod's item is saved as <namespace>__<id>.png."""
    if ref in HAS_ICON:
        return True
    if ref in NO_ICON:
        return False
    ns, iid = split(ref)
    if draw_icon(ref, os.path.join(ICONS, icon_file(ref))):
        HAS_ICON.add(ref)
        return True
    NO_ICON.add(ref)
    return False


def icon_file(ref):
    ns, iid = split(ref)
    return f"{iid}.png" if ns == "reverseeon" else f"{ns}__{iid}.png"


# ── recipes ─────────────────────────────────────────────────────────────────
RECIPES = {}
for f in glob.glob(os.path.join(RES, "data/reverseeon/recipes/**/*.json"), recursive=True):
    r = json.loads(read(f))
    conds = r.get("conditions", [])
    if r.get("type") == "forge:conditional":
        conds = r["recipes"][0].get("conditions", [])
        r = r["recipes"][0]["recipe"]
    # a recipe that exists only with another mod installed says so
    r["_needs"] = [c["modid"] for c in conds if c.get("type") == "forge:mod_loaded" and c.get("modid") != "reverseeon"]
    res = r.get("result")
    rid = res if isinstance(res, str) else (res or {}).get("item")
    if rid and rid.startswith("reverseeon:"):
        RECIPES.setdefault(rid.split(":")[1], []).append(r)


def pretty(ref):
    return ref.split(":")[-1].replace("_", " ").title()


# A tag is shown as one typical member of it, as the game's recipe book does.
TAG_SHOWN_AS = {
    "minecraft:planks": "minecraft:oak_planks", "minecraft:wool": "minecraft:white_wool",
    "minecraft:saplings": "minecraft:oak_sapling", "minecraft:music_discs": "minecraft:music_disc_13",
    "minecraft:soul_fire_base_blocks": "minecraft:soul_sand", "minecraft:logs": "minecraft:oak_log",
}
def tag_member(tag):
    """The first plain item in one of this mod's own tags."""
    ns, path = split(tag)
    p = os.path.join(RES, "data", ns, "tags", "items", path + ".json")
    if ns != "reverseeon" or not os.path.exists(p):
        return None
    vals = json.loads(read(p)).get("values", [])
    return next((v for v in vals if isinstance(v, str) and not v.startswith("#")), None)


MOD_NAMES = {"irons_spellbooks": "Iron's Spellbooks", "create": "Create", "tiab": "Time in a Bottle"}


# Item pages are served at items/<section>/<page>/, three folders down from the site's root.
R = "../../../"


def icon_src(file):
    return f"{R}assets/icons/{file}"


def item_href(iid, here=None):
    """Where an item's entry is: its own page, or its family's page at its anchor."""
    page = FAMILY.get(iid)
    if not page:
        return None
    if page == here:
        return f"#{iid}"
    return f"{R}items/{PAGE_OF[iid]}/{page}/" + (f"#{iid}" if page != iid else "")


def ingredient_html(ing, here):
    if isinstance(ing, list):
        ing = ing[0]
    if "tag" in ing:
        label = "Any " + pretty(ing["tag"])
        shown = TAG_SHOWN_AS.get(ing["tag"]) or tag_member(ing["tag"])
        if shown and ensure_icon(shown):
            return (f'<span class="re-cell" title="{html.escape(label)}">'
                    f'<img src="{icon_src(icon_file(shown))}" alt="{html.escape(label)}"></span>')
        return f'<span class="re-cell re-text" title="{html.escape(label)}">{html.escape(label)}</span>'
    ref = ing.get("item", "?")
    if not ref.startswith("reverseeon:"):
        ns = ref.split(":")[0]
        label = pretty(ref) + ("" if ns == "minecraft" else f" ({MOD_NAMES.get(ns, ns)})")
        inner = (f'<img src="{icon_src(icon_file(ref))}" alt="{html.escape(label)}">' if ensure_icon(ref)
                 else html.escape(pretty(ref)))
        cls = "re-cell re-vanilla" + ("" if "<img" in inner else " re-text")
        if ns == "minecraft":
            return (f'<a class="{cls}" href="https://minecraft.wiki/w/{pretty(ref).replace(" ", "_")}" '
                    f'title="{html.escape(label)}">{inner}</a>')
        return f'<span class="{cls}" title="{html.escape(label)}">{inner}</span>'
    iid = ref.split(":")[1]
    nm = html.escape(name(iid))
    href = item_href(iid, here)
    inner = f'<img src="{icon_src(iid + ".png")}" alt="{nm}">' if ensure_icon(iid) else f'<span>{nm}</span>'
    cls = "re-cell" if ensure_icon(iid) else "re-cell re-text"
    return f'<a class="{cls}" href="{href}" title="{nm}">{inner}</a>' if href         else f'<span class="{cls}" title="{nm}">{inner}</span>'


def result_html(iid, here, count):
    nm = html.escape(name(iid))
    img = f'<img src="{icon_src(iid + ".png")}" alt="{nm}">' if ensure_icon(iid) else f"<span>{nm}</span>"
    c = f'<span class="re-count">{count}</span>' if count > 1 else ""
    return f'<span class="re-cell re-result" title="{nm}">{img}{c}</span>'


def recipe_html(r, here, iid):
    html_ = recipe_box(r, here, iid)
    if html_ and r.get("_needs"):
        mods = " and ".join(MOD_NAMES.get(m, m) for m in r["_needs"])
        html_ = html_.replace('</span>', f' · with {html.escape(mods)} installed</span>', 1)
    return html_


def recipe_box(r, here, iid):
    t = r["type"].split(":")[1]
    count = (r.get("result") or {}).get("count", 1) if isinstance(r.get("result"), dict) else 1
    out = result_html(iid, here, count)
    if t == "crafting_shaped":
        rows = r["pattern"]
        w = max(len(x) for x in rows)
        cells = []
        for row in rows:
            for c in row.ljust(w):
                cells.append('<span class="re-cell"></span>' if c == " " else ingredient_html(r["key"][c], here))
        grid = f'<div class="re-grid" style="grid-template-columns:repeat({w},2.6rem)">{"".join(cells)}</div>'
        return f'<div class="re-recipe"><span class="re-kind">Crafting</span>{grid}<span class="re-arrow">→</span>{out}</div>'
    if t == "crafting_shapeless":
        cells = "".join(ingredient_html(i, here) for i in r["ingredients"])
        return (f'<div class="re-recipe"><span class="re-kind">Crafting (any shape)</span>'
                f'<div class="re-grid re-loose">{cells}</div><span class="re-arrow">→</span>{out}</div>')
    if t in ("smelting", "blasting"):
        kind = "Furnace" if t == "smelting" else "Blast Furnace"
        return (f'<div class="re-recipe"><span class="re-kind">{kind}</span>'
                f'<div class="re-grid re-loose">{ingredient_html(r["ingredient"], here)}</div>'
                f'<span class="re-arrow">→</span>{out}</div>')
    return ""


# ── pages ───────────────────────────────────────────────────────────────────
HEADER = "<!-- Generated by tools/gen_items.py from the mod's files. Edit the mod, then run it again. -->\n\n"
GUIDES = os.path.join(ROOT, "guides", "items")

# ⚠️ Only pages this script wrote: a hand-written page can live beside them.
os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, "**", "*.md"), recursive=True):
    if read(f).startswith(HEADER.strip()):
        os.remove(f)
for d in sorted(glob.glob(os.path.join(OUT, "*", "")), reverse=True):
    if not os.listdir(d):
        os.rmdir(d)

# Where an item comes from besides a recipe: who drops it, which chests hold it, what it comes out of.
LOOT_PLACES = {
    "chests/london_house": "London houses", "chests/london_office": "London offices", "chests/london_pub": "London pubs",
    "chests/london_shop": "London shops", "chests/london_warehouse": "London warehouses",
    "chests/manus_outpost": "Manus Outposts", "chests/suspicious_abandoned_house": "Abandoned Houses",
    "chests/suspicious_abandoned_house_spare": "Abandoned Houses",
    "depth_of_myth/chest_shallow": "the Depth of Myth's shallow chests",
    "depth_of_myth/chest_mid": "the Depth of Myth's middle chests", "depth_of_myth/chest_deep": "the Depth of Myth's deep chests",
    "furniture/desk": "London desks", "furniture/drawers": "London chests of drawers", "furniture/filing": "London filing cabinets",
    "furniture/fridge": "London fridges", "furniture/kitchen": "London kitchen counters", "furniture/sink": "London sinks",
    "furniture/till": "London cash registers", "furniture/wardrobe": "London wardrobes",
}
LOOT_FROM = {"gameplay/frostbound_parcel": "frostbound_parcel", "gameplay/unclaimed_parcel": "unclaimed_parcel",
             "gameplay/parcel_common": "unclaimed_parcel", "gameplay/parcel_jackpot": "unclaimed_parcel"}
DROPS, FOUND, COMES_FROM = {}, {}, {}
for f in glob.glob(os.path.join(RES, "data/reverseeon/loot_tables/**/*.json"), recursive=True):
    rel = os.path.relpath(f, os.path.join(RES, "data/reverseeon/loot_tables")).replace(os.sep, "/")[:-5]
    found = set(re.findall(r'"reverseeon:([a-z0-9_]+)"', read(f)))
    for iid in found:
        if rel.startswith("entities/"):
            ent = rel.split("/")[1]
            DROPS.setdefault(iid, []).append(LANG.get(f"entity.reverseeon.{ent}", ent.replace("_", " ").title()))
        elif rel in LOOT_PLACES:
            FOUND.setdefault(iid, []).append(LOOT_PLACES[rel])
        elif rel in LOOT_FROM and LOOT_FROM[rel] != iid:
            COMES_FROM.setdefault(iid, []).append(LOOT_FROM[rel])

# What each item goes into.
USED_IN = {}
for out_id, rs in RECIPES.items():
    for r in rs:
        for ref in set(re.findall(r'"reverseeon:([a-z0-9_]+)"', json.dumps({k: v for k, v in r.items() if k != "result"}))):
            if ref != out_id:
                USED_IN.setdefault(ref, [])
                if out_id not in USED_IN[ref]:
                    USED_IN[ref].append(out_id)


def guide(page_id):
    """A hand-written guide for a page: extra infobox rows between --- lines, then Markdown for the page."""
    p = os.path.join(GUIDES, page_id + ".md")
    if not os.path.exists(p):
        return {"rows": []}, ""
    text = read(p)
    meta = {"rows": []}
    if text.startswith("---"):
        head, text = text[3:].split("\n---", 1)
        for line in head.strip().splitlines():
            if line.startswith("## "):
                meta["rows"].append((None, line[3:].strip()))
            elif ":" in line:
                k, v = line.split(":", 1)
                k, v = k.strip(), v.strip()
                if k in ("picture", "caption", "type"):
                    meta[k] = v
                else:
                    meta["rows"].append((k, v))
    return meta, text.strip("\n") + "\n"


def names_list(xs):
    xs = list(dict.fromkeys(xs))
    return ", ".join(xs[:-1]) + (" and " if len(xs) > 1 else "") + xs[-1]


def describe(iid):
    """The Tome's words, the tooltip's lines."""
    out = []
    main, notes = tome_text(TOME.get(iid, []))
    if main:
        out.append("\n" + "  \n".join(html.escape(x, quote=False) for x in main) + "\n")
    if notes:
        out.append("\n" + "  \n".join(f"*{html.escape(x, quote=False)}*" for x in notes) + "\n")
    tips = tooltips(iid)
    if tips:
        out.append("\n" + "\n".join(f"- {html.escape(x, quote=False)}" for x in tips) + "\n")
    return "".join(out)


def obtaining(iid, here):
    """How to get it: recipes, drops, chests, parcels."""
    out = []
    rs = [x for x in (recipe_html(r, here, iid) for r in RECIPES.get(iid, [])) if x]
    if rs:
        out.append("\n".join(rs) + "\n")
    if iid in DROPS:
        out.append(f"\n- **Dropped by** {names_list(DROPS[iid])}.\n")
    if iid in FOUND:
        out.append(f"\n- **Found in** chests in {names_list(FOUND[iid])}.\n")
    if iid in COMES_FROM:
        links = [f'<a href="{item_href(x, here)}">{html.escape(name(x))}</a>' for x in dict.fromkeys(COMES_FROM[iid])]
        out.append(f"\n- **Comes out of** {names_list(links)}.\n")
    return "".join(out).replace("\n\n- ", "\n- ")


def used_in(iid, here):
    outs = [o for o in USED_IN.get(iid, []) if o in FAMILY]
    if not outs:
        return ""
    cells = "".join(f'<a class="re-cell" href="{item_href(o, here)}" title="{html.escape(name(o))}">'
                    f'<img src="{icon_src(o + ".png")}" alt="{html.escape(name(o))}"></a>' if ensure_icon(o) else
                    f'<a class="re-cell re-text" href="{item_href(o, here)}">{html.escape(name(o))}</a>' for o in outs)
    return f'<div class="re-grid re-loose">{cells}</div>\n'


def infobox(title_, pic, caption, rows):
    h = [f'<div class="re-infobox" markdown>\n<p class="re-ib-title">{html.escape(title_)}</p>\n']
    if pic:
        h.append(f'<img class="re-ib-pic{" re-ib-icon" if "/icons/" in pic else ""}" src="{pic}" alt="">\n')
    if caption:
        h.append(f'<div class="re-ib-cap">{caption}</div>\n')
    h.append("\n<table>\n")
    for k, v in rows:
        if k is None:
            h.append(f'<tr class="re-ib-head"><th colspan="2">{v}</th></tr>\n')
        elif k == "":
            h.append(f'<tr><td colspan="2">{v}</td></tr>\n')
        else:
            h.append(f"<tr><th>{k}</th><td>{v}</td></tr>\n")
    h.append("</table>\n</div>\n")
    return "".join(h)


def get_it(iid):
    ways = []
    if iid in RECIPES:
        ways.append("Crafted")
    if iid in DROPS:
        ways.append("Dropped")
    if iid in FOUND or iid in COMES_FROM:
        ways.append("Found")
    return ", ".join(ways)


index_rows = []
pages = []
for key, ids in SECTIONS:
    if key in SKIP_SECTIONS:
        for iid in ids:
            ensure_icon(iid)  # the spawn eggs' icons are used on the creature pages
        continue
    if not ids:
        continue
    pages.append(key)
    t = title(key)
    os.makedirs(os.path.join(OUT, key), exist_ok=True)
    fams = {}
    for iid in ids:
        fams.setdefault(FAMILY[iid], []).append(iid)
    cards = []
    for fam, members in fams.items():
        first = fam if fam in members else members[0]
        fam_name = FAMILY_TITLE.get(fam) or name(first)
        meta, body = guide(fam)
        pic = meta.get("picture") and f"{R}assets/{meta['picture']}"
        if not pic and ensure_icon(first):
            pic = icon_src(first + ".png")
        kind = "Block" if f"block.reverseeon.{first}" in LANG else "Item"
        rows = [(None, meta.get("type", kind)), ("Section", f'<a href="../">{html.escape(t)}</a>')]
        if len(members) == 1:
            if get_it(first):
                rows.append(("Get it", get_it(first)))
        else:
            rows.append(("Variants", str(len(members))))
        # a guide's row replaces the generated row of the same name
        mine = {k for k, _ in meta["rows"] if k}
        rows = [r for r in rows if r[0] is None or r[0] not in mine] + meta["rows"]
        rows += [(None, "ID"), ("", "<br>".join(f"<code>reverseeon:{m}</code>" for m in members))]
        md = [HEADER, f"# {fam_name}\n\n", infobox(fam_name, pic, meta.get("caption", ""), rows)]
        if len(members) == 1:
            md.append(describe(first))
            if body:
                md.append("\n" + body)
            got = obtaining(first, fam)
            if got:
                md.append("\n## How to get it\n\n" + got)
            ui = used_in(first, fam)
            if ui:
                md.append("\n## Used to make\n\n" + ui)
        else:
            md.append(f"\n{len(members)} blocks share this page.\n")
            if body:
                md.append("\n" + body)
            for m in members:
                icon = f'<img class="re-icon" src="{icon_src(m + ".png")}" alt="">' if ensure_icon(m) else ""
                md.append(f'\n## {name(m)} {{ #{m} }}\n<div class="re-item" markdown>{icon}<div markdown>\n')
                md.append(describe(m) or "\n")
                md.append("\n</div></div>\n")
                got = obtaining(m, fam)
                if got:
                    md.append("\n" + got)
                ui = used_in(m, fam)
                if ui:
                    md.append("\n**Used to make**\n\n" + ui)
        md.append('\n<div class="re-clear"></div>\n')
        with open(os.path.join(OUT, key, f"{fam}.md"), "w", encoding="utf-8") as fh:
            fh.write("".join(md))
        for m in members:
            index_rows.append((name(m), m, key))
        img = f'<img src="../../assets/icons/{first}.png" alt="">' if ensure_icon(first) else ""
        more = f'<small>{len(members)} variants</small>' if len(members) > 1 else ""
        cards.append(f'<a class="re-card" href="{fam}/">{img}<span>{html.escape(fam_name)}</span>{more}</a>')
    intro = read(os.path.join(GUIDES, "_" + key + ".md")) if os.path.exists(os.path.join(GUIDES, "_" + key + ".md")) else ""
    with open(os.path.join(OUT, key, "index.md"), "w", encoding="utf-8") as fh:
        fh.write(HEADER + f"# {t}\n\n" + (intro + "\n" if intro else "")
                 + f'<div class="re-cards">\n{"".join(cards)}\n</div>\n')

# The wordmark (the title alone, no scene behind it), and the sound credits as the mod keeps them.
for src, dst in (("listing/logo/reverse_eon_wordmark.png", "docs/assets/wordmark.png"),):
    if os.path.exists(os.path.join(MOD, src)):
        shutil.copyfile(os.path.join(MOD, src), os.path.join(ROOT, dst))
credits = read(os.path.join(MOD, "SOUND_CREDITS.md"))
credits = credits[credits.index("| Sound |"):] if "| Sound |" in credits else credits
with open(os.path.join(ROOT, "docs/reference/sound-credits.md"), "w", encoding="utf-8") as fh:
    fh.write(HEADER + "# Sound Credits\n\nThe mod's sound effects are cut and layered from these recordings, used under the "
             "[Pixabay Content License](https://pixabay.com/service/license-summary/). The music is the mod's own.\n\n"
             + credits)

# Vertin's Ledger, from the mod's quest files, into its place on the Quests page.
quests = {}
for f in glob.glob(os.path.join(RES, "data/reverseeon/quests/*.json")):
    quests["reverseeon:" + os.path.basename(f)[:-5]] = json.loads(read(f))
ledger = ["| | Quest | How | Opens after | Storm Fragments |\n|---|---|---|---|---|\n"]
for qid, q in sorted(quests.items(), key=lambda kv: kv[1].get("order", 0)):
    icon = q.get("icon", "")
    img = f'<img class="re-icon-sm" src="../../assets/icons/{icon_file(icon)}" alt="">' if icon and ensure_icon(icon) else ""
    after = ", ".join(LANG.get(quests[r]["title"], r) for r in q.get("requires", []) if r in quests) or "—"
    ledger.append(f"| {img} | **{LANG.get(q['title'], q['title'])}** | {LANG.get(q.get('hint', ''), '')} | {after} | "
                  f"{q.get('reward_fragments', 0)} |\n")
qpage = os.path.join(ROOT, "docs/islanders/quests.md")
qtext = read(qpage)
a, b = qtext.index("<!-- ledger:start -->"), qtext.index("<!-- ledger:end -->")
with open(qpage, "w", encoding="utf-8") as fh:
    fh.write(qtext[:a] + "<!-- ledger:start -->\n<!-- The table below is written by tools/gen_items.py from the "
             "mod's quest files. -->\n\n" + "".join(ledger) + "\n" + qtext[b:])

index = [HEADER, "# All Items\n\nEvery item and block in Reverse Eon, A to Z. Use the search box (top right) to find "
         "an item by any word in its description.\n\n| | Item | Section |\n|---|---|---|\n"]
for nm, iid, key in sorted(index_rows, key=lambda x: x[0].lower()):
    icon = f'<img class="re-icon-sm" src="../assets/icons/{iid}.png" alt="">' if iid in HAS_ICON else ""
    anchor = "" if FAMILY[iid] == iid else f"#{iid}"
    index.append(f"| {icon} | [{nm}]({key}/{FAMILY[iid]}.md{anchor}) | [{title(key)}]({key}/index.md) |\n")
with open(os.path.join(OUT, "index.md"), "w", encoding="utf-8") as fh:
    fh.write("".join(index))

print(f"{len(index_rows)} items on {sum(1 for _ in glob.glob(os.path.join(OUT, '*', '*.md')))} pages in {len(pages)} sections, {len(HAS_ICON)} icons, "
      f"{sum(1 for _, i, _ in index_rows if i in TOME)} with Tome text, "
      f"{sum(1 for _, i, _ in index_rows if i in RECIPES)} with recipes")
