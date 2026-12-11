# Pull the MW3 images the GrayWolf glb references (GrayWolf wrote no pixels: "no pixels in the
# zone or the .iwd files") out of the MW3 iwds and convert them to DDS for Blender (bake albedo /
# alpha cut-outs, minimap and loadscreen renders).  Output: build/tex_dds/<image>.dds
# usage: python -I extract_preview_textures.py
import glob, json, os, re, shutil, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(W, "..", "..", "..")))
import paths
OAT = paths.OAT_341
OUT = os.path.join(W, "build", "tex_dds")
GLB = os.path.join(W, "gw", "mw3", "maps", "mp_shipment.glb")
IWDS = sorted(glob.glob(os.path.normpath(os.path.join(paths.MW3_GAME, "main", "iw_*.iwd")))) + \
    [os.path.normpath(os.path.join(paths.MW3_GAME, "storage", "iw5", "usermaps", "mp_shipment", "mp_shipment.iwd"))]


def glb_image_names():
    import struct
    b = open(GLB, "rb").read()
    jl = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + jl])
    names = set()
    for im in g.get("images", []):
        n = im.get("name") or os.path.splitext(os.path.basename(im.get("uri", "")))[0]
        if n:
            names.add(n)
    return names


def main():
    want = glb_image_names()
    os.makedirs(OUT, exist_ok=True)
    tmp = os.path.join(OUT, "_iwi")
    os.makedirs(tmp, exist_ok=True)
    found = {}
    for a in IWDS:          # later archives (usermap) override earlier ones
        if not os.path.isfile(a):
            continue
        with zipfile.ZipFile(a) as z:
            for n in z.namelist():
                low = n.replace("\\", "/")
                if low.lower().startswith("images/") and low.lower().endswith(".iwi"):
                    stem = low[7:-4]
                    if stem in want:
                        found[stem] = (a, n)
    got = []
    for stem, (a, n) in sorted(found.items()):
        if os.path.isfile(os.path.join(OUT, stem + ".dds")):
            got.append(stem)
            continue
        with zipfile.ZipFile(a) as z:
            p = os.path.join(tmp, stem + ".iwi")
            open(p, "wb").write(z.read(n))
        got.append(stem)
    iwis = [os.path.join(tmp, f) for f in os.listdir(tmp) if f.endswith(".iwi")]
    for i in range(0, len(iwis), 40):
        subprocess.run([os.path.join(OAT, "ImageConverter.exe"), "--iw5"] + iwis[i:i + 40],
                       capture_output=True, text=True)
    n = 0
    for f in os.listdir(tmp):
        if f.endswith(".dds"):
            shutil.move(os.path.join(tmp, f), os.path.join(OUT, f))
            n += 1
    shutil.rmtree(tmp, ignore_errors=True)
    missing = sorted(want - set(found))
    print("glb images %d, found in iwds %d, converted now %d, missing %d" % (len(want), len(found), n, len(missing)))
    if missing:
        print("missing:", missing[:30])
    return 0


if __name__ == "__main__":
    sys.exit(main())
