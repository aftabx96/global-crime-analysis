"""Collect and clean official Pakistan crime data for the dashboard.

Sources
- Pakistan Bureau of Statistics (pbs.gov.pk): yearly, monthly and province tables
- CPLC (web.cplc.app): one PDF per month for Karachi

Run from the project folder:  python scripts/get_pakistan_data.py
Needs: pip install requests beautifulsoup4 pandas openpyxl pdfplumber
"""
import json
import os
import re
import time

import pandas as pd
import pdfplumber
import requests
from bs4 import BeautifulSoup

PBS = "https://www.pbs.gov.pk/wp-content/uploads/2020/07/"
CPLC = "https://web.cplc.app"
PBS_DIR = "data/raw/pakistan_pbs/"
CPLC_DIR = "data/raw/pakistan_cplc/"
OUT = "data/pakistan/"
HEADERS = {"User-Agent": "student-crime-project"}
for folder in [PBS_DIR, CPLC_DIR, OUT]:
    os.makedirs(folder, exist_ok=True)


def download(url, path):
    if not os.path.exists(path):
        r = requests.get(url, headers=HEADERS, timeout=60)
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(r.content)
        time.sleep(0.5)


for name in ["Annual-Crime.xlsx", "Month-Wise-Crime-Data.xlsx", "Province-Wise-Crime-data.xlsx",
             "Crime-by-Type-by-Provinces.pdf", "crimes_reported_by_type_and_provinces.pdf"]:
    download(PBS + name, PBS_DIR + name)

# ---------- 1. All Pakistan, 1980 to 2025 ----------
yearly = pd.read_excel(PBS_DIR + "Annual-Crime.xlsx", header=None).dropna(axis=1, how="all")
yearly = yearly.iloc[:, [0, 1, 2]]
yearly.columns = ["Year", "All Crimes", "Murders"]
yearly = yearly.apply(pd.to_numeric, errors="coerce").dropna().astype(int)
yearly.to_csv(OUT + "pakistan_yearly.csv", index=False)

# ---------- 2. Murders by month, 2022 to 2024 ----------
table = pd.read_excel(PBS_DIR + "Month-Wise-Crime-Data.xlsx", header=None)
murders = table[table[0].astype(str).str.strip() == "Murder"]
rows = []
for year, (_, r) in zip([2022, 2023, 2024], murders.iterrows()):
    for month in range(1, 13):
        rows.append([year, month, int(r[month])])
monthly = pd.DataFrame(rows, columns=["Year", "Month Number", "Murders"])
monthly["Month"] = pd.to_datetime(monthly["Month Number"].astype(str), format="%m").dt.strftime("%b")
monthly.to_csv(OUT + "pakistan_monthly_murders.csv", index=False)

# ---------- 3. Provinces, 2017 to 2025 ----------
PROVINCES = ["Punjab", "Sindh", "KP", "Balochistan", "Islamabad", "Railways police",
             "Gilgit-Baltistan", "Azad Kashmir", "Pakistan"]
TYPES = {"murder": "Murder", "attempt to murder": "Murder attempt", "attempted murder": "Murder attempt",
         "kidnapping /abduction": "Kidnapping", "kidnapping/abduction": "Kidnapping", "dacocity": "Dacoity",
         "dacoity": "Dacoity", "robbery": "Robbery", "burglary": "Burglary", "cattle theft": "Cattle theft",
         "m.v. theft/ snatching": "Theft", "moter vehical theft": "Theft", "other theft": "Theft",
         "total recorded crime": "Total", "total": "Total"}  # anything else becomes "Other"
rows = []


def add(year, crime, numbers):
    crime = TYPES.get(crime.strip().lower(), "Other")
    for province, n in zip(PROVINCES, numbers):
        rows.append([year, province, crime, int(n)])


# 2017-2019 and 2020-2021 are in PDFs
for name, years in [("crimes_reported_by_type_and_provinces.pdf", [2017, 2018, 2019]),
                    ("Crime-by-Type-by-Provinces.pdf", [2020, 2021])]:
    with pdfplumber.open(PBS_DIR + name) as pdf:
        lines = "\n".join(p.extract_text() or "" for p in pdf.pages).splitlines()
    year = None
    for line in lines:
        if re.fullmatch(r"20\d\d", line.strip()):
            year = int(line)
        m = re.match(r"([A-Za-z][A-Za-z./ ]*?)\s+((?:[\d,]+\s+){8}[\d,]+)$", line.strip())
        if m and year in years:
            add(year, m[1], m[2].replace(",", "").split())

# 2022-2024 are in Excel
table = pd.read_excel(PBS_DIR + "Province-Wise-Crime-data.xlsx", header=None).dropna(axis=1, how="all")
year = None
for r in table.itertuples(index=False):
    if str(r[0]).strip()[:4] in ("2022", "2023", "2024"):
        year = int(str(r[0]).strip()[:4])
    elif year and pd.notna(r[1]) and pd.notna(r[9]):
        add(year, str(r[0]), r[1:10])

# 2025 is the last block of the PBS table in our own collected data
raw = pd.read_csv("data/raw/pakistan_aggregate_stats.csv", dtype=str, keep_default_na=False)
raw = raw[raw.source_file.str.contains("Province_Wise_Crime")]
for text in raw.original_row:
    values = list(json.loads(text).values())
    if values[0] >= 29:
        add(2025, values[1], values[2:11])

p = pd.DataFrame(rows, columns=["Year", "Province", "Crime Type", "Cases"])
p = p.groupby(["Year", "Province", "Crime Type"], as_index=False).Cases.sum()

# check the parts against the printed totals
parts = p[p["Crime Type"] != "Total"].groupby(["Year", "Province"]).Cases.sum()
totals = p[p["Crime Type"] == "Total"].set_index(["Year", "Province"]).Cases
gap = parts - totals
print("Province totals that do not add up in the official table:\n", gap[gap != 0].to_string())
print("Years:", sorted(p.Year.unique()))

# the printed total is the official number, so put any gap into "Other"
p = p[p["Crime Type"] != "Total"].set_index(["Year", "Province", "Crime Type"]).Cases
for (year, province), g in gap[gap != 0].items():
    p.loc[(year, province, "Other")] -= g
p = p.reset_index()
p = p[p.Province != "Pakistan"]
PEOPLE = {"Punjab": 127688922, "Sindh": 55696147, "KP": 40856097,
          "Balochistan": 14894402, "Islamabad": 2363863}  # 2023 census
p["Population"] = p.Province.map(PEOPLE).astype("Int64")
p.to_csv(OUT + "pakistan_provinces.csv", index=False)

# ---------- 4. Karachi, month by month (web scraping) ----------
page = requests.get(CPLC + "/khi_statistic/", headers=HEADERS, timeout=60)
soup = BeautifulSoup(page.text, "html.parser")
links = set()
for tag in soup.find_all(True):
    for value in tag.attrs.values():
        links.update(re.findall(r"\S+\.pdf", str(value)))

NAMES = {"4 WHEELERS SNATCHED": "Car snatched", "4 WHEELERS THEFT": "Car stolen",
         "2 WHEELERS SNATCHED": "Bike snatched", "2 WHEELERS THEFT": "Bike stolen",
         "MOBILE PHONE SNATCHED": "Phone snatched", "KIDNAPPING FOR RANSOM": "Kidnapping for ransom",
         "EXTORTION": "Extortion", "HOMICIDE": "Homicide"}
rows = []
for link in sorted(links):
    m = re.search(r"/([A-Za-z]{3})[A-Za-z]*_(20\d\d)\.pdf", link)
    if not m or "jan_to_dec" in link:
        continue
    month = pd.to_datetime(m[1] + " " + m[2], format="%b %Y")
    path = CPLC_DIR + month.strftime("%Y-%m") + ".pdf"
    download(link if link.startswith("http") else CPLC + link, path)
    with pdfplumber.open(path) as pdf:
        text = "\n".join(x.extract_text() or "" for x in pdf.pages)
    for old, new in NAMES.items():
        found = re.search(old.replace(" ", r"\s+") + r"\s+([\d,]+)", text)
        rows.append([month, new, int(found[1].replace(",", "")) if found else None])
karachi = pd.DataFrame(rows, columns=["Month", "Crime Type", "Cases"])
print("Karachi months:", karachi.Month.nunique(), "missing numbers:", karachi.Cases.isna().sum())
karachi = karachi.dropna().sort_values(["Month", "Crime Type"])
karachi["Cases"] = karachi.Cases.astype(int)
karachi.to_csv(OUT + "karachi_monthly.csv", index=False, date_format="%Y-%m-%d")
