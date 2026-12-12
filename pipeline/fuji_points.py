"""Mount Fuji as a 3D cloud of light: the front page's WebGL view, rendered as a wallpaper.

Points along every 10 m contour ring from 1,000 m to the summit, at their real positions and
true vertical scale, seen on the desktop with the same tilted perspective camera as ParticleStage.vue
(scene 'fuji3d'; the phone looks down more steeply, PHONE_VIEW),
with ~10x more points than the browser draws. Colour = height (the red-Fuji ramp). Points
hidden behind the near slope are left out, so the far rings do not show through the cone.
"""
import numpy as np
from scipy.ndimage import grey_erosion
import fuji as F
from common import Canvas, caption, save, DESKTOP, PHONE

KM, k = 111.32, np.cos(np.radians(F.SUMMIT[1]))
rng = np.random.default_rng(11)

pts = []
for lev, c in F.CONTOURS:
    if lev < 1000:
        continue
    lon = F.LON0 + c[:, 1] * F.RES; lat = F.LAT0 - c[:, 0] * F.RES
    x = (lon - F.SUMMIT[0]) * KM * k; y = (lat - F.SUMMIT[1]) * KM
    keep = np.hypot(x, y) < 13.5
    if keep.sum() < 3:
        continue
    # densify along the ring so points are spread evenly, not clumped at raw vertices
    xs, ys = x[keep], y[keep]
    seg = np.hypot(np.diff(xs), np.diff(ys)); L = np.concatenate([[0], np.cumsum(seg)])
    n = max(3, int(L[-1] / 0.012))
    t = np.sort(rng.random(n)) * L[-1]
    pts.append(np.stack([np.interp(t, L, xs), np.interp(t, L, ys), np.full(n, lev / 1000.0)], 1))
P = np.concatenate(pts)
print(len(P), "points on the rings")

ROT = 0.95          # turned a little past the browser's opening angle: the Hōei crater faces us


# the phone looks down more steeply and closer: from the browser's ~11.5 degrees the cone was a thin
# band across the tall screen; from above, its flanks run down the screen (tilt, zoom, lift)
PHONE_VIEW = dict(tilt=np.radians(28), zoom=5.0, lift=0.05)


def project(P, W, H):
    """Same maths as the WebGL vertex shader (fuji3d branch) on the desktop; the phone tilts further."""
    x, y = P[:, 0] / 13.5, P[:, 1] / 13.5
    z = (P[:, 2] - 1.9) / 13.5                        # true vertical scale, as x and y
    c, s = np.cos(ROT), np.sin(ROT)
    rx, ry = x * c - y * s, x * s + y * c
    a = W / H
    if a >= 1:
        persp = 1.0 / (1.0 + ry * 0.28)
        qx, qy = rx * persp * 0.92, (z * 0.98 + ry * 0.20 - 0.10) * persp * 0.92   # looking down ~11.5°
        cx, cy = qx / a * 2.5, qy * 2.5 + 0.02            # zoomed in: the cone fills the frame
        return (cx * 0.5 + 0.5) * W, (0.5 - cy * 0.5) * H, persp, ry
    t = PHONE_VIEW["tilt"]
    d = ry * np.cos(t) - z * np.sin(t)                # depth along the line of sight
    persp = 1.0 / (1.0 + d * 0.28)
    qx, qy = rx * persp * 0.92, (z * np.cos(t) + ry * np.sin(t) + PHONE_VIEW["lift"]) * persp * 0.92
    cx, cy = qx * PHONE_VIEW["zoom"], qy * a * PHONE_VIEW["zoom"]
    return (cx * 0.5 + 0.5) * W, (0.5 - cy * 0.5) * H, persp, d


def hidden(sx, sy, depth, W, H, q=4):
    """Points behind the near slope: a depth buffer built from the points themselves (nearest per
    quarter-res pixel, eroded so the gaps between rings close)."""
    zb = np.full((H // q + 1, W // q + 1), np.inf, np.float32)
    ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    xi, yi = (sx[ok] / q).astype(int), (sy[ok] / q).astype(int)
    np.minimum.at(zb, (yi, xi), depth[ok].astype(np.float32))
    zb = grey_erosion(zb, size=(5, 5))
    out = np.zeros(len(sx), bool)
    out[ok] = depth[ok] > zb[yi, xi] + 0.04         # 0.04 = about 540 m behind the nearest surface
    return out


def render(W, H, out):
    phone = H > W
    sx, sy, persp, depth = project(P, W, H)
    behind = hidden(sx, sy, depth, W, H)
    col = F.ecolor(P[:, 2] * 1000)
    h = P[:, 2] / 3.776
    fade = np.clip((P[:, 2] - 1.0) / 0.7, 0, 1) ** 1.6     # low rings dissolve instead of ending on a hard edge
    w = (0.15 + 0.85 * h ** 1.2) * fade * persp * 0.06 * (1.5 * (PHONE_VIEW["zoom"] / 2.8) ** 2 if phone else 1) * ~behind     # brighter: the far side no longer adds its light
    cv = Canvas(W, H)
    cv.add_points(sx, sy, col, w)
    z = min(W, H) / 2160
    im = cv.finish(core=0.9 * max(1, z), glow=6 * z, glow_amt=0.55, gain=4.2, black=1.5e-2)
    caption(im, "富士山  Mount Fuji in points", "A point on every 10 m contour from 1,000 m up, at its real place in 3D",
            ramp=F.RAMP)
    save(im, out)


if __name__ == "__main__":
    render(*DESKTOP, "out/fuji_points_desktop.png")
    render(*PHONE, "out/fuji_points_phone.png")
