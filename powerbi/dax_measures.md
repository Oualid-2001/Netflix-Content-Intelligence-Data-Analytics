# Power BI Model and Measures

## Tables and relationships

Import the five processed CSVs: `netflix_cleaned.csv`, `netflix_countries.csv`, `netflix_genres.csv`, `netflix_directors.csv`, and `netflix_cast.csv`. Name the tables `netflix_cleaned`, `netflix_countries`, `netflix_genres`, `netflix_directors`, and `netflix_cast`. Create one-to-many relationships from `netflix_cleaned[show_id]` to each dimension table's `show_id`; keep filter direction single unless the report model specifically requires otherwise.

Add this calculated column to the title table to parse movie minutes and TV seasons into a number. The separate type filters keep these unlike units from being compared directly.

```DAX
Duration Value =
VAR RawDuration = netflix_cleaned[duration]
VAR WithoutMinutes = SUBSTITUTE(RawDuration, " min", "")
VAR WithoutPluralSeasons = SUBSTITUTE(WithoutMinutes, " Seasons", "")
VAR NumericText = SUBSTITUTE(WithoutPluralSeasons, " Season", "")
RETURN IF(ISBLANK(RawDuration), BLANK(), VALUE(NumericText))
```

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

Median Movie Runtime Minutes =
CALCULATE(MEDIAN(netflix_cleaned[Duration Value]), netflix_cleaned[type] = "Movie")

Median TV Seasons =
CALCULATE(MEDIAN(netflix_cleaned[Duration Value]), netflix_cleaned[type] = "TV Show")

TV Shows With One Season =
CALCULATE([TV Show Titles], netflix_cleaned[Duration Value] = 1)

TV One Season Share = DIVIDE([TV Shows With One Season], [TV Show Titles])

Rating Share Within Format =
DIVIDE([Total Titles], CALCULATE([Total Titles], REMOVEFILTERS(netflix_cleaned[rating])))

Median Synopsis Characters = MEDIANX(netflix_cleaned, LEN(netflix_cleaned[description]))

Titles with a Listed Director = DISTINCTCOUNT(netflix_directors[show_id])

Titles with a Listed Cast Member = DISTINCTCOUNT(netflix_cast[show_id])
```

Format `Movie Share`, `TV Show Share`, `TV One Season Share`, and `Rating Share Within Format` as percentages. Country, genre, director, and cast visuals must use distinct title counts because these dimensions contain multiple rows per title.

## Build status

The PNGs in `powerbi/screenshots/` are Python-generated chart previews for the proposed overview, content, geography, and time-trend pages. They are not captures of a Power BI report. The native `.pbix` model and report pages still need to be created and saved in Power BI Desktop.