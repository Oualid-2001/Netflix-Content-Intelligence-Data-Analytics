-- Run after importing the processed CSVs into the SQLite tables.
SELECT 'null_show_id' AS check_name, COUNT(*) AS issue_count
FROM netflix_titles WHERE show_id IS NULL OR TRIM(show_id) = '';

SELECT 'duplicate_show_id' AS check_name, COUNT(*) AS issue_count
FROM (SELECT show_id FROM netflix_titles GROUP BY show_id HAVING COUNT(*) > 1);

SELECT 'invalid_type' AS check_name, COUNT(*) AS issue_count
FROM netflix_titles WHERE type NOT IN ('Movie', 'TV Show');

SELECT 'unmatched_country' AS check_name, COUNT(*) AS issue_count
FROM netflix_countries c LEFT JOIN netflix_titles t USING (show_id) WHERE t.show_id IS NULL;

SELECT 'unmatched_genre' AS check_name, COUNT(*) AS issue_count
FROM netflix_genres g LEFT JOIN netflix_titles t USING (show_id) WHERE t.show_id IS NULL;

SELECT 'unmatched_director' AS check_name, COUNT(*) AS issue_count
FROM netflix_directors d LEFT JOIN netflix_titles t USING (show_id) WHERE t.show_id IS NULL;

SELECT 'unmatched_cast' AS check_name, COUNT(*) AS issue_count
FROM netflix_cast c LEFT JOIN netflix_titles t USING (show_id) WHERE t.show_id IS NULL;