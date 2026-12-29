"""Views of each economy from orbit, drawn from NASA's Blue Marble mosaic (July 2004, about 500 m per pixel, public domain).

They are projections of a cloud-free satellite mosaic, not photographs taken at one moment, and the site says so.
usage: render_views.py WORKDIR OUTDIR [CODE ...]   WORKDIR holds src/day*.npy and borders.json (see README.md here)
"""
import json, sys
from pathlib import Path
import cv2, numpy as np
SS = 1.25
work, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
LV = {k: np.load(work / f"src/day{'' if k == 1 else k}.npy", mmap_mode="r") for k in (1, 2, 4, 8)}
B = json.loads((work / "borders.json").read_text()); rad = np.radians
NIGHT = lambda: cv2.GaussianBlur(cv2.cvtColor(cv2.imread(str(work / 'src/BlackMarble_2016_3km.jpg')), cv2.COLOR_BGR2RGB), (0, 0), .9)
HALF = rad(20)  # half of the vertical field of view


def xyz(lon, lat): lon, lat = rad(np.asarray(lon, float)), rad(np.asarray(lat, float)); return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)


def ring_area(r):
    p = np.asarray(r, float); lon = np.unwrap(p[:, 0], period=360); return abs(np.sum((lon - np.roll(lon, 1)) * np.sin(rad((p[:, 1] + np.roll(p[:, 1], 1)) / 2)))) * 57.3


def main_part(polys):
    """Largest landmass plus everything near it, so distant dependencies do not push the camera away."""
    P = sorted(((ring_area(p[0]), xyz(*np.asarray(p[0], float).T)) for p in polys), key=lambda t: -t[0]); big = P[0][1]; c = big.mean(0); c /= np.linalg.norm(c)
    reach = max(np.arccos(np.clip(big @ c, -1, 1)).max() * 1.9, rad(4)); keep = [q for a, q in P if np.arccos(np.clip(q.mean(0) @ c / np.linalg.norm(q.mean(0)), -1, 1)) < reach and (a > P[0][0] * .004 or len(P) < 40)]
    v = np.concatenate(keep); lo = (v.max(0) + v.min(0)) / 2; return v, lo / np.linalg.norm(lo)


def camera(t, h, cx, cy=.52, py=.5):
    """Height h (Earth radii), looking north past target t, horizon near the top edge."""
    dip = np.arccos(1 / (1 + h)); below = HALF * .78; pitch = min(dip + below, rad(88))  # centre ray below the local horizontal
    ta = pitch + np.arctan((cy - .5) * 2 * np.tan(HALF)); s = (1 + h) * np.cos(ta); s = min(s, .9999)  # angle at the target from the sine rule
    arc = np.arccos(s) * 0 + (np.pi / 2 - ta) ; g = np.pi - np.arcsin(np.clip((1 + h) * np.sin(np.pi / 2 - ta), -1, 1)); arc = np.pi - (np.pi / 2 - ta) - g
    north = np.array([0, 0, 1.]) - t * t[2]; north /= max(np.linalg.norm(north), 1e-9); up = t * np.cos(arc) - north * np.sin(arc); pos = up * (1 + h); nn = north * np.cos(arc) + t * np.sin(arc)
    f = nn * np.cos(pitch) - up * np.sin(pitch); u = nn * np.sin(pitch) + up * np.cos(pitch); r = np.cross(f, u); return pos, f, u, r, (cx, py)


def project(v, cam, w, h):
    pos, f, u, r, (cx, py) = cam; d = v - pos; z = d @ f; k = h / 2 / np.tan(HALF); vis = (v @ pos) > 1; return np.stack([cx * w + (d @ r) / z * k, py * h - (d @ u) / z * k], -1), vis & (z > 0)


def fit(v, t, cx, aspect, fw=.46, fh=.56, cy=.52):
    lo, hi = np.log(.075), np.log(3.2)
    for _ in range(26):
        m = (lo + hi) / 2; q, vis = project(v, camera(t, np.exp(m), cx, cy), aspect, 1.); q = q[vis]
        big = len(q) < len(v) * .97 or max(np.ptp(q[:, 0]) / (fw * aspect), np.ptp(q[:, 1]) / fh) > 1
        lo, hi = (m, hi) if big else (lo, m)
    return np.exp(hi)


def sample(lon, lat, foot, night=False):
    if night:
        a = NIGHT(); u = ((lon + np.pi) / (2 * np.pi) * a.shape[1] - .5).astype(np.float32); v = ((np.pi / 2 - lat) / np.pi * a.shape[0] - .5).astype(np.float32)
        return np.concatenate([cv2.remap(a, u[i:i + 30000, None], v[i:i + 30000, None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0] for i in range(0, len(u), 30000)]).astype(np.float32) / 255
    out = np.zeros(lon.shape + (3,), np.float32); lv = np.clip(np.round(np.log2(np.maximum(foot, 1e-9) / (2 * np.pi / 86400))), 0, 3).astype(int)
    for i, k in enumerate((1, 2, 4, 8)):
        s = lv == i
        if not s.any(): continue
        a = LV[k]; hh, ww = a.shape[:2]; x = (lon[s] + np.pi) / (2 * np.pi) * ww - .5; y = (np.pi / 2 - lat[s]) / np.pi * hh - .5; x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = (x - x0)[:, None].astype(np.float32); fy = (y - y0)[:, None].astype(np.float32); acc = 0
        y0, y1 = np.clip(y0, 0, hh - 1), np.clip(y0 + 1, 0, hh - 1); lx, ly = x0.min(), y0.min()
        if x0.max() - lx < ww // 2 and lx >= 0 and x0.max() + 1 < ww: a = np.asarray(a[ly:y1.max() + 1, lx:x0.max() + 2]); y0, y1, x0 = y0 - ly, y1 - ly, x0 - lx; x1 = x0 + 1
        else: x1 = (x0 + 1) % ww; x0 = x0 % ww
        out[s] = (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy
    return out / 255


def smooth(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def render(codes, name, whole=False, cx=.67, at=None, night=False, tall=False):
    W, H = (1200, 1800) if tall else (1920, 1080); cx = .5 if tall else cx; cy = .4 if tall else .52
    polys = [p for c in codes for p in B.get(c, [])]; w, h = int(W * SS), int(H * SS)
    if whole: v = xyz(*np.asarray([at or [20, 10]], float).T) if at or not polys else np.concatenate([xyz(*np.asarray(p[0], float).T) for p in polys]); t = v.mean(0); t /= np.linalg.norm(t); t = xyz(np.degrees(np.arctan2(t[1], t[0])), np.clip(np.degrees(np.arcsin(t[2])), -25, 32)); hgt = 2.6
    else: v, t = main_part(polys); hgt = fit(v, t, cx, W / H, *((.8, .36, cy) if tall else ()))
    cam = camera(t, hgt, cx, cy) if not whole else globe(t, cx, tall); pos, f, u, r, (_, py) = cam; k = h / 2 / np.tan(HALF)
    X, Y = np.meshgrid((np.arange(w) + .5 - cx * w) / k, (py * h - np.arange(h) - .5) / k); d = f + X[..., None] * r + Y[..., None] * u; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    b = d @ pos; c = pos @ pos - 1; disc = b * b - c; hit = disc > 0; dist = np.where(hit, -b - np.sqrt(np.maximum(disc, 0)), 0); P = pos + d * dist[..., None]
    img = np.zeros((h, w, 3), np.float32); n = P[hit]; mu = -np.einsum('ij,ij->i', n, d[hit]); lat = np.arcsin(np.clip(n[:, 2], -1, 1)); lon = np.arctan2(n[:, 1], n[:, 0]); foot = dist[hit] / k / np.sqrt(np.maximum(mu, .05))
    col = sample(lon, lat, foot, night)
    if night: gl = smooth(.3, .8, col[:, 0] - .25 * col[:, 2])[:, None]; col = col @ np.array([.3, .5, .2], np.float32); col = np.power(col, .9)[:, None] * np.array([.62, .74, 1.], np.float32) * .8 + gl * np.array([1.9, 1.55, 1.05], np.float32)
    g = col @ np.array([.3, .59, .11], np.float32); water = smooth(.02, .1, col[:, 2] - col[:, 0]) * (not night); col = g[:, None] + (col - g[:, None]) * (1 - .3 * water[:, None]); col = np.power(np.clip(col, 0, 1), 1.06) * (1.14 - .42 * water[:, None])
    mask = np.zeros((h, w), np.uint8); line = np.zeros((h, w), np.uint8)
    for p in polys:
        for j, ring in enumerate(p):
            q = xyz(*np.asarray(ring, float).T); q, vis = project(q, cam, w, h)
            if not vis.any(): continue
            q = np.clip(q[vis], -3 * w, 4 * w); one = np.zeros_like(mask) if j else mask; pts = np.round(q * 16).astype(np.int32)
            if vis.sum() > 2: cv2.fillPoly(one, [pts], 255, cv2.LINE_AA, 4)
            if j: mask[one > 127] = 0
            cv2.polylines(line, [pts], bool(vis.all()), 255, 1 if len(polys) > 12 or whole else 2, cv2.LINE_AA, 4)
    if not whole and (mask > 127).mean() < .004: line = cv2.dilate(line, np.ones((2, 2), np.uint8))
    soft = cv2.GaussianBlur(mask, (0, 0), 1.2)[hit][:, None] / 255.; sun = r * -.55 + u * .35 - f * .75; sun /= np.linalg.norm(sun); lit = np.ones(len(n)) if night else .3 + .85 * smooth(-.15, .85, n @ sun)
    col *= lit[:, None]; col = col * (.5 + .62 * soft if polys else 1.); haze = (np.power(1 - np.clip(mu, 0, 1), 3.2) * .62)[:, None]; col = col * (1 - haze) + np.array([.23, .47, .92], np.float32) * haze * lit[:, None] * 1.1; img[hit] = col
    near = np.sqrt(np.maximum(pos @ pos - b * b, 0)); out_ = np.where((~hit) & (b < 0), near - 1, 9); rim = np.exp(-out_ / (.0042 + .004 * hgt)); img += rim[..., None] * np.array([.2, .46, 1.], np.float32) * .78 * (~hit)[..., None]
    L = (line.astype(np.float32) / 255 * (.45 if whole else .72))[..., None]; img = img * (1 - L) + L * np.array([.95, .97, 1.], np.float32)
    if not whole:
        q, _ = project(v, cam, w, h); s = np.ptp(q, 0).max()
        if s < 84 * SS: c = tuple(int(z) for z in (q.max(0) + q.min(0)) / 2 * 16); cv2.circle(img, c, int(58 * SS * (1.25 if tall else 1) * 16), (.95, .97, 1.), 2, cv2.LINE_AA, 4)
    img = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(img, (0, 0), 1.0); img = np.clip(img + (img - a) * .45, 0, 1); im = (img[..., ::-1] * 255 + .5).astype(np.uint8)
    cv2.imwrite(str(out / f"{name}{'-p' if tall else ''}.webp"), im, [cv2.IMWRITE_WEBP_QUALITY, 74])
    return hgt * 6371


def globe(t, cx, tall=False): north = np.array([0, 0, 1.]) - t * t[2]; north /= np.linalg.norm(north); return t * (5.1 if tall else 3.55), -t, north, np.cross(-t, north), (cx, .37 if tall else .5)


if __name__ == "__main__":
    groups = json.loads((work / "groups.json").read_text()) if (work / "groups.json").exists() else {}
    for c in sys.argv[3:] or [*json.loads((work / "codes.json").read_text()), *groups]:
        for tall in (False, True): km = render(groups[c].get('codes', []), c, True, at=groups[c].get('at'), night=groups[c].get('night', False), tall=tall) if c in groups else render([c], c, tall=tall)
        print(c, round(km), "km", flush=True)
