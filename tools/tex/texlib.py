"""Helpers for the tileable texture library: periodic noise, periodic patterns, seam removal, map derivation.

Everything works on float32 arrays in 0..1, size S x S, and is periodic (wraps) by construction.
Needs numpy, scipy, pillow (see tools/tex/README.md for the venv).
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image


# ---------------------------------------------------------------- basics
def grid(S, T):
    """Pixel-centre coordinates in metres for a tile T metres wide."""
    a = (np.arange(S, dtype=np.float32) + 0.5) * (T / S)
    return np.meshgrid(a, a)  # X, Y (Y down)


def blur(a, sigma):
    return ndi.gaussian_filter(a, sigma, mode="wrap") if sigma > 0 else a


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def norm01(a, lo=1, hi=99):
    p0, p1 = np.percentile(a, [lo, hi])
    return np.clip((a - p0) / max(p1 - p0, 1e-6), 0, 1)


def fbm(S, seed, beta=2.0, lo=1, hi=None, ax=1.0, ay=1.0):
    """Periodic spectral noise, zero mean, unit std. beta: spectral slope (0 white, 2 cloudy, 3 smooth).
    lo/hi: band in cycles per tile. ax/ay > 1 squeeze that axis' frequencies (stretch features along it)."""
    rng = np.random.default_rng(seed)
    fx = np.fft.fftfreq(S) * S
    FX, FY = np.meshgrid(fx, fx)
    f = np.sqrt((FX * ax) ** 2 + (FY * ay) ** 2)
    amp = np.where(f > 0, np.maximum(f, 1e-6) ** (-beta / 2), 0)
    amp[f < lo] = 0
    if hi:
        amp *= np.exp(-(f / hi) ** 4)
    spec = amp * np.exp(2j * np.pi * rng.random((S, S)))
    n = np.fft.ifft2(spec).real
    n -= n.mean()
    return (n / (n.std() + 1e-9)).astype(np.float32)


_HT = {}


def hashf(ids, seed):
    """Deterministic 0..1 value per integer id (random table lookup, so neighbours are uncorrelated)."""
    if seed not in _HT:
        _HT[seed] = np.random.default_rng(7000 + seed).random(1 << 16).astype(np.float32)
    i = ids.astype(np.int64)
    return _HT[seed][((i * 40503) ^ (i >> 7) * 9973 ^ (i * i * 31)) & 0xFFFF]


def sample(tex, X, Y, T, ox=0.0, oy=0.0, scale=1.0):
    """Sample a periodic S x S texture covering T metres at metre coords (X+ox, Y+oy)*scale, wrapping."""
    S = tex.shape[0]
    ix = np.floor(((X + ox) * scale) * (S / T)).astype(np.int64) % S
    iy = np.floor(((Y + oy) * scale) * (S / T)).astype(np.int64) % S
    return tex[iy, ix]


def warp(X, Y, T, seed, amp, freq=3):
    """Hand-drawn wobble: displace coordinates by periodic low-frequency noise (amp in metres)."""
    S = X.shape[0]
    return (X + amp * fbm(S, seed, 3.0, 1, freq * 3)) % T, (Y + amp * fbm(S, seed + 1, 3.0, 1, freq * 3)) % T


# ---------------------------------------------------------------- patterns
def courses(X, Y, T, rows, cuts_fn):
    """Coursed blocks. rows: list of row heights summing to T. cuts_fn(r) -> sorted x cut positions in [0,T).
    Returns dict: id, d (metres to nearest block edge), u, v (0..1 in block), row, bw, bh."""
    yb = np.concatenate([[0], np.cumsum(rows)])
    r = np.clip(np.searchsorted(yb, Y, "right") - 1, 0, len(rows) - 1)
    o = {k: np.zeros(X.shape, np.float32) for k in ("d", "u", "v", "bw", "bh", "dx", "dy")}
    ids = np.zeros(X.shape, np.int64)
    for k in range(len(rows)):
        m = r == k
        if not m.any():
            continue
        c = np.sort(np.asarray(cuts_fn(k), dtype=np.float64) % T)
        x = X[m]
        i = np.searchsorted(c, x, "right") - 1  # -1 means the wrapping block
        left = np.where(i < 0, c[-1] - T, c[np.clip(i, 0, len(c) - 1)])
        j = i + 1
        right = np.where(j >= len(c), c[0] + T, c[np.clip(j, 0, len(c) - 1)])
        bw = right - left
        u = (x - left) / bw
        v = (Y[m] - yb[k]) / rows[k]
        dx = np.minimum(u, 1 - u) * bw
        dy = np.minimum(v, 1 - v) * rows[k]
        o["u"][m], o["v"][m], o["bw"][m], o["bh"][m] = u, v, bw, rows[k]
        o["dx"][m], o["dy"][m], o["d"][m] = dx, dy, np.minimum(dx, dy)
        ids[m] = k * 1000 + (i % len(c))
    o["id"], o["row"] = ids, r
    return o


def voronoi(X, Y, T, pts):
    """Periodic Voronoi cells. pts: (n,2) metres in [0,T). Returns id, d (metres to the cell border), and
    r (distance to the cell's own point)."""
    n = len(pts)
    rep = np.concatenate([pts + np.array([i * T, j * T]) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    q = np.stack([X.ravel(), Y.ravel()], 1)
    dist, idx = cKDTree(rep).query(q, k=2)
    p1, p2 = rep[idx[:, 0]], rep[idx[:, 1]]
    e = p2 - p1
    d = np.abs(((q - (p1 + p2) / 2) * e).sum(1)) / (np.linalg.norm(e, axis=1) + 1e-9)
    sh = X.shape
    return {"id": (idx[:, 0] % n).reshape(sh), "d": d.reshape(sh).astype(np.float32),
            "r": dist[:, 0].reshape(sh).astype(np.float32)}


def relax(pts, T, it=2, seed=0):
    """Lloyd relaxation on a torus (evens out cell sizes)."""
    rng = np.random.default_rng(seed)
    for _ in range(it):
        q = rng.random((60000, 2)) * T
        rep = np.concatenate([pts + np.array([i * T, j * T]) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        idx = cKDTree(rep).query(q)[1]
        base = idx % len(pts)
        off = q - rep[idx]  # offset from the owning (replicated) point
        acc = np.zeros_like(pts)
        cnt = np.zeros(len(pts))
        np.add.at(acc, base, off)
        np.add.at(cnt, base, 1)
        pts = (pts + acc / np.maximum(cnt, 1)[:, None]) % T
    return pts


# ---------------------------------------------------------------- generated sources -> seamless
def load_square(path, n):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    s = int(min(w, h) * 0.94)  # trim the outer 3 % (models often darken or frame the border)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    if n:
        im = im.resize((n, n), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255.0


def flatten_light(rgb, sigma):
    """Remove baked large-scale lighting: divide by the heavily blurred luminance."""
    lum = rgb.mean(2)
    low = ndi.gaussian_filter(lum, sigma, mode="reflect")
    return np.clip(rgb * (low.mean() / np.maximum(low, 1e-3))[..., None], 0, 1)


def _seam_cost(img, ov, joint_bias):
    N = img.shape[1] - ov
    A, B = img[:, :ov], img[:, N:]
    cost = ((A - B) ** 2).sum(2)
    if joint_bias:  # prefer running the seam along dark joints
        cost = cost + joint_bias * np.minimum(A.mean(2), B.mean(2)) ** 2
    return ndi.gaussian_filter(cost, 1.0), A, B


def _dp(c):
    acc = c.copy()
    for y in range(1, acc.shape[0]):
        p = acc[y - 1]
        m = np.minimum(p, np.minimum(np.roll(p, 1), np.roll(p, -1)))
        m[0], m[-1] = min(p[0], p[1]), min(p[-1], p[-2])
        acc[y] += m
    return acc


def _cut_x(img, ov, joint_bias=0.0, feather=1.5):
    """Make periodic in x by laying the right `ov` columns over the left `ov` columns along a minimum-error
    seam (image quilting). img: H x (N+ov) x C -> H x N x C. The seam is searched on a vertically tiled cost so
    it closes on itself."""
    H, W, _ = img.shape
    N = W - ov
    cost, A, B = _seam_cost(img, ov, joint_bias)
    acc = _dp(np.concatenate([cost] * 3, 0))
    path = np.zeros(acc.shape[0], int)
    path[-1] = acc[-1].argmin()
    for y in range(acc.shape[0] - 2, -1, -1):
        x = path[y + 1]
        lo, hi = max(x - 1, 0), min(x + 2, ov)
        path[y] = lo + acc[y, lo:hi].argmin()
    path = path[H:2 * H]
    m = (np.arange(ov)[None, :] < path[:, None]).astype(np.float32)  # 1 -> take B (left of the seam)
    m = ndi.gaussian_filter(m, feather, mode="nearest")
    m[:, 0], m[:, -1] = 1, 0
    out = img[:, :N].copy()
    out[:, :ov] = B * m[..., None] + A * (1 - m[..., None])
    return out


def _best_cut_x(img, lo=0.78, hi=0.93, joint_bias=0.0):
    """Try every period between lo and hi of the width and keep the one whose seam costs least."""
    H, W, _ = img.shape
    small = img[::2, ::2]
    best = None
    for P in range(int(lo * W) // 2, int(hi * W) // 2, 2):
        ov = small.shape[1] - P
        cost = _seam_cost(small, ov, joint_bias)[0]
        e = _dp(cost)[-1].min() / small.shape[0]
        if best is None or e < best[0]:
            best = (e, P * 2)
    return _cut_x(img, W - best[1], joint_bias), best


def make_seamless(rgb, S, joint_bias=0.0, fade_y=False):
    """Any square painting -> S x S, periodic in both axes: minimum-error seams at the best-matching period
    per axis, then a wrap-aware resample."""
    a, bx = _best_cut_x(rgb, joint_bias=joint_bias)
    if fade_y:  # lines running along y (wood grain): a wide cross-fade hides better than a cut across them
        H = a.shape[0]
        ov = H // 4
        w = smooth(0, 1, np.arange(ov) / (ov - 1))[:, None, None]
        b = a[:H - ov].copy()
        b[:ov] = a[H - ov:] * (1 - w) + a[:ov] * w
        by = (0, H - ov)
    else:
        b, by = _best_cut_x(a.transpose(1, 0, 2), joint_bias=joint_bias)
        b = b.transpose(1, 0, 2)
    z = ndi.zoom(b, (S / b.shape[0], S / b.shape[1], 1), order=3, mode="grid-wrap", grid_mode=True)
    return np.clip(z, 0, 1).astype(np.float32), (bx[1], by[1])


def blend_seamless(rgb, seed=0, band=0.18):
    """Alternative for unstructured sources: cross-fade with the half-offset copy through a noisy mask."""
    N = rgb.shape[0]
    t = np.abs(np.arange(N) / N - 0.5) * 2  # 0 centre .. 1 edge

    def mask(axis, sd):
        n = fbm(N, sd, 2.0, 2, 24) * 0.12
        tt = t[None, :] if axis == 1 else t[:, None]
        return smooth(1 - band * 2, 1 - band * 0.3, tt + n * smooth(0.3, 0.6, tt) * (1 - smooth(0.93, 1, tt)))

    mx = mask(1, seed)[..., None]
    a = rgb * (1 - mx) + np.roll(rgb, N // 2, 1) * mx
    my = mask(0, seed + 1)[..., None]
    return a * (1 - my) + np.roll(a, N // 2, 0) * my


def seam_score(a):
    """Mean absolute step across the wrap edges relative to the mean interior step (about 1 = seamless)."""
    g = a if a.ndim == 2 else a.mean(2)
    ix = np.abs(np.diff(g, axis=1)).mean()
    iy = np.abs(np.diff(g, axis=0)).mean()
    return float(np.abs(g[:, 0] - g[:, -1]).mean() / ix), float(np.abs(g[0] - g[-1]).mean() / iy)


# ---------------------------------------------------------------- map derivation
def desat(rgb, keep=0.2):
    """Near-neutral albedo: keep only a fraction of the chroma."""
    lum = (rgb * np.array([0.299, 0.587, 0.114], np.float32)).sum(2, keepdims=True)
    return lum + (rgb - lum) * keep


def lum_of(rgb):
    return (rgb * np.array([0.299, 0.587, 0.114], np.float32)).sum(2)


def height_from_lum(lum, low=48, fine=0.8):
    """Painted textures: dark = recessed. Band-pass the luminance (drop broad tone, drop pixel noise)."""
    h = blur(lum, fine) - blur(lum, low)
    return norm01(h, 0.5, 99.5)


def normal_from_height(h, T, relief_m, strength=1.0):
    """Tangent-space normal, OpenGL convention (+Y up, as three.js expects). h 0..1 spans relief_m metres."""
    S = h.shape[0]
    px = T / S
    hm = h * relief_m * strength
    dx = (np.roll(hm, -1, 1) - np.roll(hm, 1, 1)) / (2 * px)
    dy = (np.roll(hm, -1, 0) - np.roll(hm, 1, 0)) / (2 * px)  # image y is down
    n = np.stack([-dx, dy, np.ones_like(hm)], 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def ao_from_height(h, T, relief_m, radius_m=0.04, k=1.0):
    """Cavity occlusion: how far a texel sits below its neighbourhood."""
    S = h.shape[0]
    s = max(radius_m * S / T, 1.0)
    cav = np.maximum(blur(h, s) - h, 0) + 0.5 * np.maximum(blur(h, s * 3) - h, 0)
    return np.clip(1 - k * cav * (relief_m / radius_m) * 2.5, 0.25, 1)


def down(a, f):
    """Box downsample by integer factor f."""
    if f == 1:
        return a
    S = a.shape[0] // f
    return a.reshape(S, f, S, f, *a.shape[2:]).mean((1, 3))


def to_u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
