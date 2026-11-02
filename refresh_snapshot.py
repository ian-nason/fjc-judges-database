"""Acquire exactly the audited small FJC exports; preserve any existing files."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent

def acquire(record, destination):
    destination = Path(destination)
    expected = record['sha256']
    if destination.exists():
        if destination.stat().st_size == record['bytes'] and hashlib.sha256(destination.read_bytes()).hexdigest() == expected:
            return
        raise ValueError(f'Existing source differs; preserved: {destination}')
    partial = destination.with_suffix(destination.suffix + '.part')
    if partial.exists():
        raise FileExistsError(f'Incomplete source preserved: {partial}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    digest = hashlib.sha256()
    with urllib.request.urlopen(record['url'], timeout=30) as response, partial.open('xb') as output:
        while block := response.read(65536):
            size += len(block)
            if size > record['bytes'] or size > 10 * 1024**2:
                raise ValueError('Source exceeded pinned size or 10 MiB limit')
            output.write(block)
            digest.update(block)
    if size != record['bytes'] or digest.hexdigest() != expected:
        raise ValueError('Source changed after audit; incomplete download preserved')
    partial.rename(destination)

if __name__ == '__main__':
    records = json.loads((ROOT / 'docs/source-lock-2026-11-02.json').read_text())['sources']
    for record in records:
        acquire(record, ROOT / 'data/raw-2026-11-02' / record['file'])
        print(record['file'], record['bytes'], record['sha256'], flush=True)
