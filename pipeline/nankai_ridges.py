"""The Nankai Trough, off Shikoku and the Kii Peninsula, in ridge lines like trench_ridges.py:

    ridges   profiles across the trough, stacked up its length, seen from off Kyushu looking
             east-north-east towards Suruga Bay (out/nankai_ridges_{desktop,phone}.png)
    sea      profiles along the trough, stacked from the Philippine Sea towards land, seen from the
             south: seamounts, the trough, the slope, then Shikoku and Kii (out/nankai_sea_{desktop,phone}.png)

The trough is shallower than the Japan Trench (under 5 km), so its colour ramp spans 5 km and the
relief is stretched more (EXAG). A small map of Japan beside the caption draws the trough's line.

Data: ETOPO 2022 60 arc-second relief (dl/topo/etopo2022_60s_japan.nc, as trench_ridges.py).

    python nankai_ridges.py [ridges|sea]
"""
import sys
import numpy as np
from common import Canvas, caption, save, locator, DESKTOP, PHONE
from trench_ridges import Frame, Cam, depth, Z, LAT, LON

EXAG = 10.0
DEPTH = [(-4900, (0.45, 0.22, 0.95)), (-4300, (0.30, 0.36, 1.00)), (-3200, (0.20, 0.58, 1.00)),
         (-1800, (0.28, 0.80, 1.00)), (-500, (0.60, 0.93, 1.00)), (-50, (0.88, 0.98, 1.00)),
         (0, (1.00, 0.78, 0.50)), (1900, (1.00, 0.95, 0.85))]


def colour(z):
    ks = np.array([k for k, _ in DEPTH], float); cs = np.array([c for _, c in DEPTH])
    return np.stack([np.interp(z, ks, cs[:, i]) for i in range(3)], -1).astype(np.float32)


def trough_line():
    """The trough's floor every half degree from 133.5 to 138.5 E: going south from the coast, the
    first floor deeper than 3,500 m, then the deepest point within 0.6 degrees south of it (further
    out, the Shikoku Basin is nearly as deep, so the plain minimum would land there)."""
    lons, lats = np.arange(133.5, 138.51, 0.5), []
    m = (LAT > 30) & (LAT < 35.5)
    la = LAT[m]
    for lo in lons:
        c = Z[m, np.argmin(abs(LON - lo))]
        n = np.nonzero(c < -3500)[0][-1]
        near = (la <= la[n]) & (la > la[n] - 0.6)
        lats.append(la[np.argmin(np.where(near, c, 0))])
    return lons, np.array(lats)


TROUGH = trough_line()
# the trough's general line, from those points: about 61 degrees east of north
AXIS = dict(lon=135.6, lat=32.45, az=61)
ACROSS = dict(AXIS, az=AXIS["az"] - 90)                      # turned a quarter: y from the sea towards land

VIEWS = {
    "desktop": {
        "ridges": dict(frame=AXIS, near=-260, far=360, step=4.0, left=-170, right=230, land=0.75,
                       cam=dict(dist=600, cam_h=70, target_h=-30, fov_deg=44, y_frac=0.56, x0=10)),
        "sea": dict(frame=ACROSS, near=-120, far=260, step=3.0, left=-420, right=420, land=1.0,
                    cam=dict(dist=360, cam_h=230, target_h=-40, fov_deg=60, y_frac=0.56, x0=0)),
    },
    # the phone: closer and from higher up, so the lines fill the tall screen
    "phone": {
        # the trough climbing the screen as a canyon, the land on the left
        "ridges": dict(frame=AXIS, near=-120, far=330, step=3.0, left=-90, right=130, land=0.75,
                       cam=dict(dist=250, cam_h=260, target_h=-40, fov_deg=28, y_frac=0.53, x0=20)),
        # seamounts at the bottom, the trough across the middle, Shikoku and Kii at the top
        "sea": dict(frame=ACROSS, near=-150, far=200, step=2.0, left=-140, right=140, land=1.0,
                    cam=dict(dist=260, cam_h=260, target_h=-40, fov_deg=30, y_frac=0.42, x0=0)),
    },
}
TEXT = {"ridges": "Profiles across the trough, from off Kyushu towards Suruga Bay",
        "sea": "Profiles along the trough, seen from the Philippine Sea towards Shikoku and Kii"}


def render(name, W, H, out):
    phone = H > W
    V = VIEWS["phone" if phone else "desktop"][name]
    F = Frame(**V["frame"])
    cam = Cam(W, H, **V["cam"])
    rows = np.arange(V["near"], V["far"] + 1e-9, V["step"])
    s = np.linspace(V["left"], V["right"], 3000)
    cv = Canvas(W, H)
    horizon = np.full(W + 2, np.inf)
    for i, t in enumerate(rows):                              # near to far: each line hides what is behind it
        zz = depth(F, s, np.full_like(s, t))
        x, y, _ = cam.project(s, np.full_like(s, t), zz / 1000 * EXAG)
        cols = np.arange(max(int(np.ceil(x.min())), 0), min(int(x.max()), W - 1) + 1)
        if len(cols) < 2:
            continue
        yc, zc, sc = np.interp(cols, x, y), np.interp(cols, x, zz), np.interp(cols, x, s)
        vis = yc < horizon[cols] - 0.5
        horizon[cols] = np.minimum(horizon[cols], yc)
        far = np.clip(1.15 - i / max(len(rows) - 1, 1) * 0.6, 0.55, 1.15)
        w = 0.42 * (1.2 if phone else 1) * far * (0.75 + 0.35 * np.clip(-zc / 4800, 0, 1)) * vis
        w = np.where(zc > 0, w * V["land"], w)
        edge = np.clip(np.minimum(sc - V["left"], V["right"] - sc) / (0.12 * (V["right"] - V["left"])), 0, 1)
        edge = np.minimum(edge, np.clip(np.minimum(cols, W - 1 - cols) / (0.08 * W), 0, 1))
        w = w * edge * edge * (3 - 2 * edge)
        cv.add_polyline(cols, yc, colour(zc), w, step=0.5)
    im = cv.finish(core=0.45, glow=4, glow_amt=0.4, gain=3.0, black=1.5e-2)
    ty = caption(im, "南海トラフ  The Nankai Trough",
            f"{TEXT[name]}, {len(rows)} lines {V['step']:g} km apart, relief {EXAG:.0f}x  ·  ETOPO 2022",
            ramp=[c for _, c in DEPTH[:6]])
    locator(im, *TROUGH, ty)
    save(im, out)


if __name__ == "__main__":
    lo, la = TROUGH
    z = [float(Z[np.argmin(abs(LAT - b)), np.argmin(abs(LON - a))]) for a, b in zip(lo, la)]
    print("trough floor:", ", ".join(f"{a:.1f}E {b:.2f}N {-d:.0f} m" for a, b, d in zip(lo, la, z)))
    for n in sys.argv[1:] or ["ridges", "sea"]:
        for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
            render(n, W, H, f"out/nankai_{n}_{kind}.png")
