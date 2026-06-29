import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from inimerge import (
    Layer,
    MergeError,
    main,
    merge_files,
    merge_layers,
    read_layer,
    render_ini,
)


class ReadLayerTests(unittest.TestCase):
    def test_read_preserves_option_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'base.ini'
            path.write_text('[Archive]\nRootDir = /srv/logs\n', encoding='utf-8')
            layer = read_layer(path)
            self.assertEqual(layer.sections, {'Archive': {'RootDir': '/srv/logs'}})
            self.assertEqual(layer.option_count, 1)

    def test_read_reports_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(MergeError):
                read_layer(Path(tmp) / 'missing.ini')


class MergeLayerTests(unittest.TestCase):
    def test_later_layer_overrides_key(self):
        base = Layer(Path('base.ini'), {'archive': {'days': '30', 'root': '/logs'}})
        local = Layer(Path('local.ini'), {'archive': {'days': '14'}})
        merged = merge_layers([base, local])
        self.assertEqual(merged['archive'], {'days': '14', 'root': '/logs'})

    def test_new_section_is_added(self):
        base = Layer(Path('base.ini'), {'archive': {'days': '30'}})
        local = Layer(Path('local.ini'), {'upload': {'bucket': 'cold'}})
        merged = merge_layers([base, local])
        self.assertEqual(set(merged), {'archive', 'upload'})


class RenderTests(unittest.TestCase):
    def test_empty_mapping_renders_empty_text(self):
        self.assertEqual(render_ini({}), '')

    def test_render_contains_sections_and_values(self):
        text = render_ini({'archive': {'days': '14'}, 'upload': {'bucket': 'cold'}})
        self.assertIn('[archive]', text)
        self.assertIn('days = 14', text)
        self.assertIn('[upload]', text)


class CliTests(unittest.TestCase):
    def test_merge_files_writes_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / 'base.ini'
            local = root / 'local.ini'
            out = root / 'merged.ini'
            base.write_text('[archive]\nroot = /logs\ndays = 30\n', encoding='utf-8')
            local.write_text('[archive]\ndays = 14\n[upload]\nbucket = cold\n', encoding='utf-8')
            report = merge_files([base, local], out)
            self.assertEqual(report.section_count, 2)
            self.assertEqual(report.option_count, 3)
            text = out.read_text(encoding='utf-8')
            self.assertIn('days = 14', text)
            self.assertIn('[upload]', text)

    def test_main_returns_zero_and_prints_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / 'base.ini'
            out = root / 'merged.ini'
            base.write_text('[archive]\ndays = 30\n', encoding='utf-8')
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main([str(base), '--out', str(out)])
            self.assertEqual(code, 0)
            self.assertIn('wrote', stdout.getvalue())

    def test_main_reports_missing_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = main([str(root / 'missing.ini'), '--out', str(root / 'out.ini')])
            self.assertEqual(code, 2)
            self.assertIn('cannot read', stderr.getvalue())

    def test_quiet_suppresses_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / 'base.ini'
            out = root / 'merged.ini'
            base.write_text('[archive]\ndays = 30\n', encoding='utf-8')
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main([str(base), '--out', str(out), '--quiet'])
            self.assertEqual(code, 0)
            self.assertEqual(stdout.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
