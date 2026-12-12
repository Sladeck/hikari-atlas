"""The Japan Trench in ridge lines: the seafloor off Tohoku drawn as profiles across the trench,
stacked up its length and seen from the south, like fuji_ridges.py and night_ridges.py. Each line
is the floor from the slope off Honshu out over the trench to the Pacific plate; the trench is the deep
V that runs away into the distance, and the land rises at the left.

The frame turns with the trench (its general line runs roughly 15 to 20 degrees east of north here),
so every line crosses it about square. Depth is drawn exaggerated (EXAG times), or 8 km of depth under 400 km of
width would be a scratch. Colour is depth, from pale shelf to violet at the bottom.

Data: ETOPO 2022 60 arc-second relief (dl/topo/etopo2022_60s_japan.nc, as tsunami_japan.py).

    python trench_ridges.py          # out/trench_ridges_{desktop,phone}.png
"""
import numpy as np
from scipy.io import netcdf_file
from scipy.ndimage import gaussian_filter, map_coordinates
from common import Canvas, caption, save, dl, DESKTOP, PHONE

KM = 111.32
EXAG = 8.0

f = netcdf_file(dl("topo", "etopo2022_60s_japan.nc"), mmap=False)
LAT = f.variables["latitude"][:].astype(np.float64)
LON = f.variables["longitude"][:].astype(np.float64)
Z = f.variables["z"][:].astype(np.float32)                 # metres, rows south to north
f.close()
DLON, DLAT = LON[1] - LON[0], LAT[1] - LAT[0]

# depth colour: pale at the shelf, blue down the slope, violet at the trench floor; land warm and dim
DEPTH = [(-9500, (0.42, 0.22, 0.95)), (-7500, (0.30, 0.34, 1.00)), (-5500, (0.20, 0.55, 1.00)),
         (-3000, (0.25, 0.78, 1.00)), (-800, (0.55, 0.92, 1.00)), (-50, (0.85, 0.98, 1.00)),
         (0, (1.00, 0.80, 0.55)), (2000, (1.00, 0.95, 0.85))]


def colour(z):
    ks = np.array([k for k, _ in DEPTH], float); cs = np.array([c for _, c in DEPTH])
    return np.stack([np.interp(z, ks, cs[:, i]) for i in range(3)], -1).astype(np.float32)


class Frame:
    """km across (x, east of the axis) and along (y, up the axis) a line through (lon, lat) at az
    degrees east of north <-> lon / lat."""
    def __init__(self, lon, lat, az):
        self.lon, self.lat, self.k = lon, lat, np.cos(np.radians(lat))
        a = np.radians(az)
        self.along = np.array([np.sin(a), np.cos(a)])         # (east, north) of the axis
        self.across = np.array([np.cos(a), -np.sin(a)])

    def lonlat(self, x, y):
        e = x * self.across[0] + y * self.along[0]
        n = x * self.across[1] + y * self.along[1]
        return self.lon + e / (KM * self.k), self.lat + n / KM

    def xy(self, lon, lat):
        e, n = (lon - self.lon) * KM * self.k, (lat - self.lat) * KM
        return e * self.across[0] + n * self.across[1], e * self.along[0] + n * self.along[1]


ZS = gaussian_filter(Z, 0.7)                                # the 1.85 km grid, its stair steps softened


def depth(F, x, y):
    lon, lat = F.lonlat(x, y)
    return map_coordinates(ZS, [(lat - LAT[0]) / DLAT, (lon - LON[0]) / DLON], order=1, mode="nearest")


class Cam:
    """Perspective camera behind the near end of the axis (y = -dist), cam_h km up, aimed at the axis
    target_h km up; screen centre at y_frac of the height."""
    def __init__(self, W, H, dist, cam_h, target_h, fov_deg, y_frac, x0=0.0):
        self.C = np.array([x0, -dist, cam_h])
        f = np.array([x0, 0.0, target_h]) - self.C; self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 0, 1]); self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.F = W / (2 * np.tan(np.radians(fov_deg) / 2))
        self.W, self.H, self.cy = W, H, H * y_frac

    def project(self, x, y, z):
        v = np.stack([x - self.C[0], y - self.C[1], z - self.C[2]], -1)
        d = v @ self.f
        return self.W / 2 + (v @ self.r) / d * self.F, self.cy - (v @ self.u) / d * self.F, d


# the axis: the trench off Miyagi, turned to run up its length
AXIS = dict(lon=143.9, lat=38.2, az=20)
VIEW = {"desktop": dict(near=-200, far=420, step=4.0, left=-280, right=200,
                        cam=dict(dist=560, cam_h=90, target_h=-50, fov_deg=42, y_frac=0.54, x0=-40)),
        # the phone: from higher up, so the trench climbs the screen as a canyon
        "phone": dict(near=-150, far=460, step=4.0, left=-200, right=160,
                      cam=dict(dist=330, cam_h=330, target_h=-60, fov_deg=38, y_frac=0.56, x0=-20))}


def render(W, H, out, view=None, bare=False):
    phone = H > W
    V = view or VIEW["phone" if phone else "desktop"]
    F = Frame(AXIS["lon"], AXIS["lat"], AXIS["az"])
    cam = Cam(W, H, **V["cam"])
    z = min(W, H) / 2160 if not phone else W / 1290 * 0.75
    rows = np.arange(V["near"], V["far"] + 1e-9, V["step"])
    s = np.linspace(V["left"], V["right"], 3000)
    cv = Canvas(W, H)
    horizon = np.full(W + 2, np.inf)
    deepest = (0.0, None)
    for i, t in enumerate(rows):                              # near to far: each line hides what is behind it
        zz = depth(F, s, np.full_like(s, t))
        k = np.argmin(zz)
        if zz[k] < deepest[0]:
            deepest = (float(zz[k]), (float(s[k]), float(t)))
        x, y, _ = cam.project(s, np.full_like(s, t), zz / 1000 * EXAG)
        cols = np.arange(max(int(np.ceil(x.min())), 0), min(int(x.max()), W - 1) + 1)
        if len(cols) < 2:
            continue
        yc, zc, sc = np.interp(cols, x, y), np.interp(cols, x, zz), np.interp(cols, x, s)
        vis = yc < horizon[cols] - 0.5
        horizon[cols] = np.minimum(horizon[cols], yc)
        far = np.clip(1.15 - i / max(len(rows) - 1, 1) * 0.6, 0.55, 1.15)
        # the deep floor glows a little more, so the trench reads as light, not as a hole
        w = 0.42 * (1.2 if phone else 1) * far * (0.75 + 0.35 * np.clip(-zc / 8000, 0, 1)) * vis
        w = np.where(zc > 0, w * 0.6, w)                        # land quieter than the sea floor
        edge = np.clip(np.minimum(sc - V["left"], V["right"] - sc) / (0.12 * (V["right"] - V["left"])), 0, 1)
        edge = np.minimum(edge, np.clip(np.minimum(cols, W - 1 - cols) / (0.08 * W), 0, 1))
        w = w * edge * edge * (3 - 2 * edge)
        cv.add_polyline(cols, yc, colour(zc), w, step=0.5)
    im = cv.finish(core=0.45 * max(1, z), glow=4 * z, glow_amt=0.4, gain=3.0, black=1.5e-2)
    if bare:
        save(im, out)
        return deepest

    lon, lat = F.lonlat(*deepest[1])
    print(f"deepest on the drawn floor: {-deepest[0]:.0f} m at {lat:.2f} N {lon:.2f} E")
    caption(im, "日本海溝  The Japan Trench",
            f"The sea floor off Tohoku seen from the south, {len(rows)} profiles {V['step']:g} km apart, "
            f"depth {EXAG:.0f}x  ·  ETOPO 2022",
            ramp=[c for _, c in DEPTH[:6]])
    save(im, out)
    return deepest


if __name__ == "__main__":
    render(*DESKTOP, "out/trench_ridges_desktop.png")
    render(*PHONE, "out/trench_ridges_phone.png")
