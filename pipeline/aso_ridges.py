"""The Aso caldera in Kyushu, in two views drawn with fuji_ridges.py:

    ridges    ridge lines across the caldera, seen from the south-south-west (from the north on the
              phone): the rim, the floor and the central cones (out/aso_ridges_{desktop,phone}.png)
    skyline   the caldera as layered skylines, seen from the west (from the south on the phone)
              (out/aso_skyline_{desktop,phone}.png)

The caldera is 25 km north to south, so a kilometre of relief reads flat at true scale: heights are
stretched (EXAG, more on the phone, where the view is closer). Colours are Fuji's sunrise ramp scaled
to Aso's height. A small map of Japan beside the caption says where it is (common.locator).

Data: Copernicus DEM GLO-30 (30 m), four tiles (N32/N33, E130/E131) in dl/copdem/, rewritten
uncompressed once with gdal_translate as in mountains.py.

    python aso_ridges.py [ridges|skyline]
"""
import sys
from types import SimpleNamespace
import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter
import fuji as F
import fuji_ridges
from common import caption, save, dl, locator, DESKTOP, PHONE

R = 1 / 3600
LON0, LON1, LAT0, LAT1 = 130.70, 131.45, 32.60, 33.25          # the window, degrees
CENTRE = (131.065, 32.94)                                       # roughly the middle of the caldera floor
EXAG = 2.0


def load():
    """The window cut from the four tiles. Pixel centres are at (lon_t + j R, lat_t + 1 - i R)."""
    ny, nx = round((LAT1 - LAT0) / R) + 1, round((LON1 - LON0) / R) + 1
    dem = np.full((ny, nx), np.nan, np.float32)
    for lat_t in (32, 33):
        for lon_t in (130, 131):
            i0 = max(round((lat_t + 1 - LAT1) / R), 0); i1 = min(round((lat_t + 1 - LAT0) / R), 3599)
            j0 = max(round((LON0 - lon_t) / R), 0); j1 = min(round((LON1 - lon_t) / R), 3599)
            a = tifffile.imread(dl("copdem", f"Copernicus_DSM_COG_10_N{lat_t}_00_E{lon_t}_00_DEM_raw.tif"))
            r0, c0 = round((LAT1 - (lat_t + 1 - i0 * R)) / R), round((lon_t + j0 * R - LON0) / R)
            dem[r0:r0 + i1 - i0 + 1, c0:c0 + j1 - j0 + 1] = a[i0:i1 + 1, j0:j1 + 1]
    assert not np.isnan(dem).any(), "a tile is missing from dl/copdem"
    return dem


SMOOTH = gaussian_filter(load(), 1.0)

# Fuji's sunrise ramp, scaled to Aso's height: caldera floor deep crimson, rim orange, peaks pale gold
STOPS = [(e * 1600 / 3776, c) for e, c in F.STOPS]
RAMP = [c for _, c in STOPS]


def ecolor(e):
    ks = np.array([s for s, _ in STOPS]); cs = np.array([c for _, c in STOPS])
    return np.stack([np.interp(e, ks, cs[:, i]) for i in range(3)], -1)


def model(exag):
    """The window as the model fuji_ridges.render reads, heights stretched."""
    return SimpleNamespace(smooth=SMOOTH * exag, LAT0=LAT1, LON0=LON0, RES=R, SUMMIT=CENTRE, labels=[])


# Distances in km from CENTRE, as fuji_ridges.VIEW; exag overrides EXAG
VIEWS = {
    "desktop": {
        # across the caldera to the north rim, the central cones in the middle distance
        "ridges": dict(near=-15, far=17, step=0.25, half=17, spot=16, w=2.4,
                       cam=dict(dist=44, cam_h=15, az_deg=30, target_h=0.6, fov_deg=40, y_frac=0.46)),
        # low and far: the rim and the cones as layered skylines
        # far and half stop short of the Kuju volcanoes, 17 km east and 16 km north, outside the caldera
        "skyline": dict(near=-14, far=12, step=0.6, half=15, spot=18, w=2.6,
                        cam=dict(dist=36, cam_h=2.6, az_deg=90, target_h=1.2, fov_deg=44, y_frac=0.52)),
    },
    # the phone: closer and stretched more, so the lines fill the tall screen
    "phone": {
        # from the north, looking down: the north rim in front, the floor, then the cones as a skyline.
        # Seen this way the caldera's 17 km fill the screen's width and its 25 km run into the depth
        "ridges": dict(exag=3, near=-11.5, far=15, step=0.15, half=10, spot=13, w=2.6,
                       cam=dict(dist=22, cam_h=15, az_deg=180, target_h=0.4, fov_deg=26, y_frac=0.43)),
        # from the south, the other side from the ridge lines: the cones in front, then the floor
        # running back to the north rim, along the caldera's 25 km as the ridge lines are
        "skyline": dict(exag=3, near=-10.5, far=13, step=0.35, half=10, spot=13, w=2.8,
                        cam=dict(dist=24, cam_h=11, az_deg=0, target_h=0.5, fov_deg=24, y_frac=0.43)),
    },
}
TEXT = {"ridges": "Ridge lines {step} m apart across the caldera, seen from the {side}",
        "skyline": "The caldera as layered skylines {step} m apart, seen from the {side}"}
SIDE = {0: "south", 30: "south-south-west", 90: "west", 180: "north"}          # fuji_ridges.Cam's az_deg


def render(name, W, H, out):
    V = VIEWS["phone" if H > W else "desktop"][name]
    ex = V.get("exag", EXAG)
    fuji_ecolor = F.ecolor                                       # render colours by F.ecolor: Aso's ramp, fed true heights
    F.ecolor = lambda e: ecolor(np.asarray(e) / ex)
    try:
        im = fuji_ridges.render(W, H, None, model(ex), V, bare=True)
    finally:
        F.ecolor = fuji_ecolor
    ty = caption(im, "阿蘇カルデラ  The Aso caldera",
            f"{TEXT[name].format(step=round(V['step'] * 1000), side=SIDE[V['cam']['az_deg']])}, relief {ex:g}x  ·  Copernicus DEM", ramp=RAMP)
    locator(im, *CENTRE, ty)
    save(im, out)


if __name__ == "__main__":
    for n in sys.argv[1:] or ["ridges", "skyline"]:
        for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
            render(n, W, H, f"out/aso_{n}_{kind}.png")
