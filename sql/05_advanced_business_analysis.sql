-- Compare recent catalog additions with the underlying release-year mix.
WITH annual_additions AS (
    SELECT year_added, type, COUNT(*) AS titles_added
    FROM v_titles_analysis
    WHERE year_added IS NOT NULL
    GROUP BY year_added, type
), ranked AS (
    SELECT *, DENSE_RANK() OVER (PARTITION BY type ORDER BY titles_added DESC) AS volume_rank
    FROM annual_additions
)
SELECT year_added, type, titles_added
FROM ranked
WHERE volume_rank <= 3
ORDER BY type, volume_rank, year_added;

-- Share of each format in the catalog.
SELECT type, COUNT(*) AS title_count,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM netflix_titles), 2) AS catalog_share_pct
FROM netflix_titles
GROUP BY type;

-- Country breadth by title: useful for identifying internationally distributed content.
SELECT t.show_id, t.title, COUNT(c.country) AS country_count
FROM netflix_titles t
LEFT JOIN netflix_countries c USING (show_id)
GROUP BY t.show_id, t.title
ORDER BY country_count DESC, t.title
LIMIT 20;

-- Runtime for movies and season count for TV shows are different units; report them separately.
WITH parsed_duration AS (
    SELECT type,
           CAST(REPLACE(REPLACE(duration, ' Seasons', ''), ' Season', '') AS INTEGER) AS duration_value
    FROM netflix_titles
    WHERE duration IS NOT NULL
)
SELECT type,
       CASE WHEN type = 'Movie' THEN 'minutes' ELSE 'seasons' END AS unit,
       COUNT(*) AS titles_with_value,
       ROUND(AVG(duration_value), 1) AS mean_value,
       MIN(duration_value) AS min_value,
       MAX(duration_value) AS max_value
FROM parsed_duration
GROUP BY type;

-- Movie runtime bands.
WITH movie_runtime AS (
    SELECT CAST(REPLACE(duration, ' min', '') AS INTEGER) AS runtime_minutes
    FROM netflix_titles
    WHERE type = 'Movie' AND duration LIKE '% min'
)
SELECT CASE
           WHEN runtime_minutes <= 90 THEN 'Up to 90 min'
           WHEN runtime_minutes <= 120 THEN '91-120 min'
           WHEN runtime_minutes <= 150 THEN '121-150 min'
           ELSE '151+ min'
       END AS runtime_band,
       COUNT(*) AS movies,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM movie_runtime), 2) AS share_pct
FROM movie_runtime
GROUP BY runtime_band
ORDER BY MIN(runtime_minutes);

-- TV season bands.
WITH tv_seasons AS (
    SELECT CAST(REPLACE(REPLACE(duration, ' Seasons', ''), ' Season', '') AS INTEGER) AS seasons
    FROM netflix_titles
    WHERE type = 'TV Show' AND duration IS NOT NULL
)
SELECT CASE WHEN seasons = 1 THEN '1 season' WHEN seasons = 2 THEN '2 seasons' ELSE '3+ seasons' END AS season_band,
       COUNT(*) AS tv_shows,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM tv_seasons), 2) AS share_pct
FROM tv_seasons
GROUP BY season_band
ORDER BY MIN(seasons);

-- Rating mix as a within-format share; missing ratings remain visible.
WITH rating_counts AS (
    SELECT type, COALESCE(rating, 'Missing') AS rating, COUNT(*) AS titles
    FROM netflix_titles
    GROUP BY type, COALESCE(rating, 'Missing')
)
SELECT type, rating, titles,
       ROUND(100.0 * titles / SUM(titles) OVER (PARTITION BY type), 2) AS format_share_pct
FROM rating_counts
ORDER BY type, titles DESC;

-- Genre and country coverage by content format. Counts are distinct titles because both dimensions are multi-label.
SELECT t.type, g.genre, COUNT(DISTINCT g.show_id) AS titles
FROM netflix_genres g JOIN netflix_titles t USING (show_id)
GROUP BY t.type, g.genre
ORDER BY t.type, titles DESC;

SELECT t.type, c.country, COUNT(DISTINCT c.show_id) AS titles
FROM netflix_countries c JOIN netflix_titles t USING (show_id)
GROUP BY t.type, c.country
ORDER BY t.type, titles DESC;

-- Most frequently credited directors and cast members by content format.
WITH ranked_directors AS (
    SELECT t.type, d.director, COUNT(DISTINCT d.show_id) AS titles,
           DENSE_RANK() OVER (PARTITION BY t.type ORDER BY COUNT(DISTINCT d.show_id) DESC) AS credit_rank
    FROM netflix_directors d JOIN netflix_titles t USING (show_id)
    GROUP BY t.type, d.director
)
SELECT type, director, titles
FROM ranked_directors
WHERE credit_rank <= 15
ORDER BY type, credit_rank, director;

WITH ranked_cast AS (
    SELECT t.type, c.cast_member, COUNT(DISTINCT c.show_id) AS titles,
           DENSE_RANK() OVER (PARTITION BY t.type ORDER BY COUNT(DISTINCT c.show_id) DESC) AS credit_rank
    FROM netflix_cast c JOIN netflix_titles t USING (show_id)
    GROUP BY t.type, c.cast_member
)
SELECT type, cast_member, titles
FROM ranked_cast
WHERE credit_rank <= 15
ORDER BY type, credit_rank, cast_member;

-- Synopsis length by format (characters), for metadata coverage only.
SELECT type,
       COUNT(description) AS descriptions,
       ROUND(AVG(LENGTH(description)), 1) AS mean_characters,
       MIN(LENGTH(description)) AS min_characters,
       MAX(LENGTH(description)) AS max_characters
FROM netflix_titles
GROUP BY type;