"""Prototype: where the Kuroshio meets the Oyashio (親潮), 15 March 2025.

Data: NOAA CoastWatch ERDDAP. Currents: nesdisSSH1day, surface geostrophic velocity from satellite
altimetry, 0.25 degrees. Temperature: jplMURSST41, the multi-sensor sea surface temperature analysis
(MUR, 0.01 degrees, read every 0.02), both for 15 March 2025, when the cold Oyashio pushes south
along Tōhoku. Files in dl/sst/.

Streamlines as for the Kuroshio, as bright as the water is fast, but coloured by the temperature
the line crosses: deep blue below 4 °C, through cyan, to gold and warm white past 20 °C.

    python proto/oyashio.py
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import Canvas, save, EquiProj, DESKTOP, PHONE, HERE, dl
from flow import Field, streamlines, plate
from scipy.io import netcdf_file
from scipy.ndimage import map_coordinates

DATE = "2025-03-15"
BOX = (135.5, 156.5, 32, 45)
PHONE_BOX = (139.4, 150.6, 32.6, 45.6)      # north up: the Oyashio down from the top, the Kuroshio across
STOPS = [(4, (0.18, 0.32, 1.0)), (9, (0.2, 0.75, 1.0)), (14, (0.55, 0.95, 0.85)), (18, (1.0, 0.72, 0.3)), (21, (1.0, 0.93, 0.8))]


def tcolour(T):
    xs = np.array([s[0] for s in STOPS], float); cs = np.array([s[1] for s in STOPS], float)
    return np.stack([np.interp(T, xs, cs[:, k]) for k in range(3)], -1)


def render(W, H):
    f = netcdf_file(dl("sst", f"ssh_{DATE}.nc"), mmap=False)
    lat, lon = f.variables["latitude"][:].astype(float), f.variables["longitude"][:].astype(float)
    u, v = f.variables["ugos"][0].astype(float), f.variables["vgos"][0].astype(float)
    if lat[0] > lat[-1]:
        lat, u, v = lat[::-1], u[::-1], v[::-1]
    g = netcdf_file(dl("sst", f"mur_{DATE}.nc"), mmap=False)
    slat, slon = g.variables["latitude"][:].astype(float), g.variables["longitude"][:].astype(float)
    sst = g.variables["analysed_sst"][0].astype(float)
    fill = g.variables["analysed_sst"]._attributes.get("_FillValue")
    if fill is not None:
        sst[sst == fill] = np.nan
    if slat[0] > slat[-1]:
        slat, sst = slat[::-1], sst[::-1]
    print(f"sst {np.nanmin(sst):.1f} to {np.nanmax(sst):.1f} C, max current {np.nanmax(np.hypot(u, v)):.2f} m/s")
    sfill = np.where(np.isfinite(sst), sst, np.nanmean(sst))

    def temp(x, y):
        return map_coordinates(sfill, [(y - slat[0]) / (slat[1] - slat[0]), (x - slon[0]) / (slon[1] - slon[0])], order=1, mode="nearest")

    F = Field(lon, lat, u, v)
    box = PHONE_BOX if H > W else BOX
    P = EquiProj(W, H, *box, margin=0.0, mode="fill")
    c = Canvas(W, H)

    def colour(t, x, y):
        return tcolour(temp(x, y)) * (0.55 + 0.45 * t[:, None])
    streamlines(c, P, F, (box[0] - 2, box[1] + 2, box[2] - 2, box[3] + 2), density=60, steps=60, h=0.025, slow=0.02,
                bright=lambda s: np.clip((s - 0.08) / 0.9, 0, 1), colour=colour, width=0.5, curve=1.5, floor=0.006)
    im = c.finish(core=0.7, glow=5, glow_amt=0.35, gain=1.3)
    plate(im, "潮目", "Where the currents meet",
          "Off Tōhoku on 15 March 2025, the warm Kuroshio from the south runs into the cold Oyashio from the north. "
          "Each line is as bright as the water is fast and coloured by the temperature of the sea it crosses.",
          "NOAA CoastWatch: geostrophic currents from altimetry, MUR sea surface temperature",
          accent=(0.45, 0.85, 1.0), ramp=[s[1] for s in STOPS], ramp_ends="4 to 21 °C")
    return im


if __name__ == "__main__":
    for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
        if kind in (sys.argv[1:] or ["desktop", "phone"]):
            save(render(W, H), os.path.join(HERE, "out", f"oyashio_{kind}.png"))   # as published
