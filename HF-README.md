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

Biographies and appointments of 4,098 Article III federal judges, from 1789 through the
FJC source snapshot of December 20, 2026. Use the directory to study appointment timelines,
education and careers. The six tables include 4,800 appointment records; count judges
separately from appointments. The current-judges view reflects this snapshot, not a live roster.
Latest commission date in this snapshot: December 11, 2026.
**38,055 rows across 6 tables.**

| Table | Description | Row Count | Column Count |
|---|---|---|---|
| `professional_career` | One row per professional-career entry as written by the FJC (clerkships, practice, prior judgeships), in sequence | 19,495 | 4 |
| `education` | One row per degree: school, degree, year | 8,204 | 7 |
| `federal_judicial_service` | One row per Article III appointment: court, appointing president and party, ABA rating, seat, nomination, committee, Senate vote and confirmation dates, commission date, chief-judge service, senior status, termination and reason | 4,800 | 34 |
| `judges` | One row per Article III judge, 1789-present: name, birth and death date/place, gender, race or ethnicity (FJC Biographical Directory) | 4,098 | 19 |
| `other_nominations_recess` | One row per unsuccessful nomination or recess appointment, as written by the FJC | 837 | 4 |
| `other_federal_judicial_service` | One row per non-Article III federal judicial post (magistrate judge, bankruptcy judge, territorial court ...) | 621 | 5 |

## Query it remotely

```sql
INSTALL httpfs; LOAD httpfs;
ATTACH 'https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/8924391528a4de874b55770e057690597ed42160/fjc-judges.duckdb' AS fjc_judges (READ_ONLY);

SELECT appointing_president, COUNT(*) AS appointments, ROUND(AVG(confirmation_date - nomination_date)) AS avg_days_to_confirm
FROM fjc_judges.federal_judicial_service WHERE nomination_date >= '1981-01-01'
GROUP BY 1 ORDER BY MIN(nomination_date);
```

Or with the datapond clients: Python `pip install datapond`, R `install.packages("datapond")`.

This card is pinned to release revision `8924391528a4de874b55770e057690597ed42160`: [`fjc-judges.duckdb`](https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/8924391528a4de874b55770e057690597ed42160/fjc-judges.duckdb), [`DICTIONARY.md`](https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/8924391528a4de874b55770e057690597ed42160/DICTIONARY.md), [`release-manifest.json`](https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/8924391528a4de874b55770e057690597ed42160/release-manifest.json).

The query above counts appointment records, not distinct judges; the average uses only
non-NULL date differences. It does not set resource limits; the datapond examples below do.

<a id="quick-start"></a>

## Start querying with the datapond clients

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

`nid` links all six tables. Child tables can have multiple rows per judge: count distinct `nid` values for people and rows of `federal_judicial_service` for appointments. CourtListener `judges.fjc_id` joins this directory's `judges.jid`, not `nid`.

The join is incomplete. In the September 30, 2026 CourtListener snapshot, 3,710 of the November 26, 2026 directory's 4,080 judges matched; only 132 of 500 FJC judges first commissioned in August 2016 or later matched. Use a left join to keep unmatched FJC judges. The FJC sometimes supplies the same value in both ID columns; that is not a reason to join on `nid` instead.

`v_current_judges` lists active and senior appointments with no termination date as recorded in the December 20, 2026 snapshot; it is not a live roster.

### Date precision

No first-of-year dates are invented for year-only source values.

Chief-judge service exports contain years, not full dates. The four `chief_judge_*_year`
INTEGER columns retain these values; the existing DATE columns remain NULL for year-only
entries. This retains 2,455 populated year values that would otherwise be lost during conversion.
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
  1.0% of appointments (mostly 18th-19th century, plus appointees confirmed but not yet
  commissioned when the snapshot was taken).

## Installation and query limits

Install or upgrade the Python datapond package with `python -m pip install --upgrade datapond`, or install released R datapond from [CRAN](https://cran.r-project.org/package=datapond). Remote queries run on your machine. File size is disk storage, not required RAM; selected columns reduce transfer, but filters and a final `LIMIT` do not guarantee a small scan. A 128 MiB setting limits DuckDB's buffer pool, not the whole Python/R process. Larger queries can fail with spill disabled. Download only when you have room for the file, temporary download bytes and any existing copy.

<a id="coverage-fields-and-sources"></a>

## Sources and maintenance

### Sources, license and build

Source: [Federal Judicial Center (Biographical Directory of Article III Federal Judges)](https://www.fjc.gov/history/judges/biographical-directory-article-iii-federal-judges-export). License: Public domain.

Build pipeline and caveats: https://github.com/ian-nason/fjc-judges-database

### December 20, 2026 refresh

The refreshed source exports yield **38,055 rows across six tables**: 4,098 judge records and 4,800 appointment records. Compared with the November 26 snapshot, this adds 223 stored rows and 18 judge records with their 18 appointment records; no judge or appointment keys were removed. Five of the added judges were commissioned on December 11, 2026; the other 13 appointment records have no commission date yet. The latest recorded commission is December 11, 2026. Six of the seven source CSVs changed; `other-nominations-recess.csv` is byte-identical to the November 26 source and its table is row-identical to the prior release. The schemas are unchanged, and the six loaded table counts reconcile exactly to the source CSVs.

All seven source CSVs are identified by SHA-256 in `release-manifest.json` (this revision) and in the GitHub repository's `docs/source-lock-2026-12-20.json`. The build passed 21 unit tests and 15 builder checks. The release was published and hash-verified at its pinned revision by datapond-build 0.1.5; prior snapshots remain available by their immutable revisions.

### November 26, 2026 refresh

The source exports yielded **37,832 rows across six tables**: 4,080 judge records and 4,782 appointment records, with commissions through November 23, 2026. See the [source and validation record](https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/64fb39660fbf1795521c5fbcf86371bbe19be907/sources-2026-11-26.json) and the [reproducible source bundle](https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/64fb39660fbf1795521c5fbcf86371bbe19be907/release-source-2026-11-26.zip). Query the DuckDB file directly or use the R and Python examples above; the Hugging Face Dataset Viewer does not preview this DuckDB artifact.

Earlier November and October 2026 versions remain in Hugging Face history. Rebuilding must reproduce the logical tables; DuckDB bytes can differ by engine version.
