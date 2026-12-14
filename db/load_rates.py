"""Get the real data: weekly U.S. mortgage rates from FRED.

Downloads two series from the Federal Reserve Bank of St. Louis:
  MORTGAGE30US  30 year fixed rate mortgage average (Freddie Mac PMMS)
  MORTGAGE15US  15 year fixed rate mortgage average (Freddie Mac PMMS)

Saves one row per loan type per week to db/data/mortgage_rates.csv.
Run it again any time to refresh the table with the newest weeks.

    uv run python db/load_rates.py
"""

import csv
from pathlib import Path

import requests

FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"

# FRED series id -> loan_type_id in the loan_types table
SERIES_TO_LOAN_TYPE = {
    "MORTGAGE30US": 1,
    "MORTGAGE15US": 2,
}

OUTPUT_PATH = Path(__file__).parent / "data" / "mortgage_rates.csv"


def fetch_series_csv(series_id):
    """Download one FRED series as CSV text."""
    response = requests.get(FRED_CSV_URL, params={"id": series_id}, timeout=30)
    response.raise_for_status()
    return response.text


def csv_text_to_rows(csv_text, series_id, loan_type_id):
    """Turn FRED's CSV text into a list of dictionaries, one per week.

    FRED writes the date column as observation_date (older files: DATE)
    and marks a missing week with "." so those weeks are skipped.
    """
    rows = []
    reader = csv.DictReader(csv_text.splitlines())
    for record in reader:
        week_date = record.get("observation_date") or record.get("DATE")
        rate = record.get(series_id, "").strip()
        if not week_date or rate in ("", "."):
            continue
        rows.append(
            {
                "loan_type_id": loan_type_id,
                "week_date": week_date,
                "rate_pct": float(rate),
            }
        )
    return rows


def save_rows(rows, path):
    """Write the rows to a CSV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["loan_type_id", "week_date", "rate_pct"])
        writer.writeheader()
        writer.writerows(rows)


def main():
    all_rows = []
    for series_id, loan_type_id in SERIES_TO_LOAN_TYPE.items():
        csv_text = fetch_series_csv(series_id)
        rows = csv_text_to_rows(csv_text, series_id, loan_type_id)
        print(f"{series_id}: {len(rows)} weeks, {rows[0]['week_date']} to {rows[-1]['week_date']}")
        all_rows.extend(rows)
    save_rows(all_rows, OUTPUT_PATH)
    print(f"Saved {len(all_rows)} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
