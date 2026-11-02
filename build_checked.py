"""Build the pinned release in a fresh directory and emit publisher-compatible evidence."""
import argparse
import contextlib
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

import duckdb
import build_database as builder
from publish_checked import validation_report

ROOT = Path(__file__).resolve().parent
EXPECTED = {'judges': 4077, 'federal_judicial_service': 4777, 'education': 8159,
            'professional_career': 19330, 'other_federal_judicial_service': 618,
            'other_nominations_recess': 836}

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def verify_sources(raw, lock):
    """Require the full pinned inventory, even the wide export not loaded as a table."""
    sources = lock['sources']
    names = [s['file'] for s in sources]
    if len(names) != 7 or len(set(names)) != 7 or set(names) != set(builder.FILES.values()) | {'judges.csv'}:
        raise ValueError('Unexpected source inventory')
    for source in sources:
        if Path(source['file']).name != source['file']:
            raise ValueError('Unsafe source filename')
        path = Path(raw) / source['file']
        if path.stat().st_size != source['bytes'] or sha(path) != source['sha256']:
            raise ValueError('Unpinned source: ' + source['file'])
    return sources

def report(db, dictionary, raw, lock):
    sources = verify_sources(raw, lock)
    with duckdb.connect(str(db), read_only=True, config={'threads': '1', 'memory_limit': '256MiB', 'max_temp_directory_size': '0B'}) as con:
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            failures = builder.run_validation(con)
        if failures:
            raise ValueError('Builder validation failed')
        counts = {table: con.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in EXPECTED}
        if counts != EXPECTED or dict(con.execute('SELECT table_name,row_count FROM _metadata').fetchall()) != counts:
            raise ValueError('Snapshot table counts or metadata differ')
        dates = [str(x) for x in con.execute('SELECT min(commission_date),max(commission_date) FROM federal_judicial_service').fetchone()]
        if dates != ['1789-09-26', '2026-10-22']:
            raise ValueError('Snapshot date range differs')
        chief = list(con.execute('SELECT count(chief_judge_begin_year),count(chief_judge_end_year),count(chief_judge_2nd_begin_year),count(chief_judge_2nd_end_year) FROM federal_judicial_service').fetchone())
        schema = {t: con.execute('DESCRIBE ' + t).fetchall() for t in EXPECTED}
        nulls = con.execute('SELECT table_name,column_name,null_pct FROM _columns ORDER BY table_name,column_name').fetchall()
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    code = {p: sha(ROOT / p) for p in ['build_database.py', 'build_checked.py', 'refresh_snapshot.py', 'publish_checked.py', 'test_refresh.py', 'test_snapshot.py', 'test_publish_checked.py', 'test_checked.py']}
    result = {'source_snapshot': '2026-11-02', 'checked_utc': datetime.now(timezone.utc).isoformat(),
              'build_source_revision': revision, 'code_sha256': code, 'raw_directory': str(Path(raw).resolve()),
              'sources': sources, 'dictionary_sha256': sha(dictionary), 'tables': counts,
              'rows': sum(counts.values()), 'schema': schema, 'null_percentages': nulls,
              'validation': {'status': 'validated', 'sha256': sha(db), 'bytes': Path(db).stat().st_size,
                             'counts': {t: {'new': n} for t, n in counts.items()},
                             'chief_year_counts': chief, 'queries': {'dates': dates}}}
    validation_report(result)  # The unchanged publisher is the authority for the contract.
    return result, log.getvalue()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw-dir', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    args = p.parse_args()
    lock = json.loads((ROOT / 'docs/source-lock-2026-11-02.json').read_text())
    verify_sources(args.raw_dir, lock)  # Fail before creating any build output.
    args.output_dir.mkdir(parents=True, exist_ok=False)
    # Files remain visibly staged until all checks pass; preserve failures for diagnosis.
    db = args.output_dir / 'candidate.partial.duckdb'
    dictionary = args.output_dir / 'candidate.partial-DICTIONARY.md'
    command = [sys.executable, str(ROOT / 'build_database.py'), '--raw-dir', str(args.raw_dir.resolve()),
               '--output', str(db.resolve()), '--dictionary', str(dictionary.resolve())]
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=180)
    (args.output_dir / 'build.log').write_text(completed.stdout + '\n' + completed.stderr)
    if completed.returncode:
        raise RuntimeError('Staged build failed; retained for diagnosis')
    document, log = report(db, dictionary, args.raw_dir, lock)
    document['build_command'] = command
    db.rename(args.output_dir / 'fjc-judges.duckdb')
    dictionary.rename(args.output_dir / 'DICTIONARY.md')
    (args.output_dir / 'validation.log').write_text(log)
    with (args.output_dir / 'sources-2026-11-02.json').open('x') as stream:
        json.dump(document, stream, indent=2)
    print(json.dumps(document['validation'], indent=2))

if __name__ == '__main__':
    main()
