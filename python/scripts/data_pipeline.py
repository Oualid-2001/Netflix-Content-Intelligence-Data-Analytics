"""Clean the source Netflix titles CSV and create normalized dimension tables."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "raw" / "netflix_titles.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
REQUIRED_COLUMNS = {"show_id", "type", "title", "release_year"}


def load_source(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(
            f"Source CSV not found: {path}. Add netflix_titles.csv under data/raw/ "
            "or rerun with --download to fetch it from Kaggle."
        )
    frame = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError(f"Source CSV is missing required columns: {sorted(missing)}")
    return frame


def download_source(path: Path = DEFAULT_INPUT) -> None:
    """Fetch the latest Kaggle dataset copy and save its source CSV locally."""
    try:
        import kagglehub
        from kagglehub import KaggleDatasetAdapter
    except ImportError as error:
        raise RuntimeError(
            "Kaggle downloads require kagglehub. Install project dependencies with "
            "`python -m pip install -r requirements.txt`."
        ) from error

    frame = kagglehub.load_dataset(
        KaggleDatasetAdapter.PANDAS,
        "shivamb/netflix-shows",
        "netflix_titles.csv",
    )
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("Kaggle did not return the Netflix titles as a pandas DataFrame.")

    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    print(f"Downloaded {len(frame):,} source rows to {path}")


def clean_titles(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = frame.copy()
    cleaned.columns = [column.strip().lower() for column in cleaned.columns]

    text_columns = cleaned.select_dtypes(include="object").columns
    for column in text_columns:
        cleaned[column] = cleaned[column].astype("string").str.strip()
        cleaned[column] = cleaned[column].replace("", pd.NA)

    if {"rating", "duration"}.issubset(cleaned.columns):
        misplaced_duration = cleaned["rating"].str.fullmatch(r"\d+\s+min", case=False, na=False)
        recoverable_duration = misplaced_duration & cleaned["duration"].isna()
        cleaned.loc[recoverable_duration, "duration"] = cleaned.loc[recoverable_duration, "rating"]
        cleaned.loc[recoverable_duration, "rating"] = pd.NA

    cleaned = cleaned.drop_duplicates(subset="show_id", keep="first")
    cleaned["release_year"] = pd.to_numeric(cleaned["release_year"], errors="coerce").astype("Int64")

    if "date_added" in cleaned.columns:
        cleaned["date_added"] = pd.to_datetime(cleaned["date_added"], errors="coerce")

    cleaned = cleaned.dropna(subset=["show_id", "type", "title", "release_year"])
    cleaned["type"] = cleaned["type"].str.title().replace({"Tv Show": "TV Show"})
    return cleaned.reset_index(drop=True)


def split_dimension(cleaned: pd.DataFrame, column: str, output_name: str) -> pd.DataFrame:
    if column not in cleaned.columns:
        return pd.DataFrame(columns=["show_id", output_name])
    dimension = cleaned[["show_id", column]].rename(columns={column: "_source_value"}).dropna(subset=["_source_value"]).copy()
    dimension[output_name] = dimension["_source_value"].str.split(",")
    dimension = dimension.explode(output_name)
    dimension[output_name] = dimension[output_name].astype("string").str.strip()
    dimension = dimension.drop(columns="_source_value").dropna(subset=[output_name])
    dimension = dimension[dimension[output_name].ne("")]
    return dimension.drop_duplicates().reset_index(drop=True)


def run_pipeline(input_path: Path = DEFAULT_INPUT, output_dir: Path = DEFAULT_OUTPUT_DIR) -> None:
    raw = load_source(input_path)
    cleaned = clean_titles(raw)
    countries = split_dimension(cleaned, "country", "country")
    genres = split_dimension(cleaned, "listed_in", "genre")
    directors = split_dimension(cleaned, "director", "director")
    cast = split_dimension(cleaned, "cast", "cast_member")

    output_dir.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(output_dir / "netflix_cleaned.csv", index=False)
    countries.to_csv(output_dir / "netflix_countries.csv", index=False)
    genres.to_csv(output_dir / "netflix_genres.csv", index=False)
    directors.to_csv(output_dir / "netflix_directors.csv", index=False)
    cast.to_csv(output_dir / "netflix_cast.csv", index=False)
    print(
        f"Wrote {len(cleaned):,} titles, {len(countries):,} country rows, "
        f"{len(genres):,} genre rows, {len(directors):,} director rows, "
        f"and {len(cast):,} cast rows to {output_dir}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Source CSV path")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Processed output directory")
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download the latest Netflix titles CSV from Kaggle before processing",
    )
    arguments = parser.parse_args()
    if arguments.download:
        download_source(arguments.input)
    run_pipeline(arguments.input, arguments.output_dir)


if __name__ == "__main__":
    main()