# Methodology

1. Preserve the supplied raw CSV unchanged.
2. Profile field types, missing values, uniqueness, and category distributions before cleaning.
3. Trim text fields, map blank strings to missing values, keep the first row for duplicate `show_id`, parse `release_year` as an integer, and parse `date_added` where possible. If a value matching `NN min` is stored in `rating` and `duration` is blank, move it to `duration` and mark the rating missing; three source records required this repair.
4. Exclude rows missing required identifiers, title type, title name, or release year from the cleaned table. Review the exclusion count before interpreting results.
5. Split comma-separated country, genre, director, and cast values into title-to-dimension tables. These tables are many-to-many and must be counted with distinct title identifiers.
6. Analyze movie runtime in minutes separately from TV-show season counts. Compare rating shares within each format, and report release/addition trends, genre/country representation, credits, and synopsis lengths by format where useful.
7. Use descriptive statistics and clearly label denominators. Do not interpret catalog presence as viewership or popularity.

8. Load the processed title and dimension CSVs into SQLite and run the quality checks before using the analysis queries.
9. Recreate Excel and PDF deliverables from `python/scripts/generate_deliverables.py`; dashboard PNGs are Python-generated chart previews, not Power BI screenshots.

Dataset source attribution: [Kaggle `shivamb/netflix-shows`](https://www.kaggle.com/datasets/shivamb/netflix-shows), whose dataset page lists CC0: Public Domain. The local file matches the 8,807-row, 12-column schema; its exact Kaggle version and retrieval date were not independently byte-matched. The analysis used 8,807 source rows.