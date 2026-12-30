# Data quality report

The source CSV contains 8,807 rows and 12 columns. The pipeline produced 8,807 cleaned titles, 10,012 title-country associations, 19,323 title-genre associations, 6,977 title-director associations, and 64,124 title-cast associations. No rows were removed and `show_id` was unique in the source.

| Check | Result |
| --- | ---: |
| Missing `show_id` | 0 |
| Duplicate `show_id` rows | 0 |
| Invalid title types after normalization | 0 |
| Invalid `release_year` values | 0 |
| Runtime-like values remaining in cleaned `rating` | 0 |
| Unmatched country associations | 0 |
| Unmatched genre associations | 0 |
| Unmatched director associations | 0 |
| Unmatched cast associations | 0 |

Missing values in the source:

| Field | Missing | Missing % |
| --- | ---: | ---: |
| `director` | 2,634 | 29.91% |
| `country` | 831 | 9.44% |
| `cast` | 825 | 9.37% |
| `date_added` | 10 | 0.11% |
| `rating` | 4 | 0.05% |
| `duration` | 3 | 0.03% |

Three source movie records had values such as `74 min` in `rating` and no `duration`. The cleaning rule moved these values to `duration`. As a result, cleaned movie runtime is present for all 6,131 movies; cleaned `rating` has 7 missing values (the 4 originally missing plus these 3 corrected records).

All required fields were present in this input. The generated `excel/data_quality_report.xlsx` contains field-level profiles and validation summaries. Re-run the pipeline and `python python/scripts/data_validation.py` after replacing the source file.

The checks cover the following items:

- row counts and unique `show_id` count
- missingness by field, especially `country`, `director`, `rating`, `duration`, and `date_added`
- duplicate identifiers and invalid `release_year` values
- invalid or unexpected `type` and `rating` categories
- country, genre, director, and cast dimension row counts and referential integrity

Do not treat a missing value as zero or infer a missing category without documenting the rule. Validation confirms structural consistency; it does not verify the source's accuracy or provenance.