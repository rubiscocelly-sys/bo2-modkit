# Stitch <gun>_whitegold_<view>.png from preview subdirs into one labelled sheet per view. ASCII only.
# usage: python contact_sheet.py <out_prefix> <dir>:<gun,gun,...> [<dir>:<guns> ...]
import os, sys
from PIL import Image, ImageDraw, ImageFont
CAMO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PREV = os.path.join(CAMO, 'preview')
TW, TH, COLS = 960, 540, 3
out_prefix = sys.argv[1]
items = []
for spec in sys.argv[2:]:
    d, guns = spec.split(':')
    items += [(d, g) for g in guns.split(',')]
try:
    font = ImageFont.truetype('arial.ttf', 34)
except Exception:
    font = ImageFont.load_default()
for view in ('left34', 'right34'):
    rows = (len(items) + COLS - 1) // COLS
    sheet = Image.new('RGB', (TW * COLS, TH * rows), (10, 10, 12))
    dr = ImageDraw.Draw(sheet)
    for i, (d, g) in enumerate(items):
        p = os.path.join(PREV, d, f'{g}_whitegold_{view}.png')
        x, y = (i % COLS) * TW, (i // COLS) * TH
        if os.path.exists(p):
            sheet.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        dr.text((x + 14, y + 10), g.upper(), fill=(255, 210, 90), font=font)
    op = os.path.join(PREV, f'{out_prefix}_{view}.png')
    sheet.save(op)
    print(op)
