# Re-render only the loadscreen from the saved baked blend (geo/mp_shipment.blend) and rewrite
# build/art/loadscreen_mp_shipment.dds:  blender -b geo\mp_shipment.blend --python tools\redo_loadscreen.py
import bpy, os, sys
TOOLS = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    os.path.join(os.getcwd(), "tools")
src = open(os.path.join(TOOLS, "run_v02.py"), encoding="utf-8").read().replace("\nmain()\n", "\n")
exec(src)
for s in bpy.data.scenes:
    s.view_layers[0].update()
enable_gpu()
preview_baked(LOAD_EYE, LOAD_TARGET, 1920, 1080, name="loadscreen_raw.png")
write_dxt1(os.path.join(ART, "loadscreen_mp_shipment.dds"),
           load_png(os.path.join(ART, "loadscreen_raw.png"), (2048, 1024)))
print("loadscreen redone")
