"""Shared helpers for the Hikari Atlas wallpapers: additive light on pure black.

Everything is accumulated into a float RGB buffer (light adds up, never paints over),
blurred into a soft core + wide glow, tone-mapped with 1 - exp(-x) and saved as PNG
with every unlit pixel forced to exactly #000000.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

DESKTOP, PHONE = (3840, 2160), (1290, 2796)

HERE = os.path.dirname(os.path.abspath(__file__))
# raw downloaded datasets (see README, "Data"); pipeline/dl/ by default, or set HIKARI_DL
DL = os.environ.get("HIKARI_DL", os.path.join(HERE, "dl"))
# the website's public folder, where export_web.py and export_particles.py write by default
WEB_PUBLIC = os.path.join(HERE, "..", "public")


def dl(*parts):
    return os.path.join(DL, *parts)


def _font(*c):
    p = next((p for p in c if os.path.exists(p)), None)
    if p is None:
        raise FileNotFoundError("no CJK font found for captions; install Noto Sans CJK or add a path in common.py: "
                                + ", ".join(c))
    return p

F_LIGHT = _font("/usr/share/fonts/opentype/noto/NotoSansCJK-Light.ttc",
                "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc")
F_REG = _font("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/System/Library/Fonts/ヒラギノ角ゴシック W5.ttc")


class Canvas:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.buf = np.zeros((H, W, 3), np.float32)

    @property
    def phone(self):
        return self.H > self.W

    def add_points(self, x, y, rgb, w=1.0):
        """Bilinear (sub-pixel) additive deposit of N points. rgb: (N,3) or (3,)"""
        x = np.asarray(x, np.float32); y = np.asarray(y, np.float32)
        rgb = np.broadcast_to(np.asarray(rgb, np.float32), (len(x), 3))
        w = np.broadcast_to(np.asarray(w, np.float32), (len(x),))
        x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64)
        fx, fy = x - x0, y - y0
        for dx, dy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)),
                           (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            xi, yi = x0 + dx, y0 + dy
            ok = (xi >= 0) & (xi < self.W) & (yi >= 0) & (yi < self.H)
            for c in range(3):
                np.add.at(self.buf[..., c], (yi[ok], xi[ok]), (rgb[ok, c] * w[ok] * ww[ok]))

    def add_polyline(self, x, y, rgb, w=1.0, step=0.6):
        """Densify a polyline into samples every `step` px (colour/weight interpolated)."""
        x = np.asarray(x, np.float32); y = np.asarray(y, np.float32)
        if len(x) < 2:
            return
        rgb = np.broadcast_to(np.asarray(rgb, np.float32), (len(x), 3))
        w = np.broadcast_to(np.asarray(w, np.float32), (len(x),))
        seg = np.hypot(np.diff(x), np.diff(y))
        n = np.maximum(1, np.ceil(seg / step).astype(int))
        idx = np.repeat(np.arange(len(seg)), n)
        t = np.concatenate([np.arange(k) / k for k in n]).astype(np.float32)
        X = x[idx] + (x[idx + 1] - x[idx]) * t
        Y = y[idx] + (y[idx + 1] - y[idx]) * t
        C = rgb[idx] + (rgb[idx + 1] - rgb[idx]) * t[:, None]
        Wt = (w[idx] + (w[idx + 1] - w[idx]) * t) * step   # constant brightness per px length
        self.add_points(X, Y, C, Wt)

    def finish(self, core=0.8, glow=5.0, glow_amt=0.35, gain=1.0, gamma=0.85, black=6e-3):
        b = self.buf
        out = np.empty_like(b)
        for c in range(3):
            out[..., c] = gaussian_filter(b[..., c], core) + glow_amt * gaussian_filter(b[..., c], glow)
        img = np.clip(1.0 - np.exp(-out * gain), 0, 1) ** gamma
        arr = (img * 255 + 0.5).astype(np.uint8)
        arr[out.max(-1) * gain < black] = 0          # guaranteed true black
        return Image.fromarray(arr)


# captions are drawn on a plate (plate()); HIKARI_CAPTION=text brings back the old plain text
CAPTION = os.environ.get("HIKARI_CAPTION", "plate")
# wallpapers carry only the plate's title and description: no labels, axes or north arrows on the
# picture, and no colour key or source line on the plate (the chapter page gives those).
# HIKARI_LABELS=1 brings them all back.
SHOW_LABELS = os.environ.get("HIKARI_LABELS") == "1"


def _as_plate(im, title, desc, ramp, phone):
    """The usual caption arguments, drawn as a plate: "富士山  Mount Fuji" gives the Japanese name and
    the title, "what it shows  ·  source" the description and the source, and the ramp the key and
    the plate's light (its most vivid colour)."""
    import re
    m = re.match(r"^([^\x00-\x7f][^ ]*?)\s{2,}(.*)$", title)
    jp, en = (m.group(1), m.group(2)) if m else ("", title)
    what, src = (desc.rsplit("  ·  ", 1) + [""])[:2] if "  ·  " in desc else (desc, "")
    if ramp is not None:
        r = np.asarray(ramp, np.float32)
        acc = r[np.argmax(r.max(1) - r.min(1) + 0.3 * r.max(1))]
    else:
        acc = (0.75, 0.75, 0.75)
    plate(im, jp, en, what, src, accent=tuple(acc), ramp=ramp, phone=phone)
    return _PLATE_TOP[0]


_PLATE_TOP = [0]
_PLATE_RECT = [None]                                       # the last plate drawn (x0, y0, x1, y1), until saved


def caption(im, title, desc="", ramp=None, phone=None):
    """The caption, bottom-left. By default on a plate (plate(), through _as_plate()); it returns the
    plate's top (y), so locator() can sit above it.
    With HIKARI_CAPTION=text, the old plain text: a short title, and under it a smaller dim line saying
    what the picture is, led by an optional thin colour bar (list of rgb 0..1). The description wraps
    onto more lines rather than run past the strip export_particles.py blanks, and a soft halo dims the
    light under the words so they read over any picture. Returns the title's baseline (y)."""
    if CAPTION == "plate":
        return _as_plate(im, title, desc, ramp, phone)
    if not SHOW_LABELS:                                    # as plate(): no colour bar, no source
        ramp, desc = None, desc.rsplit("  ·  ", 1)[0]
    _PLATE_RECT[0] = "text"                                # save() records that this render has no plate
    W, H = im.size
    phone = H > W if phone is None else phone
    u = H / 2160 if not phone else W / 1290 * 0.9
    ft = ImageFont.truetype(F_LIGHT, int(40 * u))
    fd = ImageFont.truetype(F_LIGHT, int(23 * u))
    x = int(W * (0.06 if phone else 0.025))
    y = int(H - (150 * u if phone else 60 * u))          # the last line's middle, clear of a phone's home bar
    lw, lh = int(70 * u), max(2, int(3 * u))
    tx = x + lw + 14 * u if ramp is not None else x
    limit = W * (0.8 if phone else 0.6) - tx              # what export_particles.py blanks
    rows = []
    # too long for one line: break first before the source (after the last "  ·  "), then between words
    parts = desc.rsplit("  ·  ", 1) if desc and fd.getlength(desc) > limit else [desc] if desc else []
    for part in parts:
        rows.append("")
        for word in part.split(" "):
            if rows[-1] and fd.getlength(rows[-1] + " " + word) > limit:
                rows.append("")
            rows[-1] += (" " if rows[-1] else "") + word
    step = 30 * u
    first = y - step * (len(rows) - 1)                    # the first description line's middle
    ty = first - 26 * u if rows or ramp is not None else y + 12 * u
    lines = [((x, ty), title, ft, (170, 170, 170), "ls")]
    lines += [((tx, first + i * step), r, fd, (110, 110, 110), "lm") for i, r in enumerate(rows)]

    mask = Image.new("L", im.size, 0)                    # the halo: the words' shapes, grown and blurred
    md = ImageDraw.Draw(mask)
    for pos, text, f, _, anchor in lines:
        md.text(pos, text, font=f, fill=255, anchor=anchor, stroke_width=int(10 * u), stroke_fill=255)
    if ramp is not None:
        md.rectangle([x, first - 4 * lh, x + lw, first + 4 * lh], fill=255)
    m = gaussian_filter(np.asarray(mask, np.float32) / 255, 14 * u)
    a = np.asarray(im.convert("RGB"), np.float32) * (1 - np.clip(m * 1.8, 0, 0.94))[..., None]
    im.paste(Image.fromarray((a + 0.5).astype(np.uint8)))

    d = ImageDraw.Draw(im)
    if ramp is not None:
        ramp = np.asarray(ramp, np.float32)
        for i in range(lw):
            p = i / max(1, lw - 1) * (len(ramp) - 1)
            k, t = int(p), p - int(p)
            c = ramp[k] * (1 - t) + ramp[min(k + 1, len(ramp) - 1)] * t
            d.line([(x + i, first - lh // 2), (x + i, first - lh // 2 + lh)], fill=tuple(int(v * 255 * 0.6) for v in c))
    for pos, text, f, fill, anchor in lines:
        d.text(pos, text, font=f, fill=fill, anchor=anchor)
    return ty


def plate(im, jp, title, desc, source, accent=(0.6, 0.85, 1.0), ramp=None, ramp_ends=None, phone=None):
    """The caption on a plate: a black rounded panel (true black inside, for OLED), a thin edge in
    the picture's own light, the Japanese name in that light, the English title, what the picture
    shows, and (with HIKARI_LABELS=1 only) a last line with the colour key and the source, small and dim.
    Desktop: the Japanese name large in a column of its own, bottom-left. Phone: compact, the name and
    the title on one line, low on the screen but clear of the home bar."""
    if not SHOW_LABELS:
        source, ramp, ramp_ends = None, None, None
    W, H = im.size
    phone = H > W if phone is None else phone
    acc = np.asarray(accent, np.float32)
    col = lambda k: tuple(int(v * 255 * k) for v in acc)
    if phone:
        u = W / 1290
        fj, ft = ImageFont.truetype(F_REG, int(46 * u)), ImageFont.truetype(F_LIGHT, int(34 * u))
        fd, fs = ImageFont.truetype(F_LIGHT, int(23 * u)), ImageFont.truetype(F_LIGHT, int(19 * u))
        pad, lh = 28 * u, 32 * u
        x0, y1 = W * 0.06, H - 150 * u
        maxw = W * 0.88 - 2 * pad
        tx0 = pad                                                     # one column; the name leads the title
    else:
        u = H / 2160
        fj, ft = ImageFont.truetype(F_REG, int(64 * u)), ImageFont.truetype(F_LIGHT, int(36 * u))
        fd, fs = ImageFont.truetype(F_LIGHT, int(22 * u)), ImageFont.truetype(F_LIGHT, int(18 * u))
        pad, lh = 34 * u, 32 * u
        x0, y1 = W * 0.025, H - 64 * u
        jw = fj.getlength(jp) if jp else 0
        tx0 = pad + jw + 30 * u if jp else pad                        # the text column, after the name
        maxw = W * 0.36 - tx0 - pad                                   # a readable measure
    rows = []
    for word in desc.split(" "):
        if rows and fd.getlength(rows[-1] + " " + word) <= maxw:
            rows[-1] += " " + word
        else:
            rows.append(word)
    rw, rh = int((120 if phone else 150) * u), max(2, int(4 * u))
    key = ramp is not None
    tail = (ramp_ends + "    " if ramp_ends else "") + (source or "")
    tail_x = (rw + 16 * u) if key else 0
    head_w = (fj.getlength(jp) + 18 * u if (phone and jp) else 0) + ft.getlength(title)
    textw = max([head_w] + [fd.getlength(r) for r in rows] + [tail_x + fs.getlength(tail)])
    head_h = (fj.size if phone and jp else ft.size) * 1.15
    body_h = head_h + 10 * u + len(rows) * lh + ((8 * u + max(fs.size, rh) * 1.3) if (key or tail) else 0)
    ph = max(body_h, 0 if phone or not jp else fj.size * 1.2) + 2 * pad
    pw = tx0 + textw + pad
    y0 = y1 - ph
    r = (14 if phone else 18) * u

    # the panel: black inside, and a short soft shadow so its edge does not cut the light abruptly
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([x0, y0, x0 + pw, y1], r, fill=255)
    mf = np.asarray(m, np.float32) / 255
    mm = np.maximum(mf, gaussian_filter(mf, 12 * u) * 0.7)
    a = np.asarray(im.convert("RGB"), np.float32) * (1 - np.clip(mm, 0, 1))[..., None]
    a = (a + 0.5).astype(np.uint8)
    a[mf > 0] = 0
    im.paste(Image.fromarray(a))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0, y0, x0 + pw, y1], r, outline=col(0.32), width=max(1, int(1.5 * u)))

    tx, y = x0 + tx0, y0 + pad
    if phone:
        base = y + head_h * 0.82                                      # the name and the title share a baseline
        hx = tx
        if jp:
            d.text((hx, base), jp, font=fj, fill=col(0.85), anchor="ls")
            hx += fj.getlength(jp) + 18 * u
        d.text((hx, base), title, font=ft, fill=(215, 215, 215), anchor="ls")
    else:
        if jp:
            d.text((x0 + pad, y0 + pad), jp, font=fj, fill=col(0.85), anchor="lt")
            lx = x0 + pad + jw + 15 * u
            d.line([(lx, y0 + pad * 0.9), (lx, y1 - pad * 0.9)], fill=col(0.25), width=max(1, int(u)))
        d.text((tx, y), title, font=ft, fill=(215, 215, 215), anchor="lt")
    y += head_h + 10 * u
    for row in rows:
        d.text((tx, y), row, font=fd, fill=(135, 135, 135), anchor="lt")
        y += lh
    if key or tail:
        mid = y + 8 * u + max(fs.size, rh) * 0.55
        if key:
            rmp = np.asarray(ramp, np.float32)
            for i in range(rw):
                p = i / (rw - 1) * (len(rmp) - 1); k = int(p); t = p - k
                cc = rmp[k] * (1 - t) + rmp[min(k + 1, len(rmp) - 1)] * t
                d.line([(tx + i, mid - rh / 2), (tx + i, mid + rh / 2)], fill=tuple(int(v * 255 * 0.8) for v in cc))
        if tail:
            d.text((tx + tail_x, mid), tail, font=fs, fill=(105, 105, 105), anchor="lm")
    _PLATE_TOP[0] = y0
    _PLATE_RECT[0] = (x0, y0, x0 + pw, y1)
    return im


def save(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if _PLATE_RECT[0] is not None:                         # where the plate sits, for export_particles.py
        import json                                        # one line per render, appended (scripts run in parallel)
        rect = None if _PLATE_RECT[0] == "text" else [round(v) for v in _PLATE_RECT[0]]   # None: plain text caption
        with open(os.path.join(HERE, "out", "captions.jsonl"), "a") as f:
            f.write(json.dumps({os.path.splitext(os.path.basename(path))[0]: rect}) + "\n")
        _PLATE_RECT[0] = None
    im.save(path, optimize=True)
    a = np.asarray(im)
    print(f"{path}: black={(a.max(-1) == 0).mean():.1%}")


class EquiProj:
    """lon/lat -> pixels, equirectangular with cos(lat0) scaling, fit a box into the canvas."""
    def __init__(self, W, H, lon0, lon1, lat0, lat1, margin=0.02, mode="fit"):
        self.k = np.cos(np.radians((lat0 + lat1) / 2))
        bw, bh = (lon1 - lon0) * self.k, lat1 - lat0
        sx, sy = W * (1 - 2 * margin) / bw, H * (1 - 2 * margin) / bh
        self.s = min(sx, sy) if mode == "fit" else max(sx, sy)   # "fill" crops
        self.cx, self.cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
        self.W, self.H = W, H

    def __call__(self, lon, lat):
        return (self.W / 2 + (np.asarray(lon) - self.cx) * self.k * self.s,
                self.H / 2 - (np.asarray(lat) - self.cy) * self.s)


def flower_sprite(r, rot=0.0, petals=5):
    """Soft five-petal blossom of radius r px (float alpha map), notched petal tips."""
    n = int(np.ceil(r * 1.3)) * 2 + 1
    yy, xx = np.mgrid[:n, :n] - n // 2
    ang = np.arctan2(yy, xx) + rot
    rad = np.hypot(xx, yy) / r
    k = petals * ang / 2
    petal = np.abs(np.cos(k))                        # petal lobes
    notch = 1 - 0.25 * np.exp(-((np.abs(np.sin(k * 2))) / 0.15) ** 2) * (rad > 0.6)
    edge = petal ** 0.6 * notch
    a = np.clip((edge - rad) * 3.0, 0, 1)            # soft edge
    a += 0.6 * np.exp(-(rad / 0.18) ** 2)            # bright centre
    return a.astype(np.float32)


def add_sprite(canvas, x, y, sprite, rgb, w=1.0):
    h = sprite.shape[0] // 2
    xi, yi = int(round(x)), int(round(y))
    x0, x1 = max(xi - h, 0), min(xi + h + 1, canvas.W)
    y0, y1 = max(yi - h, 0), min(yi + h + 1, canvas.H)
    if x0 >= x1 or y0 >= y1:
        return
    s = sprite[y0 - (yi - h):y1 - (yi - h), x0 - (xi - h):x1 - (xi - h)]
    canvas.buf[y0:y1, x0:x1] += (s * w)[..., None] * np.asarray(rgb, np.float32)


def locator(im, lon, lat, title_y, phone=None, size=230):
    """A small outline of Japan's four main islands above the caption, with a dot where the picture
    is, so a close-up says where in Japan it stands. lon/lat may be arrays (a line, e.g. a trough).
    title_y: what caption() returns: the plate's top (or, with HIKARI_CAPTION=text, the title's
    baseline, which rises when the description wraps)."""
    from rivers import japan_polygons
    W, H = im.size
    phone = H > W if phone is None else phone
    u = H / 2160 if not phone else W / 1290 * 0.9
    L0, L1, A0, A1 = 129.2, 146.0, 30.8, 45.6
    k = np.cos(np.radians(38))
    s = size * u / (A1 - A0)                               # px per degree of latitude
    x0 = int(W * (0.06 if phone else 0.025))
    yb = title_y - 84 * u                                  # the map's bottom, clear of the title
    P = lambda lo, la: (x0 + (np.asarray(lo) - L0) * k * s, yb - (np.asarray(la) - A0) * s)
    rings = [r for r in japan_polygons() if np.ptp(r[:, 0]) + np.ptp(r[:, 1]) > 0.35
             and L0 < r[:, 0].mean() < L1 and A0 < r[:, 1].mean() < A1]
    mask = Image.new("L", im.size, 0)                      # a soft halo so the outline reads over the lines
    md = ImageDraw.Draw(mask)
    for r in rings:
        md.polygon(list(zip(*P(r[:, 0], r[:, 1]))), fill=255, outline=255, width=int(14 * u))
    m = gaussian_filter(np.asarray(mask, np.float32) / 255, 12 * u)
    a = np.asarray(im.convert("RGB"), np.float32) * (1 - np.clip(m * 1.8, 0, 0.94))[..., None]
    im.paste(Image.fromarray((a + 0.5).astype(np.uint8)))
    d = ImageDraw.Draw(im)
    for r in rings:
        d.line(list(zip(*P(np.r_[r[:, 0], r[0, 0]], np.r_[r[:, 1], r[0, 1]]))), fill=(90, 90, 90), width=max(1, int(1.5 * u)))
    lo, la = np.atleast_1d(lon), np.atleast_1d(lat)
    px, py = P(lo, la)
    if len(px) > 1:
        d.line(list(zip(px, py)), fill=(220, 220, 220), width=max(2, int(4 * u)))
    else:
        rr = 7 * u
        d.ellipse([px[0] - rr, py[0] - rr, px[0] + rr, py[0] + rr], fill=(230, 230, 230))
