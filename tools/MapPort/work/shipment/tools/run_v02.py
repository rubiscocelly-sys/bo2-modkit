# MapPort Shipment v0.2 driver, headless:
#   blender -b geo\mp_shipment.blend --python tools\run_v02.py -- [--skip-bake] [--quick]
# build (containers as brushes) -> densify -> bake sun+sky into vertex colour -> sky cube ->
# minimap + loadscreen renders -> DDS files in build\art -> export glbs (+ blend copy).
import bpy, os, sys, struct, time, math
import numpy as np
from mathutils import Vector

TOOLS = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    os.path.join(os.getcwd(), "tools")
for f in ("build_shipment_scene.py", "light_shipment.py"):
    exec(open(os.path.join(TOOLS, f), encoding="utf-8").read())

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "--quick" in argv
LOAD_EYE, LOAD_TARGET = (1150, -1000, 700), (0, 100, 260)
T0 = time.time()


def log(*a):
    print("[%6.0fs]" % (time.time() - T0), *a, flush=True)


def enable_gpu():
    try:
        cp = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                cp.compute_device_type = t
                cp.get_devices()
                devs = [d for d in cp.devices if d.type == t]
                if devs:
                    for d in cp.devices:
                        d.use = d.type == t
                    log("cycles device", t, [d.name for d in devs])
                    return True
            except TypeError:
                continue
    except Exception as e:
        log("gpu setup failed", e)
    return False


# ---------------------------------------------------------------- DDS (DXT1, no mips)
def encode_dxt1(img):
    """img (H, W, 3) floats 0..1 -> DXT1 bytes (ShepFX build_sky.py method)"""
    h, w, _ = img.shape
    blocks = img.reshape(h // 4, 4, w // 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3)
    lum = blocks @ np.array([0.299, 0.587, 0.114])
    hi = blocks[np.arange(len(blocks)), lum.argmax(1)]
    lo = blocks[np.arange(len(blocks)), lum.argmin(1)]

    def pack(c):
        r = np.rint(c[:, 0] * 31).astype(np.uint16)
        g = np.rint(c[:, 1] * 63).astype(np.uint16)
        b = np.rint(c[:, 2] * 31).astype(np.uint16)
        return (r << 11) | (g << 5) | b
    c0, c1 = pack(hi), pack(lo)
    swap = c0 < c1
    c0, c1 = np.where(swap, c1, c0), np.where(swap, c0, c1)
    same = c0 == c1
    c0 = np.where(same & (c0 < 0xFFFF), c0 + 1, c0)

    def unpack(c):
        return np.stack([((c >> 11) & 31) / 31, ((c >> 5) & 63) / 63, (c & 31) / 31], -1)
    p0, p1 = unpack(c0), unpack(c1)
    pal = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3], 1)
    idx = ((blocks[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(-1).argmin(-1).astype(np.uint32)
    bits = np.zeros(len(blocks), np.uint32)
    for i in range(16):
        bits |= idx[:, i] << np.uint32(2 * i)
    out = np.zeros((len(blocks), 8), np.uint8)
    out[:, 0], out[:, 1] = c0 & 0xFF, c0 >> 8
    out[:, 2], out[:, 3] = c1 & 0xFF, c1 >> 8
    for k in range(4):
        out[:, 4 + k] = (bits >> np.uint32(8 * k)) & 0xFF
    return out.tobytes()


def write_dxt1(path, img):
    h, w, _ = img.shape
    hdr = struct.pack("<4sIIIIIII44sII4sIIIIIIIIII", b"DDS ", 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, h, w,
                      w * h // 2, 0, 1, bytes(44), 32, 0x4, b"DXT1", 0, 0, 0, 0, 0, 0x1000, 0, 0, 0, 0)
    rng = np.random.default_rng(7)
    img = img + (rng.random(img.shape[:-1] + (1,)) - 0.5) * np.array([1 / 31, 1 / 63, 1 / 31])
    open(path, "wb").write(hdr + encode_dxt1(np.clip(img, 0, 1)))


def load_png(path, size=None):
    im = bpy.data.images.load(path, check_existing=False)
    if size:
        im.scale(*size)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return np.flipud(a.reshape(h, w, 4))[:, :, :3].copy()      # top row first, sRGB values


# ---------------------------------------------------------------- run
def main():
    enable_gpu()
    # blender -b does not evaluate inactive scenes on load: parented source objects would keep an
    # identity matrix_world (GrayWolf's cod_to_gltf root scale/rotation missing)
    for s in bpy.data.scenes:
        s.view_layers[0].update()
    # GrayWolf wrote no texture pixels: relink to build/tex_dds (tools/extract_preview_textures.py)
    tex = os.path.join(W, "build", "tex_dds")
    nre = 0
    for im in bpy.data.images:
        stem = os.path.splitext(os.path.basename(im.filepath.replace("\\", "/")))[0]
        p = os.path.join(tex, stem + ".dds")
        if stem and os.path.isfile(p):
            im.filepath = p
            im.reload()
            nre += 1
    log("relinked images", nre)
    st = build()
    bpy.data.scenes[MAP].view_layers[0].update()
    log("build", st)
    sc = bpy.data.scenes[MAP]
    ents = sc.collection.children["shp_col"].children["shp_col_entities"]
    # minimap corners: square around the pathnodes (+ margin)
    pn = [o.location for o in sc.collection.children["shp_col"].children["shp_col_pathnodes"].objects]
    xs = [p.x for p in pn]
    ys = [p.y for p in pn]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    half = max(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 300
    corners = ((cx - half, cy - half), (cx + half, cy + half))
    gz = st.get("ground_z", 193)
    for i, (x, y) in enumerate(corners):
        obj("minimap_corner_%d" % i, None, ents, {"classname": "script_origin", "targetname": "minimap_corner"},
            loc=(x, y, gz))
    log("minimap corners", corners)
    json.dump({"corners": corners}, open(os.path.join(W, "build", "minimap.json"), "w"))
    # game sun: direction from the bake sun, colour
    sun = bpy.data.objects["Sun"]
    sun.rotation_quaternion = sun_dir().to_track_quat("Z", "Y")
    sun.data.color = SUN_COLOR
    sun.data.energy = SUN_GAME_INTENSITY        # link_map.py writes extras.intensity from this

    if "--skip-bake" not in argv:
        densify()
        log("densified")
        bake_light(samples=24 if QUICK else 96)
        log("baked")
        ref = apply_light()
        drop_bake_attrs()
        log("applied light, ref", ref)
    os.makedirs(ART, exist_ok=True)
    render_sky(size=256 if QUICK else 1024, samples=16 if QUICK else 64)
    log("sky rendered")
    # map extent for the sky cube radius
    R = 0.0
    for o in gfx_objects():
        for c in o.bound_box:
            R = max(R, (o.matrix_world @ Vector(c)).length)
    sky_cube(R + 2000)
    pw, ph = (640, 360) if QUICK else (1600, 900)
    preview_baked((980, 880, 560), (-120, -160, 210), pw, ph, name="preview_baked_high.png")
    preview_baked((-420, -620, 262), (200, 300, 230), pw, ph, name="preview_baked_ground.png")
    preview_baked((560, -40, 250), (-600, 80, 240), pw, ph, lens=18, name="preview_baked_container.png")
    log("previews rendered")
    minimap(corners, size=512 if QUICK else 1024)
    log("minimap rendered")
    # loadscreen from the baked game-look render (the source-scene render showed foliage cards
    # as black boxes and a washed-out sky)
    preview_baked(LOAD_EYE, LOAD_TARGET, 960 if QUICK else 1920, 540 if QUICK else 1080, name="loadscreen_raw.png")
    log("loadscreen rendered")
    # DDS
    fs = 256 if QUICK else 1024
    for f in FACES:
        write_dxt1(os.path.join(ART, "shp_sky_%s.dds" % f), load_png(os.path.join(ART, "sky_%s.png" % f)))
    mm = load_png(os.path.join(ART, "minimap_raw.png"), (512, 512))
    lum = mm @ np.array([0.2126, 0.7152, 0.0722])
    mm = np.clip(lum[..., None] + (mm - lum[..., None]) * 0.75, 0, 1) * 0.92
    write_dxt1(os.path.join(ART, "compass_map_mp_shipment.dds"), mm)
    write_dxt1(os.path.join(ART, "loadscreen_mp_shipment.dds"),
               load_png(os.path.join(ART, "loadscreen_raw.png"), (2048, 1024)))
    log("dds written")
    export_glb()
    log("exported")


main()
