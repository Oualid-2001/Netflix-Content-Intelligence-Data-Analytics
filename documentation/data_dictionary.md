# Data dictionary

| Field | Meaning | Notes |
| --- | --- | --- |
| `show_id` | Source identifier for a title | Expected unique after cleaning |
| `type` | Movie or TV Show | Standardized title case |
| `title` | Catalog title | Required |
| `director` | Listed director or directors | Often missing; source text retained and split into a title-director dimension |
| `cast` | Listed cast members | Comma-delimited source field, split into a title-cast-member dimension |
| `country` | Listed production/distribution countries | Split to one row per title-country in processed dimension |
| `date_added` | Date title was added to the catalog | Parsed when valid; may be missing |
| `release_year` | Year of release | Required; integer when valid |
| `rating` | Content rating | May be missing or source-specific |
| `duration` | Runtime or season count text | Keep as source text; units differ by type |
| `listed_in` | Source genre/category labels | Split to one row per title-genre in processed dimension |
| `description` | Short source synopsis | Free text |

The actual source file may vary. Inspect its columns before analysis and record deviations here. The processed director and cast tables use `director` and `cast_member` as their respective dimension labels.