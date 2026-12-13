"""Prototype: Japan's Shinto shrines (神社) and hot springs (温泉) as points of light.

Data: OpenStreetMap contributors (ODbL), the Geofabrik Japan extract, dl/osm/japan.osm.pbf.
  shrines      every node or way tagged religion=shinto (nearly all also amenity=place_of_worship)
  hot springs  natural=hot_spring (the springs themselves) and amenity=public_bath with
               bath:type=onsen (the baths fed by them)
Ways are placed at the mean of their nodes. OSM is mapped by volunteers, so density follows how
thoroughly each place is mapped as well as what is there. The first run caches the points in
dl/osm/points.npz.

Each point is a soft dot about 2 px across (finish's core blur), so the picture holds up when zoomed.
The map is the Rivers chapter's turned national view, so the islands fill the screen.

    python proto/osm_points.py
"""
import os
import sys
import json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import Canvas, caption, save, dl, DESKTOP, PHONE, HERE

PBF = dl("osm", "japan.osm.pbf")
CACHE = dl("osm", "points.npz")


def extract():
    if os.path.exists(CACHE):
        return dict(np.load(CACHE))
    import osmium
    from osmium.filter import TagFilter
    fp = (osmium.FileProcessor(PBF, osmium.osm.NODE | osmium.osm.WAY)
          .with_locations()
          .with_filter(TagFilter(("religion", "shinto"), ("natural", "hot_spring"), ("bath:type", "onsen"))))
    pts = {"shrine": [], "spring": [], "bath": []}
    for o in fp:
        t = o.tags
        if o.is_node():
            if not o.location.valid():
                continue
            lo, la = o.location.lon, o.location.lat
        else:
            xs = [(n.lon, n.lat) for n in o.nodes if n.location.valid()]
            if not xs:
                continue
            lo, la = np.mean(xs, axis=0)
        if t.get("religion") == "shinto":
            pts["shrine"].append((lo, la))
        if t.get("natural") == "hot_spring":
            pts["spring"].append((lo, la))
        if t.get("bath:type") == "onsen" and t.get("amenity") == "public_bath":
            pts["bath"].append((lo, la))
    out = {k: np.array(v, np.float32).reshape(-1, 2) for k, v in pts.items()}
    np.savez_compressed(CACHE, **out)
    return out


def frame(W, H):
    import rivers
    R = rivers.load()
    main = R["pts"][::7]; main = main[main[:, 1] > 30.9]
    return rivers.RotProj(W, H, main)


def shrines(W, H, P):
    s = extract()["shrine"]
    s = s[s[:, 1] > 30.9]
    print(f"{len(s)} shrines in the frame")
    c = Canvas(W, H)
    x, y = P(s[:, 0], s[:, 1])
    z = min(W, H) / 2160
    c.add_points(x, y, np.array([1.0, 0.32, 0.12]), 2.2 * z)      # torii vermilion
    im = c.finish(core=1.3 * z, glow=6 * z, glow_amt=0.45, gain=1.2)
    caption(im, "神社  Jinja, the shrines",
            f"{len(s):,} places tagged Shinto, each a point of light  ·  OpenStreetMap contributors (ODbL), Geofabrik extract")
    return im


def springs(W, H, P):
    d = extract()
    sp = np.concatenate([d["spring"], d["bath"]])
    sp = sp[sp[:, 1] > 30.9]
    print(f"{len(sp)} hot springs and onsen baths in the frame")
    c = Canvas(W, H)
    x, y = P(sp[:, 0], sp[:, 1])
    z = min(W, H) / 2160
    c.add_points(x, y, np.array([0.35, 0.95, 0.85]), 5.0 * z)     # steam aqua
    im = c.finish(core=1.6 * z, glow=9 * z, glow_amt=0.6, gain=1.2)
    caption(im, "温泉  Onsen, where the ground is warm",
            f"{len(sp):,} hot springs and onsen baths, each a point of light"
            "  ·  OpenStreetMap contributors (ODbL), Geofabrik extract")
    return im


if __name__ == "__main__":
    for (W, H), kind in ((DESKTOP, "desktop"), (PHONE, "phone")):
        P = frame(W, H)
        save(shrines(W, H, P), os.path.join(HERE, "out", f"shrines_{kind}.png"))
        save(springs(W, H, P), os.path.join(HERE, "out", f"onsen_{kind}.png"))
