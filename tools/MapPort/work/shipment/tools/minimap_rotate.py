# Rotate the compass / minimap image 90 deg counter-clockwise (user request 2026-12-05).
#   blender -b --python tools\minimap_rotate.py
# build\art\minimap_raw.png -> build\art\compass_map_mp_shipment.dds (same processing as run_v02.py, old dds kept as .bak_1205)
import bpy, os, struct
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    os.path.join(os.getcwd(), "tools")
src = open(os.path.join(TOOLS, "run_v02.py"), encoding="utf-8").read()
exec(src[src.index("# ---------------------------------------------------------------- DDS"):src.index("# ---------------------------------------------------------------- run")])
ART = os.path.normpath(os.path.join(TOOLS, "..", "build", "art"))
K = int(os.environ.get("MINIMAP_ROT90", "1"))      # numpy rot90: +1 = counter-clockwise on a top-row-first image
mm = load_png(os.path.join(ART, "minimap_raw.png"), (512, 512))
lum = mm @ np.array([0.2126, 0.7152, 0.0722])
mm = np.clip(lum[..., None] + (mm - lum[..., None]) * 0.75, 0, 1) * 0.92
mm = np.ascontiguousarray(np.rot90(mm, K))
dds = os.path.join(ART, "compass_map_mp_shipment.dds")
bak = dds + ".bak_1205"
if not os.path.exists(bak) and os.path.exists(dds):
    open(bak, "wb").write(open(dds, "rb").read())
write_dxt1(dds, mm)
print("compass dds rewritten, rot90 k =", K)
