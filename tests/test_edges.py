import tempfile
import unittest
from pathlib import Path

from inimerge import MergeError, read_layer


class StrictReadTests(unittest.TestCase):
    def test_duplicate_option_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.ini'
            path.write_text('[archive]\ndays = 1\ndays = 2\n', encoding='utf-8')
            with self.assertRaises(MergeError):
                read_layer(path)

    def test_duplicate_section_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.ini'
            path.write_text('[archive]\ndays = 1\n[archive]\nroot = /logs\n', encoding='utf-8')
            with self.assertRaises(MergeError):
                read_layer(path)


if __name__ == '__main__':
    unittest.main()
