# Global Crimes dataset

> The big files described here are too large for GitHub, so they are not in this repo.

`global_crimes_raw.csv` holds 2,081,028 raw, uncleaned crime records from 4 countries (USA, Canada, UK, Pakistan). The first batch was downloaded 2026-10-24, and the files in `new data/crime-raw-data/` were merged in on 2026-10-25.

| Source | Country | Rows | Portal |
|---|---|---|---|
| `chicago` | USA | 200,000 | data.cityofchicago.org (ijzp-q8t2), 2026 records |
| `chicago_2025` | USA | 222,248 | Chicago 2025 export (`USA_CHICAGO_RAW.csv`). The 15,926 IDs already in `chicago` were dropped |
| `los_angeles` | USA | 200,000 | data.lacity.org (2nrs-mtv8) |
| `new_york` | USA | 150,000 | data.cityofnewyork.us (5uac-w243) |
| `san_francisco` | USA | 150,000 | data.sf.gov (wg3w-h783) |
| `toronto` | Canada | 497,606 | Toronto Police Service, Major Crime Indicators, full 2014-2026 export (`CANADA_RAW.csv`). It replaces the old 150k sample, which it fully contains |
| `uk` | UK | 163,236 | data.police.uk (8 English cities, last 12 months, about 1 mile around each city centre) |
| `uk_national` | UK | 495,297 | data.police.uk, all 44 forces, Sep 2023 to Aug 2026: a random ~2.8% sample of the 17.8M rows in `UK_RAW.csv` (seed 42). Crime IDs already in `uk` were dropped |
| Pakistan: terror attacks 1970-2017 | Pakistan | 1,829 | Global Terrorism Database extract, via opendata.com.pk |
| Pakistan: Lahore crime news (Urdu) | Pakistan | 788 | City42 news headlines, via opendata.com.pk |
| Pakistan: Mukhbir app reports | Pakistan | 24 | Public crime-reporting app, via opendata.com.pk |

Pakistan's police don't publish individual crime records, so these are the only open Pakistan sources that list crimes one by one. Two files hold totals rather than individual crimes, so they are kept out of the main CSV:
- `raw/pakistan_punjab_district_stats.csv`: yearly crime counts per Punjab district, 2002-2015 (6,885 rows)
- `raw/pakistan_aggregate_stats.csv`: crime counts by region/district/year/month from CPLC Karachi and Hyderabad, KP, Punjab and CrimeScope reports (7,036 rows, from `PAKISTAN_ACTUAL_DATA_MERGED.csv`)

The original per-source files are in `raw/`. To rebuild everything:

```
python scripts/download_raw.py
python scripts/add_new_data.py
python scripts/merge_raw.py
```

`add_new_data.py` reads `new data/crime-raw-data/` and writes `raw/chicago_2025.csv`, `raw/toronto_full.csv`, `raw/uk_national_sample.csv` and `raw/pakistan_aggregate_stats.csv`. `raw/toronto.csv` is no longer used by the merge.

## Known data-quality issues (left in on purpose for cleaning)
- Exact duplicate rows and repeated record IDs (mostly NYC, Toronto and UK; the UK export repeats about 2.9k Crime IDs, and anti-social-behaviour rows have no ID)
- Date formats differ by source: ISO timestamps, year-month only (UK), and `2014-January-1` (Toronto)
- Toronto dates were rebuilt from the `OCC_/REPORT_` year, month and day columns, because the export's epoch-millisecond columns had been rounded by Excel (`1.38855E+12`). Rows with no year keep that rounded value
- Times differ too: `HHMM` (LA), `HH:MM:SS` (NYC), hour only (Toronto)
- Placeholders such as `(null)`, `UNKNOWN`, `NSA`, blanks, and `0` coordinates
- Victim and suspect columns exist only for LA and NYC, and arrest/domestic only for Chicago
- Inconsistent casing and category labels across cities (for example `THEFT` vs `Larceny Theft` vs `shoplifting` vs `Other theft`)
- UK labels differ between the two UK sources (`anti-social-behaviour` vs `Anti-social behaviour`). For `uk_national`, `city` is the local authority taken from the LSOA name, `district` is the police force and `neighbourhood` is the LSOA
- Pakistan terror rows store unknown date parts as 0 (for example `1975-0-0`), and city names mix towns and districts (`Bannu` vs `Bannu district`)
- Lahore news dates are broken in the source (for example `56:00.0`), and the crime category and headline are in Urdu
- `killed`, `wounded` and `perpetrator_group` exist only for the Pakistan terror rows
- Greater Manchester Police does not publish to data.police.uk, so Manchester has only 64 rows

## Pakistan data for the dashboard (`data/pakistan/`)

Made by `scripts/get_pakistan_data.py`. These are official totals (counts), so they are kept separate from `global_crimes_clean.csv`.

| File | What it holds | Source |
|---|---|---|
| `pakistan_yearly.csv` | All crimes and murders, 1980-2025 | Pakistan Bureau of Statistics (PBS) |
| `pakistan_provinces.csv` | Cases by province and crime type, 2017-2025 | PBS (2025 block from `raw/pakistan_aggregate_stats.csv`) |
| `pakistan_monthly_murders.csv` | Murders by month, 2022-2024 | PBS |
| `karachi_monthly.csv` | Karachi street crime, Jan 2022 - Nov 2026 | CPLC monthly PDFs |

Notes: vehicle theft is counted as "Theft" from 2020 but sits inside "Other" for 2017-2019, so do not compare theft across 2019/2020.
Population is the 2023 census, so murder rates for other years are approximate. Azad Kashmir 2019 parts are 2 short of the printed total; the gap is in "Other".
