# Re-export geo/map_gfx.glb + map_col.glb from the saved baked blend without rebuilding or rebaking:
#   blender -b geo\mp_shipment.blend --python tools\reexport_glb.py
import bpy, os
TOOLS = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    os.path.join(os.getcwd(), "tools")
exec(open(os.path.join(TOOLS, "build_shipment_scene.py"), encoding="utf-8").read())
for s in bpy.data.scenes:
    s.view_layers[0].update()
export_glb()
