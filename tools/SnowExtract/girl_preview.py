"""Per-girl preview sheets: default combat outfits (+ lv2 + lv3), skins, dorm outfits.

python -I lv3preview/girl_preview.py [NNN ...] [--out DIR] [--burst DIR]
Reads the front/back renders at the top of every pmx/sheet.png in the
card, skin, lv3 and dorm source trees and writes DIR/girlNNN_<name>.png
(one image per girl). DIR defaults to the project preview dir. Render
cache is looked up in the original project cache first; missing renders
are written to DIR/renders.
"""
import csv, glob, json, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
ROOT = paths.GAME
CARDS = os.path.join(ROOT, '素材', 'Snowbreak_cards')
SKINS = os.path.join(ROOT, '素材', 'Snowbreak_skins')
LV3 = os.path.join(ROOT, '素材', 'Snowbreak_lv3')
DORM = os.path.join(ROOT, r'_modtools\CharForge\sources\dorm')
BURST = os.path.join(ROOT, '素材', 'Snowbreak_burst')
OUT_DEFAULT = os.path.join(ROOT, '素材', 'Snowbreak_preview')
OUT = OUT_DEFAULT
RENDERS = os.path.join(OUT_DEFAULT, 'renders')  # original project cache
OUT_RENDERS = RENDERS                         # cache used for missing renders
BLENDER = paths.BLENDER
RENDER_H = 1600                               # rendered height per view
NPROC = 4
DORM_SUIT = {'suit51': '宿舍·按摩', 'suit60': '宿舍·浴巾', 'suit80': '宿舍·泳装',
             'suit90': '宿舍·街机', 'suit91': '宿舍·街机(成年)'}

PW, PH = 460, 900          # one view (front or back) inside a tile
TW, TH = 2 * PW + 10, PH + 100
COLS = 5
FONT_SCALE = 1.6
BG, TILE, GOLD, GREY, HEAD = (24, 24, 30), (36, 36, 44), (255, 220, 120), (190, 190, 200), (120, 200, 255)


def set_out(path):
    """Select the final output dir and the render cache for new renders."""
    global OUT, OUT_RENDERS
    OUT = os.path.abspath(path) if path else OUT_DEFAULT
    if os.path.normcase(OUT) == os.path.normcase(OUT_DEFAULT):
        OUT_RENDERS = RENDERS
    else:
        OUT_RENDERS = os.path.join(OUT, 'renders')


def names():
    m = {}
    for f in (os.path.join(SKINS, 'names.csv'),):
        for r in csv.DictReader(open(f, encoding='utf-8-sig')):
            m[r['模型目录'].lower()] = (r['角色中文名'], r['卡名或皮肤名'], r['类型'])
    return m


class FxPath(str):
    """Sheet path whose preview is rendered with untextured (effect) materials hidden."""


def has_untextured(pmx_path):
    sys.path.insert(0, os.path.join(ROOT, r'_modtools\CharForge'))
    import pmx
    m = pmx.load(pmx_path)
    base = os.path.dirname(pmx_path)
    for mat in m.materials:
        t = mat['tex']
        if not (0 <= t < len(m.textures) and os.path.isfile(os.path.join(base, m.textures[t].replace(chr(92), os.sep)))):
            return True
    return False


class AltPath(str):
    """Sheet path of a body02 variant: renders the given pmx under its own cache name."""
    pmx = None
    suffix = ''


def pmx_of(sheet):
    if isinstance(sheet, AltPath):
        return sheet.pmx
    d = os.path.dirname(sheet)
    c = [f for f in glob.glob(os.path.join(d, '*.pmx')) if 'body02' not in os.path.basename(f)]
    return c[0] if c else None


def cache_rel(sheet):
    rel = os.path.relpath(os.path.dirname(os.path.dirname(sheet)), ROOT)
    return re.sub(r'[\\/:]+', '__', rel)


def render_key(sheet):
    """Prefer the original project cache; fall back to the output cache."""
    rel = cache_rel(sheet) + ('_fxoff' if isinstance(sheet, FxPath) else '') + getattr(sheet, 'suffix', '')
    k = os.path.join(RENDERS, rel)
    if all(os.path.isfile(k + '_%s.png' % v) for v in ('front', 'back')):
        return k
    return os.path.join(OUT_RENDERS, rel)


def views(sheet):
    """front and back Blender renders composited on the tile colour, trimmed to the figure."""
    out = []
    for v in ('front', 'back'):
        im = Image.open(render_key(sheet) + '_%s.png' % v).convert('RGBA')
        bb = im.getchannel('A').getbbox()
        if bb:
            im = im.crop((max(bb[0] - 6, 0), max(bb[1] - 6, 0), bb[2] + 6, bb[3] + 6))
        bg = Image.new('RGBA', im.size, TILE + (255,))
        bg.alpha_composite(im)
        c = bg.convert('RGB')
        c.thumbnail((PW, PH), Image.LANCZOS)
        out.append(c)
    return out


def ensure_renders(sheets):
    os.makedirs(OUT_RENDERS, exist_ok=True)
    todo = []
    for s in sheets:
        k = render_key(s)
        p = pmx_of(s)
        if p and not all(os.path.isfile(k + '_%s.png' % v) for v in ('front', 'back')):
            todo.append('%s\t%s' % (p, k) + ('\t@notex' if isinstance(s, FxPath) else ''))
    if not todo:
        return
    print('rendering %d models with %d Blender processes ...' % (len(todo), NPROC), flush=True)
    procs = []
    for i in range(NPROC):
        part = todo[i::NPROC]
        if not part:
            continue
        lst = os.path.join(OUT_RENDERS, '_jobs%d.txt' % i)
        open(lst, 'w', encoding='utf-8').write('\n'.join(part) + '\n')
        log = open(os.path.join(OUT_RENDERS, '_log%d.txt' % i), 'w', encoding='utf-8', errors='replace')
        procs.append(subprocess.Popen([BLENDER, '-b', '--factory-startup', '-P',
                                       os.path.join(ROOT, r'_modtools\SnowExtract\render_pmx.py'),
                                       '--', lst, str(RENDER_H)], stdout=log, stderr=subprocess.STDOUT))
    for p in procs:
        p.wait()
    for i in range(NPROC):
        lp = os.path.join(OUT_RENDERS, '_log%d.txt' % i)
        if os.path.isfile(lp):
            for line in open(lp, encoding='utf-8', errors='replace'):
                if line.startswith('FAILED'):
                    print(line.rstrip())


def sort_key(t):
    """Order base, then lv2, then lv3 for the same model key."""
    k = t[0].lower()
    rank = 0
    if k.endswith('_lv3'):
        k, rank = k[:-4], 2
    elif k.endswith('_lv2'):
        k, rank = k[:-4], 1
    return (k, rank)


def collect(num, nm):
    groups = {'默认战斗装 / 变体': [], '皮肤': [], '开大爆衣': [], '特效部位透明': [], '宿舍': []}
    for base, grp in ((CARDS, None), (SKINS, None)):
        for d in sorted(os.listdir(base)):
            m = re.match(r'(girl%s[a-c]?(?:_\d\d)?(?:_lv2)?)_[a-z]+$' % num, d, re.I)
            s = os.path.join(base, d, 'pmx', 'sheet.png')
            if not m or not os.path.isfile(s):
                continue
            key = m.group(1)
            zh, title, kind = nm.get(key.lower(), ('', '', ''))
            lv2 = key.lower().endswith('_lv2')
            g = '皮肤' if re.search(r'_\d\d', key) else '默认战斗装 / 变体'
            label = title + (' (成年lv2)' if lv2 else '')
            groups[g].append((key, label, s))
    for d in sorted(os.listdir(LV3)):
        m = re.match(r'(girl%s[a-c]?(?:_\d\d)?)_LV3_[a-z0-9_]+$' % num, d, re.I)
        s = os.path.join(LV3, d, 'pmx', 'sheet.png')
        if not m or not os.path.isfile(s):
            continue
        base = m.group(1)                 # model key without _LV3
        key = base + '_LV3'
        title = nm.get(base.lower(), ('', '', ''))[1]
        g = '皮肤' if re.search(r'_\d\d', base) else '默认战斗装 / 变体'
        groups[g].append((key, title + ' (lv3)', s))
    # burst: one dir per mesh, burst.json lists the skins sharing it
    burst_items = []
    if os.path.isdir(BURST):
        for d in sorted(os.listdir(BURST)):
            bj = os.path.join(BURST, d, 'burst.json')
            s = os.path.join(BURST, d, 'pmx', 'sheet.png')
            if not (os.path.isfile(bj) and os.path.isfile(s)):
                continue
            try:
                b = json.load(open(bj, encoding='utf-8'))
            except Exception:
                continue
            if str(b.get('girl', '')).zfill(3) != num:
                continue
            skins = b.get('skins') or []
            if not skins:
                continue
            label = ' / '.join(x.get('name', '') for x in skins) + '·爆衣'
            key = os.path.basename(os.path.dirname(b.get('mesh', '')))
            burst_items.append((sort_key((str(skins[0].get('key', '')),)), key, label, s))
    burst_items.sort(key=lambda x: x[0])
    groups['开大爆衣'].extend((key, label, s) for _, key, label, s in burst_items)
    seen = set()
    for g in ('默认战斗装 / 变体', '皮肤', '开大爆衣'):
        for key, label, s in groups[g]:
            p = pmx_of(s)
            if p and p not in seen and has_untextured(p):
                seen.add(p)
                groups['特效部位透明'].append((key, label + ' (特效隐藏)', FxPath(s)))
    for d in glob.glob(os.path.join(DORM, num + '_*')):
        s = os.path.join(d, 'pmx', 'sheet.png')
        if os.path.isfile(s):
            groups['宿舍'].append(('dorm', '宿舍默认', s))
        if os.path.basename(d).startswith('018_'):
            alt = os.path.join(d, 'pmx', 'weidiya_dorm_body02.pmx')
            if os.path.isfile(alt) and os.path.isfile(os.path.join(d, 'pmx', 'sheet.png')):
                ap = AltPath(os.path.join(d, 'pmx', 'sheet.png'))
                ap.pmx, ap.suffix = alt, '_body02'
                groups['宿舍'].append(('dorm_body02', '宿舍·浴缸泡沫', ap))
        for sd in sorted(glob.glob(os.path.join(d, 'suit*'))):
            s = os.path.join(sd, 'pmx', 'sheet.png')
            if os.path.isfile(s):
                k = os.path.basename(sd)
                groups['宿舍'].append((k, DORM_SUIT.get(k, k), s))
    # skins: keep lv2 and lv3 right after their base skin, in that order
    groups['皮肤'].sort(key=sort_key)
    groups['默认战斗装 / 变体'].sort(key=sort_key)
    return groups


def render(num, nm, font, fbig, fsmall, fhead):
    groups = collect(num, nm)
    ensure_renders([t[2] for v in groups.values() for t in v])
    zh = en = ''
    for k, v in nm.items():
        if k.startswith('girl' + num):
            zh = v[0]
            break
    for d in os.listdir(CARDS):
        if d.startswith('girl' + num + '_'):
            en = d.split('_')[-1]
    rows = sum((len(v) + COLS - 1) // COLS for v in groups.values() if v)
    nsec = sum(1 for v in groups.values() if v)
    H = 100 + nsec * 64 + rows * (TH + 10) + 10
    W = COLS * (TW + 10) + 10
    sheet = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(sheet)
    total = sum(len(v) for v in groups.values())
    d.text((16, 18), 'girl%s  %s (%s)   共 %d 套' % (num, zh, en, total), fill=GOLD, font=fbig)
    y = 100
    for g, items in groups.items():
        if not items:
            continue
        d.text((14, y + 10), '%s  (%d)' % (g, len(items)), fill=HEAD, font=fhead)
        y += 64
        for i, (key, label, s) in enumerate(items):
            X = 10 + (i % COLS) * (TW + 10)
            Y = y + (i // COLS) * (TH + 10)
            d.rectangle((X, Y, X + TW, Y + TH), fill=TILE)
            for j, v in enumerate(views(s)):
                sheet.paste(v, (X + j * (PW + 10) + (PW - v.width) // 2, Y + 4 + (PH - v.height)))
            d.text((X + 10, Y + PH + 12), label or '(未对应)', fill=GOLD, font=font)
            d.text((X + 10, Y + PH + 60), key, fill=GREY, font=fsmall)
        y += ((len(items) + COLS - 1) // COLS) * (TH + 10)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, 'girl%s_%s.png' % (num, en))
    sheet.save(out)
    print(out, sheet.size, {g: len(v) for g, v in groups.items()})


def main():
    global BURST
    args = sys.argv[1:]
    out = None
    burst = None
    nums = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--out':
            if i + 1 >= len(args):
                sys.exit('--out requires a directory')
            out = args[i + 1]
            i += 2
        elif a.startswith('--out='):
            out = a[len('--out='):]
            i += 1
        elif a == '--burst':
            if i + 1 >= len(args):
                sys.exit('--burst requires a directory')
            burst = args[i + 1]
            i += 2
        elif a.startswith('--burst='):
            burst = a[len('--burst='):]
            i += 1
        else:
            nums.append(a)
            i += 1
    if out is not None and not out:
        sys.exit('--out requires a directory')
    set_out(out)
    if burst:
        BURST = os.path.abspath(burst)
    nm = names()
    nums = nums or sorted({re.match(r'girl(\d{3})', d).group(1) for d in os.listdir(CARDS) if re.match(r'girl\d{3}', d)})
    font = ImageFont.truetype('msyh.ttc', 36)
    fbig = ImageFont.truetype('msyhbd.ttc', 56)
    fhead = ImageFont.truetype('msyhbd.ttc', 40)
    fsmall = ImageFont.truetype('msyh.ttc', 26)
    for n in nums:
        render(n, nm, font, fbig, fsmall, fhead)


if __name__ == '__main__':
    main()
