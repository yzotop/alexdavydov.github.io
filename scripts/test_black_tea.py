"""Guard the archival tea source against returning outbound actions."""
from pathlib import Path
import shutil
import tempfile
import unittest
from render_black_tea import ROOT, render


class TeaSourceChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ['_partials/black-tea.html', 'cases/black-tea/index.html']:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target)
        self.source = self.root / '_partials/black-tea.html'
        self.page = self.root / 'cases/black-tea/index.html'

    def test_source_and_page_match(self):
        render(self.root, check=True)
        before = self.page.read_bytes()
        render(self.root)
        self.assertEqual(self.page.read_bytes(), before)

    def test_legacy_link_in_rendered_page_is_removed_on_rebuild(self):
        self.page.write_text(self.page.read_text().replace('<h1>Чёрный чай.', '<h1><a href="https://example.org">Чёрный чай.</a>', 1))
        with self.assertRaises(ValueError):
            render(self.root, check=True)
        render(self.root)
        self.assertNotIn('https://example.org', self.page.read_text())

    def test_source_rejects_external_links_without_writing(self):
        before = self.page.read_bytes()
        self.source.write_text(self.source.read_text().replace('</article>', '<a href="https://example.org">Источник</a></article>'))
        with self.assertRaises(ValueError):
            render(self.root)
        self.assertEqual(self.page.read_bytes(), before)

    def test_source_rejects_dynamic_transitions(self):
        self.source.write_text(self.source.read_text().replace('</article>', '<script>location.href="https://example.org"</script></article>'))
        with self.assertRaises(ValueError):
            render(self.root)


if __name__ == '__main__':
    unittest.main(verbosity=2)
