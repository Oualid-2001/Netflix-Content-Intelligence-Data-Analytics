"""Validate the processed Netflix titles outputs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
EXPECTED_FILES = {
    "netflix_cleaned.csv",
    "netflix_countries.csv",
    "netflix_genres.csv",
    "netflix_directors.csv",
    "netflix_cast.csv",
}


def validate_outputs(output_dir: Path = OUTPUT_DIR) -> list[str]:
    errors: list[str] = []
    missing_files = EXPECTED_FILES - {path.name for path in output_dir.glob("*.csv")}
    if missing_files:
        return [f"Missing output files: {', '.join(sorted(missing_files))}"]

    titles = pd.read_csv(output_dir / "netflix_cleaned.csv")
    countries = pd.read_csv(output_dir / "netflix_countries.csv")
    genres = pd.read_csv(output_dir / "netflix_genres.csv")
    directors = pd.read_csv(output_dir / "netflix_directors.csv")
    cast = pd.read_csv(output_dir / "netflix_cast.csv")

    required = {"show_id", "type", "title", "release_year"}
    if not required.issubset(titles.columns):
        errors.append(f"Cleaned table is missing columns: {sorted(required - set(titles.columns))}")
    if titles["show_id"].isna().any():
        errors.append("Cleaned table contains missing show_id values")
    if titles["show_id"].duplicated().any():
        errors.append("Cleaned table contains duplicate show_id values")
    invalid_types = sorted(set(titles["type"].dropna()) - {"Movie", "TV Show"})
    if invalid_types or titles["type"].isna().any():
        errors.append(f"Cleaned table contains invalid type values: {invalid_types}")
    misplaced_durations = titles["rating"].astype("string").str.fullmatch(r"\d+\s+min", case=False, na=False)
    if misplaced_durations.any():
        errors.append(f"Cleaned table contains {int(misplaced_durations.sum())} runtime values in rating")
    known_ids = set(titles["show_id"].dropna())
    for name, dimension in (
        ("country", countries),
        ("genre", genres),
        ("director", directors),
        ("cast", cast),
    ):
        if dimension.duplicated().any():
            errors.append(f"{name.title()} table contains duplicate rows")
        if "show_id" in dimension and not set(dimension["show_id"].dropna()).issubset(known_ids):
            errors.append(f"{name.title()} table contains unknown show_id values")
    return errors


def main() -> int:
    errors = validate_outputs()
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print("PASS: processed titles and country, genre, director, and cast dimensions are structurally valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())