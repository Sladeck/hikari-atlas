"""Prototype: Japan is moving. The ground's own motion from GPS.

Data: Nevada Geodetic Laboratory, MIDAS velocities in the IGS20 frame relative to the Eurasian plate
(dl/gnss/): every station in Japan with data after 2024 from the global IGS20 file, turned into the
Eurasia-fixed frame by the rotation fitted between NGL's IGS20 and Eurasia files (see stations()). MIDAS takes the
median of one-year differences over each station's whole record and skips the jumps of known
earthquakes and equipment changes, so a station's velocity is its average motion over its record:
in Tōhoku, where most records began in the 1990s, that blends the westward squeeze before 2011 with
the eastward pull toward the trench since.

The station velocities are interpolated onto a 0.05 degree grid over Japan's land only (Natural
Earth 10 m) and traced as streamlines, as bright as the ground is fast: ember at 5 mm/yr, white
past 40 mm/yr. The sea stays black: only the land is drawn, by its own motion.

    python proto/crust.py
"""
import os
import sys
import json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import Canvas, save, EquiProj, DESKTOP, PHONE, HERE, dl
from flow import Field, streamlines, plate
from scipy.interpolate import griddata
from scipy.ndimage import gaussian_filter
from kuroshio import RotFrame
from PIL import Image, ImageDraw

AXIS = ((129.6, 31.2), (145.6, 43.6))       # Kyushu to eastern Hokkaido, laid along the screen
GRID = 0.05


def read(name):
    out = {}
    for line in open(dl("gnss", name)):
        p = line.split()
        if len(p) >= 27:
            out[p[0]] = (float(p[24]), float(p[25]) % 360, float(p[8]), float(p[9]), float(p[3]))
    return out


def enu_basis(lat, lon):
    """East and north velocity (m/yr) of a rigid rotation w (rad/yr) at lat/lon: rows to dot with w."""
    R = 6371e3
    f, l = np.radians(lat), np.radians(lon)
    E = R * np.stack([-np.sin(f) * np.cos(l), -np.sin(f) * np.sin(l), np.cos(f)], -1)
    N = R * np.stack([np.sin(l), -np.cos(l), np.zeros_like(l)], -1)
    return E, N


def stations():
    """Every station in Japan from the global IGS20 file, moved into the Eurasia-fixed frame by the
    rotation that turns IGS20 into NGL's own Eurasia frame (fitted on the stations in both files:
    NGL lists in the plate files only the stations on that plate)."""
    igs, eu = read("midas.IGS.txt"), read("midas.EU.txt")
    both = [k for k in eu if k in igs]
    lat = np.array([igs[k][0] for k in both]); lon = np.array([igs[k][1] for k in both])
    E, N = enu_basis(lat, lon)
    d = np.array([[igs[k][2] - eu[k][2], igs[k][3] - eu[k][3]] for k in both])
    A = np.vstack([E, N]); b = np.concatenate([d[:, 0], d[:, 1]])
    w, *_ = np.linalg.lstsq(A, b, rcond=None)
    print(f"Eurasia rotation fitted on {len(both)} stations, rms {np.sqrt(np.mean((A @ w - b) ** 2)) * 1000:.3f} mm/yr")
    def japan(lat, lon):            # Kyushu to Hokkaido: not Korea, the continent, Sakhalin, Taiwan or Okinawa
        return (lon >= 128 and lat <= 45.6 and not (lon < 130 and lat > 34.9)
                and not (lon < 139 and lat > 41.6))
    rows = [v for v in igs.values() if 24 < v[0] < 46.5 and 122 < v[1] < 150 and v[4] > 2024 and japan(v[0], v[1])]
    S = np.array(rows)
    E, N = enu_basis(S[:, 0], S[:, 1])
    return np.c_[S[:, 1], S[:, 0], S[:, 2] - E @ w, S[:, 3] - N @ w]


def land(lon, lat):
    """Japan's land on the grid (Natural Earth 10 m)."""
    im = Image.new("L", (len(lon), len(lat)), 0)
    d = ImageDraw.Draw(im)
    g = json.load(open(dl("ne", "land10.geojson")))
    for f in g["features"]:
        geom = f["geometry"]
        for poly in (geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]):
            r = np.asarray(poly[0])
            if r[:, 0].max() < 122 or r[:, 0].min() > 150 or r[:, 1].max() < 24 or r[:, 1].min() > 47:
                continue
            if r[:, 0].min() < 128 or r[:, 1].max() > 46:    # the continent, Korea and Sakhalin: not Japan
                continue
            xs = (r[:, 0] - lon[0]) / GRID; ys = (r[:, 1] - lat[0]) / GRID
            d.polygon(list(zip(xs, ys)), fill=1)
    return np.asarray(im, bool)


def render(W, H):
    S = stations()
    print(len(S), "stations; fastest", f"{np.hypot(S[:, 2], S[:, 3]).max() * 1000:.0f} mm/yr")
    lon = np.arange(122, 150 + 1e-9, GRID); lat = np.arange(24, 47 + 1e-9, GRID)
    LO, LA = np.meshgrid(lon, lat)
    u = griddata(S[:, :2], S[:, 2] * 1000, (LO, LA), method="linear")
    v = griddata(S[:, :2], S[:, 3] * 1000, (LO, LA), method="linear")
    # only land, and only land within reach of a station (about 40 km)
    from scipy.spatial import cKDTree
    dist, _ = cKDTree(S[:, :2] * [np.cos(np.radians(36)), 1]).query(np.c_[LO.ravel() * np.cos(np.radians(36)), LA.ravel()])
    ok = land(lon, lat) & (dist.reshape(LO.shape) < 0.4) & np.isfinite(u)
    # smooth over about 15 km, so one station's quirk does not fold the lines into knots
    fin = np.isfinite(u).astype(float)
    sm = lambda a: gaussian_filter(np.nan_to_num(a), 3) / np.maximum(gaussian_filter(fin, 3), 1e-6)
    u, v = sm(u), sm(v)
    F = Field(lon, lat, u, v, ok=ok)
    P = RotFrame(W, H, *AXIS, pad=0.04, foot=0.12) if H > W else RotFrame(W, H, *AXIS, pad=0.05, up=False)
    b = P.bounds()
    c = Canvas(W, H)
    lo, hi = 3, 40

    def colour(t, x, y):
        a, b, w_ = np.array([1.0, 0.32, 0.12]), np.array([1.0, 0.72, 0.35]), np.array([1.0, 0.96, 0.88])
        t = t[:, None]
        return np.where(t < 0.5, a + (b - a) * (t / 0.5), b + (w_ - b) * ((t - 0.5) / 0.5))
    streamlines(c, P, F, (b[0], b[1], b[2], b[3]), density=200, steps=45, h=0.02, slow=0.5,
                bright=lambda s: np.clip((s - lo) / (hi - lo), 0, 1), colour=colour, width=0.5, curve=1.3, floor=0.004)
    im = c.finish(core=0.7, glow=4, glow_amt=0.3, gain=1.3)
    plate(im, "動く列島", "Japan is moving",
          f"The ground itself, measured by {len(S)} GPS stations against the Eurasian plate: each line follows "
          "the land's drift, as bright as it is fast. Each station's average over its whole record, in Tōhoku "
          "blending the squeeze before 2011 with the pull toward the trench since.",
          "Nevada Geodetic Laboratory, MIDAS GPS velocities (IGS20, Eurasia fixed)",
          accent=(1.0, 0.6, 0.3), ramp=[(1.0, 0.32, 0.12), (1.0, 0.72, 0.35), (1.0, 0.96, 0.88)], ramp_ends=f"{lo} to {hi} mm a year")
    return im


if __name__ == "__main__":
    for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
        if kind in (sys.argv[1:] or ["desktop", "phone"]):
            save(render(W, H), os.path.join(HERE, "out", f"japan_moving_{kind}.png"))   # as published
