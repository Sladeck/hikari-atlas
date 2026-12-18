"""Japan's lights as mountains: the Black Marble night light of the Tokaido megalopolis read as
height and drawn as ridge lines in perspective, like fuji_ridges.py, so Tokyo, Nagoya and Osaka
rise as a range of light out of the dark.

Height is not radiance: NASA's grayscale stretch saturates in the city cores (they are
at full white), so the surface is the light smoothed over a few km, which turns a saturated
plateau into a summit where the lit area is widest. The vertical scale is arbitrary.

Data: night.lights() (NASA Black Marble 2016, Japan's land only).

    python night_ridges.py          # the wallpapers, and the bare frames export_particles.py samples
"""
import numpy as np
from PIL import ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
import night as N
from common import Canvas, caption, save, F_LIGHT, DESKTOP, PHONE
from common import SHOW_LABELS

KM = 111.32


class Cam:
    """Perspective camera looking along +y (north, or Geo's look bearing), dist km out, cam_h km up, aimed at target_h km above the
    view's centre; screen centre at y_frac of the height."""
    def __init__(self, W, H, dist, cam_h, target_h, fov_deg, y_frac):
        self.C = np.array([0.0, -dist, cam_h])
        f = np.array([0.0, 0.0, target_h]) - self.C; self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 0, 1]); self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.F = W / (2 * np.tan(np.radians(fov_deg) / 2))
        self.W, self.H, self.cy = W, H, H * y_frac

    def project(self, x, y, z):
        v = np.stack([x - self.C[0], y - self.C[1], z - self.C[2]], -1)
        d = v @ self.f
        return self.W / 2 + (v @ self.r) / d * self.F, self.cy - (v @ self.u) / d * self.F, d


def surface(A, sigma_km, detail, power, broad=0.0):
    """Light as height, 0..1 (1 = Tokyo): a smoothing that gives each city its shape, plus some of
    the finer light so the suburbs keep their own hills."""
    px_km = KM / N.PX                                    # one source pixel north-south, km
    S = gaussian_filter(A, sigma_km / px_km) + detail * gaussian_filter(A, 1.0 / px_km)
    if broad:                                            # the size of the whole lit area: a saturated core becomes a dome
        S = S + broad * gaussian_filter(A, 15 / px_km)
    return (S / S.max()) ** power


class Geo:
    """km across / along the view from a centre <-> lon / lat. look: the compass bearing the camera
    looks along (0 = north, the camera to the south; 254 = west-south-west, from Tokyo to Osaka)."""
    def __init__(self, lon, lat, look=0.0):
        self.lon, self.lat, self.k = lon, lat, np.cos(np.radians(lat))
        self.fe, self.fn = np.sin(np.radians(look)), np.cos(np.radians(look))

    def lonlat(self, x, y):
        e, n = x * self.fn + y * self.fe, -x * self.fe + y * self.fn
        return self.lon + e / (KM * self.k), self.lat + n / KM

    def en(self, lon, lat):
        e, n = (lon - self.lon) * KM * self.k, (lat - self.lat) * KM
        return e * self.fn - n * self.fe, e * self.fe + n * self.fn


def height(S, G, e, n):
    lon, lat = G.lonlat(e, n)
    return map_coordinates(S, [(N.LAT1 - lat) * N.PX - 0.5, (lon - N.LON0) * N.PX - 0.5], order=1, cval=0.0)


# the Tokaido megalopolis from the Pacific: Osaka at the left, Tokyo at the right
CITIES = [(139.767, 35.681, "東京  Tokyo"), (139.638, 35.444, "横浜  Yokohama"), (136.882, 35.171, "名古屋  Nagoya"),
          (135.502, 34.694, "大阪  Osaka"), (135.768, 35.012, "京都  Kyoto"), (138.383, 34.976, "静岡  Shizuoka"),
          (137.727, 34.711, "浜松  Hamamatsu")]
VIEW = {"desktop": dict(centre=(137.55, 35.2), near=-80, far=120, step=1.25, half=300, top=66.0,
                        surf=(3.0, 0.3, 1.3, 1.5), cities=[0, 2, 3, 4, 5, 6],
                        cam=dict(dist=470, cam_h=175, target_h=0, fov_deg=60, y_frac=0.60)),
        # the phone looks along the corridor instead, from high above beyond Tokyo (to the
        # east-north-east) towards Osaka: the 400 km run down the screen, Tokyo in front, Nagoya and
        # Osaka far off, Shizuoka and Hamamatsu along the coast at the left
        "phone": dict(centre=(137.6, 35.1), look=254, near=-260, far=230, step=2.5, half=90, top=55.0,
                      surf=(3.0, 0.3, 1.3, 1.5), cities=[0, 1, 2, 3, 5, 6], where="Tokyo to Osaka, seen from beyond Tokyo",
                      cam=dict(dist=360, cam_h=320, target_h=0, fov_deg=34, y_frac=0.42)),
        # the front page's particles (export_particles.py) keep the earlier phone view: Tokyo's dome
        "front": dict(centre=(139.62, 35.62), near=-45, far=75, step=1.2, half=95, top=55.0,
                      surf=(3.0, 0.3, 1.3, 1.5), cities=[0],
                      cam=dict(dist=210, cam_h=95, target_h=8, fov_deg=36, y_frac=0.58))}


def render(W, H, out, A, view=None, bare=False):
    """bare: the lines alone, no labels or caption (the front page's particles, export_particles.py)."""
    phone = H > W
    V = view or VIEW["phone" if phone else "desktop"]
    S = surface(A, *V["surf"])
    G = Geo(*V["centre"], V.get("look", 0.0))
    cam = Cam(W, H, **V["cam"])
    z = min(W, H) / 2160 if not phone else W / 1290 * 0.75
    rows = np.arange(V["near"], V["far"] + 1e-9, V["step"])
    s = np.linspace(-V["half"], V["half"], 3000)
    cv = Canvas(W, H)
    horizon = np.full(W + 2, np.inf)
    for i, t in enumerate(rows):                         # near to far: each line hides what is behind it
        h = height(S, G, s, np.full_like(s, t))
        x, y, d = cam.project(s, np.full_like(s, t), h * V["top"])
        cols = np.arange(max(int(np.ceil(x.min())), 0), min(int(x.max()), W - 1) + 1)
        if len(cols) < 2:
            continue
        yc, hc, sc = np.interp(cols, x, y), np.interp(cols, x, h), np.interp(cols, x, s)
        vis = yc < horizon[cols] - 0.5
        horizon[cols] = np.minimum(horizon[cols], yc)
        far = np.clip(1.1 - i / max(len(rows) - 1, 1) * 0.5, 0.6, 1.1)
        w = 0.5 * (1.2 if phone else 1) * far * (0.02 + 0.98 * hc ** 0.7) * vis
        edge = np.clip((V["half"] - np.abs(sc)) / (0.2 * V["half"]), 0, 1)
        edge = np.minimum(edge, np.clip(np.minimum(cols, W - 1 - cols) / (0.1 * W), 0, 1))
        w = w * edge * edge * (3 - 2 * edge)
        cv.add_polyline(cols, yc, N.lamp(np.clip(hc, 0, 1) ** 0.8), w, step=0.5)
    im = cv.finish(core=0.45 * max(1, z), glow=4 * z, glow_amt=0.45, gain=3.0, black=1.5e-2)
    if bare:
        save(im, out)
        return

    if SHOW_LABELS:                                   # labels on the picture: off, these are wallpapers
        d = ImageDraw.Draw(im)
        u = H / 2160 if not phone else W / 1290 * 0.9
        f = ImageFont.truetype(F_LIGHT, int(17 * u))
        grey = (110, 110, 110)
        for j in V.get("cities", range(len(CITIES))):
            lon, lat, name = CITIES[j]
            e, n = G.en(lon, lat)
            # the highest point of the surface within 6 km: where the summit actually is
            ee, nn = np.meshgrid(np.linspace(-6, 6, 25), np.linspace(-6, 6, 25))
            hh = height(S, G, e + ee.ravel(), n + nn.ravel())
            k = np.argmax(hh)
            hx, hy, _ = cam.project(np.array([e + ee.ravel()[k]]), np.array([n + nn.ravel()[k]]), np.array([hh[k] * V["top"]]))
            hx, hy = float(hx[0]), float(hy[0])
            if not (0 < hx < W and 0 < hy < H):
                continue
            # from the summit up past the skyline; looking along the corridor the near cities stand in
            # front of the far ones, so each label sits just above its own summit instead
            top = hy if V.get("look") else horizon[max(int(hx) - 4, 0):int(hx) + 5].min()
            d.line([(hx, hy - 14 * u), (hx, top - 60 * u)], fill=grey, width=max(1, int(u)))
            d.text((hx, top - 72 * u), name, font=f, fill=grey, anchor="ms",                   # a dark halo where it sits on the lines
                   stroke_width=int(4 * u) if V.get("look") else 0, stroke_fill=(0, 0, 0))
    where = V.get("where", "Tokyo to Osaka from the Pacific")
    caption(im, "光の山  Mountains of light",
            f"{where}, the light at night drawn as height  ·  NASA Black Marble",
            ramp=[c for _, c in N.LAMP])
    save(im, out)


if __name__ == "__main__":
    A = N.lights()
    render(*DESKTOP, "out/night_ridges_desktop.png", A)
    render(*PHONE, "out/night_ridges_phone.png", A)
    render(*DESKTOP, "out/night_ridges_bare_desktop.png", A, bare=True)
    render(*PHONE, "out/night_ridges_bare_phone.png", A, VIEW["front"], bare=True)
