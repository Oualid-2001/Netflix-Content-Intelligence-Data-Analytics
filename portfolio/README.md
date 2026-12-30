# Netflix Catalog Intelligence

An interactive, portfolio-ready analysis of the supplied Netflix titles catalog. The dashboard explores catalog composition, movie runtime, TV seasons, rating mix, release and addition timing, geography, genres, directors, cast, synopsis length, and key data-quality limitations.

## Project snapshot

- 8,807 cleaned titles: 6,131 movies and 2,676 TV shows.
- Movies account for 69.62% of the cleaned catalog.
- Movie runtime median is 98 minutes; 67% of TV shows list one season.
- TV-MA is the most common rating in both formats (33.63% of movies; 42.79% of TV shows).
- The most frequently listed country is the United States (3,690 distinct titles); the leading genre label is International Movies (2,752 distinct titles).
- Processing normalizes five title-related tables: titles, countries, genres, directors, and cast members.
- Director is missing for 2,634 source records (29.91%); country is missing for 831 (9.44%).
- The SQLite integrity checks returned zero null IDs, duplicate IDs, invalid types, or unmatched dimension references.

These are descriptive counts from a catalog snapshot. They do not measure viewing, popularity, revenue, or audience preference. Country and genre labels overlap because each title can have multiple values.

## Dashboard

Open [netflix_catalog_dashboard.html](netflix_catalog_dashboard.html) in a browser. It is self-contained, responsive, and filters the charts by content format. Rebuild it from the project root with:

The live GitHub Pages version is available at [Netflix Catalog Intelligence](https://oualid-2001.github.io/Netflix-Content-Intelligence-Data-Analytics/).

```bash
python python/scripts/generate_dashboard.py
```

## Analysis assets

- [Executive summary](../reports/executive_summary.pdf)
- [Presentation](../reports/presentation.pdf)
- [Data audit workbook](../excel/netflix_data_audit.xlsx)
- [Data-quality workbook](../excel/data_quality_report.xlsx)
- [Power BI model and DAX notes](../powerbi/dax_measures.md)

## Methods and caveats

The pipeline standardizes text, dates, title types, and release years; removes duplicate identifiers; recovers three runtime values misplaced in the source rating field; and splits country, genre, director, and cast fields into many-to-many tables. The exploratory notebook compares title release-year distributions with a Mann-Whitney test and examines rating/type association with a chi-square test. Statistical significance does not imply causality or business impact; inspect test assumptions and category conventions before interpretation.

The source is attributed to [Kaggle's `shivamb/netflix-shows`](https://www.kaggle.com/datasets/shivamb/netflix-shows), listed as CC0: Public Domain. The local file matches its schema and row count, though the exact version was not independently byte-matched. A native `.pbix` file is not included; create one in Power BI Desktop using the model notes and included processed CSVs.

## Portfolio summary

Built a reproducible Python and SQL workflow for a Netflix catalog snapshot, validated and normalized 8,807 title records, analyzed format mix, addition timing, countries, and genres, and delivered an interactive self-contained dashboard with Excel and PDF reporting. Clearly separated catalog presence from audience demand and documented source and missing-data limitations.