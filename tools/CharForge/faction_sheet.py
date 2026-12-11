"""Render the stock BO2 MP player bodies as contact sheets, one row per faction (5 class bodies each).

python faction_sheet.py <dumps_dir> <mapstable.csv> <out_dir>
  dumps_dir: one sub-folder per faction ff, made with
      Unlinker --load common_mp.ff --model-format GLTF --include-assets xmodel,material,image -o <dumps_dir>/<ff> <ff>
  mapstable.csv: mp/mapstable.csv dumped from patch_mp.ff (which factions each map uses)
Writes factions_main.png (6 factions) and factions_variants.png (snow / wet / sand versions).
Uses Blender (LOD0, textures, smooth shading) when available; --simple = built-in flat PIL renderer.
"""
import glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preview import load_skinned  # noqa: E402
from charforge import sub, cross, norm, dot  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

FONT = os.path.join(os.environ.get('WINDIR', ''), 'Fonts', 'msyh.ttc')
# class body order as chosen by maps\mp\teams\_teams::set_player_model (weapon class -> body)
CLASSES = [('assault', '突击步枪等（默认）'), ('smg', '冲锋枪'), ('lmg', '轻机枪'), ('shotgun', '霰弹枪'),
           ('sniper', '狙击枪')]
FACTIONS = {  # key: (中文名, English, model prefix)
    'seals': ('海豹突击队', 'Navy SEALs', 'c_usa_mp_seal6_'),
    'fbi': ('FBI', 'FBI', 'c_usa_mp_fbi_'),
    'isa': ('ISA 情报支援局', 'ISA', 'c_usa_mp_isa_'),
    'pmc': ('雇佣兵', 'Mercenaries (PMC)', 'c_mul_mp_pmc_'),
    'pla': ('解放军', 'PLA', 'c_chn_mp_pla_'),
    'cd': ('Cordis Die', 'Cordis Die', 'c_mul_mp_cordis_'),
}
VARIANTS = {'': ('', ''), 'snow': ('雪地', '_snw'), 'wet': ('雨天', '_w'), 'sand': ('沙漠', '_ca')}
MAP_NAMES = {
    'mp_la': 'Aftermath', 'mp_dockside': 'Cargo', 'mp_carrier': 'Carrier', 'mp_drone': 'Drone',
    'mp_express': 'Express', 'mp_hijacked': 'Hijacked', 'mp_meltdown': 'Meltdown', 'mp_overflow': 'Overflow',
    'mp_nightclub': 'Plaza', 'mp_raid': 'Raid', 'mp_slums': 'Slums', 'mp_village': 'Standoff',
    'mp_turbine': 'Turbine', 'mp_socotra': 'Yemen', 'mp_nuketown_2020': 'Nuketown 2025', 'mp_downhill': 'Downhill',
    'mp_mirage': 'Mirage', 'mp_hydro': 'Hydro', 'mp_skate': 'Grind', 'mp_concert': 'Encore', 'mp_magma': 'Magma',
    'mp_vertigo': 'Vertigo', 'mp_studio': 'Studio', 'mp_uplink': 'Uplink', 'mp_bridge': 'Detour',
    'mp_castaway': 'Cove', 'mp_paintball': 'Rush', 'mp_dig': 'Dig', 'mp_frostbite': 'Frost', 'mp_pod': 'Pod',
    'mp_takeoff': 'Takeoff'}

CELL_W, CELL_H, LABEL_W, HEAD_H = 300, 564, 330, 34
BLENDER = paths.BLENDER
ORTHO, Z_CENTER = 84.0, 37.0  # Blender ortho camera: vertical span in inches, centre height
SCALE = 5.6  # px per inch, same for every model so sizes compare


def read_maps(path):
    """faction -> {variant: [map display names]}, side per faction"""
    uses, side = {}, {}
    for line in open(path, encoding='latin-1'):
        c = line.rstrip('\n').split(',')
        if len(c) < 17 or not c[0].startswith('mp_'):
            continue
        var = c[16].strip()
        for k, f in ((1, c[1]), (2, c[2])):
            uses.setdefault(f, {}).setdefault(var, []).append(MAP_NAMES.get(c[0], c[0]))
            side[f] = '盟军方 (allies)' if k == 1 else '敌军方 (axis)'
    return uses, side


class Textures:
    def __init__(self, dumps):
        self.images = {}
        for p in glob.glob(os.path.join(dumps, '*', 'images', '*.dds')):
            self.images.setdefault(os.path.splitext(os.path.basename(p))[0], p)
        self.materials = {}
        for p in glob.glob(os.path.join(dumps, '*', 'materials', '**', '*.json'), recursive=True):
            rel = p.replace(os.sep, '/').split('/materials/', 1)[1][:-5]
            self.materials.setdefault(rel, p)
        self.cache = {}

    def color(self, mat, uv):
        if mat not in self.cache:
            self.cache[mat] = None
            mp = self.materials.get(mat)
            if mp:
                for t in json.load(open(mp, encoding='utf-8')).get('textures', []):
                    if t.get('semantic') == 'colorMap' and t['image'] in self.images:
                        try:
                            im = Image.open(self.images[t['image']]).convert('RGB')
                            im.thumbnail((512, 512))
                            self.cache[mat] = im
                        except Exception:
                            pass
                        break
        im = self.cache[mat]
        if im is None:
            return None
        return im.getpixel((int((uv[0] % 1.0) * (im.size[0] - 1)), int((uv[1] % 1.0) * (im.size[1] - 1))))


def render_cell(gltf, tex):
    _, tris, _ = load_skinned(gltf, {})
    img = Image.new('RGB', (CELL_W, CELL_H), (46, 48, 56))
    d = ImageDraw.Draw(img)
    light = norm((0.55, 0.55, 0.65))
    items = []
    for a, b, c, mat, uv, _ in tris:
        n = norm(cross(sub(b, a), sub(c, a)))
        shade = 0.35 + 0.65 * abs(dot(n, light))
        col = tex.color(mat, uv) or (150, 150, 150)
        col = tuple(int(min(255, x * shade * 1.15)) for x in col)
        pts = [(CELL_W / 2 - p[2] * SCALE, CELL_H - 18 - p[1] * SCALE) for p in (a, b, c)]
        items.append((max(a[0], b[0], c[0]), pts, col))  # front view: camera on +X
    items.sort(key=lambda x: x[0])
    for _, pts, col in items:
        d.polygon(pts, fill=col)
    return img


def find_model(dumps, ff, prefix, cls, suffix):
    names = ['%s%s%s_fb_lod0.gltf' % (prefix, cls, suffix)]
    for n in names:
        p = os.path.join(dumps, ff, 'model_export', n)
        if os.path.isfile(p):
            return p
    return None


def sheet(rows, dumps, tex, uses, side, title, out):
    font = ImageFont.truetype(FONT, 26)
    small = ImageFont.truetype(FONT, 17)
    tiny = ImageFont.truetype(FONT, 15)
    W = LABEL_W + CELL_W * len(CLASSES)
    H = 56 + HEAD_H + CELL_H * len(rows)
    img = Image.new('RGB', (W, H), (30, 31, 36))
    d = ImageDraw.Draw(img)
    d.text((16, 12), title, font=font, fill=(255, 255, 255))
    for k, (_, label) in enumerate(CLASSES):
        d.text((LABEL_W + k * CELL_W + 10, 56 + 6), label, font=small, fill=(200, 200, 210))
    for r, (fkey, var) in enumerate(rows):
        cn, en, prefix = FACTIONS[fkey]
        vname, suffix = VARIANTS[var]
        ff = 'faction_%s%s_mp' % (fkey, {'': '', 'snow': '_snow', 'wet': '_wet', 'sand': '_sand'}[var])
        y = 56 + HEAD_H + r * CELL_H
        d.rectangle([0, y, W, y + 1], fill=(70, 72, 80))
        d.text((16, y + 14), cn + ('（%s）' % vname if vname else ''), font=font, fill=(255, 230, 150))
        d.text((16, y + 52), en, font=small, fill=(210, 210, 220))
        d.text((16, y + 76), side.get(fkey, ''), font=small, fill=(150, 200, 255) if 'allies' in side.get(fkey, '')
               else (255, 150, 150))
        d.text((16, y + 100), ff + '.ff', font=tiny, fill=(150, 150, 160))
        maps = uses.get(fkey, {}).get(var, [])
        d.text((16, y + 128), '出现地图（%d 张）：' % len(maps), font=small, fill=(220, 220, 220))
        line, yy = '', y + 152
        for m in maps:
            t = (line + ', ' if line else '') + m
            if d.textlength(t, font=small) > LABEL_W - 30:
                d.text((16, yy), line, font=small, fill=(190, 190, 195)); yy += 22; line = m
            else:
                line = t
        if line:
            d.text((16, yy), line, font=small, fill=(190, 190, 195))
            yy += 22
        if not var:  # weather variants of this faction, listed on the main sheet too
            extra = ['%s(%s)' % (m, VARIANTS[v][0]) for v, ms in sorted(uses.get(fkey, {}).items()) if v
                     for m in ms]
            line, yy = '另有变体地图：', yy + 6
            for k, m in enumerate(extra):
                t = line + (', ' if k else '') + m
                if d.textlength(t, font=tiny) > LABEL_W - 30:
                    d.text((16, yy), line + ',', font=tiny, fill=(160, 200, 160)); yy += 19; line = m
                else:
                    line = t
            if extra:
                d.text((16, yy), line, font=tiny, fill=(160, 200, 160))
        for k, (cls, _) in enumerate(CLASSES):
            p = find_model(dumps, ff, prefix, cls, suffix)
            if p:
                cell = CELL_IMAGES.get(p)
                if cell is not None:
                    img.paste(cell, (LABEL_W + k * CELL_W, y + 2), cell)
                else:
                    print('  (fallback flat renderer)', p)
                    img.paste(render_cell(p, tex), (LABEL_W + k * CELL_W, y + 2))
            else:
                d.text((LABEL_W + k * CELL_W + 20, y + 200), '(无模型)', font=small, fill=(200, 120, 120))
            print('  %-10s %-6s %-8s %s' % (fkey, var or '-', cls, os.path.basename(p) if p else 'MISSING'))
    img.save(out)
    print('wrote', out, img.size)


CELL_IMAGES = {}


def blender_cells(dumps, models, out_dir):
    """Render every model once with Blender (Workbench, textures, smooth shading, AA) at 2x, then downsample."""
    import subprocess
    cells = os.path.join(os.path.abspath(out_dir), 'cells')  # Blender resolves relative paths elsewhere
    os.makedirs(cells, exist_ok=True)
    jobs = [[os.path.abspath(m), os.path.join(cells, os.path.basename(m).replace('.gltf', '.png'))] for m in models]
    cfg = {'width': CELL_W * 2, 'height': CELL_H * 2 - 4, 'ortho': ORTHO, 'z_center': Z_CENTER, 'exposure': 0.6,
           'image_dirs': [dumps], 'jobs': jobs}
    jf = os.path.join(cells, 'jobs.json')
    json.dump(cfg, open(jf, 'w', encoding='utf-8'))
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blender_render.py')
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python', script, '--', jf],
                       capture_output=True, text=True, errors='replace')
    for m, (_, png) in zip(models, jobs):  # key by the caller's path (find_model), not the absolute one
        if os.path.isfile(png):
            im = Image.open(png).convert('RGBA')
            CELL_IMAGES[m] = im.resize((CELL_W, CELL_H - 2), Image.LANCZOS)
        else:
            print('  blender did not render', m)
    if r.returncode:
        print(r.stdout[-2000:] + r.stderr[-2000:])


def main():
    dumps, mapstable, out_dir = sys.argv[1:4]
    os.makedirs(out_dir, exist_ok=True)
    uses, side = read_maps(mapstable)
    tex = Textures(dumps)
    if os.path.isfile(BLENDER) and '--simple' not in sys.argv:
        models = []
        for fkey, (_, _, prefix) in FACTIONS.items():
            for var, (_, suffix) in VARIANTS.items():
                ff = 'faction_%s%s_mp' % (fkey, {'': '', 'snow': '_snow', 'wet': '_wet', 'sand': '_sand'}[var])
                for cls, _ in CLASSES:
                    m = find_model(dumps, ff, prefix, cls, suffix)
                    if m:
                        models.append(m)
        print('rendering %d models with Blender...' % len(models))
        blender_cells(dumps, models, out_dir)
    sheet([(f, '') for f in ('seals', 'fbi', 'isa', 'pmc', 'pla', 'cd')], dumps, tex, uses, side,
          'BO2 多人模式玩家模型 · 6 个阵营（同一比例，正面）', os.path.join(out_dir, 'factions_main.png'))
    sheet([('seals', 'snow'), ('pmc', 'snow'), ('seals', 'wet'), ('pla', 'wet'), ('isa', 'sand'), ('cd', 'sand')],
          dumps, tex, uses, side, 'BO2 多人模式玩家模型 · 天气变体（只在少数地图出现）',
          os.path.join(out_dir, 'factions_variants.png'))


if __name__ == '__main__':
    main()
