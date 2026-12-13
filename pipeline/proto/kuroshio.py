"""Prototype: the Kuroshio (黒潮) as streamlines of light.

Data: NOAA CoastWatch, Sea Surface Height Anomalies and Geostrophic Currents from Altimetry
(ERDDAP nesdisSSH1day, 0.25 degrees), surface geostrophic velocity ugos/vgos for one day,
1 October 2025, 122-160 E, 20-47 N, into dl/ssh/day.nc. Geostrophic currents come from the slope of
the sea surface seen by satellite altimeters, so they miss what wind drives right at the surface.

Thousands of seeds are traced along the flow both ways; each line is as bright as the water is
fast, aqua at 0.2 m/s to white past 1.2 m/s. Land is where there is no current: it stays black.

    python proto/kuroshio.py            # desktop and phone
    python proto/kuroshio.py phone
    python proto/kuroshio.py along      # the map turned: the current up the phone, across the desktop
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import Canvas, caption, save, dl, EquiProj, DESKTOP, PHONE, HERE
from scipy.io import netcdf_file
from scipy.ndimage import map_coordinates

NC = dl("ssh", "day.nc")


def field():
    f = netcdf_file(NC, mmap=False)
    lat = f.variables["latitude"][:].astype(float)
    lon = f.variables["longitude"][:].astype(float)
    u = f.variables["ugos"][0].astype(float)
    v = f.variables["vgos"][0].astype(float)
    return lon, lat, u, v


DESKTOP_BOX = (124, 156, 22, 46.5)
# the phone: Tokara Strait at the bottom, past Shikoku and Kii, to the Boso peninsula and the
# extension's first meanders at the top
PHONE_BOX = (130.3, 139.7, 24.6, 40.6)


# the second phone: the map turned so the current's own axis, from the Tokara Strait to where it
# leaves the coast off the Boso peninsula, runs up the screen in the direction it flows
AXIS = ((129.9, 29.6), (141.6, 35.4))


class RotFrame:
    """lon/lat -> pixels on a map turned so the segment a -> b runs from the bottom to the top of the
    screen through its centre, filling the height but `pad` at each end. Local km, equirectangular.
    foot: the share of the height kept clear at the bottom (for the caption plate)."""
    def __init__(self, W, H, a, b, pad=0.1, up=True, foot=0.0):
        self.W, self.H, self.cy = W, H, H * (1 - foot) / 2
        self.lon0, self.lat0 = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        self.kx, self.ky = 111.32 * np.cos(np.radians(self.lat0)), 110.57
        dx, dy = (b[0] - a[0]) * self.kx, (b[1] - a[1]) * self.ky
        # turn a -> b to point straight up (a phone) or to the right (a desktop)
        th = (np.pi / 2 if up else 0.0) - np.arctan2(dy, dx)
        self.c, self.s_ = np.cos(th), np.sin(th)
        self.scale = (H * (1 - foot) if up else W) * (1 - 2 * pad) / np.hypot(dx, dy)    # px per km
        self.deg = np.degrees(th)

    def __call__(self, lon, lat):
        x = (np.asarray(lon) - self.lon0) * self.kx; y = (np.asarray(lat) - self.lat0) * self.ky
        xr, yr = x * self.c - y * self.s_, x * self.s_ + y * self.c
        return self.W / 2 + xr * self.scale, self.cy - yr * self.scale

    def bounds(self):
        """The lon/lat box around the screen's corners."""
        px = np.array([0, self.W, 0, self.W]) - self.W / 2; py = self.cy - np.array([0, 0, self.H, self.H])
        xr, yr = px / self.scale, py / self.scale
        x, y = xr * self.c + yr * self.s_, -xr * self.s_ + yr * self.c
        lon, lat = self.lon0 + x / self.kx, self.lat0 + y / self.ky
        return lon.min(), lon.max(), lat.min(), lat.max()


def render(W, H, box=DESKTOP_BOX, seed=7, frame=None, note=None):
    lon, lat, u, v = field()
    water = np.isfinite(u)
    u0, v0 = np.nan_to_num(u), np.nan_to_num(v)
    dl_, dla = lon[1] - lon[0], lat[1] - lat[0]

    def sample(x, y):                                     # lon/lat -> u, v (m/s), and whether in water
        j = (x - lon[0]) / dl_; i = (y - lat[0]) / dla
        uu = map_coordinates(u0, [i, j], order=1, mode="nearest")
        vv = map_coordinates(v0, [i, j], order=1, mode="nearest")
        w = map_coordinates(water.astype(float), [i, j], order=1, mode="constant") > 0.99
        return uu, vv, w

    P = frame or EquiProj(W, H, *box, margin=0.0, mode="fill")
    if frame is not None:
        box = frame.bounds()
    rng = np.random.default_rng(seed)
    # seed the view and 3 degrees around it (lines flow in from outside), 25 seeds a square degree
    l0, l1 = max(box[0] - 3, lon[0]), min(box[1] + 3, lon[-1])
    a0, a1 = max(box[2] - 3, lat[0]), min(box[3] + 3, lat[-1])
    n = int(25 * (l1 - l0) * (a1 - a0))
    sx = rng.uniform(l0, l1, n); sy = rng.uniform(a0, a1, n)
    _, _, ok = sample(sx, sy)
    sx, sy = sx[ok], sy[ok]
    c = Canvas(W, H)
    steps, h = 70, 0.035                                  # degrees per step at 1 m/s
    for direction in (1, -1):
        x, y = sx.copy(), sy.copy()
        X, Y, S = [x.copy()], [y.copy()], []
        alive = np.ones(len(x), bool)
        for _ in range(steps):
            uu, vv, w = sample(x, y)
            sp = np.hypot(uu, vv)
            S.append(sp)
            k = np.cos(np.radians(y))
            # midpoint step, normalised so every line moves at the same pace and speed sets brightness
            mx = x + direction * 0.5 * h * uu / (sp + 1e-6) / k; my = y + direction * 0.5 * h * vv / (sp + 1e-6)
            u2, v2, w2 = sample(mx, my)
            s2 = np.hypot(u2, v2) + 1e-6
            x = x + direction * h * u2 / s2 / k; y = y + direction * h * v2 / s2
            alive &= w & w2 & (sp > 0.03)
            X.append(np.where(alive, x, np.nan)); Y.append(np.where(alive, y, np.nan))
        S.append(S[-1])
        X, Y, S = np.array(X), np.array(Y), np.array(S)
        px, py = P(X, Y)
        t = np.clip((S - 0.2) / 1.0, 0, 1)
        fade = np.sin(np.linspace(0, np.pi, steps + 1)) ** 0.6 if direction == 1 else np.linspace(1, 0, steps + 1) ** 0.8
        for k in range(px.shape[1]):
            g = np.isfinite(px[:, k])
            if g.sum() < 4:
                continue
            tt = t[g, k]
            rgb = np.array([0.15, 0.75, 1.0])[None] * (1 - tt[:, None] ** 2) + np.array([0.85, 1.0, 1.0])[None] * tt[:, None] ** 2
            c.add_polyline(px[g, k], py[g, k], rgb, w=(0.003 + 0.6 * tt ** 1.8) * fade[g], step=0.8)
    im = c.finish(core=0.7, glow=5, glow_amt=0.35, gain=1.4)
    caption(im, "黒潮  Kuroshio, the black current",
            (note or "Surface currents around Japan on 1 October 2025, each line as bright as the water is fast")
            + "  ·  NOAA CoastWatch, geostrophic currents from satellite altimetry")
    return im


if __name__ == "__main__":
    which = sys.argv[1:] or ["desktop", "phone"]
    if "desktop" in which:
        save(render(*DESKTOP), os.path.join(HERE, "out", "proto", "kuroshio_desktop.png"))
    along = ("The current from the Tokara Strait to the Boso peninsula on 1 October 2025, the map turned so it runs "
             "{}, each line as bright as the water is fast")
    if "along" in which:                                   # the turned pair: up the phone, across the desktop
        F = RotFrame(*PHONE, *AXIS)
        print(f"phone turned {F.deg:.0f} degrees")
        save(render(*PHONE, frame=F, note=along.format("up the screen")), os.path.join(HERE, "out", "proto", "kuroshio_along_phone.png"))
        F = RotFrame(*DESKTOP, *AXIS, pad=0.06, up=False)
        print(f"desktop turned {F.deg:.0f} degrees")
        save(render(*DESKTOP, frame=F, note=along.format("across the screen")), os.path.join(HERE, "out", "proto", "kuroshio_along_desktop.png"))
    if "phone" in which:
        save(render(*PHONE, box=PHONE_BOX), os.path.join(HERE, "out", "proto", "kuroshio_phone.png"))
