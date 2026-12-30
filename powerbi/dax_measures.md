# Power BI Model and Measures

## Tables and relationships

Import `data/processed/netflix_cleaned.csv`, `netflix_countries.csv`, and `netflix_genres.csv` as `netflix_cleaned`, `netflix_countries`, and `netflix_genres`. Create one-to-many relationships from `netflix_cleaned[show_id]` to each dimension table's `show_id`; keep filter direction single unless the report model specifically requires otherwise.

## Measures

```DAX
Total Titles = DISTINCTCOUNT(netflix_cleaned[show_id])

Movie Titles =
CALCULATE([Total Titles], netflix_cleaned[type] = "Movie")

TV Show Titles =
CALCULATE([Total Titles], netflix_cleaned[type] = "TV Show")

Movie Share = DIVIDE([Movie Titles], [Total Titles])

TV Show Share = DIVIDE([TV Show Titles], [Total Titles])

Titles with a Listed Country = DISTINCTCOUNT(netflix_countries[show_id])

Titles with a Listed Genre = DISTINCTCOUNT(netflix_genres[show_id])

Average Release Year = AVERAGE(netflix_cleaned[release_year])
```

Format `Movie Share` and `TV Show Share` as percentages. Country and genre visuals must use distinct title counts because both dimensions contain multiple rows per title.

## Build status

The PNGs in `powerbi/screenshots/` are Python-generated chart previews for the proposed overview, content, geography, and time-trend pages. They are not captures of a Power BI report. The native `.pbix` model and report pages still need to be created and saved in Power BI Desktop.