"""Prototype: a typhoon's spiral. Typhoon Nanmadol (2022, No. 14) off Kyushu.

Data: NOAA GFS analysis (0.25 degrees) at 06 UTC (3 in the afternoon in Japan) on 18 September
2022, a few hours before Nanmadol came ashore near Kagoshima: wind 10 m above the ground, and the
lowest sea-level pressure in the analysis (953 hPa at 30.75 N, 130.75 E) for the caption. A global
model at 25 km smooths a typhoon's core: the real storm was deeper and its eyewall winds faster.

Lines follow the surface wind, as bright as it is fast, violet at 12 m/s to white past 34 m/s.
The coast is drawn faintly.

    python proto/typhoon.py
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import Canvas, save, EquiProj, DESKTOP, PHONE, HERE
from flow import gfs, Field, streamlines, plate, coast

DATE, HOUR = "20220918", 6
BOX = (118.5, 143, 23.6, 38)
AREA = (BOX[0] - 4, BOX[1] + 4, BOX[2] - 4, BOX[3] + 4)
PHONE_BOX = (125.0, 136.5, 22.6, 37.6)      # north up, the eye a little above the middle


def render(W, H):
    lon, lat, u = gfs(DATE, HOUR, "UGRD", "10 m above ground", box=AREA)
    _, _, v = gfs(DATE, HOUR, "VGRD", "10 m above ground", box=AREA)
    sp = np.hypot(u, v)
    print(f"max wind {sp.max():.1f} m/s")
    F = Field(lon, lat, u, v)
    box = PHONE_BOX if H > W else BOX
    P = EquiProj(W, H, *box, margin=0.0, mode="fill")
    c = Canvas(W, H)
    coast(c, P, box, rgb=(0.6, 0.5, 0.8), w=0.12)
    lo, hi = 12, 34

    def colour(t, x, y):
        a, b, w_ = np.array([0.45, 0.25, 1.0]), np.array([0.85, 0.55, 1.0]), np.array([1.0, 0.95, 1.0])
        t = t[:, None]
        return np.where(t < 0.5, a + (b - a) * (t / 0.5), b + (w_ - b) * ((t - 0.5) / 0.5))
    streamlines(c, P, F, AREA, density=11, steps=80, h=0.03, slow=0.5,
                bright=lambda s: np.clip((s - lo) / (hi - lo), 0, 1), colour=colour, width=0.9, curve=2.0, floor=0.001)
    im = c.finish(core=0.7, glow=6, glow_amt=0.4, gain=1.7)
    plate(im, "台風", "Typhoon Nanmadol",
          "18 September 2022, 3 in the afternoon, a few hours before it came ashore near Kagoshima. "
          f"The wind near the sea curls into the eye, as bright as it is fast: up to {sp.max():.0f} m/s in this "
          "25 km model, which smooths the core; the real eyewall was fiercer.",
          "NOAA GFS analysis: 10 m wind, 06 UTC", accent=(0.85, 0.55, 1.0),
          ramp=[(0.45, 0.25, 1.0), (0.85, 0.55, 1.0), (1, 0.95, 1)], ramp_ends=f"{lo} to {hi} m/s")
    return im


if __name__ == "__main__":
    for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
        if kind in (sys.argv[1:] or ["desktop", "phone"]):
            save(render(W, H), os.path.join(HERE, "out", f"nanmadol_2022_{kind}.png"))   # as published
