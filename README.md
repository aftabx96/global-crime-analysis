# CrimeScope: Global Crime Analysis

A data science project that studies **reported crime in four places**: Chicago (USA), Toronto (Canada), the United Kingdom and Pakistan.

We **collect** the data (with web scraping), **clean** it, **draw charts**, try **machine learning**, and build an interactive **Power BI dashboard**. Everything is written up in two reports.

**Team:** Aftab Ahmed Samoo, Saleena Ahuja, Sahil Kumar Valecha, Minahil Aurangzeb, Haseeb Mudasir
**Supervisor:** Sir Ahsan Nisar, Department of Computer Science, SZABIST (December 2026)

---

## What we found

| Question | Answer |
|---|---|
| Most common crime? | Theft in Chicago, assault in Toronto, violence and sexual offences in the UK |
| How often does a Chicago crime lead to an arrest? | About 16% of the time |
| Is Pakistan's reported crime rising? | Yes. It grew slowly from 1980, then doubled after 2018, and fell a little in 2025 |
| Which Pakistan region has the most murders **per person**? | Khyber Pakhtunkhwa (8.4 per 100,000 in 2024). Punjab reports the most crime but has only 3.8 |
| When are murders highest in Pakistan? | May to August |
| Is street crime in Karachi falling? | Bike theft fell from 3,908 a month (Jan 2022) to 2,097 (Nov 2026) |
| Homicide rate per 100,000 people (scraped from Wikipedia) | USA 5.8, Pakistan 4.3, Canada 2.0, England & Wales 0.9 |

---

## How it was done

```mermaid
flowchart LR
    A[1. Scrape and download] --> B[2. Clean and filter]
    B --> C[3. Charts]
    B --> D[4. Machine learning]
    B --> E[5. Power BI dashboard]
    C --> F[Reports]
    D --> F
    E --> F
```

**Step 1: Scraping** (`01_Data_Scraping.ipynb`)
- Scrapes the homicide-rate table for 205 countries from Wikipedia with `requests` and `BeautifulSoup`.
- Downloads the official Pakistan crime spreadsheets from the Pakistan Bureau of Statistics (PBS).
- Scrapes the CPLC Karachi website, downloads 59 monthly PDF reports and reads the numbers out of them with `pdfplumber`.

**Step 2: Cleaning** (`02_Data_Cleaning.ipynb`)
- Chicago: missing locations marked "Unknown", missing community areas filled from the same block and ward.
- Toronto: missing dates rebuilt from the timestamp, extra spaces removed, missing locations filled.
- UK: empty column removed, 77 duplicate rows removed, missing labels marked "Not Applicable" or "Unknown".
- Pakistan: messy spreadsheets turned into tidy tables, totals checked, spelling fixed.
- Result: **1,235,703 cleaned records** (Chicago 238,174, Toronto 497,606, UK 499,923).

**Step 3: Charts** (`03_Data_Visualization.ipynb`)
15 charts: bar charts, line charts, a heatmap, a box plot and a hotspot map. They are saved in `04_Visualizations/`.

**Step 4: Machine learning** (`04_Machine_Learning.ipynb`)

| Question | Model | Result |
|---|---|---|
| Will a Chicago crime lead to an arrest? | Logistic Regression and **Random Forest** | Random Forest is right 89% of the time (always guessing "no arrest" gets 84%) |
| How many crimes next month in Toronto? | Linear Regression | Off by about 265 a month; better than guessing "same as last month" (294) |
| Where do UK crimes group together? | K-Means (5 clusters) | Silhouette score 0.51 (moderate separation) |
| How many crimes in Pakistan in 2026? | Linear Regression | About 1.53 million, but this model is weaker than simply using last year's number |

**Step 5: Power BI dashboard** (`05_Power_BI/CrimeScope_Final.pbix`)
5 pages: an **Overview** that compares all four places (filters, cards, crimes per month, crimes by type, mix of crime and homicide rates), then one page each for Chicago, Toronto, the UK and Pakistan.

![Dashboard overview](05_Power_BI/overview.jpg)

Power Query also cleans and filters the data: it removes duplicates and empty rows, keeps only 2025 for Chicago, trims text, fixes names (for example "NSA" becomes "Not Specified" and "AJK" becomes "Azad Kashmir") and removes bad coordinates.

---

## Folders

| Folder / file | What's inside |
|---|---|
| `01_Data_Scraping.ipynb` ... `04_Machine_Learning.ipynb` | The four notebooks, run in order |
| `01_Raw_Data/` | Original data (Pakistan files, scraped PDFs, Wikipedia table) |
| `03_Cleaned_Data/` | Cleaned data (Pakistan and Karachi files) |
| `04_Visualizations/` | All charts as PNG images |
| `05_Power_BI/` | The Power BI dashboard |
| `06_Reports/` | Both reports as PDF |
| `CrimeScope_Long_Report.docx` | Long report (Introduction, Abstract, Literature Review, Problem, Solution, Flowchart, Methodology, Results, Analysis, Conclusion, References) |
| `CrimeScope_Short_IEEE_Report.docx` | Short report in IEEE format |

---

## How to run it

1. Install Python 3.12, then the libraries:
   ```
   pip install -r requirements.txt
   ```
2. **Get the big data files.** They are too big for GitHub (60 to 145 MB each), so put them in `01_Raw_Data/` yourself:

   | File name | Source |
   |---|---|
   | `USA_CHICAGO_RAW.csv` | City of Chicago open data, "Crimes" dataset, 2025 records (data.cityofchicago.org) |
   | `CANADA_RAW.csv` | Toronto Police Service, Major Crime Indicators (data.torontopolice.on.ca) |
   | `UK_SAMPLE_RAW.csv` | data.police.uk, September 2023, a 500,000-row sample |

3. Open the notebooks in Jupyter and run them in order: `01`, `02`, `03`, `04`. Notebook `02` creates the cleaned files that `03`, `04` and Power BI use.
4. Open `05_Power_BI/CrimeScope_Final.pbix` in Power BI Desktop. The data is already saved inside the file. To refresh it on your computer, go to **Transform data → Manage Parameters** and set **DataFolder** to your own `03_Cleaned_Data\` folder, then click **Refresh**.

---

## Things to keep in mind

- **Reported crime is not all crime.** Many crimes are never reported.
- **The places can't be compared directly.** Chicago and Toronto are cities, the UK file is a one-month sample, and Pakistan only publishes totals.
- **Big counts don't mean dangerous.** Punjab has the most crime because it has the most people; per person, its murder rate is low.
- **The predictions are experiments**, not real forecasts.

The earlier single-notebook version of this project is saved under the tag [`v1-single-notebook`](https://github.com/aftabx96/global-crime-analysis/tree/v1-single-notebook).
