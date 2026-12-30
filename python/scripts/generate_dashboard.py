"""Build a self-contained, interactive portfolio dashboard from processed CSVs."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from plotly.offline import get_plotlyjs


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_PATH = PROJECT_ROOT / "portfolio" / "netflix_catalog_dashboard.html"
CONTENT_TYPES = ("Movie", "TV Show")


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    titles = pd.read_csv(DATA_DIR / "netflix_cleaned.csv")
    countries = pd.read_csv(DATA_DIR / "netflix_countries.csv")
    genres = pd.read_csv(DATA_DIR / "netflix_genres.csv")
    return titles, countries, genres


def aggregate_data(
    titles: pd.DataFrame,
    countries: pd.DataFrame,
    genres: pd.DataFrame,
) -> dict[str, object]:
    titles = titles.copy()
    titles["date_added"] = pd.to_datetime(titles["date_added"], errors="coerce")
    titles["year_added"] = titles["date_added"].dt.year
    titles["duration_value"] = pd.to_numeric(
        titles["duration"].astype("string").str.extract(r"(\d+)")[0], errors="coerce"
    )
    title_counts = titles["type"].value_counts()
    country_data = countries.merge(titles[["show_id", "type"]], on="show_id", validate="many_to_one")
    genre_data = genres.merge(titles[["show_id", "type"]], on="show_id", validate="many_to_one")

    def top_credits(frame: pd.DataFrame, column: str) -> dict[str, int]:
      credits = frame[["show_id", column]].dropna().copy()
      credits[column] = credits[column].str.split(",")
      credits = credits.explode(column)
      credits[column] = credits[column].astype("string").str.strip()
      credits = credits.loc[credits[column].ne("")]
      return {
        str(name): int(count)
        for name, count in credits.groupby(column)["show_id"].nunique()
        .sort_values(ascending=False).head(12).items()
      }

    by_type: dict[str, object] = {}
    for content_type in CONTENT_TYPES:
        subset = titles.loc[titles["type"].eq(content_type)]
        by_type[content_type] = {
            "titles": int(len(subset)),
            "release_years": {
                str(int(year)): int(count)
                for year, count in subset["release_year"].value_counts().sort_index().items()
            },
            "added_years": {
                str(int(year)): int(count)
                for year, count in subset["year_added"].dropna().astype(int).value_counts().sort_index().items()
            },
            "countries": {
                str(name): int(count)
                for name, count in country_data.loc[country_data["type"].eq(content_type)]
                .groupby("country")["show_id"].nunique().sort_values(ascending=False).head(12).items()
            },
            "genres": {
                str(name): int(count)
                for name, count in genre_data.loc[genre_data["type"].eq(content_type)]
                .groupby("genre")["show_id"].nunique().sort_values(ascending=False).head(12).items()
            },
              "directors": top_credits(subset, "director"),
              "cast": top_credits(subset, "cast"),
            "description_chars_median": round(float(subset["description"].dropna().str.len().median()), 1),
        }

    runtime_bins = pd.cut(
        titles.loc[titles["type"].eq("Movie"), "duration_value"],
        bins=[0, 90, 120, 150, float("inf")],
        labels=["Up to 90 min", "91-120 min", "121-150 min", "151+ min"],
        include_lowest=True,
    )
    season_values = titles.loc[titles["type"].eq("TV Show"), "duration_value"]
    season_bins = pd.cut(
        season_values,
        bins=[0, 1, 2, float("inf")],
        labels=["1 season", "2 seasons", "3+ seasons"],
        include_lowest=True,
    )
    rating_table = pd.crosstab(titles["rating"].fillna("Missing"), titles["type"])
    type_totals = titles["type"].value_counts()
    rating_counts = {
        content_type: {
            str(rating): int(count)
            for rating, count in rating_table[content_type].sort_values(ascending=False).items()
        }
        for content_type in CONTENT_TYPES
    }
    rating_shares = {
        content_type: {
            str(rating): round(float(count / type_totals[content_type] * 100), 2)
            for rating, count in rating_table[content_type].items()
        }
        for content_type in CONTENT_TYPES
    }

    all_added_years = titles["year_added"].dropna().astype(int)
    all_release_years = titles["release_year"].dropna().astype(int)
    top_country = countries.groupby("country")["show_id"].nunique().idxmax()
    top_genre = genres.groupby("genre")["show_id"].nunique().idxmax()
    return {
        "content_types": list(CONTENT_TYPES),
        "by_type": by_type,
        "movie_runtime": {
            "median": float(titles.loc[titles["type"].eq("Movie"), "duration_value"].median()),
            "mean": round(float(titles.loc[titles["type"].eq("Movie"), "duration_value"].mean()), 1),
            "valid_count": int(titles.loc[titles["type"].eq("Movie"), "duration_value"].count()),
            "buckets": {
                str(name): int(count)
            for name, count in runtime_bins.value_counts().reindex(runtime_bins.cat.categories, fill_value=0).items()
            },
        },
        "tv_seasons": {
            "median": float(season_values.median()),
            "one_season_share": round(float(season_values.eq(1).mean() * 100), 1),
            "valid_count": int(season_values.count()),
            "buckets": {
                str(name): int(count)
            for name, count in season_bins.value_counts().reindex(season_bins.cat.categories, fill_value=0).items()
            },
        },
        "rating_counts": rating_counts,
        "rating_shares": rating_shares,
        "total_titles": int(len(titles)),
        "type_counts": {key: int(title_counts.get(key, 0)) for key in CONTENT_TYPES},
        "movie_share": round(100 * title_counts.get("Movie", 0) / max(len(titles), 1), 1),
        "top_country": str(top_country),
        "top_country_count": int(countries.loc[countries["country"].eq(top_country), "show_id"].nunique()),
        "top_genre": str(top_genre),
        "top_genre_count": int(genres.loc[genres["genre"].eq(top_genre), "show_id"].nunique()),
        "release_year_min": int(all_release_years.min()),
        "release_year_max": int(all_release_years.max()),
        "added_year_min": int(all_added_years.min()),
        "added_year_max": int(all_added_years.max()),
        "missing_added_date_count": int(titles["year_added"].isna().sum()),
    }


HTML_TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Interactive analysis of a Netflix titles catalog snapshot: format, release and addition trends, country and genre mix.">
  <meta name="theme-color" content="#171717">
  <title>Netflix Catalog Intelligence | Portfolio Dashboard</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #1d2021;
      --muted: #687071;
      --paper: #f4f6f3;
      --white: #ffffff;
      --line: #d7ddda;
      --red: #e50914;
      --teal: #087f8c;
      --gold: #b57923;
      --blue: #426b86;
      --black: #171717;
      --serif: 'Palatino Linotype', 'Book Antiqua', Georgia, serif;
      --sans: 'Avenir Next', 'Trebuchet MS', sans-serif;
    }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      color: var(--ink);
      background-color: var(--paper);
      background-image: repeating-linear-gradient(0deg, transparent 0, transparent 31px, rgba(28,45,41,.025) 32px);
      font-family: var(--sans);
      font-size: 15px;
      line-height: 1.5;
    }
    .masthead {
      min-height: 58px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 clamp(20px, 5vw, 76px);
      background: var(--black);
      color: #fff;
    }
    .brand { display: flex; align-items: center; gap: 12px; font-size: 12px; font-weight: 700; text-transform: uppercase; }
    .brand-mark { color: var(--red); font-family: var(--serif); font-size: 24px; line-height: 1; }
    .masthead nav { display: flex; gap: clamp(14px, 3vw, 34px); }
    .masthead a { color: #d7dbd9; text-decoration: none; font-size: 11px; text-transform: uppercase; }
    .masthead a:hover, .masthead a:focus-visible { color: #fff; text-decoration: underline; text-underline-offset: 4px; }
    main { max-width: 1440px; margin: 0 auto; padding: 0 clamp(20px, 5vw, 76px) 56px; }
    .intro { padding: clamp(38px, 7vw, 88px) 0 34px; display: grid; grid-template-columns: minmax(0, 1fr) minmax(200px, 310px); align-items: end; gap: 32px; }
    .eyebrow { margin: 0 0 12px; color: var(--red); font-size: 11px; font-weight: 800; text-transform: uppercase; }
    h1 { max-width: 820px; margin: 0; font-family: var(--serif); font-weight: 500; font-size: clamp(40px, 6vw, 76px); line-height: .98; }
    .intro-copy { color: var(--muted); font-size: 13px; }
    .intro-copy strong { color: var(--ink); }
    .kpis { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); margin: 6px 0 32px; border-top: 1px solid var(--ink); border-bottom: 1px solid var(--line); }
    .kpi { min-height: 112px; padding: 18px 20px 16px 0; }
    .kpi + .kpi { border-left: 1px solid var(--line); padding-left: 22px; }
    .kpi-label { display: block; color: var(--muted); font-size: 10px; text-transform: uppercase; }
    .kpi-value { display: block; margin-top: 7px; color: var(--ink); font-family: var(--serif); font-size: clamp(25px, 3vw, 36px); line-height: 1.1; }
    .kpi-note { display: block; margin-top: 5px; color: var(--muted); font-size: 10px; }
    .controls { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 0; border-top: 1px solid var(--line); }
    .controls label { color: var(--muted); font-size: 11px; text-transform: uppercase; }
    .control-group { display: flex; align-items: center; gap: 10px; }
    select { min-width: 150px; border: 1px solid #929c98; border-radius: 2px; padding: 9px 34px 9px 11px; color: var(--ink); background: var(--white); font: inherit; font-size: 12px; }
    .filter-note { color: var(--muted); font-size: 11px; }
    .section-heading { display: flex; align-items: baseline; justify-content: space-between; gap: 18px; margin: 24px 0 12px; }
    .section-heading h2 { margin: 0; font-family: var(--serif); font-size: 25px; font-weight: 500; }
    .section-heading p { margin: 0; color: var(--muted); font-size: 11px; }
    .dashboard-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px 24px; }
    .viz { min-width: 0; background: rgba(255,255,255,.82); border-top: 2px solid var(--ink); padding: 12px 12px 8px; }
    .viz.wide { grid-column: 1 / -1; }
    .viz-title { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; padding: 0 8px; }
    .viz-title h3 { margin: 0; font-size: 12px; font-weight: 800; text-transform: uppercase; }
    .viz-title span { color: var(--muted); font-size: 10px; }
    .plot { width: 100%; height: 330px; }
    .plot.tall { height: 360px; }
    .method { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; margin-top: 34px; padding: 20px 0 10px; border-top: 1px solid var(--ink); }
    .method h2 { margin: 0 0 8px; font-family: var(--serif); font-size: 20px; font-weight: 500; }
    .method p { margin: 0; color: var(--muted); font-size: 12px; }
    .source-line { margin-top: 22px; padding-top: 12px; border-top: 1px solid var(--line); color: var(--muted); font-size: 10px; }
    footer { display: flex; justify-content: space-between; gap: 16px; padding: 18px clamp(20px, 5vw, 76px); color: #c3c8c6; background: var(--black); font-size: 10px; }
    @media (max-width: 760px) {
      .masthead { align-items: flex-start; flex-direction: column; gap: 10px; padding-top: 13px; padding-bottom: 12px; }
      .masthead nav { width: 100%; justify-content: space-between; gap: 8px; }
      .masthead a { font-size: 9px; }
      .intro { grid-template-columns: 1fr; gap: 18px; }
      .intro-copy { max-width: 520px; }
      .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .kpi:nth-child(3) { border-left: 0; padding-left: 0; border-top: 1px solid var(--line); }
      .kpi:nth-child(4) { border-top: 1px solid var(--line); }
      .dashboard-grid { grid-template-columns: 1fr; gap: 12px; }
      .viz.wide { grid-column: auto; }
      .plot, .plot.tall { height: 300px; }
      .method { grid-template-columns: 1fr; gap: 18px; }
      .section-heading { align-items: flex-start; flex-direction: column; gap: 4px; }
      footer { flex-direction: column; }
    }
    @media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
  </style>
  <script>__PLOTLY_JS__</script>
</head>
<body>
  <header class="masthead">
    <div class="brand"><span class="brand-mark">N</span><span>Content intelligence</span></div>
    <nav aria-label="Dashboard sections">
      <a href="#overview">Overview</a><a href="#catalog">Catalog mix</a><a href="#geography">Geography</a><a href="#method">Method</a>
    </nav>
  </header>
  <main>
    <section class="intro" id="overview">
      <div><p class="eyebrow">Portfolio project / catalog analytics</p><h1>Inside the Netflix catalog</h1></div>
      <div class="intro-copy"><strong>A descriptive view of titles, formats, geography and time.</strong><br>Counts represent listed catalog content, not views, popularity or audience demand.</div>
    </section>
    <section class="kpis" aria-label="Catalog summary">
      <div class="kpi"><span class="kpi-label">Catalog titles</span><span class="kpi-value">__TOTAL__</span><span class="kpi-note">cleaned unique title records</span></div>
      <div class="kpi"><span class="kpi-label">Movie share</span><span class="kpi-value">__MOVIE_SHARE__%</span><span class="kpi-note">of all catalog titles</span></div>
      <div class="kpi"><span class="kpi-label">Top listed country</span><span class="kpi-value">__TOP_COUNTRY__</span><span class="kpi-note">__TOP_COUNTRY_COUNT__ distinct titles</span></div>
      <div class="kpi"><span class="kpi-label">Top genre label</span><span class="kpi-value">__TOP_GENRE__</span><span class="kpi-note">__TOP_GENRE_COUNT__ distinct titles</span></div>
      <div class="kpi"><span class="kpi-label">Median movie runtime</span><span class="kpi-value">__MOVIE_MEDIAN__ min</span><span class="kpi-note">__MOVIE_RUNTIME_COUNT__ movies with runtime</span></div>
      <div class="kpi"><span class="kpi-label">TV shows with 1 season</span><span class="kpi-value">__TV_SINGLE_SHARE__%</span><span class="kpi-note">of titles with a season count</span></div>
    </section>
    <section id="catalog">
      <div class="controls">
        <div class="control-group"><label for="type-filter">Content format</label><select id="type-filter"><option value="All">All formats</option><option value="Movie">Movies</option><option value="TV Show">TV shows</option></select></div>
        <span class="filter-note">Filter applies to trends, ratings, country, genre and credits. Runtime and seasons stay type-specific.</span>
      </div>
      <div class="section-heading"><h2>Catalog mix and content detail</h2><p>Format selector filters comparable content categories.</p></div>
      <div class="dashboard-grid">
        <article class="viz"><div class="viz-title"><h3>Format composition</h3><span>all titles</span></div><div class="plot" id="format-chart" aria-label="Donut chart showing title counts by format"></div></article>
        <article class="viz"><div class="viz-title"><h3>Titles added</h3><span>valid addition dates only</span></div><div class="plot" id="added-chart" aria-label="Line chart showing titles added per year"></div></article>
        <article class="viz wide"><div class="viz-title"><h3>Release-year distribution</h3><span>title count by release year</span></div><div class="plot tall" id="release-chart" aria-label="Line chart showing catalog counts by release year"></div></article>
        <article class="viz"><div class="viz-title"><h3>Movie runtime</h3><span>__MOVIE_RUNTIME_COUNT__ valid movie durations</span></div><div class="plot" id="runtime-chart" aria-label="Bar chart showing movie runtime ranges"></div></article>
        <article class="viz"><div class="viz-title"><h3>TV show seasons</h3><span>__TV_SEASON_COUNT__ valid season counts</span></div><div class="plot" id="season-chart" aria-label="Bar chart showing TV show season counts"></div></article>
        <article class="viz wide"><div class="viz-title"><h3>Content ratings by format</h3><span>share within selected format; missing values included</span></div><div class="plot tall" id="rating-chart" aria-label="Grouped horizontal bars showing rating shares by content type"></div></article>
        <article class="viz" id="geography"><div class="viz-title"><h3>Top countries</h3><span>distinct titles per country</span></div><div class="plot tall" id="country-chart" aria-label="Horizontal bar chart showing the top countries"></div></article>
        <article class="viz"><div class="viz-title"><h3>Top genre labels</h3><span>distinct titles per genre</span></div><div class="plot tall" id="genre-chart" aria-label="Horizontal bar chart showing the top genres"></div></article>
        <article class="viz"><div class="viz-title"><h3>Top directors</h3><span>distinct titles with a listed director</span></div><div class="plot tall" id="director-chart" aria-label="Horizontal bar chart showing the top directors"></div></article>
        <article class="viz"><div class="viz-title"><h3>Top cast</h3><span>distinct titles with a listed cast member</span></div><div class="plot tall" id="cast-chart" aria-label="Horizontal bar chart showing the most credited cast members"></div></article>
        <article class="viz wide"><div class="viz-title"><h3>Synopsis length</h3><span>median characters by format</span></div><div class="plot" id="synopsis-chart" aria-label="Bar chart showing median synopsis length by content type"></div></article>
      </div>
    </section>
    <section class="method" id="method">
      <div><h2>What this analysis says</h2><p>The catalog contains __TOTAL__ titles. Movies make up __MOVIE_SHARE__% of the records; median movie runtime is __MOVIE_MEDIAN__ minutes. __TV_SINGLE_SHARE__% of TV shows have one season. The leading country and genre are __TOP_COUNTRY__ and __TOP_GENRE__, respectively. Country and genre labels overlap because titles may list several values.</p></div>
      <div><h2>Scope and caveats</h2><p>This is a snapshot of catalog metadata. Addition-year counts omit __MISSING_ADDED__ records without a valid date. Three misplaced duration values were recovered from the source rating field and cleared from ratings. The supplied file's provenance and retrieval date have not been independently verified. These data do not measure viewing, engagement, licensing economics or causality.</p></div>
    </section>
    <p class="source-line">Source file: user-provided Netflix titles CSV. Generated from the project's processed tables. Updated from the local data when the dashboard generator runs.</p>
  </main>
  <footer><span>Netflix Content Intelligence &amp; Data Analytics</span><span>Portfolio dashboard / descriptive catalog analysis</span><span>Code by Walid Arrich</span></footer>
  <script type="application/json" id="dashboard-data">__DATA__</script>
  <script>
    const data = JSON.parse(document.getElementById('dashboard-data').textContent);
    const colors = { Movie: '#e50914', 'TV Show': '#087f8c', accent: '#b57923', blue: '#426b86', ink: '#1d2021', muted: '#687071', grid: '#e5e9e6' };
    const config = { responsive: true, displayModeBar: false, scrollZoom: false };
    const base = { paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)', font: { family: 'Avenir Next, Trebuchet MS, sans-serif', color: colors.ink, size: 11 }, margin: { l: 42, r: 18, t: 10, b: 42 }, xaxis: { gridcolor: colors.grid, zerolinecolor: colors.grid, linecolor: colors.grid }, yaxis: { gridcolor: colors.grid, zerolinecolor: colors.grid, linecolor: colors.grid }, hoverlabel: { bgcolor: '#171717', font: { color: '#ffffff' } } };
    function mergedSeries(key, type) {
      const selectedTypes = type === 'All' ? data.content_types : [type];
      const counts = {};
      selectedTypes.forEach(name => Object.entries(data.by_type[name][key]).forEach(([year, count]) => counts[year] = (counts[year] || 0) + count));
      return Object.entries(counts).sort((a, b) => Number(a[0]) - Number(b[0]));
    }
    function categorySeries(key, type) {
      const selectedTypes = type === 'All' ? data.content_types : [type];
      const counts = {};
      selectedTypes.forEach(name => Object.entries(data.by_type[name][key]).forEach(([label, count]) => counts[label] = (counts[label] || 0) + count));
      return Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 10).reverse();
    }
    function lineTraces(key, type) {
      const selectedTypes = type === 'All' ? data.content_types : [type];
      return selectedTypes.map(name => {
        const rows = mergedSeries(key, name);
        return { x: rows.map(row => Number(row[0])), y: rows.map(row => row[1]), type: 'scatter', mode: 'lines+markers', name: name === 'Movie' ? 'Movies' : 'TV shows', line: { color: colors[name], width: 2.5 }, marker: { size: 5 }, hovertemplate: '%{x}: %{y:,}<extra>%{fullData.name}</extra>' };
      });
    }
    function ratingTraces(type) {
      const selectedTypes = type === 'All' ? data.content_types : [type];
      const totals = {};
      selectedTypes.forEach(name => Object.entries(data.rating_counts[name]).forEach(([rating, count]) => totals[rating] = (totals[rating] || 0) + count));
      const ratings = Object.keys(totals).sort((a, b) => totals[b] - totals[a]);
      return selectedTypes.map(name => ({
        x: ratings.map(rating => data.rating_shares[name][rating] || 0),
        y: ratings,
        type: 'bar',
        orientation: 'h',
        name: name === 'Movie' ? 'Movies' : 'TV shows',
        marker: { color: colors[name] },
        hovertemplate: '%{y}: %{x:.1f}% of %{fullData.name}<extra></extra>'
      }));
    }
    function draw(type) {
      Plotly.react('format-chart', [{ type: 'pie', hole: .67, labels: ['Movies', 'TV shows'], values: [data.type_counts.Movie, data.type_counts['TV Show']], sort: false, textinfo: 'label+percent', textposition: 'outside', marker: { colors: [colors.Movie, colors['TV Show']], line: { color: '#ffffff', width: 2 } }, hovertemplate: '%{label}: %{value:,} titles (%{percent})<extra></extra>' }], { ...base, showlegend: false, margin: { l: 24, r: 24, t: 16, b: 22 } }, config);
      Plotly.react('added-chart', lineTraces('added_years', type), { ...base, showlegend: true, legend: { orientation: 'h', y: 1.16, x: 0 }, xaxis: { ...base.xaxis, title: 'Catalog addition year', dtick: 2 }, yaxis: { ...base.yaxis, title: 'Titles added', rangemode: 'tozero' } }, config);
      Plotly.react('release-chart', lineTraces('release_years', type), { ...base, showlegend: true, legend: { orientation: 'h', y: 1.16, x: 0 }, xaxis: { ...base.xaxis, title: 'Release year', dtick: 5 }, yaxis: { ...base.yaxis, title: 'Catalog titles', rangemode: 'tozero' } }, config);
      Plotly.react('runtime-chart', [{ x: Object.keys(data.movie_runtime.buckets), y: Object.values(data.movie_runtime.buckets), type: 'bar', marker: { color: colors.Movie }, hovertemplate: '%{x}: %{y:,} movies<extra></extra>' }], { ...base, showlegend: false, xaxis: { ...base.xaxis, title: 'Runtime range' }, yaxis: { ...base.yaxis, title: 'Movies', rangemode: 'tozero' } }, config);
      Plotly.react('season-chart', [{ x: Object.keys(data.tv_seasons.buckets), y: Object.values(data.tv_seasons.buckets), type: 'bar', marker: { color: colors['TV Show'] }, hovertemplate: '%{x}: %{y:,} TV shows<extra></extra>' }], { ...base, showlegend: false, xaxis: { ...base.xaxis, title: 'Season count' }, yaxis: { ...base.yaxis, title: 'TV shows', rangemode: 'tozero' } }, config);
      Plotly.react('rating-chart', ratingTraces(type), { ...base, barmode: 'group', showlegend: true, legend: { orientation: 'h', y: 1.12, x: 0 }, margin: { l: 90, r: 18, t: 12, b: 42 }, xaxis: { ...base.xaxis, title: 'Share within format (%)', rangemode: 'tozero' }, yaxis: { ...base.yaxis, gridcolor: 'rgba(0,0,0,0)' } }, config);
      [['country-chart', 'countries', colors.blue], ['genre-chart', 'genres', colors.accent], ['director-chart', 'directors', colors.teal], ['cast-chart', 'cast', colors.gold]].forEach(([id, key, color]) => {
        const rows = categorySeries(key, type);
        Plotly.react(id, [{ x: rows.map(row => row[1]), y: rows.map(row => row[0]), type: 'bar', orientation: 'h', marker: { color, cornerradius: 2 }, hovertemplate: '%{y}: %{x:,} distinct titles<extra></extra>' }], { ...base, showlegend: false, margin: { l: 150, r: 18, t: 8, b: 34 }, xaxis: { ...base.xaxis, title: 'Distinct titles', rangemode: 'tozero' }, yaxis: { ...base.yaxis, gridcolor: 'rgba(0,0,0,0)' } }, config);
      });
      const selectedTypes = type === 'All' ? data.content_types : [type];
      Plotly.react('synopsis-chart', [{ x: selectedTypes.map(name => name === 'Movie' ? 'Movies' : 'TV shows'), y: selectedTypes.map(name => data.by_type[name].description_chars_median), type: 'bar', marker: { color: selectedTypes.map(name => colors[name]) }, hovertemplate: '%{x}: %{y:.0f} median characters<extra></extra>' }], { ...base, showlegend: false, xaxis: { ...base.xaxis, title: 'Content type', gridcolor: 'rgba(0,0,0,0)' }, yaxis: { ...base.yaxis, title: 'Median description characters', rangemode: 'tozero' } }, config);
    }
    draw('All');
    document.getElementById('type-filter').addEventListener('change', event => draw(event.target.value));
  </script>
</body>
</html>
'''


def render_dashboard(data: dict[str, object]) -> str:
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    html = HTML_TEMPLATE.replace("__PLOTLY_JS__", get_plotlyjs())
    html = html.replace("__DATA__", payload)
    values = {
        "__TOTAL__": f"{data['total_titles']:,}",
        "__MOVIE_SHARE__": str(data["movie_share"]),
        "__TOP_COUNTRY__": str(data["top_country"]),
        "__TOP_COUNTRY_COUNT__": f"{data['top_country_count']:,}",
        "__TOP_GENRE__": str(data["top_genre"]),
        "__TOP_GENRE_COUNT__": f"{data['top_genre_count']:,}",
        "__MOVIE_MEDIAN__": str(int(data["movie_runtime"]["median"])),
        "__MOVIE_RUNTIME_COUNT__": f"{data['movie_runtime']['valid_count']:,}",
        "__TV_SINGLE_SHARE__": str(data["tv_seasons"]["one_season_share"]),
        "__TV_SEASON_COUNT__": f"{data['tv_seasons']['valid_count']:,}",
        "__RELEASE_MIN__": str(data["release_year_min"]),
        "__RELEASE_MAX__": str(data["release_year_max"]),
        "__ADDED_MIN__": str(data["added_year_min"]),
        "__ADDED_MAX__": str(data["added_year_max"]),
        "__MISSING_ADDED__": str(data["missing_added_date_count"]),
    }
    for marker, value in values.items():
        html = html.replace(marker, value)
    return html


def main() -> None:
    titles, countries, genres = load_data()
    data = aggregate_data(titles, countries, genres)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(render_dashboard(data), encoding="utf-8")
    print(f"Created interactive dashboard: {OUTPUT_PATH} ({OUTPUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()