import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.render_navigation import refresh
from scripts.validate_site import Links

ROOT = Path(__file__).resolve().parents[1]


def manifest_years(root):
    """Years listed in brief_index.json (any year, not a fixed one)."""
    manifest = json.loads((Path(root) / 'brief_index.json').read_text(encoding='utf-8'))
    return [str(y['year']) for y in manifest['years']]


class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.years = manifest_years(ROOT)
        names = ['brief_index.json', 'index.html']
        for year in self.years:
            names += [f'index/{year}.json', f'{year}/index.html']
        for name in names:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def navigation_pages(self):
        return ['index.html'] + [f'{year}/index.html' for year in self.years]

    def test_refresh_is_idempotent(self):
        pages = self.navigation_pages()
        refresh(self.root)
        first = [(self.root / p).read_bytes() for p in pages]
        refresh(self.root)
        self.assertEqual(first, [(self.root / p).read_bytes() for p in pages])

    def test_refresh_uses_manifest_and_escapes_text(self):
        path = self.root / 'brief_index.json'
        data = json.loads(path.read_text())
        data['recent_briefs'][-1]['title'] = '<script>alert("x")</script> & title'
        data['recent_briefs'][-1]['report'] = '2026/10/new.html?a=1&b=2'
        path.write_text(json.dumps(data))
        refresh(self.root)
        page = (self.root / 'index.html').read_text()
        self.assertIn('&lt;script&gt;', page)
        self.assertNotIn('<script>', page)
        # Locate the report link itself instead of assuming a fixed position,
        # because the year navigation grows when a new year is added.
        hrefs = Links(page).hrefs
        self.assertIn('2026/10/new.html?a=1&b=2', hrefs)
        self.assertEqual([h for h in hrefs if h.startswith('2026/10/new.html')], ['2026/10/new.html?a=1&b=2'])

    def test_refresh_updates_year_counts(self):
        for year in self.years:
            with self.subTest(year=year):
                path = self.root / f'index/{year}.json'
                original = path.read_text()
                data = json.loads(original)
                data['months'][-1]['brief_count'] = 7
                path.write_text(json.dumps(data))
                refresh(self.root)
                self.assertIn('7 份简报', (self.root / f'{year}/index.html').read_text())
                path.write_text(original)
                refresh(self.root)


if __name__ == '__main__':
    unittest.main()
