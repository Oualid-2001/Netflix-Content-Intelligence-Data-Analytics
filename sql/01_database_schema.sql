-- SQLite schema for the cleaned title table and normalized dimensions.
CREATE TABLE IF NOT EXISTS netflix_titles (
    show_id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    title TEXT NOT NULL,
    director TEXT,
    cast TEXT,
    date_added TEXT,
    release_year INTEGER NOT NULL,
    rating TEXT,
    duration TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS netflix_countries (
    show_id TEXT NOT NULL REFERENCES netflix_titles(show_id),
    country TEXT NOT NULL,
    PRIMARY KEY (show_id, country)
);

CREATE TABLE IF NOT EXISTS netflix_genres (
    show_id TEXT NOT NULL REFERENCES netflix_titles(show_id),
    genre TEXT NOT NULL,
    PRIMARY KEY (show_id, genre)
);

CREATE TABLE IF NOT EXISTS netflix_directors (
    show_id TEXT NOT NULL REFERENCES netflix_titles(show_id),
    director TEXT NOT NULL,
    PRIMARY KEY (show_id, director)
);

CREATE TABLE IF NOT EXISTS netflix_cast (
    show_id TEXT NOT NULL REFERENCES netflix_titles(show_id),
    cast_member TEXT NOT NULL,
    PRIMARY KEY (show_id, cast_member)
);

CREATE INDEX IF NOT EXISTS idx_netflix_titles_release_year ON netflix_titles(release_year);
CREATE INDEX IF NOT EXISTS idx_netflix_titles_type ON netflix_titles(type);