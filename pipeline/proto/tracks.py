"""Animal paths from GBIF records that name the individual (organismID).

    humpbacks()  Happywhale - Humpback whale in North Pacific Ocean (CC BY-NC 4.0): photo-identified sightings.
                 Every whale photographed at least once in Japan's waters, with all its sightings anywhere.
    turtles()    NMFS Turtle Tracking (CC BY-NC 4.0): satellite fixes of loggerhead turtles (its olive ridleys left out).

Both are cached as CSV in dl/gbif/. Run this file to download them.
"""
import os
import sys
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import dl

API = "https://api.gbif.org/v1/occurrence/search"
HUMPBACK_DS = "6cb6ab2b-b5ac-4134-9b25-574dcfcbef09"
TURTLE_DS = "fcd286f9-7e0f-4584-81dd-b50e932fecc7"
JAPAN = dict(decimalLatitude="24,46", decimalLongitude="122,150")


def _get(q):
    url = API + "?" + urllib.parse.urlencode(q, doseq=True)
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(url, timeout=120))
        except Exception:
            time.sleep(2 + 3 * i)
    raise RuntimeError(url)


def _all(q, cap=100000):
    rows, off = [], 0
    while off < cap:
        d = _get(dict(q, limit=300, offset=off))
        rows += d["results"]
        off += 300
        if d["endOfRecords"]:
            break
    return rows


def _table(rows):
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame([dict(id=r.get("organismID"), t=r.get("eventDate"), lon=r.get("decimalLongitude"),
                              lat=r.get("decimalLatitude"), name=(r.get("occurrenceRemarks") or ""),
                              place=r.get("locality") or r.get("stateProvince") or r.get("country"))
                         for r in rows]).dropna(subset=["id", "lon", "lat", "t"])


def humpbacks():
    path = dl("gbif", "humpbacks.csv")
    if not os.path.exists(path):
        near = _table(_all(dict(datasetKey=HUMPBACK_DS, **JAPAN)))
        ids = sorted(near.id.unique())
        print(f"{len(ids)} humpbacks seen in Japan's waters; fetching their sightings everywhere")
        with ThreadPoolExecutor(6) as ex:
            parts = list(ex.map(lambda i: _table(_all(dict(datasetKey=HUMPBACK_DS, organismId=i))), ids))
        df = pd.concat(parts)
        df["name"] = df.name.str.extract(r'"organism_name":"([^"]*)"')
        df.to_csv(path, index=False)
    return pd.read_csv(path)


def turtles():
    path = dl("gbif", "turtles.csv")
    if not os.path.exists(path):
        jobs = [dict(datasetKey=TURTLE_DS, year=y, month=m) for y in range(1995, 2015) for m in range(1, 13)]
        with ThreadPoolExecutor(6) as ex:                  # by month: deep offsets are very slow in the API
            df = pd.concat([p for p in ex.map(lambda q: _table(_all(q)), jobs) if len(p)])
        olive = set(_table(_all(dict(datasetKey=TURTLE_DS, taxonKey=2442153))).id)   # 10 olive ridleys
        df["species"] = np.where(df.id.isin(olive), "Lepidochelys olivacea", "Caretta caretta")
        df.drop(columns=["name"]).to_csv(path, index=False)
    df = pd.read_csv(path)
    return df[df.species == "Caretta caretta"]


OBIS = "https://api.obis.org/v3/occurrence"
CURLEW_DS = "8e323d59-ae6c-4b62-840e-8f6eb68e40ed"     # Far Eastern Curlew GPS, EAAF (CC BY-NC 4.0)
ALBATROSS_DS = "5df9142f-39ea-4009-bdf8-e706fe32a9f6"  # TOPP Albatrosses 2002-06 (CC BY-NC 4.0)
TUNA_DS = "1004a490-c117-4712-9868-a8412420f4c8"       # TOPP Fish: Pacific bluefin tuna (unrestricted)


def obis(dataset, name):
    """Every record of an OBIS dataset (paged by id), as id, t, lon, lat, species, cached as CSV.
    The id is organismID, or for TOPP fish the tag number in front of the date in catalogNumber."""
    path = dl("gbif", name + ".csv")
    if not os.path.exists(path):
        rows, after = [], None
        while True:
            q = dict(datasetid=dataset, size=5000)
            if after:
                q["after"] = after
            url = OBIS + "?" + urllib.parse.urlencode(q)
            for i in range(5):
                try:
                    d = json.load(urllib.request.urlopen(url, timeout=300))
                    break
                except Exception:
                    time.sleep(3 + 5 * i)
            else:
                raise RuntimeError(url)
            res = d["results"]
            if not res:
                break
            for r in res:
                oid = r.get("organismID") or (r.get("catalogNumber") or "")[:-8] or None
                rows.append((oid, r.get("eventDate"), r.get("decimalLongitude"), r.get("decimalLatitude"),
                             r.get("scientificName")))
            after = res[-1]["id"]
            print(f"{name}: {len(rows)}", flush=True)
        pd.DataFrame(rows, columns=["id", "t", "lon", "lat", "species"]).dropna(subset=["id"]).to_csv(path, index=False)
    return pd.read_csv(path, dtype={"id": str})


if __name__ == "__main__":
    obis(CURLEW_DS, "curlews")
    obis(ALBATROSS_DS, "albatrosses")
    obis(TUNA_DS, "tuna")
    h = humpbacks()
    print(f"humpbacks: {h.id.nunique()} whales, {len(h)} sightings")
    t = turtles()
    print(f"turtles: {t.id.nunique()} turtles, {len(t)} fixes")
