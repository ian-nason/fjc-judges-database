# FJC Biographical Directory of Article III Federal Judges as a DuckDB database

Biographies and appointments of 4,098 Article III federal judges, from 1789 through the FJC source snapshot of December 20, 2026. Use the directory to study appointment timelines, education and careers. The six tables include 4,800 appointment records; count judges separately from appointments. The current-judges view reflects this snapshot, not a live roster.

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

The directory contains FJC records for U.S. Article III judges from 1789 onward. **38,055 rows across six tables.** Latest commission date in this snapshot: December 11, 2026.

| Table | One row per | Rows |
|-------|-------------|-----:|
| `judges` | judge: name, birth/death date and place, gender, race or ethnicity | 4,098 |
| `federal_judicial_service` | Article III appointment: court, appointing president and party, ABA rating, seat, nomination, committee, Senate vote, confirmation, commission, chief-judge service, senior status, termination | 4,800 |
| `education` | degree | 8,204 |
| `professional_career` | career entry (free text, in sequence) | 19,495 |
| `other_federal_judicial_service` | non-Article III federal judicial post (magistrate, bankruptcy, territorial ...) | 621 |
| `other_nominations_recess` | unsuccessful nomination or recess appointment (free text) | 837 |

`nid` links the six tables within this directory. Child tables have several rows per judge, so count distinct `nid` values for people and appointment rows for service records. For CourtListener, join `courtlistener.judges.fjc_id` to this database's `judges.jid`, not `nid`.

The join is incomplete. In the September 30, 2026 CourtListener snapshot, 3,710 of the November 26, 2026 directory's 4,080 judges matched; only 132 of 500 FJC judges first commissioned in August 2016 or later matched. Use a left join to keep unmatched FJC judges. The FJC sometimes supplies the same value in both ID columns; that is not a reason to join on `nid` instead.

`v_current_judges` lists appointments with no termination date as recorded in the published December 20, 2026 source snapshot (active and senior service). It is not a live roster. Columns and null rates: [DICTIONARY.md](DICTIONARY.md).

Companion datasets: [FJC case-level Integrated Database](https://github.com/ian-nason/fjc-database) and [SCDB](https://github.com/ian-nason/scdb-database).

### Date precision

No first-of-year dates are invented for year-only source values.

Chief-judge service exports contain years, not full dates. The four `chief_judge_*_year`
INTEGER columns retain these values; the existing DATE columns remain NULL for year-only
entries. This retains 2,455 populated year values (December 20, 2026 snapshot) that would
otherwise be lost during conversion.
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

## More example queries

Count U.S. Court of Appeals appointments by appointing party and decade, count distinct judge records, or compare nomination-to-confirmation time. The first two blocks are additional Python/R examples.

```python
import datapond
con = datapond.connect("fjc-judges")
con.execute("SET memory_limit='128MiB'; SET threads=1; SET max_temp_directory_size='0B'")
con.sql("""
    SELECT party_of_appointing_president AS party, EXTRACT(YEAR FROM commission_date) // 10 * 10 AS decade, COUNT(*) AS appointments
    FROM federal_judicial_service WHERE court_type = 'U.S. Court of Appeals'
    GROUP BY 1, 2 ORDER BY 2, 1
""").show()
con.close()
```

```r
con <- datapond::dp_connect("fjc-judges")
DBI::dbExecute(con, "SET memory_limit='128MiB'; SET threads=1; SET max_temp_directory_size='0B'")
DBI::dbGetQuery(con, "SELECT count(*) AS judges FROM judges")
datapond::dp_disconnect(con)
```

The following SQL assumes this database is the default catalog. Its count is appointment records, not distinct judges; the average uses only non-NULL date differences.

```sql
-- days from nomination to confirmation, by president
SELECT appointing_president, COUNT(*) AS appointments, ROUND(AVG(confirmation_date - nomination_date)) AS avg_days
FROM federal_judicial_service WHERE nomination_date >= '1981-01-01' GROUP BY 1 ORDER BY MIN(nomination_date);
```

<a id="advanced-access-quick-start"></a>

## Other ways to connect

The refreshed database file is approximately 3.51 MiB on disk.

Install or upgrade the Python datapond package with `python -m pip install --upgrade datapond` (the examples use 0.1.7), or install released R datapond from [CRAN](https://cran.r-project.org/package=datapond) with `install.packages("datapond")`. The examples are tested with released R 0.1.1. Python 0.1.1 cannot attach the hyphenated `fjc-judges` ID; upgrade before running the examples above.

Remote queries run on your machine. File size is disk storage, not required RAM; selected columns reduce transfer, but filters and a final `LIMIT` do not guarantee a small scan. A 128 MiB setting limits DuckDB's buffer pool, not the whole Python/R process. Larger queries can fail with spill disabled. Download only when you have room for the file, temporary download bytes and any existing copy. The R/Python examples above set limits immediately after connecting. The [direct DuckDB SQL example in the dataset card](https://huggingface.co/datasets/Nason/fjc-judges-database#other-ways-to-connect-direct-duckdb-sql) is an alternative connection and does not set resource limits.

<a id="coverage-fields-and-sources"></a>

## Sources and maintenance

### Sources and license

Source: [Federal Judicial Center (Biographical Directory of Article III Federal Judges)](https://www.fjc.gov/history/judges/biographical-directory-article-iii-federal-judges-export). License: Public domain.


### December 20, 2026 refresh

The refreshed source exports (retrieved December 20, 2026) yield **38,055 rows across six tables**: 4,098 judge records and 4,800 appointment records. Compared with the published November 26 snapshot, this adds 223 stored rows and 18 judge records (`nid`s) with their 18 appointment records; no judge or appointment keys were removed, and four existing judge rows changed (two gained full birth/death dates after deaths recorded in late 2026; two recent judges' gender and race or ethnicity moved from "Not Yet Available" to recorded values). Of the 18 added judges, five were commissioned on December 11, 2026 and 13 have appointment records with no commission date yet, so the latest recorded commission is December 11, 2026.

Six of the seven source CSVs changed since the November 26 source lock (reconfirmed unchanged on November 29); `other-nominations-recess.csv` is byte-identical and its table is row-identical to the published release. The schemas are unchanged, and all six loaded table counts reconcile exactly to the source CSVs. The build passed 21 unit tests and 15 builder checks. Released datapond clients were not re-smoked for this release (none was installed in the build environment); the published artifact passed an anonymous HTTP range request and an anonymous DuckDB httpfs `_metadata` query at the pinned revision.

Published with datapond-build 0.1.5 `publish_release` (two commits: data + dictionary + manifest, then the card pinned to the data revision; every file verified by content identity at the final revision). Verified release revision: [`97884de79540c194ebadfd7a56b05a5f938b5e51`](https://huggingface.co/datasets/Nason/fjc-judges-database/commit/97884de79540c194ebadfd7a56b05a5f938b5e51). The previous release remains available at revision `64fb39660fbf1795521c5fbcf86371bbe19be907` (rollback path).

See the [source lock](docs/source-lock-2026-12-20.json), [validation summary](docs/refresh-2026-12-20.json) and the [verified release manifest](docs/release-manifest-2026-12-20.json) for exact input and artifact identities.

### November 26, 2026 refresh

The refreshed source exports yield **37,832 rows across six tables**: 4,080 judge records and 4,782 appointment records. Compared with the November 16 snapshot, this adds 25 stored rows, two judge records and four appointment records; no judge or appointment keys were removed. The latest recorded commission is November 23, 2026. The schemas are unchanged, and the six loaded table counts reconcile exactly to the source CSVs.

All seven source CSVs are identified by SHA-256 in the source lock. The build passed 21 unit tests and 15 builder checks. Released Python datapond 0.1.7 and R datapond 0.1.1 both opened and queried the exact candidate locally. Other dependent platforms are not implied by these tests. The prior snapshot remains available by its immutable revision.

See the [source lock](docs/source-lock-2026-11-26.json) and [validation summary](docs/refresh-2026-11-26.json) for exact input and artifact identities.

### November 16, 2026 refresh

The snapshot contains 37,807 rows across six tables, including 4,078 judges and 4,778 Article III appointments. It adds one judge and ten stored rows relative to November 8. The maximum commission date remains October 22, 2026. All seven official CSVs are pinned in `docs/source-lock-2026-11-16.json`; all six loaded CSV row counts reconcile exactly. The existing 21 unit tests and 15 builder checks pass.

The public database is 3682304 bytes; SHA-256 `b39a7a128eec777cf6c89fc43ca1cf944869df5213a6a5d81c05dd2639ac3f02`. Use the immutable catalog URL for reproducibility. The [source bundle](https://huggingface.co/datasets/Nason/fjc-judges-database/resolve/main/release-source-2026-11-16.zip) contains the exact CSVs, code and pins.

```sh
python rebuild_20261116.py --raw-dir data/raw-2026-11-16 --output-dir artifacts-new
```

The prior November 8 and November 2 versions remain in Hugging Face history. Rebuilding must reproduce the logical tables; DuckDB bytes can differ by engine version.

### November 2, 2026 historical refresh

The audited build in `data/review-v3/fjc-judges.duckdb` contains 37,797 rows
across the same six tables and 4,077 judges. Four of seven export hashes differ
from the **published October 17 source manifest** (five differ from the older local
raw cache). Latest commission date advances from October 2 to October 22, 2026.
The checked build requires exact snapshot counts and dates, all 15 builder checks,
and a publisher-compatible validation report. Regression and client receipts are in `evidence/`.
The [immutable published release](https://huggingface.co/datasets/Nason/fjc-judges-database/commit/70e819689c22f846e7396ae623a390836a82dd80)
is 3,944,448 bytes, SHA-256
`fade09c78d0e177f365083673054e0005a46ec826c279b43c2446afc46a37567`.
The guarded publisher verified both the immutable revision and `main`, including
all table counts, chief-judge year precision and the October 22 commission date.

Exact source pins, sizes and prior published hashes are in
[`docs/source-lock-2026-11-02.json`](docs/source-lock-2026-11-02.json); row counts,
schema, null statistics and artifact SHA-256 are in
[`docs/refresh-2026-11-02.json`](docs/refresh-2026-11-02.json).
The new downloader limits each export to its audited size (and 10 MiB maximum),
checks SHA-256 and preserves mismatched or incomplete files for review.

```sh
python refresh_snapshot.py
python build_checked.py --raw-dir data/raw-2026-11-02 --output-dir data/review-v3
python -m unittest -v test_refresh test_snapshot test_publish_checked test_checked
```

Use a new output path if the build already exists. The public quick-start examples
above address this November 2 release through the existing registry's `main` URL.

### October 17, 2026 refresh

37,797 rows across six tables, including 4,077 judges. Source identities, hashes and checks are in
[`docs/refresh-2026-10-17.json`](docs/refresh-2026-10-17.json). Commission dates run through October 2, 2026.

### Build

```bash
work="/path/to/new-refresh"
mkdir -p "$work"
./download_data.sh --refresh --output-dir "$work/data/raw"
.venv/bin/python build_database.py --raw-dir "$work/data/raw" \
  --output "$work/fjc-judges.duckdb" --dictionary "$work/DICTIONARY.md"
.venv/bin/python test_refresh.py -v
```

The builder refuses an existing database, WAL or dictionary, and rejects unparseable typed values before loading a table. Approximate birth/degree years remain available as raw text. It defaults to 1 GB DuckDB memory, one
thread and 256 MiB maximum spill; `DATAPOND_MEMORY_LIMIT` and `DATAPOND_THREADS` override
the first two. The October refresh used 256 MB and one thread. Audit before publishing.
`publish_checked.py` validates the candidate hash and local queries, atomically uploads the
database/card/provenance, then verifies pinned and main remote checksums and queries. It
uses existing authentication and an installed HTTP extension; it does not install software.

Published artifact: [immutable October snapshot](https://huggingface.co/datasets/Nason/fjc-judges-database/commit/ed77e33910daecf8467fba011743b1d0d6b0a2df). Both the pinned artifact and `main` passed remote hash, count and precision checks. See [`docs/publication-2026-10-17.json`](docs/publication-2026-10-17.json).

#### Audited publication and recovery

The checked publisher requires Python 3.11 or later. It defaults to standard LFS transfer with one upload worker (`HF_HUB_DISABLE_XET=1`) to avoid unnecessary transfer-library thread pools.

After independently auditing the source snapshot, generate a provenance JSON with
`source_snapshot`, `validation` (including SHA-256, byte size, table counts,
`chief_year_counts` and commission-date coverage), and `dictionary_sha256` from the
dictionary generated with that candidate. The checked publisher accepts this nested
report or a separate flat validation report. It verifies the candidate, counts,
dictionary and license before contacting the publication API.

```bash
.venv/bin/python publish_checked.py --db "$work/fjc-judges.duckdb" \
  --provenance docs/refresh-2026-10-17.json --dictionary "$work/DICTIONARY.md" \
  --expected-parent PREVIOUS_HF_COMMIT --receipt "$work/publication.json" --dry-run
```

Inspect the rendered `publication.README.md`, then run the same command without
`--dry-run` to upload all four files in one commit. If upload succeeds but remote
verification fails, retain the receipt and retry the same arguments with
`--verify-only --commit UPLOADED_COMMIT` (omit `--dry-run`). This sends no upload.
Both pinned and `main` hashes, table counts and source-precision queries must pass.
LFS hashes are checked directly; plain blobs are hashed with a bounded streamed read.

The receipt records the previous immutable Hugging Face commit. To roll back an
incorrect publication, retrieve and verify the prior database and README at that
revision, then restore them in one new commit guarded by the current remote head.
The previous October baseline had no dictionary or source-provenance file: also
remove the two newly introduced hosted metadata paths in that rollback commit,
while retaining their local evidence. Leave `.gitattributes` unchanged.
Do not reset history, delete the retained local source/candidate, or automatically
overwrite a head that another publisher has changed.

### License

Code: MIT. Data: public domain (Federal Judicial Center).

The reviewed current hosted card is retained in [HF-README.md](HF-README.md). Since the December 20, 2026 release the card is generated from `card.yaml` by datapond-build's `publish_release`, which pins the card's URLs to the immutable data revision; `card.yaml` carries the recurring reader guidance and caveats. For a future release, update counts, snapshot dates and version links in `card.yaml`, retain the guidance and caveats, inspect the rendered card (`--render-only`) before upload, and refresh the retained copy afterwards.

The verified prior public HF snapshot has identical table counts and appointment
keys. Judge Angela Colmenero's existing appointment (nid 13762219, sequence 1)
gained commission date 2026-10-22; see `evidence/review-v3/published-comparison.json`.
