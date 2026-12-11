# -*- coding: utf-8 -*-
"""Generate Blender EEVEE front previews (work/<name>/preview_blender.png) for CharForge packages.

Usage:
  python -I _modtools\\CharForge\\blender_preview.py [--force] [--jobs N] [pkg_name ...]

Checks for a matching cached Blender render first (only when the character config has no
exclude/unlit overrides); otherwise renders in headless Blender via SnowExtract/render_pmx.py
(passing the CharForge character config as the 3rd column so excluded/unlit materials match
the built mod), trims transparent margins, and composites onto (36, 36, 44).
"""
import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import paths  # noqa: E402
import charpack  # noqa: E402

RENDER_PMX = os.path.join(TOOLS, 'SnowExtract', 'render_pmx.py')
RENDERS_CACHE = os.path.join(paths.GAME, '素材', 'Snowbreak_preview', 'renders')
TILE_BG = (36, 36, 44)
PAD = 12
RENDER_H = 1600
DEFAULT_JOBS = 4


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def _png_chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)


def _crop_and_save_stdlib(src_png, dst_png):
    """Pure-stdlib 8-bit PNG reader + alpha-bbox crop + composite onto TILE_BG + RGB PNG writer."""
    data = open(src_png, 'rb').read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('Not a PNG file: %s' % src_png)
    pos = 8
    w = h = depth = ctype = None
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b'IHDR':
            w, h, depth, ctype, comp, filt, inter = struct.unpack('>IIBBBBB', chunk)
            if depth != 8 or ctype not in (2, 6) or comp != 0 or filt != 0 or inter != 0:
                raise ValueError('Unsupported PNG format (%dx%d depth=%d type=%d)' % (w, h, depth, ctype))
        elif tag == b'IDAT':
            idat.extend(chunk)
        elif tag == b'IEND':
            break
    bpp = 4 if ctype == 6 else 3
    stride = w * bpp
    raw = zlib.decompress(bytes(idat))
    rows = []
    prev = bytearray(stride)
    idx = 0
    for _ in range(h):
        ftype = raw[idx]
        idx += 1
        cur = bytearray(raw[idx:idx + stride])
        idx += stride
        if ftype == 1:
            for i in range(bpp, stride):
                cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + _paeth(a, b, c)) & 0xFF
        elif ftype != 0:
            raise ValueError('Unsupported PNG filter %d' % ftype)
        rows.append(cur)
        prev = cur

    x0, y0, x1, y1 = w, h, -1, -1
    if ctype == 6:
        for y, row in enumerate(rows):
            for x in range(w):
                if row[x * 4 + 3] > 0:
                    if x < x0:
                        x0 = x
                    if x > x1:
                        x1 = x
                    if y < y0:
                        y0 = y
                    if y > y1:
                        y1 = y
    if x1 < x0 or y1 < y0:
        x0, y0, x1, y1 = 0, 0, w - 1, h - 1
    else:
        x0 = max(0, x0 - PAD)
        y0 = max(0, y0 - PAD)
        x1 = min(w - 1, x1 + PAD)
        y1 = min(h - 1, y1 + PAD)

    nw, nh = x1 - x0 + 1, y1 - y0 + 1
    br, bg_g, bb = TILE_BG
    out_raw = bytearray()
    for y in range(y0, y1 + 1):
        out_raw.append(0)
        row = rows[y]
        if ctype == 6:
            for x in range(x0, x1 + 1):
                o = x * 4
                r, g, b, a = row[o], row[o + 1], row[o + 2], row[o + 3]
                if a == 255:
                    out_raw.extend((r, g, b))
                elif a == 0:
                    out_raw.extend((br, bg_g, bb))
                else:
                    ia = 255 - a
                    out_raw.append((r * a + br * ia + 127) // 255)
                    out_raw.append((g * a + bg_g * ia + 127) // 255)
                    out_raw.append((b * a + bb * ia + 127) // 255)
        else:
            out_raw.extend(row[x0 * 3:(x1 + 1) * 3])

    ihdr = struct.pack('>IIBBBBB', nw, nh, 8, 2, 0, 0, 0)
    png_bytes = (
        b'\x89PNG\r\n\x1a\n'
        + _png_chunk(b'IHDR', ihdr)
        + _png_chunk(b'IDAT', zlib.compress(bytes(out_raw), 6))
        + _png_chunk(b'IEND', b'')
    )
    tmp = dst_png + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(png_bytes)
    os.replace(tmp, dst_png)


def crop_and_save(src_png, dst_png):
    """Trim transparent border (with PAD), composite over TILE_BG, and save as RGB PNG."""
    try:
        from PIL import Image
    except ImportError:
        _crop_and_save_stdlib(src_png, dst_png)
        return
    im = Image.open(src_png).convert('RGBA')
    bb = im.getchannel('A').getbbox()
    if bb:
        im = im.crop((max(bb[0] - PAD, 0), max(bb[1] - PAD, 0),
                      min(im.width, bb[2] + PAD), min(im.height, bb[3] + PAD)))
    bg = Image.new('RGBA', im.size, TILE_BG + (255,))
    bg.alpha_composite(im)
    tmp = dst_png + '.tmp'
    bg.convert('RGB').save(tmp, format='PNG')
    os.replace(tmp, dst_png)


def _char_config(name):
    """Return (cfg_path_or_None, exclude_tuple, unlit_tuple, fallback_pmx)."""
    cfg_path = os.path.join(HERE, 'characters', name + '.json')
    if not os.path.isfile(cfg_path):
        return None, (), (), None
    d = json.load(open(cfg_path, encoding='utf-8'))
    excl = tuple(sorted(int(x) for x in (d.get('exclude') or [])))
    unlit = tuple(sorted(
        (k, v.get('alpha'), v.get('color'), v.get('glow', 1.0))
        for k, v in (d.get('materials') or {}).items()
        if v.get('alpha') in ('unlit', 'unlit_opaque')
    ))
    pmx = d.get('pmx')
    if pmx and not os.path.isabs(pmx):
        pmx = os.path.normpath(os.path.join(os.path.dirname(cfg_path), pmx))
    return cfg_path, excl, unlit, pmx


def _find_cached_front(pmx_path, has_cfg_overrides):
    """Return an existing Blender *_front.png if a genuine cached render matches."""
    if has_cfg_overrides or not os.path.isdir(RENDERS_CACHE):
        return None
    pdir = os.path.dirname(os.path.abspath(pmx_path))
    if os.path.basename(pdir).lower() != 'pmx':
        return None
    char_dir = os.path.dirname(pdir)
    try:
        rel = os.path.relpath(char_dir, paths.GAME)
    except ValueError:
        return None
    if rel.startswith('..'):
        return None
    key = re.sub(r'[\\/:]+', '__', rel)
    if 'body02' in os.path.basename(pmx_path).lower():
        key += '_body02'
    cand = os.path.join(RENDERS_CACHE, key + '_front.png')
    return cand if os.path.isfile(cand) else None


def build_previews(names=None, force=False, jobs=DEFAULT_JOBS):
    pkgs = charpack.list_packages()
    if names:
        wanted = set(names)
        pkgs = [m for m in pkgs if m['name'] in wanted]

    total = len(pkgs)
    skipped = []
    reused = []
    rendered = []
    failed = []
    todo_groups = {}  # (norm_pmx, excl, unlit) -> {'pmx': ..., 'cfg': ..., 'pkgs': [...]}

    for m in pkgs:
        name = m['name']
        dst = os.path.join(m['dir'], 'preview_blender.png')
        if not force and os.path.isfile(dst):
            skipped.append(name)
            continue
        cfg_path, excl, unlit, cfg_pmx = _char_config(name)
        pmx_path = m.get('pmx') or cfg_pmx
        if not pmx_path or not os.path.isfile(pmx_path):
            failed.append((name, '缺少源 PMX：%s' % (pmx_path or '<空>')))
            continue
        cached = _find_cached_front(pmx_path, bool(excl or unlit))
        if cached:
            try:
                crop_and_save(cached, dst)
                reused.append((name, cached))
            except Exception as e:
                failed.append((name, '裁剪现成图失败：%s' % e))
            continue
        sig = (os.path.normcase(os.path.abspath(pmx_path)), excl, unlit)
        grp = todo_groups.setdefault(sig, {'pmx': os.path.abspath(pmx_path), 'cfg': cfg_path, 'pkgs': []})
        grp['pkgs'].append((name, dst))

    if todo_groups:
        if not os.path.isfile(paths.BLENDER):
            for grp in todo_groups.values():
                for name, _ in grp['pkgs']:
                    failed.append((name, '找不到 Blender：%s' % paths.BLENDER))
        else:
            groups = list(todo_groups.values())
            nproc = max(1, min(jobs, len(groups)))
            tmp = tempfile.mkdtemp(prefix='cf_blender_pv_')
            try:
                procs = []
                for idx, grp in enumerate(groups):
                    grp['prefix'] = os.path.join(tmp, 'job_%03d' % idx)
                for p_i in range(nproc):
                    part = groups[p_i::nproc]
                    lst = os.path.join(tmp, 'list_%d.txt' % p_i)
                    log_path = os.path.join(tmp, 'log_%d.txt' % p_i)
                    with open(lst, 'w', encoding='utf-8') as f:
                        for grp in part:
                            cols = [grp['pmx'], grp['prefix']]
                            if grp['cfg']:
                                cols.append(grp['cfg'])
                            f.write('\t'.join(cols) + '\n')
                    log_f = open(log_path, 'w', encoding='utf-8', errors='replace')
                    flags = 0x08000000 if os.name == 'nt' else 0
                    proc = subprocess.Popen(
                        [paths.BLENDER, '-b', '--factory-startup', '-P', RENDER_PMX, '--', lst, str(RENDER_H)],
                        stdout=log_f, stderr=subprocess.STDOUT, creationflags=flags,
                    )
                    procs.append((proc, log_f, log_path))

                for proc, log_f, _ in procs:
                    proc.wait()
                    log_f.close()

                fail_msgs = {}
                for _, _, log_path in procs:
                    if os.path.isfile(log_path):
                        for line in open(log_path, encoding='utf-8', errors='replace'):
                            if line.startswith('FAILED '):
                                rest = line[7:].strip()
                                fail_msgs[rest.split(' ', 1)[0]] = rest

                for grp in groups:
                    front = grp['prefix'] + '_front.png'
                    if not os.path.isfile(front):
                        reason = fail_msgs.get(grp['pmx'], 'Blender 未生成正面图')
                        for name, _ in grp['pkgs']:
                            failed.append((name, reason))
                        continue
                    for name, dst in grp['pkgs']:
                        try:
                            crop_and_save(front, dst)
                            rendered.append((name, grp['pmx'], grp['cfg']))
                        except Exception as e:
                            failed.append((name, '写入预览失败：%s' % e))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)

    return {
        'total': total,
        'skipped': skipped,
        'reused': reused,
        'rendered': rendered,
        'failed': failed,
    }


def main():
    ap = argparse.ArgumentParser(description='Generate Blender EEVEE front previews for CharForge packages.')
    ap.add_argument('names', nargs='*', help='Optional package names to process (default: all)')
    ap.add_argument('--force', action='store_true', help='Re-render even if preview_blender.png exists')
    ap.add_argument('--jobs', type=int, default=DEFAULT_JOBS, help='Parallel Blender processes (default: 4)')
    args = ap.parse_args()

    res = build_previews(args.names or None, force=args.force, jobs=args.jobs)
    print('人物包总数：%d' % res['total'])
    print('已跳过（已存在）：%d' % len(res['skipped']))
    print('用现成图的数量：%d' % len(res['reused']))
    print('新渲染的数量：%d' % len(res['rendered']))
    print('失败的数量：%d' % len(res['failed']))
    if res['failed']:
        for name, reason in res['failed']:
            print('  FAILED %s: %s' % (name, reason))
        sys.exit(1)


if __name__ == '__main__':
    main()
