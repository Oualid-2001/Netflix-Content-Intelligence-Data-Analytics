# Key findings

## Catalog mix

- The catalog contains 8,807 titles: 6,131 movies (69.62%) and 2,676 TV shows (30.38%). The denominator is all cleaned titles.
- Movies have a median release year of 2016; TV shows have a median release year of 2018. A two-sided Mann-Whitney test reports U=5,820,528 and p=2.051e-105. This compares release-year distributions within this catalog; it is not evidence of audience preference.

## Movies and TV shows

- Movie runtime is available for all 6,131 movies after recovering three `NN min` values misplaced in the source `rating` field. Median runtime is 98 minutes and mean runtime is 99.6 minutes. The largest runtime band is 91-120 minutes (2,996 movies; 48.87%).
- All 2,676 TV shows have a season count. The median is one season; 1,793 shows (67.00%) list one season, 425 (15.88%) list two, and 458 (17.12%) list three or more.
- TV-MA is the most common rating for both formats: 33.63% of movies and 42.79% of TV shows. TV-14 is next for both (23.28% and 27.39%). Shares use each format's title count as the denominator and include missing ratings.
- The most common movie genres are International Movies (2,752), Dramas (2,427), and Comedies (1,674). For TV shows they are International TV Shows (1,351), TV Dramas (763), and TV Comedies (581).
- The United States is the most frequently listed country for movies (2,752) and TV shows (938). Country and genre associations overlap and are distinct-title counts, not exclusive shares.
- Median synopsis length is 146 characters for both formats. Among listed credits, Anupam Kher appears in the most movie titles (42); Takahiro Sakurai leads TV-show cast credits (25). Director and cast counts split comma-delimited source fields and count distinct titles.

## Geography and genres

- The most frequently listed countries are the United States (3,690 titles), India (1,046), and the United Kingdom (806).
- The most frequent genre labels are International Movies (2,752 titles), Dramas (2,427), and Comedies (1,674).
- Country and genre fields are multi-label. Their counts overlap and should be reported as distinct titles per label, not as exclusive shares of the catalog.

## Timing

- Among titles with a valid `date_added`, movie additions peak in 2019 (1,424 titles); TV show additions peak in 2020 (595 titles).
- Ten source records have no `date_added`, so addition-year analysis excludes those records. Release year and catalog addition year describe different events.

## Statistical note

The notebook's chi-square test reports an association between title type and rating (chi-square=1,046.18, df=13, p=2.097e-215) after correcting the three misplaced duration values. Treat this as exploratory: inspect expected cell counts and rating conventions, and do not infer causality or viewing behavior. Runtime minutes and TV season counts use different units and are summarized separately. The dataset is a catalog snapshot, not a random sample of viewers.