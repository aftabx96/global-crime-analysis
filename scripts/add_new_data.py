"""Turn the files in data/new data/crime-raw-data/ into per-source raw files in data/raw/.

- USA_CHICAGO_RAW.csv  -> raw/chicago_2025.csv   (only ids not already in raw/chicago.csv)
- CANADA_RAW.csv       -> raw/toronto_full.csv   (superset of raw/toronto.csv, replaces it in the merge)
- UK_RAW.csv           -> raw/uk_national_sample.csv (random ~500k rows, Crime IDs already in raw/uk.csv dropped)
- PAKISTAN_ACTUAL_DATA_MERGED.csv -> raw/pakistan_aggregate_stats.csv (counts, not merged)

Run scripts/merge_raw.py afterwards to rebuild global_crimes_raw.csv.
"""
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
NEW_DIR = ROOT / "data" / "new data" / "crime-raw-data"
RAW_DIR = ROOT / "data" / "raw"

UK_SAMPLE_SIZE = 500_000
UK_TOTAL_ROWS = 17_834_804  # rows in UK_RAW.csv, excluding the header
SEED = 42


def chicago():
    old_ids = set(pd.read_csv(RAW_DIR / "chicago.csv", dtype=str, usecols=["id"]).id)
    new = pd.read_csv(NEW_DIR / "USA_CHICAGO_RAW.csv", dtype=str, keep_default_na=False)
    new = new[~new.id.isin(old_ids)]
    new.to_csv(RAW_DIR / "chicago_2025.csv", index=False)
    print(f"chicago_2025: {len(new):,} rows")


def uk():
    old_ids = set(pd.read_csv(RAW_DIR / "uk.csv", dtype=str, usecols=["persistent_id"],
                              keep_default_na=False).persistent_id) - {""}
    # Bernoulli sampling keeps every month and force in proportion to its size
    rng = np.random.default_rng(SEED)
    frac = UK_SAMPLE_SIZE / UK_TOTAL_ROWS
    out = RAW_DIR / "uk_national_sample.csv"
    total = 0
    for i, chunk in enumerate(pd.read_csv(NEW_DIR / "UK_RAW.csv", dtype=str, keep_default_na=False,
                                          chunksize=1_000_000)):
        chunk = chunk[~chunk["Crime ID"].isin(old_ids)]
        chunk = chunk[rng.random(len(chunk)) < frac]
        chunk.to_csv(out, index=False, mode="w" if i == 0 else "a", header=i == 0)
        total += len(chunk)
    print(f"uk_national_sample: {total:,} rows")


if __name__ == "__main__":
    chicago()
    shutil.copyfile(NEW_DIR / "CANADA_RAW.csv", RAW_DIR / "toronto_full.csv")
    shutil.copyfile(NEW_DIR / "PAKISTAN_ACTUAL_DATA_MERGED.csv", RAW_DIR / "pakistan_aggregate_stats.csv")
    uk()
