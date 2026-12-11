# Procedural white-marble / white-jade textures for the White-Gold camo A layer (tileable).
# Reuses the noise / vein-walk helpers of the black-gold generator. Needs numpy:
#   <Blender>\5.3\python\bin\python.exe -I marble_white.py <out_dir> [size]
# Writes <name>_col.png, <name>_spc.png (RGB = specular tint, used for the iridescent variant)
# and <name>_vein.png for each candidate, plus _tiles.png (2x2 tiling check).
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "blackgold", "tools"))
from marble import grf, warp, sstep, veins, write_png      # noqa: E402


def blur(f, sigma):
    """Periodic gaussian blur via FFT."""
    n = f.shape[0]
    k = np.fft.fftfreq(n)
    kx, ky = np.meshgrid(k, k)
    return np.fft.ifft2(np.fft.fft2(f) * np.exp(-2 * (np.pi * sigma) ** 2 * (kx * kx + ky * ky))).real


def smoky(v, s, wide=5.0, mid=1.6):
    """Turn crisp vein strokes into diffuse ink: thin core + two soft halos."""
    a = blur(v, mid * s)
    b = blur(v, wide * s)
    return np.clip(0.55 * v + 0.9 * a / max(a.max(), 1e-6) * v.max() * 0.6 + 1.4 * b / max(b.max(), 1e-6) * 0.35, 0, 1)


def wisp(v, s, near=2.6, far=7.5, core=0.12):
    """A wisp of smoke / grey gauze: almost no hard core, two wide soft layers."""
    a = blur(v, near * s); b = blur(v, far * s)
    return np.clip(core * v + 0.55 * a / max(a.max(), 1e-6) + 0.60 * b / max(b.max(), 1e-6), 0, 1)


def ground(n, rng, level, cloud, grain, tint=(1.0, 1.0, 1.0)):
    c = grf(n, rng, 3.2, 1, 8) * 0.65 + grf(n, rng, 2.4, 6, 40) * 0.35
    c = warp(c, grf(n, rng, 3.0, 1, 5) * 18 * n / 512, grf(n, rng, 3.0, 1, 5) * 18 * n / 512)
    g = grf(n, rng, 0.6, 40, None)
    val = level - cloud * np.abs(c) ** 1.3 * 1.2 + grain * g          # clouds only darken: white stays white
    return np.stack([val * t for t in tint], -1), c


def candidate(name, n, seed):
    rng = np.random.default_rng(seed)
    s = n / 512.0
    spc = np.zeros((n, n, 3)) + np.array([52, 52, 54])                 # v1.1: 96 glowed in game on a white base
    if name == "1_snow":            # fine-vein snow white: cool white, faint grey clouds, sparse smoky ink
        b, c = ground(n, rng, 243, 10.0, 1.2, tint=(0.995, 1.0, 1.008))
        v = veins(n, rng, angle=1.15, n_main=2, main_w=0.6, main_i=0.75, branch=0.5, hair=0.45, s=s)
        v = wisp(v, s, near=2.2, far=6.0, core=0.32)                       # user 2026-11-16: lighter + a little wider, "a wisp of smoke"
        col = b + v[..., None] * (np.array([92, 100, 116]) - b) * 0.9      # v1.1: v2 was invisible in game
    elif name == "2_sand":          # warm ivory with sand-coloured clouds, taupe veins
        b, c = ground(n, rng, 242, 5.0, 1.2, tint=(1.0, 0.955, 0.875))        # v1.2: warmer, the game grade hid 0.985/0.955
        sand = sstep(0.2, 1.8, grf(n, rng, 3.2, 1, 6))[..., None] * np.array([-14, -30, -60])
        v = veins(n, rng, angle=1.0, n_main=2, main_w=0.6, main_i=0.7, branch=0.45, hair=0.4, s=s)
        v = smoky(v, s, wide=5.0)
        col = b + sand + v[..., None] * (np.array([186, 178, 166]) - b) * 0.75   # user: lighter / whiter veins
    elif name == "3_pearl":         # mother-of-pearl: pastel iridescent clouds in colour AND specular tint
        b, c = ground(n, rng, 244, 5.0, 1.0)
        ph = grf(n, rng, 3.4, 1, 5) * 1.6 + grf(n, rng, 2.6, 4, 16) * 0.5        # hue phase field
        ph = warp(ph, grf(n, rng, 3.0, 1, 4) * 24 * s, grf(n, rng, 3.0, 1, 4) * 24 * s)
        hue = np.stack([np.cos(ph * 2.2), np.cos(ph * 2.2 + 2.094), np.cos(ph * 2.2 + 4.189)], -1)
        col = b + hue * 13.5 - 5.5                                         # pastel pink / mint / lilac
        spc = np.array([59, 59, 61]) + hue * 30                         # reflections pick up the colour
        v = veins(n, rng, angle=1.2, n_main=2, main_w=0.5, main_i=0.6, branch=0.4, hair=0.35, s=s)
        v = smoky(v, s, wide=5.0)
        col = col + v[..., None] * (np.array([108, 108, 120]) - col) * 0.7
    elif name == "4_calacatta":     # bolder (still sparse) smoky grey veins with a little warm gold in them
        b, c = ground(n, rng, 244, 6.0, 1.2, tint=(1.0, 0.998, 0.992))
        v = veins(n, rng, angle=0.95, n_main=2, main_w=1.5, main_i=0.9, branch=0.5, hair=0.3, s=s)
        core = v.copy()
        v = smoky(v, s, wide=10.0, mid=3.0)
        col = b + v[..., None] * (np.array([104, 106, 112]) - b) * 0.9
        gold = blur(core, 2.2 * s) * sstep(0.3, 1.4, grf(n, rng, 3.0, 1, 6))
        col = col + (gold / max(gold.max(), 1e-6))[..., None] * (np.array([186, 150, 84]) - col) * 0.55
    else:
        raise SystemExit(name)
    col = col * TONE.get(name, 0.91)                    # v1.1: the game adds the specular on top; 237 looked self-lit
    return np.clip(col, 0, 255), np.clip(spc, 0, 255), v


# per-stone brightness. v1.2: direct sunlight washes pale colours out, so the stones that live on
# colour (pearl, sand) get a darker base and much stronger colour; snow stays as accepted.
TONE = {"1_snow": 0.91, "2_sand": 0.87, "3_pearl": 0.855, "4_calacatta": 0.91}
NAMES = ["1_snow", "2_sand", "3_pearl", "4_calacatta"]
SEEDS = {"1_snow": 5101, "2_sand": 5202, "3_pearl": 5303, "4_calacatta": 5404}

if __name__ == "__main__":
    out = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 512
    os.makedirs(out, exist_ok=True)
    tiles = []
    for nm in NAMES:
        col, spc, v = candidate(nm, n, SEEDS[nm])
        write_png(os.path.join(out, nm + "_col.png"), np.round(col))
        write_png(os.path.join(out, nm + "_spc.png"), np.round(spc))
        write_png(os.path.join(out, nm + "_vein.png"), np.round(v * 255))
        g = col.mean(-1)
        print("%-12s mean %.1f  p1 %.1f  p5 %.1f  p95 %.1f  dark(<200) %.2f%%  rgb mean %s"
              % (nm, g.mean(), np.percentile(g, 1), np.percentile(g, 5), np.percentile(g, 95),
                 (g < 200).mean() * 100, np.round(col.reshape(-1, 3).mean(0), 1)))
        tiles.append(np.tile(np.round(col).astype(np.uint8), (2, 2, 1)))
    write_png(os.path.join(out, "_tiles.png"), np.concatenate(tiles, 1))
