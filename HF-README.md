---
license: other
license_name: public-domain
license_link: https://www.fjc.gov/history/judges
task_categories:
  - tabular-classification
  - tabular-regression
tags:
  - judges
  - federal-courts
  - judiciary
  - fjc
  - biographical
  - duckdb
  - datapond
pretty_name: FJC Biographical Directory of Article III Federal Judges (1789-present)
size_categories:
  - 10K<n<100K
---

# Federal Judges Biographical Database (FJC)

Biographies and appointments of 4,080 Article III federal judges, from 1789 through the FJC source snapshot of November 26, 2026. Use the directory to study appointment timelines, education and careers. The six tables include 4,782 appointment records; count judges separately from appointments. The current-judges view reflects this snapshot, not a live roster.

<a id="quick-start"></a>

## Start querying

Compare appointment counts and average days from nomination to confirmation by appointing president, for nominations from 1981 onward. Counts are appointments, not distinct judges; the average uses records with both dates.

Choose R or Python. Install datapond once: use `install.packages("datapond")` in R, or run `python -m pip install datapond` in a terminal.

### R

```r
library(datapond)
con <- dp_connect("fjc-judges")
tryCatch({
  DBI::dbExecute(con, "SET threads=1")
  DBI::dbExecute(con, "SET memory_limit='128MiB'")
  DBI::dbExecute(con, "SET max_temp_directory_size='0B'")
  print(DBI::dbGetQuery(con, "SELECT appointing_president, COUNT(*) AS appointments, ROUND(AVG(confirmation_date - nomination_date)) AS avg_days_to_confirm
FROM federal_judicial_service WHERE nomination_date >= '1981-01-01'
GROUP BY 1 ORDER BY MIN(nomination_date)"))
}, finally = dp_disconnect(con))
```

### Python

```python
import datapond
con = datapond.connect('fjc-judges')
try:
    con.execute("SET threads=1")
    con.execute("SET memory_limit='128MiB'")
    con.execute("SET max_temp_directory_size='0B'")
    print(con.execute("""SELECT appointing_president, COUNT(*) AS appointments, ROUND(AVG(confirmation_date - nomination_date)) AS avg_days_to_confirm
FROM federal_judicial_service WHERE nomination_date >= '1981-01-01'
GROUP BY 1 ORDER BY MIN(nomination_date)""").fetchall())
finally:
    con.close()
```

Queries run on your computer and read the byte ranges they need. A small result can still require a large scan. These examples limit DuckDB to one thread and a 128 MiB buffer pool with disk spill disabled; that is not a limit on the entire R or Python process. Larger analyses may need more memory or a local download with enough disk space.

<a id="additional-dataset-notes"></a>

## Tables, fields and joins

See the [data dictionary](https://github.com/ian-nason/fjc-judges-database/blob/main/DICTIONARY.md) for column definitions.

The directory contains FJC records for U.S. Article III judges from 1789 onward. **37,832 rows across six tables.** Latest commission date in this snapshot: November 23, 2026.

| Table | Description | Row Count | Column Count |
|---|---|---|---|
| `judges` | One row per Article III judge, 1789-present: name, birth and death date/place, gender, race or ethnicity (FJC Biographical Directory) | 4,080 | 19 |
| `federal_judicial_service` | One row per Article III appointment: court, appointing president and party, ABA rating, seat, nomination, committee, Senate vote and confirmation dates, commission date, chief-judge service, senior status, termination and reason | 4,782 | 34 |
| `education` | One row per degree: school, degree, year | 8,165 | 7 |
| `professional_career` | One row per professional-career entry as written by the FJC (clerkships, practice, prior judgeships), in sequence | 19,349 | 4 |
| `other_federal_judicial_service` | One row per non-Article III federal judicial post (magistrate judge, bankruptcy judge, territorial court ...) | 619 | 5 |
| `other_nominations_recess` | One row per unsuccessful nomination or recess appointment, as written by the FJC | 837 | 4 |

`nid` links all six tables. Child tables can have multiple rows per judge: count distinct `nid` values for people and rows of `federal_judicial_service` for appointments. CourtListener `judges.fjc_id` joins this directory’s `judges.jid`, not `nid`.

The join is incomplete. In the September 30, 2026 CourtListener snapshot, 3,710 of this directory's 4,080 judges match; only 132 of 500 FJC judges first commissioned in August 2016 or later match. Use a left join to keep unmatched FJC judges. The FJC sometimes supplies the same value in both ID columns; that is not a reason to join on `nid` instead.

`v_current_judges` lists active and senior appointments with no termination date as recorded in the November 26, 2026 snapshot; it is not a live roster.

### Date precision

No first-of-year dates are invented for year-only source values.

Chief-judge service exports contain years, not full dates. The four `chief_judge_*_year`
INTEGER columns retain these values; the existing DATE columns remain NULL for year-only
entries. This recovers 2,447 populated year values previously lost during conversion.
`birth_year_raw` and `degree_year_raw` preserve approximate years and ranges such as
`ca. 1793` and `1949-1951`; the corresponding INTEGER remains NULL when precision is uncertain.

## Researcher caveats

- The FJC updates the export as judges are commissioned or leave; this build is a snapshot
  (`_metadata.built_at`). A new audited build is needed to refresh it; no automatic refresh is promised.
- `judges.csv` on the FJC site is the same data denormalised into 225 columns; it is not
  loaded. The wide-to-long export files are.
- Free-text tables (`professional_career`, `other_nominations_recess`,
  `other_federal_judicial_service.description`) are the FJC's prose; parse with care.
- `seat_id` links successive holders of one seat; it is blank for some historical courts.
- Dates before 1900 are exact where the FJC records them; `commission_date` is missing for
  0.7% of appointments (mostly 18th-19th century).

<a id="advanced-access-query-it-remotely"></a>

## Other ways to connect: direct DuckDB SQL

This direct example does not set resource limits; the first R/Python examples above do.

Use a DuckDB SQL client for this alternative connection. The query counts appointment records, not distinct judges; the average uses only non-NULL date differences.

```sql
INSTALL httpfs; LOAD httpfs;
ATTACH 'https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/main/fjc-judges.duckdb' AS fjc_judges (READ_ONLY);

SELECT appointing_president, COUNT(*) AS appointments, ROUND(AVG(confirmation_date - nomination_date)) AS avg_days_to_confirm
FROM fjc_judges.federal_judicial_service WHERE nomination_date >= '1981-01-01'
GROUP BY 1 ORDER BY MIN(nomination_date);
```

## Installation and query limits

Install or upgrade Python datapond (tested 0.1.7), or use CRAN R datapond 0.1.1. Remote queries run on your machine. File size is disk storage, not required RAM; selected columns reduce transfer, but filters and a final `LIMIT` do not guarantee a small scan. A 128 MiB setting limits DuckDB's buffer pool, not the whole Python/R process. Larger queries can fail with spill disabled. Download only when you have room for the file, temporary download bytes and any existing copy.

<a id="coverage-fields-and-sources"></a>

## Sources and maintenance

### Sources, license and build

Source: [Federal Judicial Center (Biographical Directory of Article III Federal Judges)](https://www.fjc.gov/history/judges/biographical-directory-article-iii-federal-judges-export). License: Public domain.

Build pipeline and caveats: https://github.com/ian-nason/fjc-judges-database
Source: https://www.fjc.gov/history/judges (public domain).

### November 26, 2026 refresh

The refreshed source exports yield **37,832 rows across six tables**: 4,080 judge records and 4,782 appointment records. Compared with the November 16 snapshot, this adds 25 stored rows, two judge records and four appointment records; no judge or appointment keys were removed. The latest recorded commission is November 23, 2026. The schemas are unchanged, and the six loaded table counts reconcile exactly to the source CSVs.

All seven source CSVs are identified by SHA-256 in the source lock. The build passed 21 unit tests and 15 builder checks. Released Python datapond 0.1.7 and R datapond 0.1.1 both opened and queried the exact candidate locally. Other dependent platforms are not implied by these tests. The prior snapshot remains available by its immutable revision.

See the [source and validation record](sources-2026-11-26.json) and the [reproducible source bundle](release-source-2026-11-26.zip). Query the DuckDB file directly or use the R and Python examples above; the Hugging Face Dataset Viewer does not preview this DuckDB artifact.

### November 16, 2026 refresh

The snapshot contains 37,807 rows across six tables, including 4,078 judges and 4,778 Article III appointments. It adds one judge and ten stored rows relative to November 8. The maximum commission date remains October 22, 2026. All seven official CSVs are pinned in `docs/source-lock-2026-11-16.json`; all six loaded CSV row counts reconcile exactly. The existing 21 unit tests and 15 builder checks pass.

The public database is 3682304 bytes; SHA-256 `b39a7a128eec777cf6c89fc43ca1cf944869df5213a6a5d81c05dd2639ac3f02`. Use the immutable catalog URL for reproducibility. The [source bundle](https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/main/release-source-2026-11-16.zip) contains the exact CSVs, code and pins.

```sh
python rebuild_20261116.py --raw-dir data/raw-2026-11-16 --output-dir artifacts-new
```

The prior November 8 and November 2 versions remain in Hugging Face history. Rebuilding must reproduce the logical tables; DuckDB bytes can differ by engine version.
