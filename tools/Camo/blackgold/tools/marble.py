# Procedural black-marble / black-jade textures for the Black-Gold camo A layer.
# Tileable (everything is built from periodic FFT noise).  Needs numpy -> run with Blender's python:
#   <Blender>\5.3\python\bin\python.exe -I marble.py <out_dir> [size]
# Writes <name>_col.png (sRGB colour), <name>_vein.png (vein mask, grey) for each candidate.
import os, struct, sys, zlib
import numpy as np


def write_png(path, arr):
    arr = np.asarray(arr, dtype=np.uint8)
    if arr.ndim == 2:
        arr = arr[:, :, None]
    h, w, c = arr.shape
    ct = {1: 0, 3: 2, 4: 6}[c]
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ct, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def grf(n, rng, beta, lo=1.0, hi=None, aniso=1.0, angle=0.0):
    """Periodic gaussian random field, power spectrum ~ k^-beta, band [lo, hi] cycles per tile.
    aniso > 1 stretches features along `angle` (radians)."""
    fx = np.fft.fftfreq(n) * n
    kx, ky = np.meshgrid(fx, fx)
    ca, sa = np.cos(angle), np.sin(angle)
    ku = kx * ca + ky * sa            # along the stretch direction
    kv = -kx * sa + ky * ca
    k = np.sqrt((ku * aniso) ** 2 + kv ** 2)
    amp = np.zeros_like(k)
    m = k >= lo
    if hi:
        m &= k <= hi
    amp[m] = k[m] ** (-beta / 2.0)
    spec = amp * np.exp(2j * np.pi * rng.random((n, n)))
    f = np.fft.ifft2(spec).real
    return f / f.std()


def warp(f, dx, dy):
    """Sample periodic field f at (x+dx, y+dy), bilinear."""
    n = f.shape[0]
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    x = (x + dx) % n; y = (y + dy) % n
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    tx = x - x0; ty = y - y0
    x1 = (x0 + 1) % n; y1 = (y0 + 1) % n
    return (f[y0, x0] * (1 - tx) * (1 - ty) + f[y0, x1] * tx * (1 - ty)
            + f[y1, x0] * (1 - tx) * ty + f[y1, x1] * tx * ty)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lines(f, width):
    """Anti-aliased zero-contour lines of f, `width` = half width in pixels (array or scalar)."""
    gy, gx = np.gradient(f)
    gy = (np.roll(f, -1, 0) - np.roll(f, 1, 0)) / 2.0
    gx = (np.roll(f, -1, 1) - np.roll(f, 1, 1)) / 2.0
    d = np.abs(f) / (np.sqrt(gx * gx + gy * gy) + 1e-6)     # ~ distance to the contour in px
    return 1.0 - sstep(width - 0.6, width + 0.6, d)


def stroke(canvas, pts, wid, inten):
    """Rasterise a polyline (periodic canvas). pts (k,2) px, wid = half widths, inten 0..1."""
    n = canvas.shape[0]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        pad = max(wid[i], wid[i + 1]) + 2
        xs = np.arange(int(np.floor(min(x0, x1) - pad)), int(np.ceil(max(x0, x1) + pad)) + 1)
        ys = np.arange(int(np.floor(min(y0, y1) - pad)), int(np.ceil(max(y0, y1) + pad)) + 1)
        X, Y = np.meshgrid(xs.astype(float), ys.astype(float))
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy + 1e-9
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
        d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy))
        w = wid[i] + (wid[i + 1] - wid[i]) * t
        a = np.clip(w - d + 0.5, 0, 1) * np.minimum(1.0, w / 0.5) * (inten[i] + (inten[i + 1] - inten[i]) * t)
        idx = np.ix_(ys % n, xs % n)
        canvas[idx] = np.maximum(canvas[idx], a)


def smooth1d(rng, k, corr):
    """Smooth random sequence of length k, roughly unit variance, correlation length corr steps."""
    r = rng.standard_normal(k + 6 * corr)
    ker = np.exp(-0.5 * (np.arange(-3 * corr, 3 * corr + 1) / corr) ** 2)
    o = np.convolve(r, ker / np.sqrt((ker ** 2).sum()), mode="same")
    return o[3 * corr:3 * corr + k]


def walk(rng, start, angle, length, step, wander, kink):
    """Vein path: heading does a mean-reverting wander around `angle`, plus rare sharp kinks."""
    k = max(3, int(length / step))
    dev = smooth1d(rng, k, 9) * wander
    kinks = (rng.random(k) < kink) * rng.normal(0, 0.55, k)
    dev = dev + np.cumsum(kinks) * np.exp(-np.arange(k) * 0.0)
    dev = dev - np.linspace(0, dev[-1] * 0.6, k)          # do not drift away for ever
    dev += rng.normal(0, 0.10, k)                         # fracture-like jitter
    a = angle + dev
    pts = np.zeros((k + 1, 2)); pts[0] = start
    pts[1:, 0] = start[0] + np.cumsum(np.cos(a)) * step
    pts[1:, 1] = start[1] + np.cumsum(np.sin(a)) * step
    return pts, a


def veins(n, rng, angle, n_main=3, main_w=1.0, main_i=1.0, branch=0.5, hair=0.5, s=1.0):
    """Explicit vein network: long main veins, tapering branches, faint hairline crackle."""
    cv = np.zeros((n, n))
    step = 5.0 * s
    anchors = []
    for m in range(n_main):
        start = np.array([rng.random() * n, rng.random() * n])
        L = n * rng.uniform(0.9, 1.5)
        pts, a = walk(rng, start, angle + rng.normal(0, 0.12), L, step, 0.22, 0.03)
        k = len(pts)
        w = main_w * s * np.clip(0.9 + 0.55 * smooth1d(rng, k, 6), 0.3, 2.4)
        swell = np.clip(smooth1d(rng, k, 3) - 1.5, 0, None)           # short white pools
        w = w + swell * 2.4 * s
        inten = main_i * np.clip(0.72 + 0.35 * smooth1d(rng, k, 14), 0.18, 1.0)
        end = np.minimum(np.arange(k), np.arange(k)[::-1]) / 10.0     # taper both ends
        w = w * np.clip(end, 0.15, 1); inten = inten * np.clip(end + 0.3, 0, 1)
        stroke(cv, pts, w, inten)
        for i in range(4, k - 4):
            anchors.append((pts[i], a[min(i, len(a) - 1)]))
            if rng.random() < branch * 0.11:                          # branch veins
                sgn = rng.choice([-1, 1])
                bp, ba = walk(rng, pts[i], a[i] + sgn * rng.uniform(0.3, 0.9),
                              n * rng.uniform(0.10, 0.38), step, 0.30, 0.05)
                bk = len(bp)
                bw = w[i] * np.linspace(0.75, 0.12, bk)
                bi = inten[i] * np.linspace(0.85, 0.25, bk)
                stroke(cv, bp, bw, bi)
                for j in range(2, bk - 2):
                    anchors.append((bp[j], ba[min(j, len(ba) - 1)]))
    if hair > 0 and anchors:
        nh = int(26 * hair * n_main)
        for _ in range(nh):                                           # hairlines hanging off the veins
            p, a0 = anchors[rng.integers(len(anchors))]
            hp, _ = walk(rng, p + rng.normal(0, 3 * s, 2), a0 + rng.choice([-1, 1]) * rng.uniform(0.4, 1.4),
                         n * rng.uniform(0.04, 0.20), step * 0.7, 0.45, 0.10)
            hk = len(hp)
            stroke(cv, hp, np.full(hk, 0.32 * s) * np.linspace(1, 0.5, hk),
                   np.linspace(rng.uniform(0.25, 0.6), 0.08, hk))
        for _ in range(int(5 * hair * n_main)):                       # a few free crackle clusters
            c = np.array([rng.random() * n, rng.random() * n])
            for _ in range(rng.integers(3, 7)):
                hp, _ = walk(rng, c + rng.normal(0, 14 * s, 2), rng.uniform(0, 6.28),
                             n * rng.uniform(0.03, 0.10), step * 0.6, 0.6, 0.15)
                hk = len(hp)
                stroke(cv, hp, np.full(hk, 0.28 * s), np.linspace(rng.uniform(0.12, 0.3), 0.05, hk))
    return np.clip(cv, 0, 1)


def base_stone(n, rng, level, cloud, grain, tint=(1.0, 1.0, 1.03)):
    """Charcoal ground: low-frequency clouds + fine grain. Values are sRGB 0..255 floats."""
    c = grf(n, rng, 3.0, 1, 10) * 0.7 + grf(n, rng, 2.2, 8, 60) * 0.3
    g = grf(n, rng, 0.6, 40, None)
    val = level + cloud * c + grain * g
    return np.stack([val * t for t in tint], -1)


def candidate(name, n, seed):
    rng = np.random.default_rng(seed)
    s = n / 512.0
    if name == "1_marquina":          # Nero Marquina: charcoal, sparse long white veins + hairlines
        b = base_stone(n, rng, 25, 5.0, 1.6)
        v = veins(n, rng, angle=1.12, n_main=3, main_w=0.78, branch=0.6, hair=0.55, s=s)
        col = b + v[..., None] * (np.array([226, 226, 222]) - b)
    elif name == "2_inkjade":         # ink jade: deeper, cooler, only a few hairlines, soft clouds
        b = base_stone(n, rng, 17, 4.0, 0.8, tint=(0.96, 1.02, 1.06))
        v = veins(n, rng, angle=0.95, n_main=2, main_w=0.5, main_i=0.8, branch=0.35, hair=0.3, s=s)
        mist = sstep(0.9, 2.4, grf(n, rng, 3.2, 1, 5))[..., None] * np.array([9, 11, 12])
        col = b + mist + v[..., None] * (np.array([205, 212, 214]) - b) * 0.9
    elif name == "3_granite":         # charcoal granite: crystalline speckle, very few veins
        b = base_stone(n, rng, 30, 3.5, 1.2)
        cell = grf(n, rng, 0.9, 18, 110)
        cell2 = grf(n, rng, 1.2, 50, None)
        speck = 9.0 * cell + sstep(1.9, 2.7, cell2) * 46          # grains + rare mica flecks
        b = b + speck[..., None] * np.array([1.0, 1.0, 1.04])
        v = veins(n, rng, angle=1.2, n_main=1, main_w=0.7, main_i=0.85, branch=0.3, hair=0.0, s=s)
        col = b + v[..., None] * (np.array([214, 214, 212]) - b) * 0.85
    elif name == "4_goldvein":        # Portoro: black with gold veins, a few white hairlines
        b = base_stone(n, rng, 22, 4.5, 1.4)
        v = veins(n, rng, angle=1.1, n_main=3, main_w=0.85, branch=0.55, hair=0.0, s=s)
        col = b + v[..., None] * (np.array([206, 158, 64]) - b)
        w = veins(n, rng, angle=0.4, n_main=1, main_w=0.35, main_i=0.5, branch=0.4, hair=0.5, s=s)
        col = col + w[..., None] * (np.array([214, 214, 210]) - col)
        v = np.maximum(v, w)
    else:
        raise SystemExit(name)
    return np.clip(col, 0, 255), v


NAMES = ["1_marquina", "2_inkjade", "3_granite", "4_goldvein"]
SEEDS = {"1_marquina": 1116, "2_inkjade": 2207, "3_granite": 3303, "4_goldvein": 4411}

if __name__ == "__main__":
    out = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 512
    os.makedirs(out, exist_ok=True)
    for nm in NAMES:
        col, v = candidate(nm, n, SEEDS[nm])
        write_png(os.path.join(out, nm + "_col.png"), np.round(col))
        write_png(os.path.join(out, nm + "_vein.png"), np.round(v * 255))
        g = col.mean(-1)
        print("%-12s mean %.1f  p5 %.1f  p95 %.1f  vein>0.5 %.2f%%  vein>0.1 %.2f%%"
              % (nm, g.mean(), np.percentile(g, 5), np.percentile(g, 95),
                 (v > 0.5).mean() * 100, (v > 0.1).mean() * 100))
    # 2x2 tiling contact sheet to check seams and pattern density
    tiles = [np.tile(np.round(candidate(nm, n, SEEDS[nm])[0]).astype(np.uint8), (2, 2, 1)) for nm in NAMES]
    write_png(os.path.join(out, "_tiles.png"), np.concatenate(tiles, 1))
