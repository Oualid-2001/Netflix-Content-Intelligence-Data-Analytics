# Key findings

## Catalog mix

- The catalog contains 8,807 titles: 6,131 movies (69.62%) and 2,676 TV shows (30.38%). The denominator is all cleaned titles.
- Movies have a median release year of 2016; TV shows have a median release year of 2018. A two-sided Mann-Whitney test reports U=5,820,528 and p=2.051e-105. This compares release-year distributions within this catalog; it is not evidence of audience preference.

## Geography and genres

- The most frequently listed countries are the United States (3,690 titles), India (1,046), and the United Kingdom (806).
- The most frequent genre labels are International Movies (2,752 titles), Dramas (2,427), and Comedies (1,674).
- Country and genre fields are multi-label. Their counts overlap and should be reported as distinct titles per label, not as exclusive shares of the catalog.

## Timing

- Among titles with a valid `date_added`, movie additions peak in 2019 (1,424 titles); TV show additions peak in 2020 (595 titles).
- Ten source records have no `date_added`, so addition-year analysis excludes those records. Release year and catalog addition year describe different events.

## Statistical note

The notebook's chi-square test reports an association between title type and rating (chi-square=1,047.69, df=16, p=6.822e-213). Treat this as exploratory: inspect expected cell counts and rating conventions, and do not infer causality or viewing behavior. The dataset is a catalog snapshot, not a random sample of viewers.