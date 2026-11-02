import importlib.metadata,json,sys
from pathlib import Path
import datapond,datapond.registry as registry,duckdb
registry.REGISTRY_URL=sys.argv[1]
registry.CACHE_DIR=Path(sys.argv[2]);registry.CACHE_FILE=registry.CACHE_DIR/'registry.json'
probe=duckdb.connect()
assert probe.execute("SELECT installed FROM duckdb_extensions() WHERE extension_name='httpfs'").fetchone()[0]
probe.close()
assert datapond.list()==['fjc-judges']
con=datapond.connect('fjc-judges',quiet=True)
try:
 con.execute("SET memory_limit='128MiB'");con.execute('SET threads=1');con.execute("SET max_temp_directory_size='0B'")
 assert con.execute('SELECT count(*) FROM judges').fetchone()[0]==4077
 assert con.execute('SELECT count(*) FROM federal_judicial_service').fetchone()[0]==4777
 assert str(con.execute('SELECT max(commission_date) FROM federal_judicial_service').fetchone()[0])=='2026-10-22'
 assert con.execute('SELECT sum(row_count) FROM _metadata').fetchone()[0]==37797
 assert con.execute('SELECT count(*) FROM _columns').fetchone()[0]==73
 assert con.execute('SELECT count(*) FROM federal_judicial_service WHERE chief_judge_begin_year IS NOT NULL AND chief_judge_begin IS NULL').fetchone()[0]>1000
 print(json.dumps({'passed':True,'client':'Python datapond','version':importlib.metadata.version('datapond'),'duckdb':duckdb.__version__,'judges':4077,'appointments':4777,'latest_commission':'2026-10-22'}))
finally:con.close()
