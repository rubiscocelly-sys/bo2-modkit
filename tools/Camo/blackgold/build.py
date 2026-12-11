# Black-Gold camo: replaces the DLC-tab "Jungle Warfare" camo option (weaponoptions camo_mango /
# attachmenttable camo_mtp) with a two-layer material camo.
#   A = polished Nero Marquina black marble (charcoal ground, sparse thin white veins, mirror gloss)
#   B = dark gold metal (lower value / gloss than stock gold, more saturated gold hue)
#   * mp/weaponoptions.csv : camo_mango  type 0 slot 17  ->  type 1 slot 4
#   * 48 camo_<gun> assets : camoMaterials[4] rewritten (stock slot 4 = zombies materials that no
#     MP option selects) with a per-gun A/B partition copied from a stock two-layer camo
#   * A textures 512x512 (tiled TILE_A times), B textures 128x128; materials cloned from gold
#   * menu thumbnails menu_camo_mtx_mil (256x128) and menu_camo_mtx_mil_32 replaced, label changed
# Usage: python -I build.py [--install]      (textures\src_a_col.png comes from tools\marble.py)
import json, os, re, shutil, subprocess, sys, random, hashlib, zipfile
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import paths
GAME = paths.GAME
sys.path.insert(0, paths.CAMO_SHARED)
import dxt  # DXT1 / DXT5 / BC5 encoder

OAT = paths.OAT
ZONE = os.path.join(GAME, "zone", "all")
STOCK_CAMO = os.path.join(paths.CAMO_STOCK, "patch_camo_assets", "camo")
STOCK_MTL = os.path.join(paths.CAMO_STOCK, "common_mp_mtl", "materials", "mc", "mtl_weapon_camo_gold.json")
STOCK_NML = os.path.join(paths.CAMO_STOCK, "common_mp_img", "images", "camo_gold_nml.dds")
SHARED = os.path.join(paths.CAMO_STOCK, "shared_dds")
TABLES = paths.CAMO_TABLES
BUILD = os.path.join(HERE, "build")
TEX = os.path.join(HERE, "textures")
SLOT = 4                      # 1-based camoMaterials slot we take over (free: 4 / 9 / 13)
OPT = "camo_mango"            # weaponoptions name of DLC tab "Jungle Warfare"
OPT_AT = "camo_mtp"           # same option in attachmenttable.csv
TILE_A = 3.0                  # shaderConsts[0:2] of the marble layer (stock gold = 10 with a 128 px map)
STOCK_NML512 = os.path.join(paths.CAMO_STOCK, "patch_mp_img", "images", "camo_etching_nml.dds")
SIGHTS = {"camo_acog", "camo_holo", "camo_hybrid", "camo_ir", "camo_mms", "camo_reflex",
          "camo_specter", "camo_targetfinder"}

# ---- art values (sRGB 0-255) ----
# A layer: marble colour comes from textures\src_a_col.png; polished stone = neutral specular, top gloss
# STONE_SPC (specular rgb + gloss) is per variant, see VARIANTS
# B layer: dark gold. Stock gold spc is (158,136,83) gloss 247, col (21,20,13).
GOLD_COL = (46, 32, 10)            # base colour carries some gold so the hue shows outside highlights
GOLD_SPC = (146, 108, 40, 222)     # darker + more saturated than stock, lower gloss

# Explicit partitions, in place of "copy some stock camo's split". Always a real two-layer entry:
# A list -> camo layer 0, B list -> camo layer 1, camo material suffix = position inside the layer
# (that is how every stock entry is laid out).  Names are the base-material suffix after
# "mtl_t6_wpn_<gun>_".
# 2026-11-16, in-game evidence (FN57 showed its own garbled weapon texture): the earlier "flatten
# everything into layer 0 and duplicate into layer 1" layout is WRONG, and so was the red-white
# conclusion "some weapons only honour layer 0".  The real cause: the FN57's stock gold layer 1 has
# useColorMap = true (= draw the WEAPON's own colour map instead of the camo's), and we copied
# that flag.  It is the only one of the 48 assets with it.  patch_camos now forces it to false.
PARTITION = {
    "camo_fiveseven": {"A": ["camo1"], "B": ["camo2", "camo3"]},      # frame/grip marble, slide gold
    "camo_ballista": {"A": ["camo1", "scope_camo1"], "B": ["camo2", "camo3", "scope_camo2"]},
    "camo_scarh": {"gold": True},                                      # stock gold split and order
    "camo_pdw57": {"A": ["camo2", "camo3"], "B": ["camo1", "camo4"]},  # user 2026-11-16: swap A/B
}

# ---- variants: same mod, different A-layer stone. All replace Jungle Warfare -> mutually exclusive.
# key: (mod folder, source texture stem in cand_tex, STONE_SPC, mod.json name)
VARIANTS = {
    "marquina": ("mp_blackgold", "1_marquina", (92, 92, 96, 250), "Black Gold Camo"),
    "inkjade": ("mp_blackgold_jade", "2_inkjade", (100, 102, 106, 252), "Black Gold Camo - Ink Jade"),
    "granite": ("mp_blackgold_granite", "3_granite", (84, 84, 86, 238), "Black Gold Camo - Granite"),
    "portoro": ("mp_blackgold_portoro", "4_goldvein", (92, 92, 96, 250), "Black Gold Camo - Portoro"),
}
VARIANT = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--variant=")), "marquina")
MOD, SRC_STEM, STONE_SPC, MOD_TITLE = VARIANTS[VARIANT]
BUILD = os.path.join(HERE, "build" if VARIANT == "marquina" else "build_" + VARIANT)
TEX = os.path.join(HERE, "textures" if VARIANT == "marquina" else "textures_" + VARIANT)

IMG = {
    "a_col": "~-gcamo_blackgold_a_col",
    "a_spc": "~~-gcamo_blackgold_a_spc",
    "a_nml": "camo_blackgold_a_nml",
    "b_col": "~-gcamo_blackgold_b_col",
    "b_spc": "~~-gcamo_blackgold_b_spc",
    "b_nml": "camo_blackgold_b_nml",
}
THUMB = "menu_camo_mtx_mil"
THUMB32 = "menu_camo_mtx_mil_32"
MAT_A = "mc/mtl_weapon_camo_blackgold"
MAT_B = "mc/mtl_weapon_camo_blackgold_alt"


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="latin-1", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def make_textures():
    os.makedirs(TEX, exist_ok=True)
    rnd = random.Random(1116)
    a_col = Image.open(os.path.join(HERE, "cand_tex", SRC_STEM + "_col.png")).convert("RGBA")
    assert a_col.size == (512, 512), a_col.size
    a_spc = Image.new("RGBA", (512, 512), STONE_SPC)
    N = 128
    b_col = Image.new("RGBA", (N, N)); b_spc = Image.new("RGBA", (N, N))
    pc, ps = b_col.load(), b_spc.load()
    gains = [1.0 + rnd.uniform(-0.05, 0.05) for _ in range(N)]
    gains = [(gains[i - 1] + 2 * gains[i] + gains[(i + 1) % N]) / 4 for i in range(N)]
    for y in range(N):
        g = gains[y]
        for x in range(N):
            pc[x, y] = tuple(min(255, int(round(v * g))) for v in GOLD_COL) + (255,)
            ps[x, y] = tuple(min(255, int(round(v * g))) for v in GOLD_SPC[:3]) + (GOLD_SPC[3],)
    out = {}
    for key, im, fmt, mips in (("a_col", a_col, "DXT1", 10), ("a_spc", a_spc, "DXT5", 10),
                               ("b_col", b_col, "DXT1", 8), ("b_spc", b_spc, "DXT5", 8)):
        p = os.path.join(TEX, IMG[key] + ".dds")
        dxt.save_mipped(p, im, fmt, mips)
        im.save(os.path.join(TEX, "preview_" + key + ".png"))
        out[key] = p
    p = os.path.join(TEX, IMG["a_nml"] + ".dds")
    dxt.save_mipped_bc5(STOCK_NML512, p, Image.new("RGBA", (512, 512), (128, 128, 255, 255)), 10)
    out["a_nml"] = p
    p = os.path.join(TEX, IMG["b_nml"] + ".dds")
    dxt.save_mipped_bc5(STOCK_NML, p, Image.new("RGBA", (N, N), (128, 128, 255, 255)), 8)
    out["b_nml"] = p
    # menu thumbnail 256x128 DXT1: a crop of the marble (brightened a little for the UI) with a
    # diagonal dark-gold band on the right; the 32x32 variant is the same picture squeezed square.
    S = 2
    m = a_col.convert("RGB").resize((512 * S, 512 * S), Image.LANCZOS).crop((0, 300, 512 * S, 300 + 256 * S))
    m = m.point(lambda v: min(255, int(v * 1.25 + 4)))
    d = ImageDraw.Draw(m)
    W, H = 256 * 2 * S, 128 * 2 * S
    d.polygon([(0.66 * W, H), (0.86 * W, 0), (W, 0), (W, H)], fill=(150, 112, 44))
    d.polygon([(0.80 * W, H), (W, 0), (W, 0), (W, H)], fill=(104, 76, 28))
    d.line([(0.66 * W, H), (0.86 * W, 0)], fill=(214, 176, 96), width=3 * S)
    th = m.resize((256, 128), Image.LANCZOS).convert("RGBA")
    p = os.path.join(TEX, THUMB + ".dds"); dxt.save_mipped(p, th, "DXT1", 1); out["thumb"] = p
    th.save(os.path.join(TEX, "preview_thumb.png"))
    p = os.path.join(TEX, THUMB32 + ".dds")
    dxt.save_mipped(p, th.resize((32, 32), Image.LANCZOS), "DXT1", 1); out["thumb32"] = p
    for k, p in sorted(out.items()):
        print("dds  %-38s %6d bytes" % (os.path.basename(p), os.path.getsize(p)))
    return out


def suffix(name):
    return re.search(r"((?:_attach)?(?:_\d+)?)$", name).group(1)


def pick_source(name, doc):
    """Which stock material camo's A/B partition this gun borrows (1-based slot)."""
    groups = doc["camoMaterials"]
    if name in SIGHTS:
        return 1                                     # sights: keep the stock gold naming
    bases = [o["baseMaterial"] for g in groups for m in g["materials"] for o in m["materialOverrides"]]
    body = min(sorted(set(bases)), key=len) if bases else None
    best, score = 1, -1
    for i, g in enumerate(groups, 1):
        if i == SLOT:                                # never borrow the slot we overwrite
            continue
        n = [len(m["materialOverrides"]) for m in g["materials"]]
        if len(n) < 2 or not n[0] or not n[1]:
            continue
        a_bases = [o["baseMaterial"] for o in g["materials"][0]["materialOverrides"]]
        s = (n[0] + n[1]) * 10 + (2 if body in a_bases else 0) + (1 if i == 1 else 0)
        if s > score:
            best, score = i, s
    return best


def base_name_map(doc):
    """local suffix -> full base material name (e.g. 'scope_camo1' -> 'mc/..._scope_camo1')."""
    names = sorted({o["baseMaterial"] for g in doc["camoMaterials"]
                    for m in g["materials"] for o in m["materialOverrides"]})
    pre = os.path.commonprefix(names)
    cut = pre.rfind("_")
    pre = pre[:cut + 1] if cut >= 0 else pre
    return {n[len(pre):]: n for n in names}


def explicit_entry(doc, spec, gun):
    """Hand-made partition as a real two-layer entry (see PARTITION comment)."""
    tmpl = doc["camoMaterials"][0]
    assert len(tmpl["materials"]) >= 2, (gun, "gold has <2 layers")
    m = base_name_map(doc)
    new = json.loads(json.dumps(tmpl))
    new["materials"] = new["materials"][:2]
    if spec.get("gold"):
        la = [o["baseMaterial"] for o in tmpl["materials"][0]["materialOverrides"]]
        lb = [o["baseMaterial"] for o in tmpl["materials"][1]["materialOverrides"]]
    else:
        la, lb = [], []
        for tag, dst in (("A", la), ("B", lb)):
            for local in spec[tag]:
                base = m.get(local)
                assert base, (gun, "unknown base material", local, sorted(m))
                dst.append(base)
    assert la and lb and not set(la) & set(lb), (gun, la, lb)
    for layer, fam, bases in ((new["materials"][0], MAT_A, la), (new["materials"][1], MAT_B, lb)):
        layer["materialOverrides"] = [{"baseMaterial": b, "camoMaterial": fam + ("" if i == 0 else "_%d" % i)}
                                      for i, b in enumerate(bases)]
    return new


def patch_camos(raw):
    os.makedirs(os.path.join(raw, "camo"), exist_ok=True)
    ours, refs_m, refs_i, report = set(), set(), set(), []
    names = sorted(os.path.splitext(n)[0] for n in os.listdir(STOCK_CAMO) if n.endswith(".json"))
    for n in names:
        with open(os.path.join(STOCK_CAMO, n + ".json"), "r", encoding="utf-8") as f:
            doc = json.load(f)
        src = pick_source(n, doc)
        if n in PARTITION:
            new = explicit_entry(doc, PARTITION[n], n)
            src = -1                                     # hand-made partition
        else:
            new = json.loads(json.dumps(doc["camoMaterials"][src - 1]))
        gold = doc["camoMaterials"][0]["materials"]
        seen = set()
        for li, layer in enumerate(new["materials"]):
            # shader constants / map flags of the stock gold camo (same techset as our materials)
            g = gold[min(li, len(gold) - 1)]
            for k in ("shaderConsts", "useColorMap", "useNormalMap", "useSpecularMap"):
                layer[k] = json.loads(json.dumps(gold[0][k] if li == 0 else g[k]))
            layer["useColorMap"] = False                 # true = weapon's own colour map shows instead (FN57)
            if li == 0:                                  # marble map is 512 px with long veins: tile it less
                layer["shaderConsts"][0] = layer["shaderConsts"][1] = TILE_A
            for ov in layer["materialOverrides"]:
                if n in PARTITION:                       # already named by explicit_entry
                    ours.add(ov["camoMaterial"])
                    continue
                m = (MAT_A if li == 0 else MAT_B) + suffix(ov["camoMaterial"])
                assert m not in seen, (n, m)
                seen.add(m)
                ov["camoMaterial"] = m
                ours.add(m)
        doc["camoMaterials"][SLOT - 1] = new
        with open(os.path.join(raw, "camo", n + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, indent=4); f.write("\n")
        for key in ("patternBaseImage", "solidBaseImage"):
            if doc.get(key):
                refs_i.add(doc[key])
        for s in doc["camoSets"]:
            refs_i.add(s["patternCamoImage"]); refs_i.add(s["solidCamoImage"])
        for g in doc["camoMaterials"]:
            for layer in g["materials"]:
                for ov in layer["materialOverrides"]:
                    refs_m.add(ov["baseMaterial"]); refs_m.add(ov["camoMaterial"])
        report.append((n, src, [len(m["materialOverrides"]) for m in new["materials"]]))
    refs_m -= ours
    return names, sorted(ours), sorted(refs_m), sorted(refs_i), report


def main():
    build_only = "--no-install" in sys.argv
    install = "--install" in sys.argv
    shutil.rmtree(BUILD, ignore_errors=True)
    raw = os.path.join(BUILD, "raw")
    for d in ("images", os.path.join("materials", "mc"), "mp"):
        os.makedirs(os.path.join(raw, d))
    os.makedirs(os.path.join(BUILD, "zone_source"))

    dds = make_textures()
    # DDS -> IWI
    jobs = [(p, TEX) for p in dds.values()] + [(os.path.join(SHARED, n), SHARED)
                                                for n in ("camo_code_nml.dds", "~-gcamo_code_spc.dds")]
    for p, cwd in jobs:
        n = os.path.basename(p)
        rc, out = run([os.path.join(OAT, "ImageConverter.exe"), "--t6", n], cwd=cwd)
        iwi = os.path.splitext(p)[0] + ".iwi"
        if rc or not os.path.isfile(iwi):
            raise SystemExit("IWI FAIL %s: %s" % (n, out[-300:]))
        shutil.copyfile(iwi, os.path.join(raw, "images", os.path.basename(iwi)))

    names, ours, refs_m, refs_i, report = patch_camos(raw)
    for n, src, cnt in report:
        print("camo %-22s source %-5s A/B overrides %s" % (n, "hand" if src < 0 else "slot %d" % src, cnt))

    # materials: clone of stock gold, three textures swapped
    with open(STOCK_MTL, "r", encoding="utf-8") as f:
        tmpl = json.load(f)
    for m in ours:
        doc = json.loads(json.dumps(tmpl))
        k = "b" if m.startswith(MAT_B) else "a"
        for t in doc["textures"]:
            if t["name"] == "Camo_Detail_Map": t["image"] = IMG[k + "_nml"]
            elif t["name"] == "SpecularAndGloss": t["image"] = IMG[k + "_spc"]
            elif t["name"] == "colorMap": t["image"] = IMG[k + "_col"]
        with open(os.path.join(raw, "materials", m + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, indent=4); f.write("\n")
    print("materials: %d  %s" % (len(ours), " ".join(o.split("camo_")[-1] for o in ours)))

    # tables
    def table(name, fn):
        with open(os.path.join(TABLES, name), "rb") as f:
            text = f.read().decode("latin-1")
        lines = text.split("\n")
        hit = 0
        for i, ln in enumerate(lines):
            new = fn(ln.rstrip("\r").split(","))
            if new:
                lines[i] = ",".join(new) + ("\r" if ln.endswith("\r") else ""); hit += 1
        assert hit == 1, (name, hit)
        with open(os.path.join(raw, "mp", name), "wb") as f:
            f.write("\n".join(lines).encode("latin-1"))

    def wo(c):
        if len(c) > 4 and c[1] == "camo" and c[2] == OPT:
            assert c[3] == "0" and c[4] == "17", c
            c[3], c[4] = "1", str(SLOT); return c
    def at(c):
        if len(c) > 7 and c[1] == "camo" and c[4] == OPT_AT:
            c[3] = "BLACK GOLD"; return c          # label literal; keep the stock description macro
    table("weaponoptions.csv", wo)
    table("attachmenttable.csv", at)

    refs = [("material", m) for m in refs_m] + [("image", i) for i in refs_i]
    lines = [">game,T6", ">name,mod", ">iwd,mod", ""]
    lines += ["%s,,%s" % r for r in refs]
    lines += ["image," + IMG[k] for k in sorted(IMG)] + ["image," + THUMB, "image," + THUMB32]
    lines += ["material," + m for m in ours]
    lines += ["camo," + n for n in names]
    lines += ["stringtable,mp/weaponoptions.csv", "stringtable,mp/attachmenttable.csv"]
    with open(os.path.join(BUILD, "zone_source", "mod.zone"), "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("zone: %d lines, %d external refs" % (len(lines), len(refs)))

    rc, out = run([os.path.join(OAT, "Linker.exe"), "--base-folder", BUILD,
                   "--load", os.path.join(ZONE, "patch_mp.ff"), "--load", os.path.join(ZONE, "common_mp.ff"),
                   "--load", os.path.join(ZONE, "common_patch_mp.ff"), "mod"], cwd=OAT)
    bad = [l for l in out.splitlines() if "ERROR" in l or "WARN" in l]
    print("LINKER rc=%d  problems=%d" % (rc, len(bad)))
    for l in bad[:15]: print("   " + l)
    for l in out.splitlines()[-3:]: print("   | " + l)
    od = os.path.join(BUILD, "zone_out", "mod")
    ff, iwd = os.path.join(od, "mod.ff"), os.path.join(od, "mod.iwd")
    if not os.path.isfile(ff):
        raise SystemExit("mod.ff MISSING")

    # read back
    rc, out = run([os.path.join(OAT, "Unlinker.exe"), "--list", "--no-color",
                   "--load", os.path.join(ZONE, "patch_mp.ff"), "--load", os.path.join(ZONE, "common_mp.ff"),
                   "--load", os.path.join(ZONE, "common_patch_mp.ff"), ff], cwd=OAT)
    got = {}
    for l in out.splitlines():
        l = l.strip()
        if "," in l and not l.startswith(">"):
            t, _, nm = l.partition(",")
            got.setdefault(t.strip(), []).append(nm.strip())
    print("readback:", {k: len(v) for k, v in sorted(got.items())})
    print("  images:", got.get("image"))
    print("  stringtables:", got.get("stringtable"))
    with zipfile.ZipFile(iwd) as z:
        for i in z.infolist(): print("  iwd %-44s %6d" % (i.filename, i.file_size))
    for p in (ff, iwd):
        print("%s %d bytes md5 %s" % (os.path.basename(p), os.path.getsize(p),
                                      hashlib.md5(open(p, "rb").read()).hexdigest().upper()))
    if install:
        dst = os.path.join(GAME, "storage", "t6", "mods", MOD)
        tl = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
        if ("plutonium" in tl or "t6mp" in tl) and os.path.isfile(os.path.join(dst, "mod.ff")):
            raise SystemExit("GAME RUNNING: not replacing %s (close the game, then --install again)" % MOD)
        os.makedirs(dst, exist_ok=True)
        shutil.copyfile(ff, os.path.join(dst, "mod.ff")); shutil.copyfile(iwd, os.path.join(dst, "mod.iwd"))
        with open(os.path.join(dst, "mod.json"), "w", encoding="ascii") as f:
            json.dump({"name": MOD_TITLE, "author": "local", "version": "1.0",
                       "description": "Replaces the Jungle Warfare camo (DLC tab): A = black marble, B = dark gold"}, f, indent=2)
        print("installed ->", dst)


if __name__ == "__main__":
    main()
