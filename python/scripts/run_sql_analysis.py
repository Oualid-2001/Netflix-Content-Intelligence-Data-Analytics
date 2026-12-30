"""Load processed CSVs into SQLite and run the project's SQL analyses."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed"
SQL_DIR = PROJECT_ROOT / "sql"
TITLE_COLUMNS = [
    "show_id",
    "type",
    "title",
    "director",
    "cast",
    "date_added",
    "release_year",
    "rating",
    "duration",
    "description",
]


def run_query_file(connection: sqlite3.Connection, path: Path) -> None:
    statement_buffer = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        statement_buffer += line
        if sqlite3.complete_statement(statement_buffer):
            statement = statement_buffer.strip()
            statement_buffer = ""
            if not statement:
                continue
            cursor = connection.execute(statement)
            if cursor.description:
                print(f"\n{path.name}")
                for row in cursor.fetchall():
                    print(" | ".join(str(value) for value in row))
    if statement_buffer.strip():
        raise ValueError(f"Incomplete SQL statement in {path}")


def main() -> None:
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript((SQL_DIR / "01_database_schema.sql").read_text(encoding="utf-8"))

    titles = pd.read_csv(DATA_DIR / "netflix_cleaned.csv")
    titles[TITLE_COLUMNS].to_sql("netflix_titles", connection, if_exists="append", index=False)
    pd.read_csv(DATA_DIR / "netflix_countries.csv").to_sql(
        "netflix_countries", connection, if_exists="append", index=False
    )
    pd.read_csv(DATA_DIR / "netflix_genres.csv").to_sql(
        "netflix_genres", connection, if_exists="append", index=False
    )
    pd.read_csv(DATA_DIR / "netflix_directors.csv").to_sql(
        "netflix_directors", connection, if_exists="append", index=False
    )
    pd.read_csv(DATA_DIR / "netflix_cast.csv").to_sql(
        "netflix_cast", connection, if_exists="append", index=False
    )

    for filename in (
        "02_data_quality_checks.sql",
        "03_data_transformation.sql",
        "04_exploratory_analysis.sql",
        "05_advanced_business_analysis.sql",
    ):
        run_query_file(connection, SQL_DIR / filename)
    connection.close()


if __name__ == "__main__":
    main()