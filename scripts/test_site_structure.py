#!/usr/bin/env python3
"""Проверки публикации на временных копиях; рабочее дерево не меняется."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class PublicationChecks(unittest.TestCase):
    def test_sitemap_sections_use_the_canonical_page(self):
        from generate_sitemap import normalize_loc
        for path in ("/teaching/", "/teaching/#mm26", "/teaching/?utm_campaign=mm26#mm26"):
            self.assertEqual(normalize_loc(path), "https://davydov.my/teaching/")

    def test_tournament_preserves_originals_and_public_only_projection(self):
        from check_tournament import check
        check()
        source = ROOT / "ai-first/workshop/tournament"
        target = self.root / "ai-first/workshop/tournament"
        shutil.copytree(source, target, dirs_exist_ok=True)
        original = target / "raw/atlas-T1-final-answer.json"
        saved = original.read_bytes()
        original.write_bytes(saved + b"\n")
        with self.assertRaisesRegex(AssertionError, "Changed original"):
            check(self.root)
        original.write_bytes(saved)
        (target / "raw/private-request.json").write_text("{}")
        with self.assertRaisesRegex(AssertionError, "Unexpected or missing public files"):
            check(self.root)
        (target / "raw/private-request.json").unlink()
        newer = target / "repeat/raw/stocks-clarified-T1-final-answer.json"
        saved = newer.read_bytes()
        newer.write_bytes(saved + b"\n")
        with self.assertRaisesRegex(AssertionError, "Changed repeat original"):
            check(self.root)
        newer.write_bytes(saved)
        html = target / "index.html"
        html.write_text(html.read_text().replace("Повтор: уточнили условие закупки", "Ручная правка блока", 1))
        with self.assertRaisesRegex(AssertionError, "Generated repeat block drift"):
            check(self.root)
        html.write_text(html.read_text().replace("Ручная правка блока", "Повтор: уточнили условие закупки", 1))
        for name in ("review-pair/raw/case-42-review-answer.json", "review-pair/inputs/case-17-draft.json"):
            original = target / name
            saved = original.read_bytes()
            original.write_bytes(saved + b"\n")
            with self.assertRaisesRegex(AssertionError, "Changed pair original"):
                check(self.root)
            original.write_bytes(saved)
        html.write_text(html.read_text().replace("Найдёт ошибку и сохранит верный заказ?", "Ручная правка контрольной пары", 1))
        with self.assertRaisesRegex(AssertionError, "Generated pair block drift"):
            check(self.root)
        html.write_text(html.read_text().replace("Ручная правка контрольной пары", "Найдёт ошибку и сохранит верный заказ?", 1))
        for name in ("before/raw/case-237-review-answer.json", "after/raw/case-237-review-answer.json", "inputs/case-237-draft.json", "outputs/case-237-final.json"):
            original = target / "approval-gate" / name
            saved = original.read_bytes()
            original.write_bytes(saved + b"\n")
            with self.assertRaisesRegex(AssertionError, "Changed gate original"):
                check(self.root)
            original.write_bytes(saved)
        html.write_text(html.read_text().replace("Одобрили — не переписываем</h2>", "Ручная правка gate</h2>", 1))
        with self.assertRaisesRegex(AssertionError, "Generated gate block drift"):
            check(self.root)
        html.write_text(html.read_text().replace("Ручная правка gate</h2>", "Одобрили — не переписываем</h2>", 1))
        saved = html.read_text()
        changed = saved.replace('Открыть этап 2 →', 'Ручная правка читательского входа', 1)
        self.assertNotEqual(saved, changed, "Negative test must change the current reader entry")
        html.write_text(changed)
        with self.assertRaisesRegex(AssertionError, "Generated reader route drift"):
            check(self.root)

    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.TemporaryDirectory(prefix="davydov-fixture-")
        cls.fixture = Path(cls.base.name)
        for path in ROOT.rglob("*.html"):
            rel = path.relative_to(ROOT)
            if any(p.startswith((".", "_")) for p in rel.parts):
                continue
            target = cls.fixture / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
        for name in ["site_materials.py", "render_materials.py", "render_home.py", "render_davydov_v2.py",
                     "render_ai_analyst_hub.py", "render_shared_memory_hub.py", "check_class_collisions.py",
                     "render_site_header.py"]:
            target = cls.fixture / "scripts" / name
            target.parent.mkdir(exist_ok=True)
            shutil.copy2(ROOT / "scripts" / name, target)
        (cls.fixture / "assets").mkdir(exist_ok=True)
        for name in ["search-index.json", "home-practice.json"]:
            shutil.copy2(ROOT / "assets" / name, cls.fixture / "assets" / name)
        shutil.copytree(ROOT / "assets/dv2/svg", cls.fixture / "assets/dv2/svg")
        shutil.copy2(ROOT / "style.css", cls.fixture / "style.css")
        shutil.copytree(ROOT / "_partials", cls.fixture / "_partials")

    @classmethod
    def tearDownClass(cls):
        cls.base.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="davydov-negative-")
        self.root = Path(self.temp.name)
        shutil.copytree(self.fixture, self.root, dirs_exist_ok=True)

    def tearDown(self):
        self.temp.cleanup()

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, str(self.root / "scripts" / name), *args],
                              cwd=self.root, capture_output=True, text=True)

    def test_current_outputs_match_sources(self):
        for name in ["render_home.py", "render_materials.py", "render_davydov_v2.py"]:
            result = self.run_script(name, "--check")
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_handwritten_catalog_topic_is_detected_without_writing(self):
        page = self.root / "materials/index.html"
        self.assertIn('data-topic="ai"', page.read_text())
        page.write_text(page.read_text().replace('data-topic="ai"', 'data-topic="money"', 1))
        changed = page.read_bytes()
        self.assertNotEqual(self.run_script("render_materials.py", "--check").returncode, 0)
        self.assertEqual(page.read_bytes(), changed)
        self.assertEqual(self.run_script("render_materials.py").returncode, 0)
        self.assertEqual(self.run_script("render_materials.py", "--check").returncode, 0)

    def test_handwritten_workshop_entry_is_detected_without_writing(self):
        page = self.root / "materials/index.html"
        self.assertIn("Открыть AI-мастерскую →", page.read_text())
        page.write_text(page.read_text().replace("Открыть AI-мастерскую →", "Непроверенная копия", 1))
        changed = page.read_bytes()
        self.assertNotEqual(self.run_script("render_materials.py", "--check").returncode, 0)
        self.assertEqual(page.read_bytes(), changed)
        self.assertEqual(self.run_script("render_materials.py").returncode, 0)
        self.assertEqual(self.run_script("render_materials.py", "--check").returncode, 0)

    def test_missing_workshop_stops_generators_without_partial_output(self):
        (self.root / "ai-first/workshop/index.html").unlink()
        for script, output in [("render_home.py", "index.html"),
                               ("render_materials.py", "materials/index.html")]:
            page = self.root / output
            old = page.read_bytes()
            result = self.run_script(script)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("/ai-first/workshop/", result.stderr)
            self.assertEqual(page.read_bytes(), old)

    def test_missing_case_stops_both_generators_without_partial_output(self):
        (self.root / "cases/ub22/index.html").unlink()
        for script, output in [("render_home.py", "index.html"),
                               ("render_materials.py", "materials/index.html")]:
            page = self.root / output
            old = page.read_bytes()
            result = self.run_script(script)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("/cases/ub22/", result.stderr)
            self.assertEqual(page.read_bytes(), old)

    def test_independent_ai_article_does_not_need_a_series_number(self):
        url = "/workspace/articles/new-independent-post/"
        page = self.root / url.strip("/") / "index.html"
        page.parent.mkdir()
        page.write_text('<html><head><meta name="material-topic" content="ai">'
                        '<meta property="article:published_time" content="2026-10-27">'
                        '<meta name="description" content="Опубликованный самостоятельный разбор">'
                        '</head><body><h1>Новый AI-first разбор</h1></body></html>')
        index = self.root / "assets/search-index.json"
        entries = json.loads(index.read_text())
        entries.append({"type": "article", "url": url, "tags": ["AI-first"]})
        index.write_text(json.dumps(entries))
        result = self.run_script("render_materials.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f'href="{url}"', (self.root / "materials/index.html").read_text())
        self.assertEqual(self.run_script("render_home.py", "--check").returncode, 0)

    def test_independent_ai_dates_override_index_order_and_preserve_the_rest(self):
        page = self.root / "materials/index.html"
        def urls():
            return re.findall(r'<li class="dv-catalog-item".*?<a href="([^"]+)"',
                              page.read_text().split('id="topic-ai">', 1)[1].split("</details>", 1)[0], re.S)
        before = urls()
        index = self.root / "assets/search-index.json"
        entries = json.loads(index.read_text())
        fixtures = [("z-newer", "2099-02-01"), ("a-older", "2099-01-02T12:00:00+03:00")]
        for slug, date in fixtures:
            url = f"/workspace/articles/{slug}/"
            article = self.root / url.strip("/") / "index.html"
            article.parent.mkdir()
            article.write_text('<meta name="material-topic" content="ai">'
                               f'<meta property="article:published_time" content="{date}">'
                               '<meta name="description" content="Проверка порядка по дате">'
                               f'<h1>{slug}</h1>')
            entries.append({"type": "article", "url": url})
        # Индекс теперь начинается со старого текста, а его URL идёт первым
        # по алфавиту: ни один из этих порядков не должен победить дату.
        index.write_text(json.dumps(list(reversed(entries))))
        result = self.run_script("render_materials.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(urls()[:2], [f"/workspace/articles/{slug}/" for slug, _ in fixtures])
        self.assertEqual(urls()[2:], before)

    def test_missing_or_invalid_ai_date_stops_without_writing(self):
        article = self.root / "workspace/articles/company-brain/index.html"
        original = article.read_text()
        for value in [None, "2026-02-30", "not-a-date"]:
            with self.subTest(date=value):
                replacement = '' if value is None else f'<meta property="article:published_time" content="{value}">'
                article.write_text(re.sub(r'<meta property="article:published_time"[^>]+>',
                                          replacement, original))
                for script, output in [("render_materials.py", "materials/index.html"),
                                       ("render_home.py", "index.html")]:
                    page = self.root / output
                    before = page.read_bytes()
                    result = self.run_script(script)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("/workspace/articles/company-brain/", result.stderr)
                    self.assertEqual(page.read_bytes(), before)

    def test_frozen_research_does_not_reappear_from_search_metadata(self):
        url = "/workspace/articles/sgr-ab-decisions/"
        page = self.root / url.strip("/") / "index.html"
        page.write_text('<html><head><meta name="material-topic" content="ai"></head>'
                        '<body><h1>Замороженная статья</h1></body></html>')
        index = self.root / "assets/search-index.json"
        entries = json.loads(index.read_text())
        entries.append({"type": "article", "url": url, "tags": ["AI-first"]})
        index.write_text(json.dumps(entries))
        self.assertEqual(self.run_script("render_materials.py", "--check").returncode, 0)
        self.assertNotIn(f'href="{url}"', (self.root / "materials/index.html").read_text())

    def test_reading_routes_match_catalog_and_articles(self):
        source = (self.root / "materials/index.html").read_text()
        paths = re.findall(r'<li class="dv-catalog-item".*?<a href="([^"]+)"', source, re.S)
        self.assertNotIn("/cases/ub22/", paths)
        self.assertIn("/workspace/articles/honesty-probe-hint/", paths)
        self.assertIn('href="/workspace/articles/question-paths/"', source)
        self.assertNotIn("/workspace/articles/question-paths/", paths)
        routes = json.loads((self.root / "assets/home-practice.json").read_text())["projects"]
        for route in routes:
            for step in route["steps"]:
                self.assertIn(step["path"], paths)
                page = self.root / step["path"].strip("/") / "index.html"
                self.assertIn(f'href="{step["project"]}"', page.read_text())
        page.write_text(page.read_text().replace('class="reading-check"', 'class="changed"'))
        before = page.read_bytes()
        self.assertNotEqual(self.run_script("render_materials.py", "--check").returncode, 0)
        self.assertEqual(page.read_bytes(), before)

    def test_broken_evidence_target_prevents_all_writes(self):
        config = self.root / "assets/home-practice.json"
        routes = json.loads(config.read_text())
        routes["projects"][0]["steps"][0]["evidence"]["title"] = "Правка"
        routes["projects"][-1]["steps"][-1]["evidence"]["href"] = "#missing-proof"
        config.write_text(json.dumps(routes))
        first = self.root / routes["projects"][0]["steps"][0]["path"].strip("/") / "index.html"
        before = first.read_bytes()
        result = self.run_script("render_materials.py")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing-proof", result.stderr)
        self.assertEqual(first.read_bytes(), before)

    def test_invalid_project_url_does_not_publish(self):
        config = self.root / "assets/home-practice.json"
        data = json.loads(config.read_text())
        data["projects"][0]["url"] = "javascript:alert(1)"
        config.write_text(json.dumps(data))
        page = self.root / "index.html"
        old = page.read_bytes()
        self.assertNotEqual(self.run_script("render_home.py").returncode, 0)
        self.assertEqual(page.read_bytes(), old)

    def test_collision_checker_recognizes_versioned_stylesheet(self):
        # Остальные страницы fixture не имеют собственных стилей этого класса.
        (self.root / "style.css").write_text(".collision_probe{font-size:40px}")
        (self.root / "collision-probe.html").write_text(
            '<link rel="stylesheet" href="/style.css?v=test">'
            '<style>.collision_probe{margin:0}</style><p class="collision_probe">Текст</p>')
        result = self.run_script("check_class_collisions.py")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("collision_probe", result.stderr)

    def test_stylesheet_change_invalidates_shared_url(self):
        pages = [self.root / path for path in ("index.html", "materials/index.html")]
        href = re.compile(r'href="(/style\.css\?v=[^"]+)"')
        old = href.search(pages[0].read_text())[1]
        with (self.root / "style.css").open("a") as css:
            css.write("\n/* cache probe */\n")
        result = self.run_script("render_site_header.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        versions = {href.search(page.read_text())[1] for page in pages}
        self.assertEqual(len(versions), 1)
        self.assertNotIn(old, versions)

    def test_contacts_stay_on_inner_pages_and_do_not_repeat_on_home(self):
        result = self.run_script("render_site_header.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name, expected in [("index.html", 0), ("materials/index.html", 1),
                               ("workspace/articles/task-brief/index.html", 1)]:
            footer = (self.root / name).read_text().split('<!-- footer:start -->')[1]
            footer = footer.split('<!-- footer:end -->')[0]
            for url in ["https://t.me/Datalake", "https://www.linkedin.com/in/alexanderdavydow/"]:
                self.assertEqual(footer.count(f'href="{url}"'), expected, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
