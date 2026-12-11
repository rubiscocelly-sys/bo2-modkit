# Rebuild only the collision / entity scene and export geo\map_col.glb (map_gfx.glb untouched).
#   blender -b geo\mp_shipment_v08_col.blend --python tools\run_col.py
import bpy, os, sys
TOOLS = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    os.path.join(os.getcwd(), "tools")
sys.path.insert(0, TOOLS)
for f in ("build_shipment_scene.py",):
    exec(open(os.path.join(TOOLS, f), encoding="utf-8").read())
src_scene_ = bpy.data.scenes.get("mw3_shipment_src")
build(do_gfx=False)
export_col_glb(save_blend=os.path.normpath(os.path.join(TOOLS, "..", "geo", "mp_shipment_v09_col.blend")))
