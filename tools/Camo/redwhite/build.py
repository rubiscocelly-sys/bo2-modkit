# Red-White camo: replaces the DLC-tab "CE Digital" camo option (camo_collectors) with a
# two-layer material camo. A = white spray paint, B = bright crimson baked-red metal.
#   * mp/weaponoptions.csv : camo_collectors  type 0 slot 14  ->  type 1 slot 13
#   * 48 camo_<gun> assets : camoMaterials[13] rewritten (stock slot 13 = the dangling
#     "3layer" / zmb_dlc4_alt zombie-side materials nobody can select in MP) with a per-gun
#     A/B partition copied from a stock two-layer camo of the same gun (gold preferred)
#   * 6 new 128x128 textures + materials cloned from mtl_weapon_camo_gold
#   * menu thumbnail image menu_camo_bo2_collectors_pattern replaced, card label changed
# Usage: python -I build.py [--install]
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
MOD = "mp_redwhite"
SLOT = 13                     # 1-based camoMaterials slot we take over (free: 4 / 9 / 13)
OPT = "camo_collectors"       # DLC tab "CE Digital"
SIGHTS = {"camo_acog", "camo_holo", "camo_hybrid", "camo_ir", "camo_mms", "camo_reflex",
          "camo_specter", "camo_targetfinder"}

# ---- art values (sRGB 0-255) ----
# A layer: white spray paint, same numbers as the shipped blue-white mod
WHITE_COL = (238, 239, 242)
WHITE_SPC = (58, 58, 60, 120)      # dielectric paint: weak neutral highlight, medium gloss
# B layer: "baked red" (candidate 2, 2026-11-15 second pass -- candidate 1 read like ruby/glass)
PICK_COL = (198, 26, 48)
RED_COL = (83, 11, 20)             # base colour, same hue darkened (x0.42) so unlit areas stay red
RED_SPC = (234, 31, 57, 232)       # specular colour = pick lifted x1.18, gloss 232 (was 242 = too glassy)

# Explicit partitions, in place of "copy some stock camo's split".
# Names are the base-material suffix after "mtl_t6_wpn_<gun>_" / "mtl_t6_wpn_<gun>_scope_".
# IMPORTANT (2026-11-15, in-game evidence): some weapons only honour camo layer 0 -- the FN57's
# slide stayed stock black when it was listed in layer 1. So every hand-made partition puts ALL
# of its overrides in layer 0, each with its own material (white or red), and duplicates them into
# layer 1 so the result is identical whichever layer the game ends up applying last.
PARTITION = {
    "camo_fiveseven": {
        "white": ["camo1"],                        # frame + grip + magazine body
        "red": ["camo2", "camo3"],                 # slide + slide panels / controls
    },
    "camo_ballista": {
        "white": ["camo1", "scope_camo1"],         # receiver / rail / stock / bipod + scope tube
        "red": ["camo2", "camo3", "scope_camo2"],  # barrel / magazine / bolt cover + scope bell
    },
    # SCAR-H: our generic pick landed on a slot whose layers are inverted vs gold (user report).
    "camo_scarh": {"gold": True},                  # stock gold split: layer0 white, layer1 red
}

IMG = {
    "a_col": "~-gcamo_redwhite_a_col",
    "a_spc": "~~-gcamo_redwhite_a_spc",
    "a_nml": "camo_redwhite_a_nml",
    "b_col": "~-gcamo_redwhite_b_col",
    "b_spc": "~~-gcamo_redwhite_b_spc",
    "b_nml": "camo_redwhite_b_nml",
}
THUMB = "menu_camo_bo2_collectors_pattern"
MAT_A = "mc/mtl_weapon_camo_redwhite"
MAT_B = "mc/mtl_weapon_camo_redwhite_alt"


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="latin-1", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def make_textures():
    os.makedirs(TEX, exist_ok=True)
    N = 128
    rnd = random.Random(1115)
    flat = lambda c: Image.new("RGBA", (N, N), c if len(c) == 4 else c + (255,))
    a_col = flat(WHITE_COL)
    a_spc = flat(WHITE_SPC)
    # brushed metal: faint horizontal streaks (per-row gain, tiles in both directions)
    b_col = Image.new("RGBA", (N, N)); b_spc = Image.new("RGBA", (N, N))
    pc, ps = b_col.load(), b_spc.load()
    gains = [1.0 + rnd.uniform(-0.07, 0.07) for _ in range(N)]
    gains = [(gains[i - 1] + 2 * gains[i] + gains[(i + 1) % N]) / 4 for i in range(N)]
    for y in range(N):
        g = gains[y]
        for x in range(N):
            pc[x, y] = tuple(min(255, int(round(v * g))) for v in RED_COL) + (255,)
            ps[x, y] = tuple(min(255, int(round(v * g))) for v in RED_SPC[:3]) + (RED_SPC[3],)
    nml = Image.new("RGBA", (N, N), (128, 128, 255, 255))
    out = {}
    for key, im, fmt in (("a_col", a_col, "DXT1"), ("a_spc", a_spc, "DXT5"),
                         ("b_col", b_col, "DXT1"), ("b_spc", b_spc, "DXT5")):
        p = os.path.join(TEX, IMG[key] + ".dds")
        dxt.save_mipped(p, im, fmt, 8)
        im.save(os.path.join(TEX, "preview_" + key + ".png"))
        out[key] = p
    for key in ("a_nml", "b_nml"):
        p = os.path.join(TEX, IMG[key] + ".dds")
        dxt.save_mipped_bc5(STOCK_NML, p, nml, 8)
        out[key] = p
    # menu thumbnail 256x128 DXT1, single mip: white field, diagonal crimson metal band
    # (same single-band composition the user picked for blue-white over the striped variant)
    S = 4
    th = Image.new("RGB", (256 * S, 128 * S), WHITE_COL)
    d = ImageDraw.Draw(th)
    d.polygon([(110 * S, 128 * S), (190 * S, 0), (256 * S, 0), (256 * S, 128 * S)], fill=(198, 26, 48))
    d.polygon([(150 * S, 128 * S), (230 * S, 0), (256 * S, 0), (256 * S, 128 * S)], fill=(140, 14, 32))
    d.line([(110 * S, 128 * S), (190 * S, 0)], fill=(240, 96, 112), width=3 * S)
    th = th.resize((256, 128), Image.LANCZOS).convert("RGBA")
    p = os.path.join(TEX, THUMB + ".dds")
    dxt.save_mipped(p, th, "DXT1", 1)
    th.save(os.path.join(TEX, "preview_thumb.png"))
    out["thumb"] = p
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
    body = min(set(bases), key=len) if bases else None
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
    """Hand-made partition as a real two-layer entry: white -> camo layer 0, red -> layer 1,
    camo material suffix = position inside the layer (the layout of every stock entry).
    2026-11-16: the old "flatten into layer 0 + duplicate into layer 1" layout was wrong, and so was
    the conclusion "some weapons only honour layer 0". Real cause of the FN57 problem: its stock gold
    layer 1 has useColorMap = true (draw the weapon's own colour map); patch_camos forces it false."""
    tmpl = doc["camoMaterials"][0]
    assert len(tmpl["materials"]) >= 2, (gun, "gold has <2 layers")
    m = base_name_map(doc)
    new = json.loads(json.dumps(tmpl))
    new["materials"] = new["materials"][:2]
    if spec.get("gold"):
        white = [o["baseMaterial"] for o in tmpl["materials"][0]["materialOverrides"]]
        red = [o["baseMaterial"] for o in tmpl["materials"][1]["materialOverrides"]]
    else:
        white, red = [], []
        for tag, dst in (("white", white), ("red", red)):
            for local in spec[tag]:
                base = m.get(local)
                assert base, (gun, "unknown base material", local, sorted(m))
                dst.append(base)
    assert white and red and not set(white) & set(red), (gun, white, red)
    for layer, fam, bases in ((new["materials"][0], MAT_A, white), (new["materials"][1], MAT_B, red)):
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
            assert c[3] == "0" and c[4] == "14", c
            c[3], c[4] = "1", str(SLOT); return c
    def at(c):
        if len(c) > 7 and c[1] == "camo" and c[4] == OPT:
            c[3] = "RED WHITE"; return c          # label literal; keep the stock description macro
    table("weaponoptions.csv", wo)
    table("attachmenttable.csv", at)

    refs = [("material", m) for m in refs_m] + [("image", i) for i in refs_i]
    lines = [">game,T6", ">name,mod", ">iwd,mod", ""]
    lines += ["%s,,%s" % r for r in refs]
    lines += ["image," + IMG[k] for k in sorted(IMG)] + ["image," + THUMB]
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
            json.dump({"name": "Red White Camo", "author": "local", "version": "1.0",
                       "description": "Replaces the CE Digital camo (DLC tab): A = white paint, B = bright crimson metal"}, f, indent=2)
        print("installed ->", dst)


if __name__ == "__main__":
    main()
