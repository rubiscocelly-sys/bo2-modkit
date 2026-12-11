# -*- coding: utf-8 -*-
"""modpreview: identify an installed mod and pull its own menu thumbnail.

The mod list has to say what an installed mod actually is, and the description panel
should show the same picture the game shows:

  * a weapon mod ships the CaC weapon icon        -> images/menu_mp_weapons_<gun>[._big]
  * a camo mod ships the CaC camo tile            -> images/menu_camo_<name>[_32]

Both live in the mod's mod.iwd (an IWD is a plain zip of images/<name>.iwi), so no
Unlinker round trip is needed for the thumbnail: we read the zip entry, decode the
IWI (DXT1 / DXT5 / raw) and cache a PNG under preview/<mod>/. The full asset list
(which weapons a mod adds, whether it has a sound bank) does need Unlinker --list;
that is only run for the selected row and cached next to the PNG.

Caching matters: the mod page is rebuilt on every profile change, and OAT takes about
a second per mod. info.json carries the mod file signature (size + mtime of mod.ff and
mod.iwd) and the decoder version, so a rebuilt mod is re-read automatically.
"""
import json
import os
import re
import struct
import subprocess
import tempfile
import zipfile

from PIL import Image

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(TOOL_DIR, "preview")
DECODER_VERSION = 3

WEAPON_PREFIX = "menu_mp_weapons_"
CAMO_PREFIX = "menu_camo_"

KIND_LABEL = {"weapon": "武器 mod", "camo": "迷彩 mod", "other": "外部 mod"}
ZONE_RE = re.compile(r"^([a-z_]+), (.*)$")

_DXT1 = 0x0B
_DXT5 = 0x0D


# ---------------------------------------------------------------- IWI decoding

def _rgb565(c):
    r = (c >> 11) & 0x1F
    g = (c >> 5) & 0x3F
    b = c & 0x1F
    return (r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2)


def _dxt5_block(buf, off):
    a0, a1 = buf[off], buf[off + 1]
    abits = int.from_bytes(buf[off + 2:off + 8], "little")
    c0 = int.from_bytes(buf[off + 8:off + 10], "little")
    c1 = int.from_bytes(buf[off + 10:off + 12], "little")
    cbits = int.from_bytes(buf[off + 12:off + 16], "little")
    if a0 > a1:
        ap = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
    else:
        ap = [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]
    r0, g0, b0 = _rgb565(c0)
    r1, g1, b1 = _rgb565(c1)
    cp = [(r0, g0, b0, 0), (r1, g1, b1, 0)]
    if c0 > c1:
        cp += [((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3, 0),
               ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3, 0)]
    else:
        cp += [((r0 + r1) // 2, (g0 + g1) // 2, (b0 + b1) // 2, 0), (0, 0, 0, 0)]
    out = []
    for i in range(16):
        ai = (abits >> (3 * i)) & 0x7
        ci = (cbits >> (2 * i)) & 0x3
        r, g, b, _ = cp[ci]
        out.append((r, g, b, ap[ai]))
    return out


def _dxt1_block(buf, off):
    c0 = int.from_bytes(buf[off:off + 2], "little")
    c1 = int.from_bytes(buf[off + 2:off + 4], "little")
    cbits = int.from_bytes(buf[off + 4:off + 8], "little")
    r0, g0, b0 = _rgb565(c0)
    r1, g1, b1 = _rgb565(c1)
    cp = [(r0, g0, b0, 255), (r1, g1, b1, 255)]
    if c0 > c1:
        cp += [((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3, 255),
               ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3, 255)]
    else:
        cp += [((r0 + r1) // 2, (g0 + g1) // 2, (b0 + b1) // 2, 255), (0, 0, 0, 0)]
    return [cp[(cbits >> (2 * i)) & 0x3] for i in range(16)]


def iwi_size(data):
    """(width, height) from an IWI header; None when the header is not understood."""
    if len(data) < 10 or data[:3] not in (b"IWi", b"IWI"):
        return None
    w, h = struct.unpack_from("<HH", data, 6)
    return (w, h) if w and h else None


def decode_iwi(data):
    """Decode the top mip of a T6 IWI. Returns (PIL image, (version, format, w, h))."""
    if len(data) < 64 or data[:3] not in (b"IWi", b"IWI"):
        raise ValueError("不是 IWI 文件")
    ver, fmt = data[3], data[4]
    w, h = struct.unpack_from("<HH", data, 6)
    if not w or not h:
        raise ValueError("IWI 尺寸为 0")
    hdr = 64
    bw, bh = (w + 3) // 4, (h + 3) // 4
    if fmt == _DXT5:
        block, size = _dxt5_block, 16
    elif fmt == _DXT1:
        block, size = _dxt1_block, 8
    else:
        # uncompressed fallback (BGRA / RGB); menu thumbnails are always DXT1/DXT5
        payload = data[hdr:]
        if len(payload) >= w * h * 4:
            img = Image.frombytes("RGBA", (w, h), payload[:w * h * 4], "raw", "BGRA")
            return img, (ver, fmt, w, h)
        if len(payload) >= w * h * 3:
            img = Image.frombytes("RGB", (w, h), payload[:w * h * 3], "raw", "BGR")
            return img, (ver, fmt, w, h)
        raise ValueError("不支持的 IWI 格式 0x%02X" % fmt)
    need = bw * bh * size
    if len(data) - hdr < need:
        raise ValueError("IWI 像素数据不足（%d < %d）" % (len(data) - hdr, need))
    img = Image.new("RGBA", (w, h))
    px = img.load()
    o = hdr
    for by in range(bh):
        for bx in range(bw):
            blk = block(data, o)
            o += size
            for i in range(16):
                x = bx * 4 + (i & 3)
                y = by * 4 + (i >> 2)
                if x < w and y < h:
                    px[x, y] = blk[i]
    return img, (ver, fmt, w, h)


# ---------------------------------------------------------------- files / cache

def mod_dir(paths, mod):
    d = os.path.join(paths.game, "storage", "t6", "mods", mod)
    if os.path.isdir(d):
        return d
    w = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weapon_mods", mod)
    if os.path.isdir(w):
        return w
    return d


def _signature(src):
    out = []
    for name in ("mod.ff", "mod.iwd"):
        p = os.path.join(src, name)
        try:
            st = os.stat(p)
            out += [st.st_size, st.st_mtime_ns]
        except OSError:
            out += [0, 0]
    return out


def _cache_dir(mod):
    d = os.path.join(CACHE_DIR, mod)
    try:
        os.makedirs(d, exist_ok=True)
        return d
    except OSError:
        d = os.path.join(tempfile.gettempdir(), "weaponforge_preview", mod)
        os.makedirs(d, exist_ok=True)
        return d


def _load_info(mod, sig):
    p = os.path.join(_cache_dir(mod), "info.json")
    try:
        with open(p, "r", encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        return None
    if info.get("sig") != sig or info.get("decoder") != DECODER_VERSION:
        return None
    png = os.path.join(_cache_dir(mod), "preview.png")
    if info.get("preview_name") and not os.path.isfile(png):
        return None
    return info


def _save_info(mod, info):
    p = os.path.join(_cache_dir(mod), "info.json")
    try:
        with open(p, "w", encoding="utf-8") as f:
            json.dump(info, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def _images(iwd):
    """{basename without .iwi: (w, h)} for every image in the mod's IWD."""
    out = {}
    if not iwd or not os.path.isfile(iwd):
        return out
    try:
        with zipfile.ZipFile(iwd) as z:
            for name in z.namelist():
                low = name.lower()
                if not low.startswith("images/") or not low.endswith(".iwi"):
                    continue
                base = os.path.basename(name)[:-4]
                try:
                    with z.open(name) as f:
                        head = f.read(10)
                except (KeyError, OSError, zipfile.BadZipFile):
                    continue
                size = iwi_size(head)
                if size:
                    out[base] = size
    except (OSError, zipfile.BadZipFile):
        return {}
    return out


def _pick(kind, images):
    """Largest menu image that stands for this mod, or None."""
    if kind == "weapon":
        names = [n for n in images if n.startswith(WEAPON_PREFIX)]
    elif kind == "camo":
        names = [n for n in images if n.startswith(CAMO_PREFIX) and not n.endswith("_32")]
    else:
        names = []
    if not names:
        return None
    return max(names, key=lambda n: (images[n][0] * images[n][1], n))


def _write_preview(mod, iwd, name):
    png = os.path.join(_cache_dir(mod), "preview.png")
    try:
        with zipfile.ZipFile(iwd) as z:
            key = next((n for n in z.namelist()
                        if os.path.basename(n)[:-4] == name and n.lower().endswith(".iwi")), None)
            if not key:
                return None, "IWD 里找不到 %s.iwi" % name
            data = z.read(key)
        img, (ver, fmt, w, h) = decode_iwi(data)
        tmp = png + ".tmp"
        img.save(tmp, "PNG")
        os.replace(tmp, png)
        return png, None
    except Exception as e:  # a broken thumbnail must never break the mod list
        return None, "%s: %s" % (name, e)


# ---------------------------------------------------------------- zone detail

def _zone_lines(paths, src):
    """One Unlinker --list call: the zone lines of the mod (own assets and references)."""
    ff = os.path.join(src, "mod.ff")
    flags = 0x08000000 if os.name == "nt" else 0
    p = subprocess.run([paths.unlinker, "--list", ff], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, creationflags=flags)
    out = p.stdout.decode("utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(out[-800:])
    return out.splitlines()


def _detail(paths, src):
    """What the mod adds: weapons, camo assets, sound bank, stringtables / localize."""
    own = []
    for line in _zone_lines(paths, src):
        m = ZONE_RE.match(line.strip())
        if not m:
            continue
        typ, rest = m.group(1), m.group(2).strip()
        if rest.startswith(","):  # reference to a stock asset
            continue
        own.append((typ, rest))
    counts = {}
    for typ, _ in own:
        counts[typ] = counts.get(typ, 0) + 1
    return {
        "weapons": [n for t, n in own if t == "weapon"],
        "camos": counts.get("camo", 0),
        "soundbanks": [n for t, n in own if t == "soundbank"],
        "stringtables": [n for t, n in own if t == "stringtable"],
        "localizes": counts.get("localize", 0),
        "counts": counts,
    }


# ---------------------------------------------------------------- public

def info(paths, mod, detail=False):
    """Classify one installed mod and (optionally) read its full asset list.

    Always cheap unless detail=True: the thumbnail comes from the zip, and the asset
    list is cached after the first selection.
    """
    src = mod_dir(paths, mod)
    sig = _signature(src)
    cached = _load_info(mod, sig)
    if cached is None:
        iwd = os.path.join(src, "mod.iwd")
        images = _images(iwd)
        if any(n.startswith(WEAPON_PREFIX) for n in images):
            kind = "weapon"
        elif any(n.startswith(CAMO_PREFIX) for n in images):
            kind = "camo"
        else:
            kind = "other"
        name = _pick(kind, images)
        png, err = _write_preview(mod, iwd, name) if name else (None, None)
        cached = {"sig": sig, "decoder": DECODER_VERSION, "kind": kind,
                  "images": len(images), "preview_name": name,
                  "preview_size": list(images[name]) if name else None,
                  "preview_png": png, "preview_error": err}
        _save_info(mod, cached)
    if detail and "weapons" not in cached:
        try:
            cached.update(_detail(paths, src))
        except Exception as e:
            cached["detail_error"] = str(e)
        _save_info(mod, cached)
    cached["kind_label"] = KIND_LABEL.get(cached.get("kind"), KIND_LABEL["other"])
    return cached


def preview_path(paths, mod):
    """Cached PNG for a mod, or None. Cheap: opens the zip only when not cached."""
    try:
        return info(paths, mod).get("preview_png")
    except Exception:
        return None


def preview_caption(info_):
    """One line describing where the sidebar picture comes from."""
    if not info_.get("preview_name"):
        if info_.get("kind") == "camo":
            return "这个迷彩 mod 没有带游戏里的迷彩选择缩略图（menu_camo_*），侧边栏不显示预览。"
        return "没有找到可用的菜单预览图。"
    w, h = info_.get("preview_size") or (0, 0)
    what = "CaC 武器图标" if info_["preview_name"].startswith(WEAPON_PREFIX) else "迷彩选择缩略图"
    return "%s：%s（%d×%d）%s" % (what, info_["preview_name"], w, h,
                                  "，解码失败：%s" % info_["preview_error"]
                                  if info_.get("preview_error") else "")
