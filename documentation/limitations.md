# Limitations

- The catalog is a snapshot, not a complete history of availability or removals.
- Listed country, genre, cast, and director values may be incomplete, inconsistent, or source-dependent. Comma-delimited credits are split as listed; they do not capture role, billing order, or contribution level.
- `date_added` describes catalog addition, not production or release timing.
- `duration` has different meanings for movies and TV shows and is stored as text. Movie minutes and TV seasons are analyzed separately and should not be compared as if they were the same unit.
- Three movie runtime values were found in the source `rating` field and moved to `duration`; their ratings are treated as missing. Rating systems vary by format and may also vary by region/source.
- Synopsis length is a text-length measure, not a measure of quality, sentiment, or topic.
- Catalog counts do not measure viewing, engagement, audience preference, or business performance.
- Dataset coverage, collection date, and licensing context must be verified for the supplied file.