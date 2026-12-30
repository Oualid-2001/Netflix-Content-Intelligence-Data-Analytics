# Netflix Content Intelligence & Data Analytics

A reproducible project for profiling, cleaning, exploring, and analyzing the supplied Netflix titles catalog.

## Project status

The source dataset and all five processed CSVs are included. The source matches the 8,807-row, 12-column Kaggle `shivamb/netflix-shows` dataset, whose page lists CC0: Public Domain. Excel workbooks, PDF reports, a self-contained interactive portfolio dashboard at `portfolio/netflix_catalog_dashboard.html`, and Python-generated chart previews are also included. The audit workbook contains aggregate profiles, not a second copy of the raw records. A native `.pbix` report still needs to be assembled in Power BI Desktop; the PNGs in `powerbi/screenshots/` are reference charts, not screenshots captured from Power BI.

## Live dashboard

The GitHub Pages workflow publishes the interactive dashboard as the website homepage: [Open the Netflix catalog dashboard](https://oualid-2001.github.io/Netflix-Content-Intelligence-Data-Analytics/).

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python python/scripts/data_pipeline.py
python python/scripts/data_validation.py
python python/scripts/run_sql_analysis.py
python python/scripts/generate_deliverables.py
python python/scripts/generate_dashboard.py
```

On Windows, activate the environment with `.venv\Scripts\activate`.

The pipeline writes:

- `data/processed/netflix_cleaned.csv`
- `data/processed/netflix_countries.csv`
- `data/processed/netflix_genres.csv`
- `data/processed/netflix_directors.csv`
- `data/processed/netflix_cast.csv`

Run the notebooks in `python/notebooks/` in order. They analyze the full metadata set, including movie runtime, TV seasons, rating mix, genres, countries, cast, directors, synopsis length, release years, and addition years. `run_sql_analysis.py` loads the five processed CSVs into an in-memory SQLite database and runs all SQL checks and analyses. `generate_deliverables.py` recreates the Excel workbooks, PDFs, and chart previews. `generate_dashboard.py` creates the self-contained interactive portfolio page at `portfolio/netflix_catalog_dashboard.html`.

## Expected input

The included source is attributed to [Kaggle's Netflix Movies and TV Shows dataset](https://www.kaggle.com/datasets/shivamb/netflix-shows), listed as CC0: Public Domain. The optional `--download` flag retrieves the latest Kaggle copy and may require Kaggle API access. To use another licensed copy, replace `data/raw/netflix_titles.csv` and rerun the pipeline.

The input is a CSV with the common Netflix titles fields, including `show_id`, `type`, `title`, `director`, `cast`, `country`, `date_added`, `release_year`, `rating`, `duration`, `listed_in`, and `description`. The pipeline tolerates absent optional columns but requires `show_id`, `type`, `title`, and `release_year`.

## Structure

- `data/`: CC0-attributed raw input and five processed tables
- `python/`: repeatable pipeline, validation, and analysis notebooks
- `sql/`: schema, quality checks, transformations, and business analysis
- `excel/`: generated audit and data-quality workbooks
- `powerbi/`: DAX measures and chart previews; create the `.pbix` in Power BI Desktop
- `portfolio/`: self-contained interactive HTML dashboard to open or publish
- `reports/`: generated executive summary and presentation PDFs
- `documentation/` and `notes/`: business context, methods, findings, and open questions

## Reproducibility

Keep the raw source unchanged. Re-run the pipeline, validator, SQL analysis, and deliverable generator after replacing the input. The supplied file's provenance and retrieval date were not verified; see `documentation/methodology.md` before publishing results.