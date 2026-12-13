"""Prototype: the jet stream over Japan, 8 February 2025.

Data: NOAA GFS analysis (0.25 degrees), wind at the 250 hPa level (about 10 km up) at 00 UTC on
8 February 2025, the fastest of the winter's days scanned over Japan (every second day of January
and February 2025): 117 m/s, about 420 km/h, at 30-40 N, 130-145 E. Read from the NOAA Open Data
bucket on AWS (see flow.gfs).

Lines are traced along the wind, as bright as it is fast: indigo at 45 m/s, white past 115 m/s.
The coast is drawn faintly so Japan can be found under the river of air.

    python proto/jetstream.py
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import Canvas, save, EquiProj, DESKTOP, PHONE, HERE
from kuroshio import RotFrame
from flow import gfs, Field, streamlines, plate, coast

DATE = "20250208"
BOX = (104, 168, 15, 51)
DATA = (85, 185, 5, 65)
# the phone: the map turned so the jet runs up the screen, from China at the bottom to the Pacific
PHONE_AXIS = ((110, 30.5), (170, 37.5))


def render(W, H):
    lon, lat, u = gfs(DATE, 0, "UGRD", "250 mb", box=DATA)
    _, _, v = gfs(DATE, 0, "VGRD", "250 mb", box=DATA)
    F = Field(lon, lat, u, v)
    sp = np.hypot(u, v)
    print(f"max {sp.max():.0f} m/s")
    if H > W:
        P = RotFrame(W, H, *PHONE_AXIS, pad=0.02, foot=0.12)
        b = P.bounds()
    else:
        P, b = EquiProj(W, H, *BOX, margin=0.0, mode="fill"), BOX
    c = Canvas(W, H)
    coast(c, P, b, rgb=(0.55, 0.5, 0.7), w=0.12)
    lo, hi = 45, 115

    def colour(t, x, y):
        a, b, w_ = np.array([0.35, 0.3, 1.0]), np.array([0.75, 0.7, 1.0]), np.array([1.0, 0.97, 1.0])
        t = t[:, None]
        return np.where(t < 0.5, a + (b - a) * (t / 0.5), b + (w_ - b) * ((t - 0.5) / 0.5))
    streamlines(c, P, F, (b[0] - 8, b[1] + 4, b[2] - 4, b[3] + 4), density=6, steps=90, h=0.09,
                slow=3, bright=lambda s: np.clip((s - lo) / (hi - lo), 0, 1), colour=colour, width=0.45, curve=2.2, floor=0.0015)
    im = c.finish(core=0.7, glow=5, glow_amt=0.3, gain=1.1)
    plate(im, "偏西風", "The jet stream",
          f"The wind 10 km above Japan at 9 in the morning on 8 February 2025, each line as bright as the air is fast. "
          f"Over Japan it reached {sp[np.ix_((lat >= 30) & (lat <= 40), (lon >= 130) & (lon <= 145))].max():.0f} m/s, about "
          f"{sp[np.ix_((lat >= 30) & (lat <= 40), (lon >= 130) & (lon <= 145))].max() * 3.6:.0f} km/h.",
          "NOAA GFS analysis, 250 hPa wind, 00 UTC", accent=(0.75, 0.7, 1.0),
          ramp=[(0.35, 0.3, 1.0), (0.75, 0.7, 1.0), (1, 0.97, 1)], ramp_ends=f"{lo} to {hi} m/s")
    return im


if __name__ == "__main__":
    for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
        if kind in (sys.argv[1:] or ["desktop", "phone"]):
            save(render(W, H), os.path.join(HERE, "out", f"jetstream_{kind}.png"))   # as published
