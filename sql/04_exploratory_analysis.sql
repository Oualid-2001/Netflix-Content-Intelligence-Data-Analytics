-- Catalog mix by format.
SELECT type, COUNT(*) AS titles
FROM netflix_titles GROUP BY type ORDER BY titles DESC;

-- Titles added by year and format.
SELECT year_added, type, COUNT(*) AS titles_added
FROM v_titles_analysis
WHERE year_added IS NOT NULL
GROUP BY year_added, type
ORDER BY year_added, type;

-- Most represented genres.
SELECT genre, COUNT(DISTINCT show_id) AS titles
FROM netflix_genres GROUP BY genre ORDER BY titles DESC LIMIT 15;

-- Top represented countries.
SELECT country, COUNT(DISTINCT show_id) AS titles
FROM netflix_countries GROUP BY country ORDER BY titles DESC LIMIT 15;