"""Generate Excel workbooks, chart previews, and PDF reports from processed data."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from openpyxl.styles import Alignment, Font, PatternFill
from scipy.stats import chi2_contingency, mannwhitneyu


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "netflix_titles.csv"
DATA_DIR = PROJECT_ROOT / "data" / "processed"
EXCEL_DIR = PROJECT_ROOT / "excel"
REPORTS_DIR = PROJECT_ROOT / "reports"
POWERBI_DIR = PROJECT_ROOT / "powerbi"
RED = "#E50914"
INK = "#222222"
GRAY = "#666666"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(RAW_PATH)
    titles = pd.read_csv(DATA_DIR / "netflix_cleaned.csv")
    countries = pd.read_csv(DATA_DIR / "netflix_countries.csv")
    genres = pd.read_csv(DATA_DIR / "netflix_genres.csv")
    directors = pd.read_csv(DATA_DIR / "netflix_directors.csv")
    cast = pd.read_csv(DATA_DIR / "netflix_cast.csv")
    return raw, titles, countries, genres, directors, cast


def profile_fields(raw: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "dtype": raw.dtypes.astype(str),
            "missing_count": raw.isna().sum(),
            "missing_pct": (raw.isna().mean() * 100).round(2),
            "distinct_count": raw.nunique(dropna=True),
        }
    ).sort_values("missing_pct", ascending=False).reset_index(names="field")


def build_summary(
    raw: pd.DataFrame,
    titles: pd.DataFrame,
    countries: pd.DataFrame,
    genres: pd.DataFrame,
    directors: pd.DataFrame,
    cast: pd.DataFrame,
) -> pd.DataFrame:
    invalid_types = int((~titles["type"].isin(["Movie", "TV Show"])).sum())
    unknown_ids = set(titles["show_id"].dropna())
    added = pd.to_datetime(titles["date_added"], errors="coerce")
    misplaced_duration = raw["rating"].astype("string").str.fullmatch(r"\d+\s+min", case=False, na=False) & raw["duration"].isna()
    return pd.DataFrame(
        [
            ("Raw rows", len(raw)),
            ("Cleaned titles", len(titles)),
            ("Rows removed", len(raw) - len(titles)),
            ("Unique title IDs", titles["show_id"].nunique()),
            ("Duplicate source IDs", int(raw["show_id"].duplicated().sum())),
            ("Country associations", len(countries)),
            ("Genre associations", len(genres)),
            ("Director associations", len(directors)),
            ("Cast associations", len(cast)),
                        ("Misplaced runtimes recovered", int(misplaced_duration.sum())),
                        ("Cleaned missing rating values", int(titles["rating"].isna().sum())),
                        ("Cleaned missing duration values", int(titles["duration"].isna().sum())),
            ("Missing country values", int(raw["country"].isna().sum())),
            ("Missing director values", int(raw["director"].isna().sum())),
            ("Missing date_added values", int(raw["date_added"].isna().sum())),
            ("Invalid title types", invalid_types),
            ("Invalid release years", int(pd.to_numeric(raw["release_year"], errors="coerce").isna().sum())),
            ("Unmatched country IDs", int((~countries["show_id"].isin(unknown_ids)).sum())),
            ("Unmatched genre IDs", int((~genres["show_id"].isin(unknown_ids)).sum())),
            ("Earliest valid added year", int(added.dt.year.min())),
            ("Latest valid added year", int(added.dt.year.max())),
        ],
        columns=["metric", "value"],
    )


def category_tables(
    titles: pd.DataFrame,
    countries: pd.DataFrame,
    genres: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    type_counts = titles["type"].value_counts().rename_axis("type").reset_index(name="titles")
    type_counts["catalog_share_pct"] = (type_counts["titles"] / len(titles) * 100).round(2)
    ratings = titles["rating"].value_counts(dropna=False).rename_axis("rating").reset_index(name="titles")
    country_counts = (
        countries.groupby("country")["show_id"].nunique().sort_values(ascending=False)
        .rename("distinct_titles").reset_index()
    )
    genre_counts = (
        genres.groupby("genre")["show_id"].nunique().sort_values(ascending=False)
        .rename("distinct_titles").reset_index()
    )
    return type_counts, ratings, country_counts, genre_counts


def annual_tables(titles: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    release_counts = (
        titles.groupby(["release_year", "type"]).size().rename("titles").reset_index()
    )
    added = titles.assign(year_added=pd.to_datetime(titles["date_added"], errors="coerce").dt.year)
    added_counts = (
        added.dropna(subset=["year_added"])
        .groupby(["year_added", "type"]).size().rename("titles_added").reset_index()
    )
    added_counts["year_added"] = added_counts["year_added"].astype(int)
    return release_counts, added_counts


def content_type_tables(
    titles: pd.DataFrame,
    countries: pd.DataFrame,
    genres: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    analysis = titles.copy()
    analysis["duration_value"] = pd.to_numeric(
        analysis["duration"].astype("string").str.extract(r"(\d+)")[0], errors="coerce"
    )
    analysis["description_chars"] = analysis["description"].fillna("").str.len()
    format_rows = []
    for content_type, subset in analysis.groupby("type", sort=True):
        duration = subset["duration_value"].dropna()
        format_rows.append(
            {
                "type": content_type,
                "titles": len(subset),
                "catalog_share_pct": round(len(subset) / len(analysis) * 100, 2),
                "rating_missing": int(subset["rating"].isna().sum()),
                "median_release_year": subset["release_year"].median(),
                "median_runtime_minutes": duration.median() if content_type == "Movie" else pd.NA,
                "mean_runtime_minutes": round(duration.mean(), 1) if content_type == "Movie" else pd.NA,
                "median_seasons": duration.median() if content_type == "TV Show" else pd.NA,
                "one_season_share_pct": round(duration.eq(1).mean() * 100, 2) if content_type == "TV Show" else pd.NA,
                "median_description_chars": subset["description_chars"].median(),
            }
        )
    format_summary = pd.DataFrame(format_rows)

    runtime = analysis.loc[analysis["type"].eq("Movie"), "duration_value"]
    runtime_labels = ["Up to 90 min", "91-120 min", "121-150 min", "151+ min"]
    runtime_groups = pd.cut(runtime, bins=[0, 90, 120, 150, float("inf")], labels=runtime_labels, include_lowest=True)
    movie_runtime = runtime_groups.value_counts().reindex(runtime_labels, fill_value=0).rename_axis("runtime_band").reset_index(name="movies")
    movie_runtime["share_pct"] = (movie_runtime["movies"] / max(runtime.count(), 1) * 100).round(2)

    seasons = analysis.loc[analysis["type"].eq("TV Show"), "duration_value"]
    season_labels = ["1 season", "2 seasons", "3+ seasons"]
    season_groups = pd.cut(seasons, bins=[0, 1, 2, float("inf")], labels=season_labels, include_lowest=True)
    tv_seasons = season_groups.value_counts().reindex(season_labels, fill_value=0).rename_axis("season_band").reset_index(name="tv_shows")
    tv_seasons["share_pct"] = (tv_seasons["tv_shows"] / max(seasons.count(), 1) * 100).round(2)

    rating_counts = pd.crosstab(analysis["type"], analysis["rating"].fillna("Missing")).rename_axis("type").reset_index()
    rating_shares = pd.crosstab(analysis["type"], analysis["rating"].fillna("Missing"), normalize="index").mul(100).round(2).rename_axis("type").reset_index()
    rating_counts = rating_counts.melt(id_vars="type", var_name="rating", value_name="titles")
    rating_shares = rating_shares.melt(id_vars="type", var_name="rating", value_name="share_pct")
    ratings_by_type = rating_counts.merge(rating_shares, on=["type", "rating"])

    def dimension_counts(dimension: pd.DataFrame, label: str) -> pd.DataFrame:
        merged = dimension.merge(analysis[["show_id", "type"]], on="show_id", validate="many_to_one")
        return (
            merged.groupby(["type", label])["show_id"].nunique()
            .rename("distinct_titles").reset_index().sort_values(["type", "distinct_titles"], ascending=[True, False])
        )

    credits = []
    for column in ("director", "cast"):
        people = analysis[["show_id", "type", column]].dropna().copy()
        people[column] = people[column].str.split(",")
        people = people.explode(column)
        people[column] = people[column].astype("string").str.strip()
        people = people.loc[people[column].ne("")]
        top_people = (
            people.groupby(["type", column])["show_id"].nunique()
            .rename("distinct_titles").reset_index().sort_values("distinct_titles", ascending=False)
            .groupby("type", sort=False).head(10)
        )
        top_people = top_people.rename(columns={column: "name"})
        top_people.insert(1, "credit_type", column)
        credits.append(top_people)

    synopsis = analysis.groupby("type")["description_chars"].agg(["count", "median", "mean", "min", "max"]).reset_index()
    synopsis["mean"] = synopsis["mean"].round(1)
    return {
        "Format_Comparison": format_summary,
        "Movie_Runtime": movie_runtime,
        "TV_Seasons": tv_seasons,
        "Ratings_By_Type": ratings_by_type.sort_values(["type", "share_pct"], ascending=[True, False]),
        "Genres_By_Type": dimension_counts(genres, "genre"),
        "Countries_By_Type": dimension_counts(countries, "country"),
        "Top_Directors_Cast": pd.concat(credits, ignore_index=True),
        "Synopsis_Length": synopsis,
    }


def style_workbook(path: Path) -> None:
    from openpyxl import load_workbook

    workbook = load_workbook(path)
    for worksheet in workbook.worksheets:
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        for cell in worksheet[1]:
            cell.fill = PatternFill("solid", fgColor="222222")
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(vertical="center")
        for column_cells in worksheet.columns:
            width = max((len(str(cell.value or "")) for cell in column_cells), default=10)
            worksheet.column_dimensions[column_cells[0].column_letter].width = min(max(width + 2, 12), 42)
    workbook.save(path)


def write_workbook(path: Path, sheets: dict[str, pd.DataFrame]) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name[:31], index=False)
    style_workbook(path)


def make_bar(ax: plt.Axes, series: pd.Series, title: str, color: str = RED) -> None:
    values = series.sort_values()
    ax.barh(values.index.astype(str), values.values, color=color, height=0.7)
    ax.set_title(title, loc="left", color=INK, fontsize=12, fontweight="bold")
    ax.grid(axis="x", color="#E5E5E5", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=9)
    ax.tick_params(axis="x", labelsize=8, colors=GRAY)


def save_previews(
    titles: pd.DataFrame,
    countries: pd.DataFrame,
    genres: pd.DataFrame,
    release_counts: pd.DataFrame,
    added_counts: pd.DataFrame,
) -> None:
    preview_dir = POWERBI_DIR / "screenshots"
    preview_dir.mkdir(parents=True, exist_ok=True)
    type_counts = titles["type"].value_counts()
    country_counts = countries.groupby("country")["show_id"].nunique().nlargest(10)
    genre_counts = genres.groupby("genre")["show_id"].nunique().nlargest(10)

    figure, axes = plt.subplots(2, 2, figsize=(12, 8))
    figure.suptitle("NETFLIX CATALOG | SNAPSHOT OVERVIEW", x=0.07, ha="left", color=INK, fontsize=17, fontweight="bold")
    make_bar(axes[0, 0], type_counts, "Titles by format", RED)
    make_bar(axes[0, 1], country_counts, "Top countries", "#333333")
    make_bar(axes[1, 0], genre_counts, "Top genres", "#777777")
    axes[1, 1].axis("off")
    axes[1, 1].text(0.02, 0.88, f"{len(titles):,}\nCATALOG TITLES", fontsize=21, color=INK, fontweight="bold", va="top")
    axes[1, 1].text(0.02, 0.55, f"{type_counts.get('Movie', 0):,} movies\n{type_counts.get('TV Show', 0):,} TV shows", fontsize=13, color=GRAY, va="top")
    axes[1, 1].text(0.02, 0.25, "Counts describe catalog presence,\nnot viewing or popularity.", fontsize=10, color=GRAY, va="top")
    figure.tight_layout(rect=(0, 0, 1, 0.94))
    figure.savefig(preview_dir / "overview.png", dpi=160, bbox_inches="tight")
    plt.close(figure)

    figure, axes = plt.subplots(2, 2, figsize=(12, 8))
    make_bar(axes[0, 0], genre_counts, "Top genres | distinct titles")
    duration_values = pd.to_numeric(titles["duration"].astype("string").str.extract(r"(\d+)")[0], errors="coerce")
    runtime = duration_values.loc[titles["type"].eq("Movie")]
    runtime_bands = pd.cut(runtime, [0, 90, 120, 150, float("inf")], labels=["Up to 90 min", "91-120 min", "121-150 min", "151+ min"], include_lowest=True)
    make_bar(axes[0, 1], runtime_bands.value_counts().rename_axis("runtime band"), "Movie runtime | minutes")
    seasons = duration_values.loc[titles["type"].eq("TV Show")]
    season_bands = pd.cut(seasons, [0, 1, 2, float("inf")], labels=["1 season", "2 seasons", "3+ seasons"], include_lowest=True)
    make_bar(axes[1, 0], season_bands.value_counts().rename_axis("TV seasons"), "TV show season count", "#087F8C")
    rating_counts = pd.crosstab(titles["rating"].fillna("Missing"), titles["type"])
    rating_share = pd.crosstab(titles["rating"].fillna("Missing"), titles["type"], normalize="columns").mul(100)
    top_ratings = rating_counts.sum(axis=1).nlargest(8).index
    rating_share.loc[top_ratings].plot.barh(ax=axes[1, 1], color=[RED, "#087F8C"])
    axes[1, 1].set_title("Top ratings by format (%)", loc="left", color=INK, fontsize=12, fontweight="bold")
    axes[1, 1].grid(axis="x", color="#E5E5E5", linewidth=0.7)
    axes[1, 1].set_axisbelow(True)
    axes[1, 1].spines[["top", "right", "left"]].set_visible(False)
    axes[1, 1].legend(frameon=False, fontsize=8)
    figure.tight_layout()
    figure.savefig(preview_dir / "content_analysis.png", dpi=160, bbox_inches="tight")
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(10, 7))
    make_bar(axis, country_counts, "TOP COUNTRIES | DISTINCT TITLES", "#333333")
    axis.set_xlabel("Distinct titles")
    figure.tight_layout()
    figure.savefig(preview_dir / "geographical_analysis.png", dpi=160, bbox_inches="tight")
    plt.close(figure)

    figure, axes = plt.subplots(2, 1, figsize=(11, 8), sharex=False)
    for label, group in release_counts.groupby("type"):
        axes[0].plot(group["release_year"], group["titles"], label=label, linewidth=2, color=RED if label == "Movie" else "#555555")
    axes[0].set_title("Catalog titles by release year", loc="left", color=INK, fontweight="bold")
    axes[0].legend(frameon=False)
    for label, group in added_counts.groupby("type"):
        axes[1].plot(group["year_added"], group["titles_added"], label=label, linewidth=2, color=RED if label == "Movie" else "#555555")
    axes[1].set_title("Catalog additions by year", loc="left", color=INK, fontweight="bold")
    axes[1].legend(frameon=False)
    figure.tight_layout()
    figure.savefig(preview_dir / "time_trends.png", dpi=160, bbox_inches="tight")
    plt.close(figure)


def save_executive_summary(
    path: Path,
    titles: pd.DataFrame,
    type_counts: pd.DataFrame,
    country_counts: pd.DataFrame,
    genre_counts: pd.DataFrame,
    profile: pd.DataFrame,
    quality: pd.DataFrame,
) -> None:
    with PdfPages(path) as pdf:
        figure = plt.figure(figsize=(8.27, 11.69))
        figure.text(0.08, 0.94, "NETFLIX CONTENT\nINTELLIGENCE", fontsize=25, color=INK, fontweight="bold", va="top")
        figure.text(0.08, 0.84, "Catalog composition, geography, genre mix, and data quality", fontsize=12, color=GRAY, va="top")
        total = len(titles)
        movie_share = type_counts.loc[type_counts["type"].eq("Movie"), "catalog_share_pct"].iloc[0]
        figure.text(0.08, 0.75, f"{total:,}\nCATALOG TITLES", fontsize=20, color=RED, fontweight="bold", va="top")
        figure.text(0.38, 0.75, f"{movie_share:.1f}%\nMOVIES", fontsize=20, color=INK, fontweight="bold", va="top")
        figure.text(0.66, 0.75, f"{int(quality.loc[quality.metric.eq('Rows removed'), 'value'].iloc[0]):,}\nROWS REMOVED", fontsize=20, color=INK, fontweight="bold", va="top")
        top_country = country_counts.iloc[0]
        top_genre = genre_counts.iloc[0]
        movie_runtime = pd.to_numeric(titles.loc[titles["type"].eq("Movie"), "duration"].astype("string").str.extract(r"(\d+)")[0], errors="coerce")
        show_seasons = pd.to_numeric(titles.loc[titles["type"].eq("TV Show"), "duration"].astype("string").str.extract(r"(\d+)")[0], errors="coerce")
        figure.text(
            0.08,
            0.60,
            "KEY READOUTS\n"
            f"- Movies are {movie_share:.1f}% of this catalog snapshot.\n"
            f"- {top_country['country']} is the most frequently listed country ({int(top_country['distinct_titles']):,} titles).\n"
            f"- {top_genre['genre']} is the most frequently listed genre ({int(top_genre['distinct_titles']):,} titles).\n"
            f"- Median movie runtime is {movie_runtime.median():.0f} minutes; {show_seasons.eq(1).mean() * 100:.1f}% of TV shows list one season.\n"
            f"- Director is the most incomplete field ({int(profile.loc[profile.field.eq('director'), 'missing_pct'].iloc[0]):.2f}% missing).",
            fontsize=12,
            color=INK,
            va="top",
            linespacing=1.7,
        )
        figure.text(
            0.08,
            0.33,
            "INTERPRETATION\nThis dataset is a catalog snapshot. Counts do not measure viewing, demand, popularity, revenue, or licensing performance. Country and genre associations are multi-label; their counts can overlap.",
            fontsize=11,
            color=GRAY,
            va="top",
            wrap=True,
            linespacing=1.6,
        )
        figure.text(0.08, 0.10, "Source: user-provided netflix_titles.csv. Source provenance and retrieval date were not verified.", fontsize=9, color=GRAY)
        pdf.savefig(figure, bbox_inches="tight")
        plt.close(figure)

        figure, axes = plt.subplots(3, 1, figsize=(8.27, 11.69))
        make_bar(axes[0], type_counts.set_index("type")["titles"], "Catalog titles by format")
        make_bar(axes[1], country_counts.head(10).set_index("country")["distinct_titles"], "Top countries")
        make_bar(axes[2], genre_counts.head(10).set_index("genre")["distinct_titles"], "Top genres", "#777777")
        figure.tight_layout()
        pdf.savefig(figure, bbox_inches="tight")
        plt.close(figure)


def save_presentation(
    path: Path,
    titles: pd.DataFrame,
    type_counts: pd.DataFrame,
    country_counts: pd.DataFrame,
    genre_counts: pd.DataFrame,
    release_counts: pd.DataFrame,
    added_counts: pd.DataFrame,
    profile: pd.DataFrame,
    type_tables: dict[str, pd.DataFrame],
) -> None:
    total = len(titles)
    with PdfPages(path) as pdf:
        figure = plt.figure(figsize=(13.33, 7.5))
        figure.text(0.07, 0.84, "NETFLIX CONTENT\nINTELLIGENCE", fontsize=30, color=INK, fontweight="bold", va="top")
        figure.text(0.07, 0.56, "Catalog composition and content mix", fontsize=16, color=GRAY)
        figure.text(0.07, 0.30, f"{total:,} titles     |     {type_counts.loc[type_counts.type.eq('Movie'), 'catalog_share_pct'].iloc[0]:.1f}% movies     |     {type_counts.loc[type_counts.type.eq('TV Show'), 'catalog_share_pct'].iloc[0]:.1f}% TV shows", fontsize=16, color=RED, fontweight="bold")
        figure.text(0.07, 0.10, "Descriptive analysis of the supplied catalog snapshot; not viewership data.", fontsize=11, color=GRAY)
        pdf.savefig(figure, bbox_inches="tight")
        plt.close(figure)

        figure, axes = plt.subplots(1, 2, figsize=(13.33, 7.5))
        make_bar(axes[0], type_counts.set_index("type")["titles"], "Catalog by format")
        for label, group in added_counts.groupby("type"):
            axes[1].plot(group["year_added"], group["titles_added"], label=label, linewidth=2, color=RED if label == "Movie" else "#555555")
        axes[1].set_title("Titles added by year", loc="left", color=INK, fontweight="bold")
        axes[1].legend(frameon=False)
        figure.tight_layout()
        pdf.savefig(figure, bbox_inches="tight")
        plt.close(figure)

        figure, axes = plt.subplots(1, 3, figsize=(13.33, 7.5))
        runtime = type_tables["Movie_Runtime"].set_index("runtime_band")["movies"]
        seasons = type_tables["TV_Seasons"].set_index("season_band")["tv_shows"]
        make_bar(axes[0], runtime, "Movie runtime (minutes)")
        make_bar(axes[1], seasons, "TV show seasons", "#087F8C")
        ratings = type_tables["Ratings_By_Type"]
        top_ratings = ratings.groupby("rating")["titles"].sum().nlargest(8).index
        rating_share = ratings.loc[ratings["rating"].isin(top_ratings)].pivot(
            index="rating", columns="type", values="share_pct"
        ).fillna(0)
        rating_share.plot.barh(ax=axes[2], color=[RED, "#087F8C"])
        axes[2].set_title("Top ratings by format (%)", loc="left", color=INK, fontsize=12, fontweight="bold")
        axes[2].set_xlabel("Share within format")
        axes[2].grid(axis="x", color="#E5E5E5", linewidth=0.7)
        axes[2].set_axisbelow(True)
        axes[2].spines[["top", "right", "left"]].set_visible(False)
        axes[2].legend(frameon=False, fontsize=8)
        figure.tight_layout()
        pdf.savefig(figure, bbox_inches="tight")
        plt.close(figure)

        figure, axes = plt.subplots(1, 2, figsize=(13.33, 7.5))
        make_bar(axes[0], country_counts.head(12).set_index("country")["distinct_titles"], "Top countries")
        make_bar(axes[1], genre_counts.head(12).set_index("genre")["distinct_titles"], "Top genres", "#777777")
        figure.tight_layout()
        pdf.savefig(figure, bbox_inches="tight")
        plt.close(figure)

        top_missing = profile.loc[profile.missing_count.gt(0)].head(8).set_index("field")["missing_pct"]
        figure, axes = plt.subplots(1, 2, figsize=(13.33, 7.5))
        make_bar(axes[0], top_missing, "Fields with missing values", "#777777")
        axes[0].set_xlabel("Missing values (%)")
        axes[1].axis("off")
        axes[1].text(0.02, 0.90, "READING THE RESULTS", fontsize=14, color=INK, fontweight="bold", va="top")
        axes[1].text(0.02, 0.75, "Country and genre are multi-label fields.\n\nCatalog presence does not indicate audience demand.\n\nThe file's source and collection date were not independently verified.", fontsize=12, color=GRAY, va="top", linespacing=1.6)
        figure.tight_layout()
        pdf.savefig(figure, bbox_inches="tight")
        plt.close(figure)


def main() -> None:
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    raw, titles, countries, genres, directors, cast = load_data()
    profile = profile_fields(raw)
    quality = build_summary(raw, titles, countries, genres, directors, cast)
    type_counts, ratings, country_counts, genre_counts = category_tables(titles, countries, genres)
    release_counts, added_counts = annual_tables(titles)
    type_tables = content_type_tables(titles, countries, genres)
    quality_checks = quality.rename(columns={"metric": "check", "value": "result"})

    write_workbook(
        EXCEL_DIR / "netflix_data_audit.xlsx",
        {
            "Overview": quality,
            "Field_Profile": profile,
            "Type_Counts": type_counts,
            "Release_Years": release_counts,
            **type_tables,
        },
    )
    write_workbook(
        EXCEL_DIR / "data_quality_report.xlsx",
        {
            "Summary": quality,
            "Field_Missingness": profile,
            "Validation_Checks": quality_checks,
            "Type_Counts": type_counts,
            "Rating_Counts": ratings,
            "Format_Comparison": type_tables["Format_Comparison"],
            "Ratings_By_Type": type_tables["Ratings_By_Type"],
        },
    )
    save_previews(titles, countries, genres, release_counts, added_counts)
    save_executive_summary(
        REPORTS_DIR / "executive_summary.pdf",
        titles,
        type_counts,
        country_counts,
        genre_counts,
        profile,
        quality,
    )
    save_presentation(
        REPORTS_DIR / "presentation.pdf",
        titles,
        type_counts,
        country_counts,
        genre_counts,
        release_counts,
        added_counts,
        profile,
        type_tables,
    )
    movie_years = titles.loc[titles["type"].eq("Movie"), "release_year"]
    show_years = titles.loc[titles["type"].eq("TV Show"), "release_year"]
    statistic, p_value = mannwhitneyu(movie_years, show_years, alternative="two-sided")
    print(f"Generated Excel workbooks, PDFs, and four dashboard chart previews for {len(titles):,} titles.")
    print(f"Mann-Whitney U for release-year distributions: U={statistic:.1f}, p={p_value:.4g}.")
    print(f"Chi-square rating-format association: p={chi2_contingency(pd.crosstab(titles['type'], titles['rating']))[1]:.4g}.")


if __name__ == "__main__":
    main()