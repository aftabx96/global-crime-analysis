# Global Crime Analysis

A data science project about crime in the **USA, Canada, the UK and Pakistan**.

We collected about **2 million crime records**, cleaned them, made graphs, used machine learning to make predictions, and built a Power BI dashboard.

![Dashboard overview](reports/dashboard/overview.jpg)

## What questions does it answer?

| Question | Answer |
|---|---|
| When does crime happen most? | More in summer and less in winter. Lowest around 5 am |
| Which crimes are most common? | Violence and theft in most places. Vehicle theft in Los Angeles |
| Which crimes lead to an arrest? | In Chicago, drug crimes almost always (96%). Fraud almost never (3%) |
| Is crime rising in Pakistan? | Reported crime doubled from 2018 to 2024, then fell 3.7% in 2025 |
| Which area of Pakistan has the most murders for its population? | Khyber Pakhtunkhwa (KP): 8.9 for every 100,000 people |
| Can a computer predict an arrest? | Partly. Our best model finds 43% of arrests, and is right 79% of the time when it says "arrest" |

## How it was done

```mermaid
flowchart LR
    A[Collect data] --> B[Clean data] --> C[Make graphs] --> D[Machine learning] --> E[Dashboard]
```

### 1. Collect the data
- **Web scraping:** country murder rates from Wikipedia, and monthly Karachi crime reports from the CPLC website
- **Downloads:** police records from official open data websites
- **Tool:** Python (`requests`, `BeautifulSoup`)

### 2. Clean the data
Started with 2,081,028 rows and ended with **1,979,087 clean rows**.
- Removed duplicates and broken rows
- Fixed the dates, because every city writes them differently
- Put all the different crime names into 14 simple groups, such as "Theft" and "Violence"
- **Tool:** Python (`pandas`)

### 3. Make graphs
Line graphs, bar charts, a heatmap, a box plot, a histogram, a scatter plot and a hotspot map. They are all in [`reports/figures`](reports/figures).
- **Tool:** Python (`matplotlib`)

| Crime hotspots in Chicago | Street crime in Karachi |
|---|---|
| ![Chicago hotspots](reports/figures/12_chicago_hotspots.png) | ![Karachi street crime](reports/figures/22_karachi_street_crime.png) |

### 4. Machine learning
| Task | Method | Result |
|---|---|---|
| Will a crime lead to an arrest? | Random Forest | F1 score 55% (always guessing "no" scores 0%) |
| How many crimes next month in Toronto? | Linear Regression | About 5% off, only slightly better than guessing "same as last month" |
| Where are Chicago's crime zones? | K-Means | 5 zones; the south-east one has the most crime |

- **Tool:** Python (`scikit-learn`)

### 5. Build the dashboard
Two pages with filters. The data is cleaned with Power Query.
- **Tool:** Power BI

![Pakistan page](reports/dashboard/pakistan.jpg)

## What is in each folder?

| Folder | What's inside |
|---|---|
| [`notebooks`](notebooks) | **Start here.** One notebook with all the code and graphs |
| [`dashboard`](dashboard) | The Power BI dashboard |
| [`scripts`](scripts) | Python files that collect the data |
| [`data`](data) | Small data files, and notes about every source |
| [`reports`](reports) | All the graphs and dashboard pictures |

## How to use it

### Just want to look?
Open [the notebook](notebooks/global_crime_analysis.ipynb) here on GitHub. All the graphs and results are already in it.

### Open the dashboard
1. Install [Power BI Desktop](https://www.microsoft.com/en-us/power-platform/products/power-bi/desktop) (free, Windows only).
2. Download [`dashboard/Crime Dashboard.pbix`](dashboard/Crime%20Dashboard.pbix) and double-click it.

The data is already inside. Don't press **Refresh**: it looks for files on the computer where the dashboard was made.

### Run the code yourself
You need Python 3.12 and Git.

1. Download the project:
   ```
   git clone https://github.com/aftabx96/global-crime-analysis.git
   cd global-crime-analysis
   ```
2. Install the tools:
   ```
   pip install -r requirements.txt
   ```
3. Open the notebook:
   ```
   jupyter notebook notebooks/global_crime_analysis.ipynb
   ```

**The main data file is not in this repo**, because it is 480 MB and GitHub's limit is 100 MB. Without it:
- You **can** run the first code cell, Step 0 (scraping) and Step 6 (Pakistan).
- To run **everything**, you need `global_crimes_raw.csv`. Put it in the `data` folder.

To collect the Pakistan data again, run:
```
python scripts/get_pakistan_data.py
```

## Where the data comes from

| Place | Source |
|---|---|
| Chicago, Los Angeles, New York, San Francisco | Each city's official open data website |
| Toronto | Toronto Police Service |
| England & Wales | data.police.uk |
| Pakistan | Pakistan Bureau of Statistics, CPLC Karachi, opendata.com.pk |
| Murder rates by country | Wikipedia |

More details are in [`data/README.md`](data/README.md).

## Good to know

- **Compare patterns, not totals.** Places cover different dates, and some data is only a sample.
- **This is reported crime only.** Crimes nobody reported are not counted.
- **Arrests are recorded only in the Chicago data.**
- **Pakistan has two kinds of data:** a few single records (mostly terror attacks), and official yearly totals. They are kept separate.
