"""Download raw, uncleaned crime incident records from public open-data portals.

Sources (all official, public, no API key required):
  - Chicago, USA        data.cityofchicago.org  (Socrata ijzp-q8t2)
  - Los Angeles, USA    data.lacity.org         (Socrata 2nrs-mtv8)
  - New York City, USA  data.cityofnewyork.us   (Socrata 5uac-w243)
  - San Francisco, USA  data.sf.gov             (Socrata wg3w-h783)
  - Toronto, Canada     Toronto Police Service  (ArcGIS Major Crime Indicators)
  - England, UK         data.police.uk          (street-level crimes API)
  - Pakistan            opendata.com.pk         (terror attacks, Lahore crime news, Mukhbir app)

Each source is saved untouched to data/raw/<source>.csv.
Run with source names to fetch only some, e.g. `python download_raw.py pakistan`.
"""
import csv
import io
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "global-crime-analysis-student-project/1.0"


def get(url, params=None, retries=5, timeout=180):
    for attempt in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
        except requests.RequestException as e:
            print(f"  retry {attempt + 1}: {e}", flush=True)
            time.sleep(2 ** attempt)
    raise RuntimeError(f"failed: {url} {params}")


SOCRATA = {
    "chicago": ("https://data.cityofchicago.org/resource/ijzp-q8t2.csv", "date DESC", 200_000),
    "los_angeles": ("https://data.lacity.org/resource/2nrs-mtv8.csv", "date_occ DESC", 200_000),
    "new_york": ("https://data.cityofnewyork.us/resource/5uac-w243.csv", "cmplnt_fr_dt DESC", 150_000),
    "san_francisco": ("https://data.sf.gov/resource/wg3w-h783.csv", "incident_datetime DESC", 150_000),
}


def download_socrata(name):
    url, order, total = SOCRATA[name]
    page = 50_000
    frames = []
    for offset in range(0, total, page):
        r = get(url, {"$limit": min(page, total - offset), "$offset": offset, "$order": order})
        df = pd.read_csv(io.StringIO(r.text), dtype=str, keep_default_na=False)
        frames.append(df)
        print(f"  {name}: {offset + len(df):,} rows", flush=True)
        if len(df) < page:
            break
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(RAW_DIR / f"{name}.csv", index=False)
    return name, len(out)


def download_toronto(total=150_000):
    url = ("https://services.arcgis.com/S9th0jAJ7bqgIRjw/arcgis/rest/services/"
           "Major_Crime_Indicators_Open_Data/FeatureServer/0/query")
    rows, offset, page = [], 0, 2000
    while len(rows) < total:
        r = get(url, {"where": "1=1", "outFields": "*", "orderByFields": "OBJECTID DESC",
                      "resultOffset": offset, "resultRecordCount": page, "f": "json"})
        feats = r.json().get("features", [])
        if not feats:
            break
        rows.extend(f["attributes"] for f in feats)
        offset += len(feats)
        if offset % 20_000 == 0:
            print(f"  toronto: {len(rows):,} rows", flush=True)
    out = pd.DataFrame(rows[:total])
    out.to_csv(RAW_DIR / "toronto.csv", index=False)
    return "toronto", len(out)


UK_CITIES = {
    "London": (51.5074, -0.1278),
    "Manchester": (53.4808, -2.2426),
    "Birmingham": (52.4862, -1.8904),
    "Leeds": (53.8008, -1.5491),
    "Liverpool": (53.4084, -2.9916),
    "Bristol": (51.4545, -2.5879),
    "Sheffield": (53.3811, -1.4701),
    "Newcastle": (54.9783, -1.6178),
}


def uk_months(n=12):
    latest = get("https://data.police.uk/api/crimes-street-dates").json()[0]["date"]
    y, m = map(int, latest.split("-"))
    months = []
    for _ in range(n):
        months.append(f"{y:04d}-{m:02d}")
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return months


def fetch_uk(city, month):
    lat, lng = UK_CITIES[city]
    r = get("https://data.police.uk/api/crimes-street/all-crime",
            {"lat": lat, "lng": lng, "date": month})
    out = []
    for c in r.json():
        loc = c.get("location") or {}
        street = loc.get("street") or {}
        outcome = c.get("outcome_status") or {}
        out.append({
            "id": c.get("id"), "persistent_id": c.get("persistent_id"), "month": c.get("month"),
            "category": c.get("category"), "location_type": c.get("location_type"),
            "location_subtype": c.get("location_subtype"), "context": c.get("context"),
            "latitude": loc.get("latitude"), "longitude": loc.get("longitude"),
            "street_id": street.get("id"), "street_name": street.get("name"),
            "outcome_category": outcome.get("category"), "outcome_date": outcome.get("date"),
            "query_city": city,
        })
    return out


def download_uk():
    jobs = [(c, m) for c in UK_CITIES for m in uk_months()]
    rows = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, chunk in enumerate(ex.map(lambda j: fetch_uk(*j), jobs), 1):
            rows.extend(chunk)
            if i % 12 == 0:
                print(f"  uk: {i}/{len(jobs)} requests, {len(rows):,} rows", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(RAW_DIR / "uk.csv", index=False)
    return "uk", len(out)


PK_BASE = "https://opendata.com.pk/dataset/"
PK_FILES = {
    # Global Terrorism Database extract for Pakistan, 1970-2017 (START, Univ. of Maryland)
    "terror_attacks": PK_BASE + "2c5dbf99-a7ac-4ea8-9514-97131b73b6d8/resource/88b86f22-f4ef-4b8f-955e-bb90e2ad917f/download/preprocessed_metadata_pakistanterrorattacks.csv",
    # Lahore crime news headlines in Urdu, scraped from City42 (UTF-16, tab separated)
    "lahore_crime_news": PK_BASE + "7c21cc51-4727-4931-801f-98f972aa62d7/resource/3afc6657-4650-4063-ab28-17577c246658/download/preprocessed_metadata_city42new.csv",
    # Crimes reported by the public through the Mukhbir app
    "mukhbir": PK_BASE + "5188cb4f-c8dd-4b9f-9cab-7ff60592e581/resource/061a0c51-e609-4a0d-b56f-b01949a615bb/download/crimes_reported_in_pakistan.csv",
    # Yearly crime counts per Punjab district, 2002-2015 (aggregates, not merged into the global file)
    "punjab_district_stats": PK_BASE + "7e2f9b3b-190c-415e-a879-e83eff2c8d30/resource/3c430502-b94d-4f5d-a917-a0e778f71998/download/punjab-crime-statistics.csv",
}


def download_pakistan():
    """Pakistan publishes no police incident data, so these come from opendata.com.pk."""
    n = 0
    for name, url in PK_FILES.items():
        (RAW_DIR / f"pakistan_{name}.csv").write_bytes(get(url).content)
        n += 1
    return "pakistan", n


if __name__ == "__main__":
    wanted = sys.argv[1:] or [*SOCRATA, "toronto", "uk", "pakistan"]
    tasks = {n: (lambda n=n: download_socrata(n)) for n in SOCRATA}
    tasks["toronto"] = download_toronto
    tasks["uk"] = download_uk
    tasks["pakistan"] = download_pakistan
    with ThreadPoolExecutor(max_workers=len(wanted)) as ex:
        for name, n in ex.map(lambda w: tasks[w](), wanted):
            print(f"DONE {name}: {n:,} rows", flush=True)
