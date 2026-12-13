"""Prototype: the winter monsoon that makes Japan's snow country, 8 January 2021.

Data: NOAA GFS analysis (0.25 degrees) at 00 UTC (9 in the morning in Japan) on 8 January 2021,
in the cold outbreak that brought the heavy snows of 7-10 January 2021 to the Japan Sea coast:
wind 10 m above the ground, and the temperature at the 850 hPa level (about 1,500 m), the usual
mark of snow weather (below about -6 °C snow reaches the plains; colder still means heavy snow).

Lines follow the surface wind, as bright as it is fast (6 to 20 m/s), coloured by the air above:
deep blue near 0 °C, through ice blue, to white below -18 °C. The coast is drawn faintly.

    python proto/monsoon.py
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import Canvas, save, EquiProj, DESKTOP, PHONE, HERE
from kuroshio import RotFrame
from flow import gfs, Field, streamlines, plate, coast

DATE = "20210108"
BOX = (122, 150, 29, 48)
AREA = (BOX[0] - 4, BOX[1] + 3, BOX[2] - 3, BOX[3] + 3)
# the phone: the map turned so the wind pours down the screen, off the continent at the top, across
# the Sea of Japan, onto Honshu near the bottom
PHONE_AXIS = ((140.0, 35.2), (131.8, 42.6))
STOPS = [(0, (0.15, 0.2, 0.9)), (-8, (0.3, 0.6, 1.0)), (-14, (0.65, 0.85, 1.0)), (-20, (0.95, 0.97, 1.0))]


def render(W, H):
    if H > W:
        P = RotFrame(W, H, *PHONE_AXIS, pad=0.04, foot=0.12)
        b = P.bounds()
        area = (int(b[0]) - 3, int(b[1]) + 4, int(b[2]) - 3, int(b[3]) + 4)   # the turned screen reaches further
    else:
        P, b, area = EquiProj(W, H, *BOX, margin=0.0, mode="fill"), BOX, AREA
    lon, lat, u = gfs(DATE, 0, "UGRD", "10 m above ground", box=area)
    _, _, v = gfs(DATE, 0, "VGRD", "10 m above ground", box=area)
    _, _, T = gfs(DATE, 0, "TMP", "850 mb", box=area)
    T = T - 273.15
    sea = np.ix_((lat >= 36) & (lat <= 42), (lon >= 131) & (lon <= 139))
    print(f"Sea of Japan: wind {np.hypot(u, v)[sea].mean():.1f} m/s mean, 850 hPa {T[sea].min():.0f} to {T[sea].max():.0f} C")
    F = Field(lon, lat, u, v, extra=T)
    c = Canvas(W, H)
    coast(c, P, b, rgb=(0.5, 0.6, 0.8), w=0.1)
    xs = np.array([s[0] for s in STOPS][::-1], float); cs = np.array([s[1] for s in STOPS][::-1], float)

    def colour(t, x, y):
        tt = F.scalar(x, y)
        return np.stack([np.interp(tt, xs, cs[:, k]) for k in range(3)], -1)
    lo, hi = 6, 20
    streamlines(c, P, F, area, density=10 if H > W else 7, steps=70, h=0.04, slow=0.5,
                bright=lambda s: np.clip((s - lo) / (hi - lo), 0, 1), colour=colour, width=0.5, curve=1.8, floor=0.002)
    im = c.finish(core=0.7, glow=5, glow_amt=0.3, gain=1.6 if H > W else 1.1)   # the zoomed phone: fewer lines a screen
    plate(im, "冬の季節風", "The snow monsoon",
          "8 January 2021, 9 in the morning: cold air pours off the continent and across the Sea of Japan, "
          "gathers moisture over the warm sea and drops it as snow on the mountains of the Japan Sea coast. "
          "Lines follow the wind near the ground, as bright as it is fast, as white as the air 1,500 m up is cold.",
          "NOAA GFS analysis: 10 m wind, 850 hPa temperature, 00 UTC", accent=(0.65, 0.85, 1.0),
          ramp=[s[1] for s in STOPS], ramp_ends="0 to -20 °C at 1,500 m")
    return im


if __name__ == "__main__":
    for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
        if kind in (sys.argv[1:] or ["desktop", "phone"]):
            save(render(W, H), os.path.join(HERE, "out", f"monsoon_{kind}.png"))   # as published
