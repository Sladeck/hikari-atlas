"""Prototype: yellow sand (黄砂). Where the air over the Gobi went, 10-14 April 2023.

Data: NOAA GFS analyses (0.25 degrees) every 6 hours from 00 UTC 10 April to 00 UTC 14 April 2023,
wind at the 700 hPa level (about 3 km up, where dust storms carry their dust). That week a dust
storm rose over Mongolia and northern China and the sand reached Japan's skies a few days later.

These are trajectories, not dust: 6,000 parcels of air start over the Gobi (41-46 N, 100-114 E) at
00 UTC on 10 April and are carried by the changing wind, hour by hour (winds interpolated between
the analyses), for four days. Each path is drawn as a line of sand-coloured light, brighter where
it travels fast. The coast is drawn faintly.

    python proto/kosa.py
"""
import os
import sys
import datetime as dt
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import Canvas, save, EquiProj, DESKTOP, PHONE, HERE
from kuroshio import RotFrame
from flow import gfs, plate, coast
from scipy.ndimage import map_coordinates
from concurrent.futures import ThreadPoolExecutor

START = dt.datetime(2023, 4, 10, 0)
HOURS = 96
BOX = (100, 156, 22, 51)
AREA = (80, 175, 15, 65)
# the phone: the map turned so the air rises from the Gobi at the bottom to Japan at the top
PHONE_AXIS = ((106.0, 42.5), (141.0, 37.5))


def winds():
    times = [START + dt.timedelta(hours=h) for h in range(0, HOURS + 1, 6)]

    def one(t):
        d, h = t.strftime("%Y%m%d"), t.hour
        lon, lat, u = gfs(d, h, "UGRD", "700 mb", box=AREA)
        _, _, v = gfs(d, h, "VGRD", "700 mb", box=AREA)
        return lon, lat, u, v
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(one, times))
    lon, lat = res[0][0], res[0][1]
    return lon, lat, np.array([r[2] for r in res]), np.array([r[3] for r in res])


def over_japan(X, Y):
    """Which parcels pass within about 50 km of Japan's land (Natural Earth 10 m outlines)."""
    import json
    from scipy.spatial import cKDTree
    from common import dl
    pts = []
    for f in json.load(open(dl("ne", "land10.geojson")))["features"]:
        g = f["geometry"]
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            r = np.asarray(poly[0])
            if r[:, 0].min() >= 128 and r[:, 0].max() <= 150 and r[:, 1].min() >= 24 and r[:, 1].max() <= 46:
                pts.append(r)
    t = cKDTree(np.vstack(pts) * [0.8, 1])
    d, _ = t.query(np.c_[X.ravel() * 0.8, Y.ravel()])
    return (d.reshape(X.shape) < 0.45).any(0)


def render(W, H):
    lon, lat, U, V = winds()
    rng = np.random.default_rng(3)
    n = 6000
    x = rng.uniform(100, 114, n); y = rng.uniform(41, 46, n)
    X, Y, S = [x.copy()], [y.copy()], []
    for hr in range(HOURS):
        k = hr / 6; i0 = min(int(k), len(U) - 2); f = k - i0
        ij = [(y - lat[0]) / (lat[1] - lat[0]), (x - lon[0]) / (lon[1] - lon[0])]
        u = (1 - f) * map_coordinates(U[i0], ij, order=1, mode="nearest") + f * map_coordinates(U[i0 + 1], ij, order=1, mode="nearest")
        v = (1 - f) * map_coordinates(V[i0], ij, order=1, mode="nearest") + f * map_coordinates(V[i0 + 1], ij, order=1, mode="nearest")
        x = x + u * 3600 / (111320 * np.cos(np.radians(y))); y = y + v * 3600 / 110570
        X.append(x.copy()); Y.append(y.copy()); S.append(np.hypot(u, v))
    S.append(S[-1])
    X, Y, S = np.array(X), np.array(Y), np.array(S)
    jp = over_japan(X, Y)
    print(f"{jp.mean():.0%} of the parcels cross Japan within {HOURS} h")
    if H > W:
        P = RotFrame(W, H, *PHONE_AXIS, pad=0.05, foot=0.12)
        b = P.bounds()
    else:
        P, b = EquiProj(W, H, *BOX, margin=0.0, mode="fill"), BOX
    g = 0.45 if H > W else 1.0          # the phone holds the paths closer together: thinner, or they burn out
    c = Canvas(W, H)
    coast(c, P, b, rgb=(0.75, 0.65, 0.5), w=0.25)
    px, py = P(X, Y)
    t = np.clip((S - 5) / 30, 0, 1)
    age = np.linspace(0, 1, HOURS + 1)
    fade = (np.sin(np.minimum(age * 6, 1) * np.pi / 2) * (1 - age) ** 0.5)
    for k in range(n):
        tt = t[:, k]
        rgb = np.array([1.0, 0.62, 0.25])[None] * (1 - tt[:, None]) + np.array([1.0, 0.92, 0.72])[None] * tt[:, None]
        c.add_polyline(px[:, k], py[:, k], rgb, w=(0.012 + 0.16 * tt ** 1.6) * fade * g, step=0.8)
    im = c.finish(core=0.7, glow=5, glow_amt=0.3, gain=1.1)
    plate(im, "黄砂", "Yellow sand",
          "Where the air over the Gobi went from 10 April 2023, the week a dust storm over Mongolia and northern China "
          f"reached Japan's skies: 6,000 parcels of air carried by the wind 3 km up for four days, {jp.mean():.0%} of them passed over Japan or within about 50 km of its coast.",
          "NOAA GFS analyses, 700 hPa wind every 6 hours; trajectories, not measured dust", accent=(1.0, 0.75, 0.4),
          ramp=[(1.0, 0.62, 0.25), (1.0, 0.92, 0.72)], ramp_ends="5 to 35 m/s")
    return im


if __name__ == "__main__":
    for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
        if kind in (sys.argv[1:] or ["desktop", "phone"]):
            save(render(W, H), os.path.join(HERE, "out", f"kosa_{kind}.png"))   # as published
