"""Shared pieces for the flow-field prototypes (the black current's family).

- gfs(): one field of the GFS analysis (NOAA, 0.25 degrees) for one time, read from the NOAA Open Data
  bucket on AWS by byte range (the .idx file says where each field sits), cached in dl/gfs/.
- streamlines(): seeds traced along a vector field both ways, each line as bright as the flow is fast.
- plate() is common.plate, the caption every wallpaper now uses (re-exported for the prototypes).
"""
import os
import sys
import urllib.error
import urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates, gaussian_filter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import dl, plate

BUCKET = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"


def gfs(date, hour, var, level, box=(90, 180, 5, 65)):
    """date 'YYYYMMDD', hour 0/6/12/18, var 'UGRD', level '250 mb' or '10 m above ground'.
    Returns lon (ascending), lat (ascending), the field (lat, lon) inside box (lon0, lon1, lat0, lat1)."""
    tag = f"{date}{hour:02d}_{var}_{level.replace(' ', '')}"
    cache = dl("gfs", tag + ".npz")
    if not os.path.exists(cache):
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        url = f"{BUCKET}/gfs.{date}/{hour:02d}/atmos/gfs.t{hour:02d}z.pgrb2.0p25.f000"
        try:
            idx = urllib.request.urlopen(url + ".idx", timeout=60).read().decode().splitlines()
        except urllib.error.HTTPError:                     # early 2021: no atmos/ folder yet
            url = url.replace("/atmos/", "/")
            idx = urllib.request.urlopen(url + ".idx", timeout=60).read().decode().splitlines()
        rows = [r.split(":") for r in idx]
        k = next(i for i, r in enumerate(rows) if r[3] == var and r[4] == level)
        start = int(rows[k][1]); end = int(rows[k + 1][1]) - 1 if k + 1 < len(rows) else ""
        req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
        msg = urllib.request.urlopen(req, timeout=120).read()
        import pygrib
        g = pygrib.fromstring(msg)
        vals = g.values.astype(np.float32)
        lats, lons = g.latlons()
        lat, lon = lats[:, 0].astype(np.float32), lons[0].astype(np.float32)
        if lat[0] > lat[-1]:
            lat, vals = lat[::-1], vals[::-1]
        np.savez_compressed(cache, lat=lat, lon=lon, v=vals)
    z = np.load(cache)
    lat, lon, v = z["lat"], z["lon"], z["v"]
    i = (lat >= box[2] - 1) & (lat <= box[3] + 1); j = (lon >= box[0] - 1) & (lon <= box[1] + 1)
    return lon[j], lat[i], v[np.ix_(i, j)]


class Field:
    """A gridded vector field (u, v on lat x lon, ascending) sampled at any lon/lat. `ok` marks where
    lines may run (water, land, anywhere); `extra` is an optional scalar (temperature) for colour."""
    def __init__(self, lon, lat, u, v, ok=None, extra=None):
        self.lon, self.lat = lon, lat
        self.ok = np.isfinite(u) & np.isfinite(v) if ok is None else ok
        self.u, self.v = np.nan_to_num(u), np.nan_to_num(v)
        self.extra = None if extra is None else np.nan_to_num(extra, nan=np.nanmean(extra))

    def _ij(self, x, y):
        return [(y - self.lat[0]) / (self.lat[1] - self.lat[0]), (x - self.lon[0]) / (self.lon[1] - self.lon[0])]

    def __call__(self, x, y):
        ij = self._ij(x, y)
        uu = map_coordinates(self.u, ij, order=1, mode="nearest")
        vv = map_coordinates(self.v, ij, order=1, mode="nearest")
        w = map_coordinates(self.ok.astype(float), ij, order=1, mode="constant") > 0.99
        return uu, vv, w

    def scalar(self, x, y):
        return map_coordinates(self.extra, self._ij(x, y), order=1, mode="nearest")


def streamlines(c, P, F, area, density=25, steps=70, h=0.035, slow=0.03, seed=7,
                bright=lambda s: np.clip((s - 0.2) / 1.0, 0, 1), colour=None, width=0.6, curve=1.8,
                floor=0.003, degrees=True):
    """Trace seeds in `area` (lon0, lon1, lat0, lat1; more than the view, so lines flow in from outside)
    along F both ways, a fixed distance h per step (degrees, or the field's own units if not degrees),
    and draw each onto canvas c through projection P. bright(speed) -> 0..1 sets weight; colour(t, x, y)
    -> rgb (N, 3); by default aqua to white like the Kuroshio."""
    rng = np.random.default_rng(seed)
    l0, l1, a0, a1 = area
    n = int(density * (l1 - l0) * (a1 - a0))
    sx = rng.uniform(l0, l1, n); sy = rng.uniform(a0, a1, n)
    _, _, ok = F(sx, sy)
    sx, sy = sx[ok], sy[ok]
    if colour is None:
        def colour(t, x, y):
            return np.array([0.15, 0.75, 1.0])[None] * (1 - t[:, None] ** 2) + np.array([0.85, 1.0, 1.0])[None] * t[:, None] ** 2
    for direction in (1, -1):
        x, y = sx.copy(), sy.copy()
        X, Y, S = [x.copy()], [y.copy()], []
        alive = np.ones(len(x), bool)
        for _ in range(steps):
            uu, vv, w = F(x, y)
            sp = np.hypot(uu, vv)
            S.append(sp)
            k = np.cos(np.radians(y)) if degrees else 1.0
            mx = x + direction * 0.5 * h * uu / (sp + 1e-9) / k; my = y + direction * 0.5 * h * vv / (sp + 1e-9)
            u2, v2, w2 = F(mx, my)
            s2 = np.hypot(u2, v2) + 1e-9
            x = x + direction * h * u2 / s2 / k; y = y + direction * h * v2 / s2
            alive &= w & w2 & (sp > slow)
            X.append(np.where(alive, x, np.nan)); Y.append(np.where(alive, y, np.nan))
        S.append(S[-1])
        X, Y, S = np.array(X), np.array(Y), np.array(S)
        px, py = P(X, Y)
        t = bright(S)
        fade = np.sin(np.linspace(0, np.pi, steps + 1)) ** 0.6 if direction == 1 else np.linspace(1, 0, steps + 1) ** 0.8
        for k in range(px.shape[1]):
            g = np.isfinite(px[:, k])
            if g.sum() < 4:
                continue
            tt = t[g, k]
            c.add_polyline(px[g, k], py[g, k], colour(tt, X[g, k], Y[g, k]),
                           w=(floor + width * tt ** curve) * fade[g], step=0.8)


def coast(c, P, box, rgb=(0.5, 0.5, 0.5), w=0.05):
    """Natural Earth 10 m coastlines inside box, drawn as faint light so the land can be found."""
    import json
    g = json.load(open(dl("ne", "land10.geojson")))
    l0, l1, a0, a1 = box
    for f in g["features"]:
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            for ring in poly:
                r = np.asarray(ring)
                if r[:, 0].max() < l0 or r[:, 0].min() > l1 or r[:, 1].max() < a0 or r[:, 1].min() > a1:
                    continue
                x, y = P(r[:, 0], r[:, 1])
                c.add_polyline(x, y, rgb, w=w, step=0.8)
