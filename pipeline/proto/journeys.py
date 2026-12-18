"""The Journeys chapter: where Japan's animals go. Paths, not points. Framed on the North Pacific, the
one exception to the Japan-only rule besides the tsunami (HANDOFF.md).

    whales          every humpback photographed in Japan's waters, each journey between two sightings at
                    least 150 km apart drawn as an arc of light: blue going north, amber going south
    whale_one       one whale, "Exited", bright over the faint arcs of the others
    turtles         the loggerhead turtles' satellite tracks, green where tagged to gold at the last fix
    turtle_one      the turtle tracked longest of those tagged off Japan, over the others
    turtle_seasons  the same tracks coloured by month
    turtle_current  the tracks off Japan over the Kuroshio's streamlines of 1 October 2025
    curlews         Far Eastern Curlews' GPS tracks between Australia and the Russian Far East

Data: GBIF.org, Happywhale - Humpback whale in North Pacific Ocean (CC BY-NC 4.0); NOAA NMFS Turtle Tracking
(CC BY-NC 4.0); Far Eastern Curlew tracking, EAAF, via OBIS (CC BY-NC 4.0); see tracks.py.
Sightings are where people photographed a whale, not a track: an arc means "seen here, later seen there".

    python proto/journeys.py                     # every wallpaper, desktop and phone, into out/
    python proto/journeys.py whales curlews      # some of them
"""
import os
import sys
import json
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Canvas, plate, save, dl, EquiProj, DESKTOP, PHONE, HERE
import tracks

PACIFIC = (108, 222, 8, 69)                    # lon (0..360), lat: Taiwan to Alaska, Hawaii to Chukotka
COAST = (0.22, 0.22, 0.22)                     # the land, dim behind the paths


class TurnProj:
    """Equirectangular, turned a quarter. north="left": east runs up the screen (a phone, so a journey
    across the Pacific climbs it). north="right": east runs down (a desktop, so a journey from the far
    south to the Arctic crosses it). foot keeps the bottom clear for the caption plate."""
    def __init__(self, W, H, lon0, lon1, lat0, lat1, margin=0.03, foot=0.16, north="left"):
        self.k = np.cos(np.radians((lat0 + lat1) / 2))
        self.cx, self.cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
        avail = H * (1 - foot)
        self.s = min(W * (1 - 2 * margin) / (lat1 - lat0), avail * (1 - 2 * margin) / ((lon1 - lon0) * self.k))
        self.W, self.yc, self.sg = W, avail / 2, (-1 if north == "left" else 1)

    def __call__(self, lon, lat):
        return (self.W / 2 + self.sg * (np.asarray(lat) - self.cy) * self.s,
                self.yc + self.sg * (np.asarray(lon) - self.cx) * self.k * self.s)


def proj(W, H, box, margin=0.02):
    return TurnProj(W, H, *box) if H > W else EquiProj(W, H, *box, margin=margin)


def card(im, jp, title, desc, source=None, accent=(0.6, 0.85, 1.0), ramp=None, ramp_ends=None):
    """The caption plate with the title and the description only: these are wallpapers, so no colour
    key, no source line and no labels on the picture. The source and the key stay here for the
    chapter's own text."""
    return plate(im, jp, title, desc, None, accent=accent)


def coast(c, P, box, rgb=(0.3, 0.3, 0.3), w=0.05):
    g = json.load(open(dl("ne", "land10.geojson")))
    l0, l1, a0, a1 = box
    for f in g["features"]:
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            for ring in poly:
                r = np.asarray(ring, float)
                lo, la = r[:, 0] % 360, r[:, 1]
                if not ((lo > l0) & (lo < l1) & (la > a0) & (la < a1)).any():
                    continue
                cut = np.where(np.abs(np.diff(lo)) > 20)[0] + 1   # rings broken at the antimeridian
                for g_ in np.split(np.arange(len(lo)), cut):
                    if len(g_) > 1:
                        x, y = P(lo[g_], la[g_])
                        c.add_polyline(x, y, rgb, w=w, step=0.8)


def arc(x0, y0, x1, y1, bend=0.22, n=90):
    """A quadratic curve from (x0, y0) to (x1, y1), bowed to the right of travel by bend * its length,
    so a journey out and the journey back draw two different curves."""
    t = np.linspace(0, 1, n)[:, None]
    dx, dy = x1 - x0, y1 - y0
    mx, my = (x0 + x1) / 2 - dy * bend, (y0 + y1) / 2 + dx * bend
    x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t ** 2 * x1
    y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t ** 2 * y1
    return x[:, 0], y[:, 0], t[:, 0]


NORTH, SOUTH = np.array([0.45, 0.8, 1.0]), np.array([1.0, 0.72, 0.4])     # going to feed, going to breed


def legs(h, min_km=150):
    """Consecutive sightings of the same whale at least min_km apart."""
    out = []
    for wid, d in h.sort_values("t").groupby("id"):
        lo, la, t = d.lon.values % 360, d.lat.values, d.t.values
        for i in range(len(d) - 1):
            km = 111 * np.hypot((lo[i + 1] - lo[i]) * np.cos(np.radians(la[i])), la[i + 1] - la[i])
            if km >= min_km:
                out.append((wid, lo[i], la[i], lo[i + 1], la[i + 1], t[i], t[i + 1], km))
    return pd.DataFrame(out, columns=["id", "lo0", "la0", "lo1", "la1", "t0", "t1", "km"])


def whales(W, H):
    h = tracks.humpbacks()
    P = proj(W, H, PACIFIC)
    z = min(W, H) / 2160
    c = Canvas(W, H)
    coast(c, P, PACIFIC, COAST, 0.08 * z)
    L = legs(h)
    rng = np.random.default_rng(5)
    for r in L.itertuples():
        x0, y0 = P(r.lo0, r.la0); x1, y1 = P(r.lo1, r.la1)
        x, y, t = arc(x0, y0, x1, y1, bend=0.16 + rng.normal(0, 0.04))
        north = r.la1 > r.la0
        col = (NORTH if north else SOUTH)[None] * (0.35 + 0.65 * np.sin(np.pi * t)[:, None] ** 0.5)
        c.add_polyline(x, y, col, w=0.9 * z)
    x, y = P(h.lon.values % 360, h.lat.values)                            # the sightings
    c.add_points(x, y, (0.85, 0.95, 1.0), 1.4 * z)
    im = c.finish(core=1.0 * z, glow=8 * z, glow_amt=0.7, gain=1.6)
    nw = L.id.nunique()
    card(im, "鯨の旅", "Kujira no tabi, the whales' journeys",
          f"{h.id.nunique()} humpbacks seen off Japan, each arc a whale found again far away: blue north, amber south.",
          "Happywhale via GBIF.org (CC BY-NC 4.0)", accent=(0.45, 0.8, 1.0),
          ramp=[NORTH, SOUTH], ramp_ends="north · south")
    return im


PLACES = {"Okinawa, Japan": "Okinawa", "Tokyo, Japan": "Ogasawara", "Kagoshima, Japan": "Amami",
          "Cagayan Valley, Philippines": "Babuyan, Philippines", "Kamtsjatka, Russia": "Kamchatka",
          "Kamchatka, Russia": "Kamchatka", "Hawaii, United States": "Hawaii", "Alaska, United States": "Alaska",
          "Chukotka, Russia": "Chukotka", "Taiwan, Taiwan": "Taiwan", "Hokkaido, Japan": "Hokkaido"}


def whale_one(W, H, wid="https://happywhale.com/individual/24212"):
    """One whale bright over the faint web of all the others. Default: Exited (RCHP), 13 sightings,
    Amami, the Philippines, Okinawa and Kamchatka."""
    h = tracks.humpbacks().sort_values("t")
    L = legs(h)
    d = h[h.id == wid]
    l = L[L.id == wid]
    name = d.name.iloc[0]
    P = proj(W, H, PACIFIC)
    z = min(W, H) / 2160
    c = Canvas(W, H)
    coast(c, P, PACIFIC, COAST, 0.08 * z)
    rng = np.random.default_rng(5)
    for r in L.itertuples():                                              # every other whale, faint
        x0, y0 = P(r.lo0, r.la0); x1, y1 = P(r.lo1, r.la1)
        x, y, t = arc(x0, y0, x1, y1, bend=0.16 + rng.normal(0, 0.04))
        c.add_polyline(x, y, (NORTH if r.la1 > r.la0 else SOUTH) * 0.10, w=0.9 * z)
    years = d.t.str[:4].astype(int).values
    y0, y1 = years.min(), years.max()
    for r in l.itertuples():
        x0, yy0 = P(r.lo0, r.la0); x1, yy1 = P(r.lo1, r.la1)
        x, y, t = arc(x0, yy0, x1, yy1, bend=0.2)
        col = (NORTH if r.la1 > r.la0 else SOUTH)[None] * (0.5 + 0.5 * np.sin(np.pi * t)[:, None] ** 0.5)
        c.add_polyline(x, y, col, w=4.0 * z)
    x, y = P(d.lon.values % 360, d.lat.values)
    c.add_points(x, y, (1, 1, 1), 10 * z)
    im = c.finish(core=1.2 * z, glow=10 * z, glow_amt=0.8, gain=1.6)
    route = " > ".join(PLACES.get(p, p) for p in pd.unique(d.place))
    card(im, "一頭の鯨", f"One whale, {name.replace(' (RCHP)', '')}",
          f"Seen on {d.t.str[:10].nunique()} days from {y0} to {y1}: {route}.",
          "Happywhale via GBIF.org (CC BY-NC 4.0)", accent=(0.45, 0.8, 1.0),
          ramp=[NORTH, SOUTH], ramp_ends="north · south")
    return im


def turtles(W, H):
    """Each turtle's satellite fixes in time order, broken where the tag fell silent for more than
    5 days or jumped more than 300 km. Colour runs along each track, from where it was tagged (green) to
    its last fix (gold)."""
    df = tracks.turtles()
    df["lon"] = df.lon % 360
    df["t"] = pd.to_datetime(df.t.str[:19], errors="coerce", format="mixed")
    df = df.dropna(subset=["t"]).sort_values(["id", "t"])
    box = (121, 251, 6, 58)
    P = proj(W, H, box, margin=0.01)
    z = min(W, H) / 2160
    c = Canvas(W, H)
    coast(c, P, box, COAST, 0.08 * z)
    A, B = np.array([0.25, 1.0, 0.6]), np.array([1.0, 0.8, 0.3])
    n = 0
    for tid, d in df.groupby("id"):
        lo, la, t = d.lon.values, d.lat.values, d.t.values
        if len(d) < 10:
            continue
        n += 1
        km = 111 * np.hypot(np.diff(lo) * np.cos(np.radians(la[1:])), np.diff(la))
        gap = (np.diff(t) / np.timedelta64(1, "D")) > 5
        cut = np.where((km > 300) | gap)[0] + 1
        f = np.linspace(0, 1, len(d))
        for g in np.split(np.arange(len(d)), cut):
            if len(g) < 3:
                continue
            x, y = P(lo[g], la[g])
            c.add_polyline(x, y, A[None] * (1 - f[g, None]) + B[None] * f[g, None], w=0.55 * z)
    im = c.finish(core=1.0 * z, glow=6 * z, glow_amt=0.6, gain=1.5)
    yrs = df.t.dt.year
    card(im, "海亀", "Umigame, the loggerhead turtles",
          f"The satellite tracks of {n} loggerheads across the North Pacific, {yrs.min()} to {yrs.max()}.",
          "NOAA NMFS Turtle Tracking via GBIF.org (CC BY-NC 4.0)", accent=(0.4, 1.0, 0.65),
          ramp=[A, B], ramp_ends="tagged · last fix")
    return im


def turtle_table():
    df = tracks.turtles().copy()
    df["lon"] = df.lon % 360
    df["t"] = pd.to_datetime(df.t.str[:19], errors="coerce", format="mixed")
    return df.dropna(subset=["t"]).sort_values(["id", "t"])


def pieces(lo, la, t, days=5, km_max=300):
    """Index runs of a track, broken where the tag fell silent or jumped."""
    km = 111 * np.hypot(np.diff(lo) * np.cos(np.radians(la[1:])), np.diff(la))
    gap = (np.diff(t) / np.timedelta64(1, "D")) > days
    cut = np.where((km > km_max) | gap)[0] + 1
    return [g for g in np.split(np.arange(len(lo)), cut) if len(g) >= 3], km


def turtle_one(W, H):
    """The turtle followed longest of those first seen in Japan's waters, bright over the others."""
    df = turtle_table()
    box = (121, 251, 6, 58)
    P = proj(W, H, box, margin=0.01)
    z = min(W, H) / 2160
    c = Canvas(W, H)
    coast(c, P, box, COAST, 0.08 * z)
    first = df.groupby("id").first()
    span = df.groupby("id").t.agg(lambda s: (s.max() - s.min()).days)
    near = first[(first.lon < 150) & (first.lat > 24)].index
    tid = span[near].idxmax()
    A, B = np.array([0.25, 1.0, 0.6]), np.array([1.0, 0.8, 0.3])
    for k, d in df.groupby("id"):
        if k == tid or len(d) < 10:
            continue
        for g in pieces(d.lon.values, d.lat.values, d.t.values)[0]:
            x, y = P(d.lon.values[g], d.lat.values[g])
            c.add_polyline(x, y, A * 0.12, w=0.5 * z)
    d = df[df.id == tid]
    lo, la, t = d.lon.values, d.lat.values, d.t.values
    f = np.linspace(0, 1, len(d))
    runs, km = pieces(lo, la, t, days=30, km_max=600)
    for g in runs:
        x, y = P(lo[g], la[g])
        c.add_polyline(x, y, A[None] * (1 - f[g, None]) + B[None] * f[g, None], w=2.2 * z)
    im = c.finish(core=1.0 * z, glow=7 * z, glow_amt=0.7, gain=1.6)
    days = (pd.Timestamp(t[-1]) - pd.Timestamp(t[0])).days
    card(im, "一匹の海亀", "One loggerhead turtle",
          f"One turtle's track, {pd.Timestamp(t[0]):%B %Y} to {pd.Timestamp(t[-1]):%B %Y}, over the others.",
          "NOAA NMFS Turtle Tracking via GBIF.org (CC BY-NC 4.0)", accent=(0.4, 1.0, 0.65),
          ramp=[A, B], ramp_ends="first fix · last fix")
    return im


def month_rgb(m):
    """A colour wheel for the months: winter ice blue, spring green, summer gold, autumn red."""
    keys = np.array([(0.35, 0.6, 1.0), (0.3, 1.0, 0.6), (1.0, 0.85, 0.3), (1.0, 0.35, 0.3), (0.35, 0.6, 1.0)])
    p = ((np.asarray(m, float) + 0.5) % 12) / 3                 # Jan 15 is mid-winter
    i = np.floor(p).astype(int); f = (p - i)[..., None]
    return keys[i] * (1 - f) + keys[i + 1] * f


def turtle_seasons(W, H):
    df = turtle_table()
    box = (121, 251, 6, 58)
    P = proj(W, H, box, margin=0.01)
    z = min(W, H) / 2160
    c = Canvas(W, H)
    coast(c, P, box, COAST, 0.08 * z)
    n = 0
    for k, d in df.groupby("id"):
        if len(d) < 10:
            continue
        n += 1
        m = d.t.dt.month.values - 1 + d.t.dt.day.values / 31
        for g in pieces(d.lon.values, d.lat.values, d.t.values)[0]:
            x, y = P(d.lon.values[g], d.lat.values[g])
            c.add_polyline(x, y, month_rgb(m[g]), w=0.55 * z)
    im = c.finish(core=1.0 * z, glow=6 * z, glow_amt=0.6, gain=1.5)
    card(im, "海亀の四季", "The turtles' seasons",
          "Loggerhead tracks by month: blue winter, green spring, gold summer, red autumn.",
          "NOAA NMFS Turtle Tracking via GBIF.org (CC BY-NC 4.0)", accent=(1.0, 0.85, 0.3),
          ramp=[month_rgb(m) for m in (0, 3, 6, 9, 12)], ramp_ends="Jan · Apr · Jul · Oct")
    return im


def turtle_current(W, H):
    """The turtles near Japan over the Kuroshio's streamlines (NOAA CoastWatch, 1 October 2025):
    a picture of the place, not of the same days."""
    import kuroshio
    from flow import Field, streamlines
    box = (124, 160, 22, 46.5) if W > H else (128, 146, 24, 42)
    P = EquiProj(W, H, *box, margin=0.0, mode="fill")
    z = min(W, H) / 2160
    c = Canvas(W, H)
    lon, lat, u, v = kuroshio.field()
    F = Field(lon, lat, u, v)
    dim = lambda t, x, y: (np.array([0.1, 0.45, 0.75])[None] * (1 - t[:, None] ** 2)
                           + np.array([0.5, 0.75, 0.85])[None] * t[:, None] ** 2) * 0.45
    streamlines(c, P, F, (box[0] - 3, min(box[1] + 3, lon[-1]), max(box[2] - 3, lat[0]), box[3] + 3),
                density=22, colour=dim)
    df = turtle_table()
    A, B = np.array([1.0, 0.85, 0.35]), np.array([1.0, 0.55, 0.2])
    n = 0
    for k, d in df.groupby("id"):
        inside = d.lon.between(box[0], box[1]) & d.lat.between(box[2], box[3])
        if inside.sum() < 5:
            continue
        n += 1
        for g in pieces(d.lon.values, d.lat.values, d.t.values)[0]:
            x, y = P(d.lon.values[g], d.lat.values[g])
            f = np.linspace(0, 1, len(g))[:, None]
            c.add_polyline(x, y, A[None] * (1 - f) + B[None] * f, w=0.75 * z)
    im = c.finish(core=0.8 * z, glow=6 * z, glow_amt=0.5, gain=1.4)
    card(im, "黒潮の海亀", "Turtles in the black current",
          f"{n} loggerheads' tracks off Japan in gold, over the Kuroshio's currents in blue.",
          "NOAA NMFS Turtle Tracking via GBIF.org (CC BY-NC 4.0)  ·  NOAA CoastWatch altimetry",
          accent=(1.0, 0.8, 0.35))
    return im


def curlew_table():
    """The curlews' GPS fixes, cleaned of position errors."""
    df = tracks.obis(tracks.CURLEW_DS, "curlews").copy()
    df["lon"] = df.lon % 360
    df["t"] = pd.to_datetime(df.t.str[:19], errors="coerce", format="mixed")
    df = df.dropna(subset=["t"]).sort_values(["id", "t"])
    df = df[df.lon.between(95, 170)]                 # none fly east of Kamchatka: further fixes are errors
    keep = []        # GPS errors: a fix far from both neighbours, which agree, reached or left above 150 km/h
    for k, d in df.groupby("id"):
        for _ in range(3):
            lo, la = d.lon.values, d.lat.values
            hr = d.t.values.astype("datetime64[s]").astype(float) / 3600
            dist = lambda a, b: 111 * np.hypot((lo[a] - lo[b]) * np.cos(np.radians(la[a])), la[a] - la[b])
            i = np.arange(1, len(d) - 1)
            din, dout, dskip = dist(i - 1, i), dist(i, i + 1), dist(i - 1, i + 1)
            fast = np.maximum(din / np.maximum(hr[i] - hr[i - 1], 0.25), dout / np.maximum(hr[i + 1] - hr[i], 0.25)) > 150
            bad = np.zeros(len(d), bool)
            bad[i] = fast & (dskip < 0.5 * np.minimum(din, dout))
            if not bad.any():
                break
            d = d[~bad]
        keep.append(d)
    return pd.concat(keep)


def curlews(W, H):
    """Far Eastern Curlews' GPS tracks between Australia and the Russian Far East. Each fix is coloured
    by where the bird was heading over the surrounding day: north blue, south amber (the whales' key)."""
    df = curlew_table()
    box = (98, 182, -42, 62)
    P = EquiProj(W, H, *box, margin=0.03) if H > W else TurnProj(W, H, *box, foot=0.0, north="right")
    z = min(W, H) / 2160
    c = Canvas(W, H)
    coast(c, P, box, COAST, 0.08 * z)
    for k, d in df.groupby("id"):
        lo, la, t = d.lon.values, d.lat.values, d.t.values
        dl = pd.Series(la).diff(24).shift(-12).bfill().ffill().values     # heading over about a day of fixes
        w = np.clip(dl / 2.0, -1, 1)[:, None] * 0.5 + 0.5
        col = NORTH[None] * w + SOUTH[None] * (1 - w)
        for g in pieces(lo, la, t, days=10, km_max=6000)[0]:
            x, y = P(lo[g], la[g])
            c.add_polyline(x, y, col[g], w=0.5 * z)
    im = c.finish(core=1.0 * z, glow=6 * z, glow_amt=0.6, gain=1.5)
    card(im, "大杓鷸", "Hōroku-shigi, the Far Eastern Curlew",
          f"{df.id.nunique()} curlews between Australia and the Russian Far East: blue north, amber south.",
          "Far Eastern Curlew tracking, EAAF, via OBIS (CC BY-NC 4.0)", accent=(0.45, 0.8, 1.0),
          ramp=[NORTH, SOUTH], ramp_ends="north · south")
    return im


SCENES = {"whales": whales, "whale_one": whale_one, "turtles": turtles, "turtle_one": turtle_one,
          "turtle_seasons": turtle_seasons, "turtle_current": turtle_current, "curlews": curlews}

if __name__ == "__main__":
    for name in sys.argv[1:] or SCENES:
        for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
            save(SCENES[name](W, H), os.path.join(HERE, "out", f"{name}_{kind}.png"))   # as published
