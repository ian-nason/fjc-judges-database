import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import io
from refresh_snapshot import acquire

class SnapshotTests(unittest.TestCase):
    def test_download_and_reuse_pin(self):
        record = {'url': 'https://example.invalid/fixture', 'bytes': 3, 'sha256': hashlib.sha256(b'abc').hexdigest()}
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'source.csv'
            with patch('urllib.request.urlopen', return_value=io.BytesIO(b'abc')) as request:
                acquire(record, target)
                acquire(record, target)
                self.assertEqual(request.call_count, 1)
            self.assertEqual(target.read_bytes(), b'abc')

    def test_mismatch_and_incomplete_preserved(self):
        record = {'url': 'https://example.invalid/fixture', 'bytes': 3, 'sha256': hashlib.sha256(b'abc').hexdigest()}
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'source.csv'
            with patch('urllib.request.urlopen', return_value=io.BytesIO(b'changed')):
                with self.assertRaises(ValueError):
                    acquire(record, target)
            self.assertFalse(target.exists())
            with self.assertRaises(FileExistsError):
                acquire(record, target)
            target.write_bytes(b'old')
            with self.assertRaises(ValueError):
                acquire(record, target)
            self.assertEqual(target.read_bytes(), b'old')

if __name__ == '__main__':
    unittest.main(verbosity=2)
