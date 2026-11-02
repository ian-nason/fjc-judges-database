"""Exercise the real guarded publisher; mock only HF head/storage reads. No network/upload."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch
import publish_checked as publisher

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--directory', type=Path, required=True)
p.add_argument('--expected-parent', required=True)
p.add_argument('--receipt', type=Path, required=True)
a = p.parse_args()
api = Mock()
api.repo_info.return_value = SimpleNamespace(sha=a.expected_parent)
api.get_paths_info.return_value = [SimpleNamespace(lfs=SimpleNamespace())]
argv = ['publish_checked.py', '--db', str(a.directory/'fjc-judges.duckdb'),
        '--provenance', str(a.directory/'sources-2026-11-02.json'), '--dictionary', str(a.directory/'DICTIONARY.md'),
        '--receipt', str(a.receipt), '--expected-parent', a.expected_parent, '--dry-run']
capture = io.StringIO()
with patch.object(sys, 'argv', argv), patch.object(publisher, 'HfApi', return_value=api), contextlib.redirect_stdout(capture):
    publisher.main()
api.create_commit.assert_not_called()
result = {'status': 'passed', 'offline': True, 'mocked': ['HF repo_info', 'HF get_paths_info'],
          'upload_calls': 0, 'command': argv, 'publisher_stdout': json.loads(capture.getvalue())}
a.receipt.write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
