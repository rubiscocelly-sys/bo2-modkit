# Read the in-game collision scan (SHPCOL lines that scripts/maps/mp/mp_shipment.gsc colscan()
# writes to games_mp.log) and draw the flagged cells over the minimap render:
#   red    = something solid between z 196 and 266 (a standing player would hit it)
#   yellow = floor found by the down trace is outside 150..205 (roof, crate top or hole)
# usage: py -3.11 -I colscan_report.py [games_mp.log]   -> build/art/colscan.png
import json, os, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(W, "..", "..", "..")))
import paths
LOG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    paths.R5369, "storage", "t6", "mods", "mp_shipment", "games_mp.log")
STEP = 48


def main():
    rows = []
    for ln in open(LOG, encoding="latin-1"):
        i = ln.find("SHPCOL ")
        if i < 0:
            continue
        p = ln[i + 7:].split()
        if len(p) == 4 and p[0].lstrip("-").isdigit():
            rows.append(tuple(int(v) for v in p))
        else:
            print(ln[i:].strip())
    (x0, y0), (x1, y1) = json.load(open(os.path.join(W, "build", "minimap.json")))["corners"]
    im = Image.open(os.path.join(W, "build", "art", "minimap_raw.png")).convert("RGB")
    sz = im.size[0]
    d = ImageDraw.Draw(im, "RGBA")

    def px(x, y):
        return (x - x0) / (x1 - x0) * sz, (y1 - y) / (y1 - y0) * sz
    h = STEP / (x1 - x0) * sz / 2
    nred = 0
    for x, y, fl, hd in rows:
        cx, cy = px(x, y)
        col = (255, 0, 0, 150) if hd < 265 else (255, 220, 0, 110)
        nred += hd < 265
        d.rectangle([cx - h, cy - h, cx + h, cy + h], fill=col)
    out = os.path.join(W, "build", "art", "colscan.png")
    im.save(out)
    print("cells flagged %d (head-height solid %d) -> %s" % (len(rows), nred, out))
    # head-height hits grouped by the height they stop at
    hs = {}
    for x, y, fl, hd in rows:
        if hd < 265:
            hs.setdefault(hd // 10 * 10, []).append((x, y))
    for k in sorted(hs):
        v = hs[k]
        print("  head %3d..%3d: %4d cells, x %d..%d y %d..%d" % (
            k, k + 9, len(v), min(a for a, b in v), max(a for a, b in v), min(b for a, b in v), max(b for a, b in v)))


if __name__ == "__main__":
    main()
