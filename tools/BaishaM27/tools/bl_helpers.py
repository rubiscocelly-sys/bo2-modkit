"""exec'd inside Blender (MCP): snapshot helpers for the fitting scene (COD inches, X fwd, Y left, Z up)."""
import bpy, math, os, sys
from mathutils import Matrix, Vector

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = None
_TOOLS = os.path.dirname(os.path.dirname(_HERE)) if _HERE else os.environ.get('BO2_TOOLS', '')
if _TOOLS and _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths
GAME = paths.GAME
OUT = os.path.join(paths.TOOLS, 'BaishaM27', 'work', 'snap')
os.makedirs(OUT, exist_ok=True)

DIRS = {'right': ((0, -1, 0), (0, 0, 1)), 'left': ((0, 1, 0), (0, 0, 1)), 'top': ((0, 0, 1), (0, 1, 0)),
        'bottom': ((0, 0, -1), (0, -1, 0)), 'front': ((1, 0, 0), (0, 0, 1)), 'rear': ((-1, 0, 0), (0, 0, 1))}


def _cam():
    c = bpy.data.objects.get('snap_cam')
    if not c:
        c = bpy.data.objects.new('snap_cam', bpy.data.cameras.new('snap_cam'))
        bpy.context.scene.collection.objects.link(c)
    return c


def snap(name, view='right', center=(5, 0, 1), scale=40, res=(1600, 800), eye=None, persp=None, color='TEXTURE',
         xray=False):
    """view: key of DIRS or a direction vector (from the target towards the eye). scale = ortho width in inches.
    persp = (location, look_at, fov_deg) for a perspective shot."""
    sc = bpy.context.scene
    c = _cam()
    if persp:
        loc, tgt, fov = persp
        c.data.type = 'PERSP'
        c.data.sensor_fit = 'HORIZONTAL'
        c.data.angle = math.radians(fov)
        d = (Vector(loc) - Vector(tgt)).normalized()
        up = Vector((0, 0, 1))
        c.location = loc
    else:
        d, up = DIRS[view] if isinstance(view, str) else (view, (0, 0, 1))
        d = Vector(d).normalized(); up = Vector(up)
        c.data.type = 'ORTHO'
        c.data.ortho_scale = scale
        c.location = Vector(center) + d * 200
    z = d
    x = up.cross(z).normalized()
    y = z.cross(x)
    R = Matrix((x, y, z)).transposed()
    c.rotation_euler = R.to_euler()
    c.data.clip_start = 0.5
    c.data.clip_end = 1000
    sc.camera = c
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = color
    sh.show_xray = xray
    sh.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    p = os.path.join(OUT, name + '.png')
    sc.render.filepath = p
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    return p


def show(*colls, only=True):
    """make exactly these collections renderable"""
    for c in bpy.context.scene.collection.children:
        on = c.name in colls
        if only or on:
            c.hide_render = not on
            c.hide_viewport = not on
