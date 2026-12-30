-- Normalize display labels for analysis without modifying source tables.
CREATE VIEW IF NOT EXISTS v_titles_analysis AS
SELECT
    show_id,
    type,
    title,
    NULLIF(TRIM(director), '') AS director,
    NULLIF(TRIM(date_added), '') AS date_added,
    release_year,
    rating,
    duration,
    CAST(strftime('%Y', date_added) AS INTEGER) AS year_added,
    CAST(strftime('%m', date_added) AS INTEGER) AS month_added
FROM netflix_titles;

CREATE VIEW IF NOT EXISTS v_catalog_by_year AS
SELECT release_year, type, COUNT(*) AS title_count
FROM netflix_titles
GROUP BY release_year, type;