# -*- coding: utf-8 -*-
"""Sniper scope overlay -> big thin black ring (merged into mp_weaponforge).

How the stock scope works (from the weapon files / material dumps, 2026-11-12):
  * weapon  adsOverlayShader / adsOverlayWidth / adsOverlayHeight (virtual 640x480 units, 480 = screen
    height) and the attachmentunique file of the active optic (adsOverlayShader again) name a material
    that is drawn centred, one pass.  The stock images (scope_overlay_<x>_1024, 1024x1024) are opaque
    black outside a circle (radius ~0.41 of the image = ~82% of the screen height), clear inside, with the
    crosshair baked in.  The area outside the 480x480 rect (left/right on a 16:9 screen) is black too.
  * We give the four sniper rifles (dsr50, ballista, svu, as50 = XPR-50) NEW materials scope_ring_* whose
    image is a wide RGBA picture: the stock inside (crosshair, soft vignette) scaled up so the circle fills
    the screen height, a thin black ring at its edge, and FULLY TRANSPARENT everywhere else.  The weapon
    files get adsOverlayWidth/Height = 1920 x 480 so the rect covers even ultra-wide screens (if the
    engine paints black outside the rect, there is no outside any more).
  * Stock materials / images are not touched (other weapons that share vzoom / IR overlays stay vanilla);
    only the sniper weapon + attachmentunique files point to the new ones.

profile["scope_ring"] = {"on": bool, "size": 0.98 (ring diameter / screen height), "thick": 0.006}
"""
import json
import os
import subprocess
import sys

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(TOOL_DIR, "scope")
SNIPERS = ["dsr50_mp", "ballista_mp", "svu_mp", "as50_mp"]
# weapons that only get a scope overlay from an optic (variable-zoom "Zoom" scope, IR): their own adsOverlayShader is
# empty, so only the overlay rect is widened and the optic attachmentunique files are re-pointed (2026-11-21)
ZOOM_HOSTS = ["hamr_mp", "lsat_mp", "mk48_mp", "qbb95_mp", "crossbow_mp"]
# stock material -> (stock image, new material)
MATERIALS = {
    "scope_overlay_dsr50": ("scope_overlay_dsr50_1024", "scope_ring_dsr50"),
    "scope_overlay_ballista": ("scope_overlay_ballista_1024", "scope_ring_ballista"),
    "scope_overlay_svu": ("scope_overlay_svu_1024", "scope_ring_svu"),
    "scope_overlay_xpr50": ("scope_overlay_xpr50_1024", "scope_ring_xpr50"),
    "scope_overlay_vzoom": ("scope_overlay_vzoom_1024", "scope_ring_vzoom"),
    "scope_overlay_specter": ("scope_overlay_specter_1024", "scope_ring_specter"),
    "scope_overlay_envg_ir": ("scope_overlay_envg_1024", "scope_ring_envg_ir"),
}
PREMULT = {"scope_overlay_envg_ir"}  # srcBlendRgb "one": colour is premultiplied by alpha
VIRT_W, VIRT_H = 1920, 480           # overlay rect in virtual units (480 = screen height)
TEX_W, TEX_H = 3840, 960             # 2 texels per virtual unit
DEFAULTS = {"on": False, "size": 0.98, "thick": 0.006}


def cfg(profile):
    c = dict(DEFAULTS)
    c.update(profile.get("scope_ring") or {})
    c["size"] = max(0.5, min(1.2, float(c["size"])))
    c["thick"] = max(0.001, min(0.05, float(c["thick"])))
    return c


def active(profile):
    return bool(cfg(profile)["on"])


def _smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def cut_radius(img, level=0.30):
    """Radius (texels from the centre) where the off-axis mean alpha first reaches `level`."""
    import math
    a = img.getchannel("A").load()
    w, h = img.size
    c = w // 2
    for r in range(int(w * 0.2), int(w * 0.5)):
        vals = []
        for deg in range(20, 70, 5):
            for q in range(4):
                th = math.radians(deg + 90 * q)
                x, y = int(c + r * math.cos(th)), int(c + r * math.sin(th))
                if 0 <= x < w and 0 <= y < h:
                    vals.append(a[x, y])
        if vals and sum(vals) / len(vals) / 255.0 >= level:
            return float(r)
    return w * 0.4


def make_ring(src, premult, size, thick):
    """src: stock RGBA overlay (PIL, square). Returns the TEX_W x TEX_H ring picture (pure PIL)."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    r_cut = cut_radius(src)
    R = size * TEX_H / 2.0                       # ring centre radius, texels
    t = max(2.0, thick * TEX_H)                  # ring thickness, texels
    s = (R - t / 2.0) / r_cut                    # stock texel -> new texel
    n = int(round(src.width * s))
    # resize channel by channel: PIL premultiplies RGBA when resizing, which would wipe the colour of
    # alpha-0 pixels (the IR scope's crosshair is additive: RGB set, alpha 0)
    scaled = Image.merge("RGBA", [c.resize((n, n), Image.LANCZOS) for c in src.split()])
    canvas = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    ox, oy = (TEX_W - n) // 2, (TEX_H - n) // 2
    canvas.paste(scaled, (ox, oy))
    # soft cut: keep the stock picture inside radius r_in, fade over its last ~28 stock texels
    r_in = r_cut * s
    f = 28.0 * s
    mask = Image.new("L", (TEX_W, TEX_H), 0)
    cx, cy = TEX_W / 2.0, TEX_H / 2.0
    rd = r_in - f / 2.0
    ImageDraw.Draw(mask).ellipse((cx - rd, cy - rd, cx + rd, cy + rd), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(f / 4.0))
    r, g, b, a = canvas.split()
    a = ImageChops.multiply(a, mask)
    if premult:
        r, g, b = (ImageChops.multiply(c, mask) for c in (r, g, b))
    # thin black ring, drawn 4x supersampled on the central square and pasted back
    K = 4
    side = TEX_H
    big = Image.new("L", (side * K, side * K), 0)
    d = ImageDraw.Draw(big)
    c0 = side * K / 2.0
    ro, ri = (R + t / 2.0) * K, (R - t / 2.0) * K
    d.ellipse((c0 - ro, c0 - ro, c0 + ro, c0 + ro), fill=255)
    d.ellipse((c0 - ri, c0 - ri, c0 + ri, c0 + ri), fill=0)
    ring_sq = big.resize((side, side), Image.LANCZOS)
    ring = Image.new("L", (TEX_W, TEX_H), 0)
    ring.paste(ring_sq, ((TEX_W - side) // 2, 0))
    inv = ImageChops.invert(ring)
    r, g, b = (ImageChops.multiply(c, inv) for c in (r, g, b))
    a = ImageChops.add(ImageChops.multiply(a, inv), ring)
    return Image.merge("RGBA", (r, g, b, a))


def _charforge():
    d = os.path.normpath(os.path.join(TOOL_DIR, "..", "CharForge"))
    if d not in sys.path:
        sys.path.insert(0, d)
    import charforge
    return charforge


def edits(vanilla, profile=None):
    """(weapon edits, attachmentunique edits) pointing the sniper rifles at the ring materials."""
    w_edits, au_edits = {}, {}
    for w in SNIPERS + ZOOM_HOSTS:
        if w not in vanilla.weapons:
            continue
        e = {"adsOverlayWidth": str(VIRT_W), "adsOverlayHeight": str(VIRT_H)}
        cur = vanilla.weapons[w].get("adsOverlayShader")
        if cur in MATERIALS:
            e["adsOverlayShader"] = MATERIALS[cur][1]
        w_edits[w] = e
        for au in vanilla.au_for_weapon(w):
            cur = vanilla.attachments_unique[au].get("adsOverlayShader")
            if cur in MATERIALS:
                au_edits[au] = {"adsOverlayShader": MATERIALS[cur][1]}
    return w_edits, au_edits


def patch_merged(raw, asset_cls, log=print):
    """Apply scope ring width/height and overlay materials to merged sniper/LMG weapons in raw/."""
    wdir = os.path.join(raw, "weapons")
    audir = os.path.join(raw, "attachmentunique")
    if not os.path.isdir(wdir):
        return 0, 0
    nw, nau = 0, 0
    for wname in sorted(os.listdir(wdir)):
        wp = os.path.join(wdir, wname)
        if not os.path.isfile(wp):
            continue
        wf = asset_cls.load(wp)
        if wf.get("weaponClass") not in ("rifle", "mg"):
            continue
        w_ov = wf.get("adsOverlayShader")
        aus = [u for u in (wf.get("attachmentUniques") or "").split("\n") if u]
        au_hits = []
        if os.path.isdir(audir):
            for au in aus:
                aup = os.path.join(audir, au)
                if os.path.isfile(aup):
                    af = asset_cls.load(aup)
                    if af.get("adsOverlayShader") in MATERIALS:
                        au_hits.append((aup, af))
        if w_ov not in MATERIALS and not au_hits:
            continue
        wf.set("adsOverlayWidth", str(VIRT_W))
        wf.set("adsOverlayHeight", str(VIRT_H))
        if w_ov in MATERIALS:
            wf.set("adsOverlayShader", MATERIALS[w_ov][1])
        wf.save(wp)
        nw += 1
        for aup, af in au_hits:
            af.set("adsOverlayShader", MATERIALS[af.get("adsOverlayShader")][1])
            af.save(aup)
            nau += 1
    if nw or nau:
        log("狙击镜圆框（合并武器）：已适配 %d 把武器、%d 个配件组合" % (nw, nau))
    return nw, nau


def used_materials(vanilla):
    """Stock materials that some sniper weapon / optic actually points at."""
    w_edits, au_edits = edits(vanilla)
    new = {e["adsOverlayShader"] for e in list(w_edits.values()) + list(au_edits.values())
           if "adsOverlayShader" in e}
    return [k for k, v in MATERIALS.items() if v[1] in new]


def prepare(profile, vanilla, raw, oat_dir, log=print):
    """Write ring images + materials into raw/. Returns (zone_lines, asset_names, summary)."""
    if not active(profile):
        return [], set(), ""
    from PIL import Image
    c = cfg(profile)
    img_dir = os.path.join(raw, "images")
    mat_dir = os.path.join(raw, "materials")
    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(mat_dir, exist_ok=True)
    cf = _charforge()
    dds, lines, names = [], [], set()
    for stock in used_materials(vanilla):
        src_img, new = MATERIALS[stock]
        src = Image.open(os.path.join(DATA_DIR, "images", src_img + ".dds")).convert("RGBA")
        ring = make_ring(src, stock in PREMULT, c["size"], c["thick"])
        p = os.path.join(img_dir, new + "_1024.dds")
        with open(p, "wb") as f:
            f.write(cf.dds_with_mips(ring, "DXT5"))
        dds.append(p)
        with open(os.path.join(DATA_DIR, "materials", stock + ".json"), "r", encoding="utf-8") as f:
            m = json.load(f)
        for t in m["textures"]:
            t["image"] = new + "_1024"
        with open(os.path.join(mat_dir, new + ".json"), "w", encoding="utf-8") as f:
            json.dump(m, f, indent=4)
        lines += ["image," + new + "_1024", "material," + new]
        names |= {new, new + "_1024"}
    conv = os.path.join(oat_dir, "ImageConverter.exe")
    flags = 0x08000000 if os.name == "nt" else 0
    r = subprocess.run([conv, "--t6"] + dds, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=flags)
    for p in dds:
        if not os.path.isfile(p[:-4] + ".iwi"):
            raise RuntimeError("ImageConverter 转换失败：%s\n%s" % (p, r.stdout.decode("utf-8", "replace")[-1500:]))
        os.remove(p)
    log("狙击镜圆框：%d 套镜片，圆框直径 = 屏幕高度 × %.2f" % (len(names) // 2, c["size"]))
    return lines, names, "狙击镜圆框"
