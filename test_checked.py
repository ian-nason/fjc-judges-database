import json
from pathlib import Path
import tempfile
import unittest
import build_checked as b
from publish_checked import validation_report

class CheckedBuildTests(unittest.TestCase):
    def test_old_report_is_rejected(self):
        # Regression for the reviewed Nov 2 candidate's incompatible flat report.
        with self.assertRaisesRegex(ValueError, 'requires'):
            validation_report({'sha256': 'a'*64, 'bytes': 4, 'tables': {'judges': 4077}})

    def test_pinned_sources_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            records = []
            for name in set(b.builder.FILES.values()) | {'judges.csv'}:
                path = raw / name
                path.write_bytes(b'original')
                records.append({'file': name, 'bytes': 8, 'sha256': b.sha(path)})
            lock = {'sources': records}
            b.verify_sources(raw, lock)
            (raw / 'demographics.csv').write_bytes(b'modified')
            with self.assertRaisesRegex(ValueError, 'Unpinned'):
                b.verify_sources(raw, lock)
            self.assertEqual((raw / 'demographics.csv').read_bytes(), b'modified')

    def test_missing_and_duplicate_inventory_rejected(self):
        for records in [[], [{'file': 'judges.csv'}]*7]:
            with self.assertRaisesRegex(ValueError, 'inventory'):
                b.verify_sources(Path('.'), {'sources': records})

if __name__ == '__main__':
    unittest.main()
