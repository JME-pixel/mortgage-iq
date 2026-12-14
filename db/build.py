"""Build the MortgageIQ database: db/database.duckdb

Tables
  loan_types      one row per mortgage product (term, number of payments)
  mortgage_rates  one row per loan type per week, real data from FRED
                  (made by db/load_rates.py)

They connect on loan_type_id.

    uv run python db/build.py
"""

from pathlib import Path

import duckdb

DB_DIR = Path(__file__).parent
DATA_DIR = DB_DIR / "data"
DB_PATH = DB_DIR / "database.duckdb"


def build_database():
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))

    con.execute(
        """
        CREATE TABLE loan_types (
            loan_type_id   INTEGER PRIMARY KEY,
            loan_name      VARCHAR NOT NULL,
            term_years     INTEGER NOT NULL,
            num_payments   INTEGER NOT NULL,
            fred_series_id VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE mortgage_rates (
            loan_type_id INTEGER NOT NULL REFERENCES loan_types (loan_type_id),
            week_date    DATE    NOT NULL,
            rate_pct     DOUBLE  NOT NULL,
            PRIMARY KEY (loan_type_id, week_date)
        )
        """
    )

    con.execute(
        "INSERT INTO loan_types SELECT * FROM read_csv(?, header = true)",
        [str(DATA_DIR / "loan_types.csv")],
    )
    con.execute(
        """
        INSERT INTO mortgage_rates
        SELECT loan_type_id, week_date, rate_pct
        FROM read_csv(?, header = true,
                      columns = {'loan_type_id': 'INTEGER',
                                 'week_date': 'DATE',
                                 'rate_pct': 'DOUBLE'})
        """,
        [str(DATA_DIR / "mortgage_rates.csv")],
    )

    for table in ["loan_types", "mortgage_rates"]:
        count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {count} rows")
    con.close()
    print(f"Built {DB_PATH}")


if __name__ == "__main__":
    build_database()
