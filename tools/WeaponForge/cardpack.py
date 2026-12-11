# -*- coding: utf-8 -*-
"""Calling card + emblem icons for WeaponForge (merged into mp_weaponforge).

Facts (tested in game with _modtools/CardTest, 2026-11-11):
  * The default calling card "Hexed" is image + material emblem_bg_default (code_post_gfx_mp.ff).
    A same-named image/material in mod.ff overrides it; 512x128 DXT1 in mod.iwd shows fine.
    Kill-cam / callouts fall back to Hexed, so replacing Hexed also shows there.
  * Emblem icons have no material: the engine draws image em_<name> directly. Stock icons are
    128x128 uncompressed RGBA, shape mask in R=G=B, alpha 0, tinted by the layer colour, so ONE
    layer = ONE colour (a full-colour RGBA icon keeps its transparency but loses its colours).
    A picture with N colours becomes N masks on N stock icons; in the emblem editor the player puts
    those icons on top of each other ("copy layer" keeps the position) and gives each its colour.

profile["card"]   = {"on": bool, "image": "<file in cards/>", "mirror": bool, "valign": 0..1}
profile["emblem"] = {"on": bool, "image": "<file in cards/>", "colors": 2..6}
"""
import json
import os
import shutil
import subprocess
import sys

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(TOOL_DIR, "cards")
TPL_DIR = os.path.join(DATA_DIR, "_template")
CARD_SIZE = (512, 128)          # stock cards are 256x64 (checked: all 248 emblem_bg_* images);
                                # 512x128 is already 2x and renders fine, so the engine stretches
                                # whatever it is given instead of sampling a fixed size
CARD_SIZE_MAX = (2048, 512)     # guard: keep under the engine's usual image limit, 4:1 kept
# a card drawn near 1:1 with a big source still softens through the downscale and DXT1;
# an unsharp pass on the final pixels reads noticeably crisper in game, so it is on by default
DEFAULT_SHARPEN = 0.5
ICON_N = 128
CARD_ASSET = "emblem_bg_default"
CARD_NAME = "Hexed"

# Stock icons that carry the masks: (internal image name, in-game name). Same format for all of them
# (128x128 uncompressed RGBA, mask in R=G=B, alpha 0, identical dds header; checked 2026-11-12).
# "gear" (default, user's choice 2026-11-12) = csv category "weapon" = the editor's GEAR tab, unlock level 0,
#   csv order; em_weapon_peacekeeper (DLC, not in code_post_gfx_mp) and em_weapon_m32 (no csv row) left out.
# "symbol" = the first version (category symbol = TOOLS tab); mp_cardtest's emblem is built on it in game.
SLOT_SETS = {
    "gear": [
        ("em_weapon_kard", "KAP-40"), ("em_weapon_fnp45", "Tac-45"), ("em_weapon_b23r", "B23R"),
        ("em_weapon_judge", "Executioner"), ("em_weapon_five_seven", "Five-seven"), ("em_weapon_mp7", "MP7"),
        ("em_weapon_skorpion", "Skorpion EVO"), ("em_weapon_pdw", "PDW-57"), ("em_weapon_chicom", "Chicom CQB"),
        ("em_weapon_msmc", "MSMC"), ("em_weapon_vector", "Vector K10"), ("em_weapon_m8a1", "M8A1"),
        ("em_weapon_scar", "SCAR-H"), ("em_weapon_an94", "AN-94"), ("em_weapon_sig556", "SWAT-556"),
        ("em_weapon_type95", "Type 25"), ("em_weapon_sa58", "FAL OSW"), ("em_weapon_smr", "SMR"),
        ("em_weapon_m27", "M27"), ("em_weapon_tar", "MTAR"), ("em_weapon_mk48", "Mk 48"),
        ("em_weapon_qbb", "QBB LSW"), ("em_weapon_lsat", "LSAT"), ("em_weapon_hamr", "HAMR"),
        ("em_weapon_ballista", "Ballista"), ("em_weapon_svu", "SVU-AS"), ("em_weapon_dsr", "DSR 50"),
        ("em_weapon_xpr", "XPR-50"), ("em_weapon_mcs", "R870 MCS"), ("em_weapon_m1216", "M1216"),
        ("em_weapon_saiga", "S12"), ("em_weapon_ksg", "KSG"), ("em_weapon_smaw", "SMAW"),
        ("em_weapon_fhj", "FHJ-18 AA"), ("em_weapon_rpg", "RPG"), ("em_weapon_riot_shield", "Assault Shield"),
        ("em_weapon_crossbow", "Crossbow"), ("em_weapon_balistic_knife", "Ballistic Knife"),
    ],
    "symbol": [
        ("em_square_full", "Square Full"), ("em_circle_full", "Full Circle"), ("em_heart_full", "Heart"),
        ("em_circle02_full", "Circle 02"), ("em_diamond_cards_full", "Diamond"),
        ("em_rectangle01_full", "Rectangle Medium"),
    ],
}
SLOT_TABS = {"gear": "GEAR（装备）", "symbol": "TOOLS（工具）"}
DEFAULT_SLOTS = "gear"
MAX_LAYERS = 32  # the stock emblem editor allows 32 layers (emblemcategoriesorlayers.csv has 32 layer rows)
ICON_SLOTS = SLOT_SETS[DEFAULT_SLOTS]
MIN_COLORS = 2


def slots_for(cfg):
    return SLOT_SETS.get(cfg.get("slots") or DEFAULT_SLOTS, SLOT_SETS[DEFAULT_SLOTS])


def max_colors(cfg):
    return min(MAX_LAYERS, len(slots_for(cfg)))


MAX_COLORS = max_colors({})

# _modtools/CardTest (the hand-built mp_cardtest, tested in game): its pictures are the default source
CARDTEST_DIR = os.path.normpath(os.path.join(TOOL_DIR, "..", "CardTest"))
CARDTEST_MOD = "mp_cardtest"
CARDTEST_SRC = {"card": "card_512.png", "emblem": "emblem_source.webp"}  # card_512 is already mirrored


def cardtest_source(kind):
    p = os.path.join(CARDTEST_DIR, CARDTEST_SRC[kind])
    return p if os.path.isfile(p) else ""


def cardtest_cfg(kind):
    """Settings that rebuild exactly what mp_cardtest has: card as-is; emblem with CardTest's 3 layer
    colours in its order (Square = cream silhouette, Full Circle = orange, Heart = black)."""
    name = import_image(kind, cardtest_source(kind))
    if kind == "card":
        return {"on": True, "image": name, "mirror": False, "valign": 0.5, "source": "cardtest"}
    cols = [[242, 226, 199], [218, 110, 62], [39, 26, 21]]
    try:
        with open(os.path.join(CARDTEST_DIR, "emblem_colors.json"), "r", encoding="utf-8") as f:
            d = json.load(f)
        cols = [d["cream(Square)"], d["orange(Full circle)"], d["black(Heart)"]]
    except (OSError, ValueError, KeyError):
        pass
    return {"on": True, "image": name, "colors": len(cols), "layer_colors": cols, "source": "cardtest",
            "slots": "symbol"}  # the layers already set up in game use Square / Full Circle / Heart


def card_cfg(profile):
    c = {"on": False, "image": "", "mirror": False, "valign": 0.5}
    c.update(profile.get("card") or {})
    return c


def card_size(cfg):
    """Output resolution of the calling card.

    The engine stretches the picture onto a 4:1 quad and does not care about the source
    size (stock is 256x64, we ship 512x128), so any 4:1 size works. DXT1 needs both sides
    to be multiples of 4, and CARD_SIZE_MAX keeps us under the usual engine image ceiling.
    """
    raw = cfg.get("size")
    if not raw:
        return CARD_SIZE
    try:
        w, h = int(raw[0]), int(raw[1])
    except (TypeError, ValueError, IndexError):
        return CARD_SIZE
    w = max(64, min(w, CARD_SIZE_MAX[0])) // 4 * 4
    h = max(16, min(h, CARD_SIZE_MAX[1])) // 4 * 4
    if abs(w / float(h) - 4.0) > 0.02:      # not 4:1 -> derive the height, never emit a wrong ratio
        h = max(16, round(w / 4.0)) // 4 * 4
    return (w, h)


def emblem_cfg(profile):
    c = {"on": False, "image": "", "colors": 3, "slots": DEFAULT_SLOTS}
    c.update(profile.get("emblem") or {})
    if c["slots"] not in SLOT_SETS:
        c["slots"] = DEFAULT_SLOTS
    c["colors"] = max(MIN_COLORS, min(max_colors(c), int(c["colors"])))
    return c


def image_path(cfg):
    return os.path.join(DATA_DIR, cfg["image"]) if cfg.get("image") else ""


def has_image(cfg):
    p = image_path(cfg)
    return bool(p) and os.path.isfile(p)


def active(profile):
    """(card on and usable, emblem on and usable)"""
    c, e = card_cfg(profile), emblem_cfg(profile)
    return bool(c["on"] and has_image(c)), bool(e["on"] and has_image(e))


def import_image(kind, src):
    """Copy a user picture into cards/ as PNG (kind = card | emblem). Returns the stored file name."""
    from PIL import Image
    os.makedirs(DATA_DIR, exist_ok=True)
    img = Image.open(src)
    img.load()
    img = img.convert("RGBA")
    name = "%s_src.png" % kind
    img.save(os.path.join(DATA_DIR, name))
    return name


INSTALLED = os.path.join(DATA_DIR, "installed.json")  # what the installed mp_weaponforge carries


def read_installed():
    try:
        with open(INSTALLED, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"card": False, "emblem": False}


def write_installed(state):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(INSTALLED, "w", encoding="utf-8") as f:
        json.dump({"card": bool(state.get("card")), "emblem": bool(state.get("emblem"))}, f)


# ---------------------------------------------------------------- calling card

def _sharpen(img, cfg):
    """Optional unsharp pass on the finished pixels (see card_image docstring)."""
    amt = cfg.get("sharpen")
    amt = DEFAULT_SHARPEN if amt is None else float(amt)
    if amt > 0:
        from PIL import ImageFilter
        img = img.filter(ImageFilter.UnsharpMask(
            radius=float(cfg.get("sharpen_radius") or 1.0),
            percent=int(round(amt * 100)),
            threshold=int(cfg.get("sharpen_threshold") or 2)))
    if cfg.get("mirror"):
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


def _punch_alpha(src):
    """Flatten onto black so a transparent PNG still yields RGB (transparent pixels keep their colour)."""
    from PIL import Image
    src = src.convert("RGBA")
    bg = Image.new("RGBA", src.size, (0, 0, 0, 255))
    return Image.alpha_composite(bg, src).convert("RGB")


def card_image(cfg, src_path=None):
    """Build the calling card picture at card_size(cfg).

    src_path overrides image_path(cfg) so callers (the CardTest builder) can point straight
    at a picture without copying it into cards/.

    Two compositions:
      full         (default) cover the whole 4:1 card with the picture, valign picks the band
      emblem_safe  the left H x H square of the card is hidden behind the player's emblem in
                   game, so compose for the visible (W-H) x H strip only - a 3:1 window fits
                   a 16:9-ish source far better than 4:1. The covered square keeps whatever
                   the source still has to the left of that strip; where the source runs out
                   it is filled with the strip's own left-edge colour.
    cfg keys: image / size / valign / mirror / emblem_safe
              sharpen (default DEFAULT_SHARPEN) / sharpen_radius / sharpen_threshold
    """
    valign = float(cfg.get("valign", 0.5))
    valign = min(1.0, max(0.0, valign))
    W, H = card_size(cfg)
    from PIL import Image
    src = _punch_alpha(Image.open(src_path or image_path(cfg)))

    if not cfg.get("emblem_safe"):
        k = max(W / src.width, H / src.height)
        w, h = max(W, round(src.width * k)), max(H, round(src.height * k))
        img = src.resize((w, h), Image.LANCZOS)
        x = (w - W) // 2
        y = int(round((h - H) * valign))
        return _sharpen(img.crop((x, y, x + W, y + H)), cfg)

    return _emblem_safe(src, W, H, valign, cfg)


def _fill_colour(strip, cfg):
    """Colour of the covered square (only ever visible if the emblem is not drawn there).

    cfg["fill"]: "theme" (default) = the strip's overall average, i.e. the picture's own
                 theme colour; "edge" = the left band (seam closer to the strip, but picks
                 up whatever prop happens to sit there); or [r, g, b].
    """
    from PIL import Image
    mode = cfg.get("fill") or "theme"
    if isinstance(mode, (list, tuple)) and len(mode) >= 3:
        return tuple(int(v) for v in mode[:3])
    if str(mode).lower() == "edge":
        w = max(1, int(strip.width * 0.12))
        return strip.crop((0, 0, w, strip.height)).resize((1, 1), Image.LANCZOS).getpixel((0, 0))
    return strip.resize((1, 1), Image.LANCZOS).getpixel((0, 0))


def _emblem_safe(src, W, H, valign, cfg):
    from PIL import Image
    vis_w = W - H                       # visible strip width (3:1 for a 1920x480 card)
    k = max(vis_w / src.width, H / src.height)
    sw, sh = max(vis_w, round(src.width * k)), max(H, round(src.height * k))
    scaled = src.resize((sw, sh), Image.LANCZOS)
    ox = (sw - vis_w) // 2
    oy = int(round((sh - H) * valign))
    vis = scaled.crop((ox, oy, ox + vis_w, oy + H))

    # fill colour: the strip's own left band, so any uncovered remainder blends into it
    canvas = Image.new("RGB", (W, H), _fill_colour(vis, cfg))
    canvas.paste(vis, (H, 0))

    # the covered square: keep source pixels when the picture still has them to the left
    if ox > 0:
        take = min(H, ox)
        canvas.paste(scaled.crop((ox - take, oy, ox, oy + H)), (H - take, 0))
    return _sharpen(canvas, cfg)


def card_image_from(path, cfg):
    """Use a picture that is already composed (e.g. one delivered for Card_Temp).

    Never crops: a 4:1 picture is stretched to the card, a 3:1 one is treated as an
    emblem-safe strip and placed on the right with the covered square filled the same way,
    anything else is covered to 4:1.
    """
    from PIL import Image
    W, H = card_size(cfg)
    src = _punch_alpha(Image.open(path))
    ratio = src.width / float(src.height)
    if abs(ratio - 3.0) <= 0.06:                      # pre-composed emblem-safe strip
        strip = src.resize((W - H, H), Image.LANCZOS)
        canvas = Image.new("RGB", (W, H), _fill_colour(strip, cfg))
        canvas.paste(strip, (H, 0))
        return _sharpen(canvas, cfg)
    if abs(ratio - 4.0) <= 0.08:                      # already a full card
        return _sharpen(src.resize((W, H), Image.LANCZOS), cfg)
    k = max(W / src.width, H / src.height)            # anything else: cover
    w, h = max(W, round(src.width * k)), max(H, round(src.height * k))
    img = src.resize((w, h), Image.LANCZOS)
    x, y = (w - W) // 2, (h - H) // 2
    return _sharpen(img.crop((x, y, x + W, y + H)), cfg)


# ---------------------------------------------------------------- emblem

def _square(src):
    """Pad to a centred square with transparent borders (keeps the whole picture)."""
    from PIL import Image
    n = max(src.size)
    out = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    out.paste(src, ((n - src.width) // 2, (n - src.height) // 2))
    return out


def _nearest(img, seeds):
    """Index of the nearest seed colour (exact squared RGB distance, first on ties) for every pixel of an
    RGB image; computed once per distinct colour (PIL's palette quantize is approximate)."""
    cols = img.getcolors(img.width * img.height)
    best = {}
    for _, p in cols:
        r, g, b = p
        best[p] = min(range(len(seeds)), key=lambda j: (r - seeds[j][0]) ** 2 + (g - seeds[j][1]) ** 2
                      + (b - seeds[j][2]) ** 2)
    return [best[p] for p in img.getdata()]


def emblem_layers(cfg, work=512):
    """Split the picture into cfg["colors"] single-colour masks.
    Returns (layers, has_alpha): layers = [(icon, english_name, (r,g,b), mask L image work x work)], bottom first.
    Layer 1 is the silhouette (picture alpha) in the most common colour; the others are the
    remaining colour regions, larger ones lower."""
    from PIL import Image
    work = int(cfg.get("work") or work)  # 128 = quantize at icon size (hard per-pixel masks)
    src = _square(Image.open(image_path(cfg)).convert("RGBA"))
    src = src.resize((work, work), Image.LANCZOS)
    alpha = src.getchannel("A")
    has_alpha = alpha.getextrema()[0] < 250
    px = list(src.getdata())
    solid = [p[:3] for p in px if p[3] >= 128]
    if not solid:
        raise ValueError("徽章图片是全透明的")
    fixed = cfg.get("layer_colors")
    k = len(fixed) if fixed else cfg["colors"]
    sample = Image.new("RGB", (len(solid), 1))
    sample.putdata(solid)
    q = sample.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    seeds = [tuple(q.getpalette()[i * 3:i * 3 + 3]) for i in range(k)]
    if fixed:  # explicit colours, layer order as given (first = silhouette)
        seeds = [tuple(int(v) for v in c) for c in fixed]
    # a few k-means rounds on the opaque pixels (median cut alone drifts towards dark mixes)
    stride = max(1, len(solid) // 60000)
    pts = solid[::stride]
    pimg = Image.new("RGB", (len(pts), 1))
    pimg.putdata(pts)
    for _ in range(0 if fixed else 8):
        acc = [[0, 0, 0, 0] for _ in seeds]
        for p, i in zip(pts, _nearest(pimg, seeds)):
            a = acc[i]
            a[0] += p[0]; a[1] += p[1]; a[2] += p[2]; a[3] += 1
        seeds = [tuple(round(a[c] / a[3]) for c in range(3)) if a[3] else s for a, s in zip(acc, seeds)]
    lab, counts = [], [0] * len(seeds)
    for p, i in zip(px, _nearest(src.convert("RGB"), seeds)):
        if p[3] >= 128:
            counts[i] += 1
            lab.append(i)
        else:
            lab.append(-1)
    order = list(range(len(seeds))) if fixed else         sorted((i for i in range(len(seeds)) if counts[i]), key=lambda i: -counts[i])
    layers = []
    for n, i in enumerate(order):
        if n == 0:
            m = alpha
        else:
            m = Image.new("L", (work, work))
            m.putdata([255 if l == i else 0 for l in lab])
        icon, en = slots_for(cfg)[n]
        layers.append((icon, en, seeds[i], m))
    return layers, has_alpha


def emblem_preview(layers, size=256):
    from PIL import Image
    prev = Image.new("RGBA", (size, size), (70, 70, 70, 255))
    for _, _, col, m in layers:
        prev.paste(Image.new("RGBA", prev.size, tuple(col) + (255,)), (0, 0), m.resize((size, size), Image.LANCZOS))
    return prev


def emblem_steps(layers):
    """Instructions for the in-game emblem editor."""
    out = []
    for n, (icon, en, col, _) in enumerate(layers):
        out.append("图层 %d：%s（%s）颜色 RGB %d,%d,%d（#%02X%02X%02X）%s" % (
            n + 1, en, icon, col[0], col[1], col[2], col[0], col[1], col[2],
            "，整体轮廓" if n == 0 else ""))
    return out


def make_preview(kind, cfg):
    """PNG preview in cards/ for the GUI; returns (path, extra text lines)."""
    os.makedirs(DATA_DIR, exist_ok=True)
    if kind == "card":
        from PIL import Image
        p = os.path.join(DATA_DIR, "card_preview.png")
        card_image(cfg).resize((320, 80), Image.LANCZOS).save(p)  # sidebar size; the mod gets 512x128
        return p, []
    layers, has_alpha = emblem_layers(cfg)
    p = os.path.join(DATA_DIR, "emblem_preview.png")
    emblem_preview(layers, 200).save(p)
    lines = emblem_steps(layers)
    if not has_alpha:
        lines.append("注意：这张图没有透明背景，整张方图都会算作轮廓（背景也是一种颜色）。")
    return p, lines


# ---------------------------------------------------------------- build

def _charforge():
    d = os.path.normpath(os.path.join(TOOL_DIR, "..", "CharForge"))
    if d not in sys.path:
        sys.path.insert(0, d)
    import charforge
    return charforge


def prepare(profile, raw, oat_dir, log=print):
    """Write the card / emblem images (+ card material) into raw/. Returns (zone_lines, asset_names, summary)."""
    card_on, emblem_on = active(profile)
    if not (card_on or emblem_on):
        return [], set(), ""
    img_dir = os.path.join(raw, "images")
    mat_dir = os.path.join(raw, "materials")
    os.makedirs(img_dir, exist_ok=True)
    dds, lines, names, parts = [], [], set(), []
    if card_on:
        cf = _charforge()
        p = os.path.join(img_dir, CARD_ASSET + ".dds")
        with open(p, "wb") as f:
            f.write(cf.dds_with_mips(card_image(card_cfg(profile)), "DXT1"))
        dds.append(p)
        os.makedirs(mat_dir, exist_ok=True)
        shutil.copyfile(os.path.join(TPL_DIR, CARD_ASSET + ".json"), os.path.join(mat_dir, CARD_ASSET + ".json"))
        lines += ["image," + CARD_ASSET, "material," + CARD_ASSET]
        names |= {CARD_ASSET}
        parts.append("名片")
        log("名片：替换默认名片 %s（%s）" % (CARD_NAME, CARD_ASSET))
    if emblem_on:
        from PIL import Image
        with open(os.path.join(TPL_DIR, "stock_icon_header.dds"), "rb") as f:
            header = f.read(128)
        layers, _ = emblem_layers(emblem_cfg(profile))
        for icon, en, col, m in layers:
            s = m.resize((ICON_N, ICON_N), Image.LANCZOS)
            z = Image.new("L", (ICON_N, ICON_N), 0)
            p = os.path.join(img_dir, icon + ".dds")
            with open(p, "wb") as f:
                f.write(header + Image.merge("RGBA", (s, s, s, z)).tobytes())
            dds.append(p)
            lines.append("image," + icon)
            names.add(icon)
        parts.append("徽章 %d 层" % len(layers))
        log("徽章：%d 个颜色图层 →" % len(layers))
        for l in emblem_steps(layers):
            log("  " + l)
    conv = os.path.join(oat_dir, "ImageConverter.exe")
    flags = 0x08000000 if os.name == "nt" else 0
    r = subprocess.run([conv, "--t6"] + dds, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=flags)
    for p in dds:
        if not os.path.isfile(p[:-4] + ".iwi"):
            raise RuntimeError("ImageConverter 转换失败：%s\n%s" % (p, r.stdout.decode("utf-8", "replace")[-1500:]))
        os.remove(p)
    return lines, names, "、".join(parts)
