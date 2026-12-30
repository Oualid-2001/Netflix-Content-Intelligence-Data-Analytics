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