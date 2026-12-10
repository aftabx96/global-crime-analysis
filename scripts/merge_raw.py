"""Merge the per-source raw files into one global CSV with a shared column layout.

Values are copied as-is (no type conversion, no null handling, no de-duplication),
so the output keeps each source's original quirks for the cleaning stage:
mixed date formats (ISO strings, epoch milliseconds, year-month only), "(null)"
placeholders, 0/blank coordinates, inconsistent casing, codes vs. labels, etc.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
OUT = ROOT / "data" / "global_crimes_raw.csv"

COLUMNS = [
    "source", "source_record_id", "country", "city", "date_occurred", "time_occurred",
    "date_reported", "crime_category", "crime_description", "crime_code",
    "location_description", "address", "district", "neighbourhood",
    "latitude", "longitude", "arrest_made", "domestic", "case_status",
    "victim_age", "victim_sex", "victim_race", "suspect_age", "suspect_sex",
    "suspect_race", "weapon", "killed", "wounded", "perpetrator_group",
]

# unified column -> original column, per source
MAPPINGS = {
    "chicago": ("USA", "Chicago", {
        "source_record_id": "id", "date_occurred": "date", "date_reported": "updated_on",
        "crime_category": "primary_type", "crime_description": "description",
        "crime_code": "iucr", "location_description": "location_description",
        "address": "block", "district": "district", "neighbourhood": "community_area",
        "latitude": "latitude", "longitude": "longitude", "arrest_made": "arrest",
        "domestic": "domestic",
    }),
    "chicago_2025": ("USA", "Chicago", {
        "source_record_id": "id", "date_occurred": "date", "date_reported": "updated_on",
        "crime_category": "primary_type", "crime_description": "description",
        "crime_code": "iucr", "location_description": "location_description",
        "address": "block", "district": "district", "neighbourhood": "community_area",
        "latitude": "latitude", "longitude": "longitude", "arrest_made": "arrest",
        "domestic": "domestic",
    }),
    "los_angeles": ("USA", "Los Angeles", {
        "source_record_id": "dr_no", "date_occurred": "date_occ", "time_occurred": "time_occ",
        "date_reported": "date_rptd", "crime_category": "crm_cd_desc",
        "crime_description": "mocodes", "crime_code": "crm_cd",
        "location_description": "premis_desc", "address": "location",
        "district": "area_name", "neighbourhood": "rpt_dist_no",
        "latitude": "lat", "longitude": "lon", "case_status": "status_desc",
        "victim_age": "vict_age", "victim_sex": "vict_sex", "victim_race": "vict_descent",
        "weapon": "weapon_desc",
    }),
    "new_york": ("USA", "New York City", {
        "source_record_id": "cmplnt_num", "date_occurred": "cmplnt_fr_dt",
        "time_occurred": "cmplnt_fr_tm", "date_reported": "rpt_dt",
        "crime_category": "ofns_desc", "crime_description": "pd_desc", "crime_code": "ky_cd",
        "location_description": "prem_typ_desc", "address": "loc_of_occur_desc",
        "district": "boro_nm", "neighbourhood": "addr_pct_cd",
        "latitude": "latitude", "longitude": "longitude", "case_status": "crm_atpt_cptd_cd",
        "victim_age": "vic_age_group", "victim_sex": "vic_sex", "victim_race": "vic_race",
        "suspect_age": "susp_age_group", "suspect_sex": "susp_sex", "suspect_race": "susp_race",
    }),
    "san_francisco": ("USA", "San Francisco", {
        "source_record_id": "incident_id", "date_occurred": "incident_datetime",
        "time_occurred": "incident_time", "date_reported": "report_datetime",
        "crime_category": "incident_category", "crime_description": "incident_description",
        "crime_code": "incident_code", "location_description": "incident_subcategory",
        "address": "intersection", "district": "police_district",
        "neighbourhood": "analysis_neighborhood", "latitude": "latitude",
        "longitude": "longitude", "case_status": "resolution",
    }),
    "toronto": ("Canada", "Toronto", {
        "source_record_id": "EVENT_UNIQUE_ID", "date_occurred": "OCC_DATE",
        "time_occurred": "OCC_HOUR", "date_reported": "REPORT_DATE",
        "crime_category": "CSI_CATEGORY", "crime_description": "OFFENCE",
        "crime_code": "UCR_CODE", "location_description": "PREMISES_TYPE",
        "address": "LOCATION_TYPE", "district": "DIVISION",
        "neighbourhood": "NEIGHBOURHOOD_158", "latitude": "LAT_WGS84",
        "longitude": "LONG_WGS84",
    }),
    "uk": ("United Kingdom", None, {
        "source_record_id": "id", "date_occurred": "month", "crime_category": "category",
        "crime_description": "context", "location_description": "location_type",
        "address": "street_name", "latitude": "latitude", "longitude": "longitude",
        "case_status": "outcome_category", "city": "query_city",
    }),
    "uk_national": ("United Kingdom", None, {
        "source_record_id": "Crime ID", "date_occurred": "Month", "crime_category": "Crime type",
        "crime_description": "Context", "address": "Location", "district": "Falls within",
        "neighbourhood": "LSOA name", "latitude": "Latitude", "longitude": "Longitude",
        "case_status": "Last outcome category", "city": "local_authority",
    }),
    "pakistan_terror_attacks": ("Pakistan", None, {
        "date_occurred": "date", "crime_category": "AttackType",
        "crime_description": "Target", "location_description": "Target_type",
        "district": "Province", "city": "city",
        "latitude": "latitude", "longitude": "longitude", "weapon": "Weapon_type",
        "killed": "Killed", "wounded": "Wounded", "perpetrator_group": "Group",
    }),
    "pakistan_lahore_crime_news": ("Pakistan", "Lahore", {
        "date_occurred": "date", "crime_category": "kEYWORD",
        "crime_description": "headline",
    }),
    "pakistan_mukhbir": ("Pakistan", None, {
        "date_occurred": "reported_crime_happen_at_datetime",
        "date_reported": "crime_reported_at_datetime", "crime_category": "crime_type",
        "crime_description": "crime_detail", "address": "area_sublocality",
        "neighbourhood": "area_locality", "district": "provience_name", "city": "city_name",
        "latitude": "reported_crime_latitude", "longitude": "reported_crime_longitude",
    }),
}

READ_OPTIONS = {
    "pakistan_lahore_crime_news": {"sep": "	", "encoding": "utf-16"},
    "pakistan_mukhbir": {"encoding": "utf-8-sig"},
}

# source -> file in raw/, when it isn't named after the source
FILES = {
    "toronto": "toronto_full.csv",
    "uk_national": "uk_national_sample.csv",
}


def toronto_dates(df):
    # the new Toronto export went through Excel, which turned the epoch-ms dates into
    # 1.38855E+12 (day precision lost), so rebuild them from the year/month/day columns
    def build(prefix):
        parts = df[f"{prefix}_YEAR"] + "-" + df[f"{prefix}_MONTH"] + "-" + df[f"{prefix}_DAY"]
        return parts.where(df[f"{prefix}_YEAR"] != "", df[f"{prefix}_DATE"])
    return df.assign(OCC_DATE=build("OCC"), REPORT_DATE=build("REPORT"))


DERIVED = {
    # GTD stores dates as separate Year/Month/Day columns, with 0 for unknown parts
    "pakistan_terror_attacks": lambda df: df.assign(date=df.Year + "-" + df.Month + "-" + df.Day),
    "toronto": toronto_dates,
    # LSOA names are "<local authority> <code>", e.g. "Bath and North East Somerset 001A"
    "uk_national": lambda df: df.assign(local_authority=df["LSOA name"].str.replace(r"\s+\w+$", "", regex=True)),
}


def load(source):
    country, city, mapping = MAPPINGS[source]
    df = pd.read_csv(RAW_DIR / FILES.get(source, f"{source}.csv"), dtype=str, keep_default_na=False,
                     **READ_OPTIONS.get(source, {}))
    if source in DERIVED:
        df = DERIVED[source](df)
    out = pd.DataFrame({col: df[orig] for col, orig in mapping.items()})
    out["source"] = source
    out["country"] = country
    if city is not None:
        out["city"] = city
    if "source_record_id" not in mapping:
        out["source_record_id"] = [f"{source}-{i}" for i in range(len(out))]
    return out.reindex(columns=COLUMNS)


if __name__ == "__main__":
    merged = pd.concat([load(s) for s in MAPPINGS], ignore_index=True)
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    # utf-8-sig so Excel shows the Urdu text correctly
    merged.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"wrote {out} : {len(merged):,} rows x {merged.shape[1]} cols")
    print(merged.groupby(["country", "source"]).size().to_string())
