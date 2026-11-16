"""Reproduce the pinned November 16 snapshot in a new output directory."""
import argparse,csv,hashlib,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parent
lock=json.loads((root/'docs/source-lock-2026-11-16.json').read_text())
for s in lock['sources']:
    f=a.raw_dir/s['file']
    with f.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    if f.stat().st_size!=s['bytes'] or digest!=s['sha256']:raise ValueError('Source identity mismatch: '+s['file'])
a.output_dir.mkdir(parents=True,exist_ok=False)
subprocess.run([sys.executable,str(root/'build_database.py'),'--raw-dir',str(a.raw_dir.resolve()),'--output',str(a.output_dir.resolve()/'fjc-judges.duckdb'),'--dictionary',str(a.output_dir.resolve()/'DICTIONARY.md')],check=True)
import duckdb
con=duckdb.connect(str(a.output_dir/'fjc-judges.duckdb'),read_only=True,config={'threads':'1','memory_limit':'128MiB'})
expected=json.loads((root/'docs/refresh-2026-11-16.json').read_text())['tables']
assert {t:con.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in expected}==expected
con.close();print('Pinned source identities and table counts verified')
