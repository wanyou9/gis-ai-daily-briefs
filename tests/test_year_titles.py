"""Year archive pages must carry their own year in <title> and <h1>."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class YearTitleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('validate_site', ROOT / 'scripts/validate_site.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.validate = staticmethod(module.validate)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'site'
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns('.git', '__pycache__'))

    def set_year_heading(self, year, text):
        path = self.root / f'{year}/index.html'
        page = path.read_text(encoding='utf-8')
        for tag in ('title', 'h1'):
            start = page.index(f'<{tag}>') + len(tag) + 2
            end = page.index(f'</{tag}>', start)
            page = page[:start] + text + page[end:]
        path.write_text(page, encoding='utf-8')

    def test_published_year_titles_pass(self):
        self.assertEqual(self.validate(self.root), [])

    def test_rejects_year_title_without_year(self):
        years = [str(y['year']) for y in json.loads((self.root / 'brief_index.json').read_text())['years']]
        self.set_year_heading(years[0], 'GIS-AI 简报索引')
        errors = self.validate(self.root)
        self.assertTrue(any('does not contain year' in e for e in errors), errors)

    def test_rejects_year_title_from_another_year(self):
        years = [str(y['year']) for y in json.loads((self.root / 'brief_index.json').read_text())['years']]
        other = str(int(years[0]) - 1)
        self.set_year_heading(years[0], f'{other} 年 GIS-AI 简报索引')
        errors = self.validate(self.root)
        self.assertTrue(any('does not contain year' in e for e in errors), errors)


if __name__ == '__main__':
    unittest.main()
