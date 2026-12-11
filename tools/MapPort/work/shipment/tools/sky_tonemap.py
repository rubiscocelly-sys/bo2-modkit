# Tone down the glare around the sun in the sky cube (v0.9, 2026-12-05).
#   blender -b --python tools\sky_tonemap.py
# build\art\sky_<face>.png (Cycles renders, untouched) -> build\art\shp_sky_<face>.dds (DXT1, what link_map.py packs).
# 1) soft knee on bright pixels, 2) angular dimming around the sun direction. Env: SKY_KNEE, SKY_SLOPE, SKY_DIM, SKY_CONE_DEG.
import bpy, os, sys, struct, math
import numpy as np
from mathutils import Vector

TOOLS = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    os.path.join(os.getcwd(), "tools")
src = open(os.path.join(TOOLS, "run_v02.py"), encoding="utf-8").read()
# reuse encode_dxt1 / write_dxt1 / load_png from run_v02 (they are plain functions defined before main())
head = src[src.index("# ---------------------------------------------------------------- DDS"):src.index("# ---------------------------------------------------------------- run")]
exec(head)
AXES = {   # same table as light_shipment.py: (center, u = image right, v = image down)
    "px": ((1, 0, 0), (0, 1, 0), (0, 0, -1)),
    "nx": ((-1, 0, 0), (0, -1, 0), (0, 0, -1)),
    "py": ((0, 1, 0), (-1, 0, 0), (0, 0, -1)),
    "ny": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
    "pz": ((0, 0, 1), (0, 1, 0), (1, 0, 0)),
    "nz": ((0, 0, -1), (0, 1, 0), (-1, 0, 0)),
}

ART = os.path.normpath(os.path.join(TOOLS, "..", "build", "art"))
KNEE = float(os.environ.get("SKY_KNEE", "0.60"))
SLOPE = float(os.environ.get("SKY_SLOPE", "0.30"))
DIM = float(os.environ.get("SKY_DIM", "0.30"))
CONE = math.radians(float(os.environ.get("SKY_CONE_DEG", "40")))
SUN_ELEV, SUN_AZ = 43.0, 51.5
e, a = math.radians(SUN_ELEV), math.radians(SUN_AZ)
to_sun = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
FACE_LIST = ["px", "nx", "py", "ny", "pz", "nz"]

best = (0, None)
sat_sum = np.zeros(3)
sat_n = 0
for f in FACE_LIST:
    p = os.path.join(ART, "sky_%s.png" % f)
    img = load_png(p)
    h, w, _ = img.shape
    c, u, v = (np.array(Vector(x)) for x in AXES[f])
    tu = (np.arange(w) + 0.5) / w
    tv = (np.arange(h) + 0.5) / h
    d = c[None, None, :] + (2 * tu[None, :, None] - 1) * u[None, None, :] + (2 * tv[:, None, None] - 1) * v[None, None, :]
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    dot = d @ to_sun
    Y = img @ np.array([0.2126, 0.7152, 0.0722])
    j, i = np.unravel_index(np.argmax(Y), Y.shape)
    if Y[j, i] > best[0]:
        best = (float(Y[j, i]), (f, int(i), int(j), float(dot[j, i])))
    m = Y > 0.985
    sat_sum += d[m].sum(0)
    sat_n += int(m.sum())
    # soft knee on luminance
    Yn = np.where(Y > KNEE, KNEE + (Y - KNEE) * SLOPE, Y)
    k = np.where(Y > 1e-6, Yn / np.maximum(Y, 1e-6), 1.0)
    # angular dimming inside the cone around the sun
    ang = np.arccos(np.clip(dot, -1, 1))
    t = np.clip(1.0 - ang / CONE, 0, 1)
    t = t * t * (3 - 2 * t)
    k = k * (1.0 - DIM * t)
    out = np.clip(img * k[..., None], 0, 1)
    bak = os.path.join(ART, "shp_sky_%s.dds.bak_1205" % f)
    dds = os.path.join(ART, "shp_sky_%s.dds" % f)
    if not os.path.exists(bak) and os.path.exists(dds):
        open(bak, "wb").write(open(dds, "rb").read())
    write_dxt1(dds, out)
    print("face", f, "max Y %.3f -> %.3f" % (Y.max(), (out @ np.array([0.2126, 0.7152, 0.0722])).max()), flush=True)
print("brightest source pixel (Y, face, x, y, dot with sun):", best)
if sat_n:
    cen = sat_sum / sat_n
    cen /= np.linalg.norm(cen)
    print("saturated pixels:", sat_n, "centroid dir", np.round(cen, 3), "angle to sun %.1f deg" % math.degrees(math.acos(float(np.clip(cen @ to_sun, -1, 1)))))
