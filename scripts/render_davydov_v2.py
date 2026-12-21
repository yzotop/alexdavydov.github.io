"""Render the Lines entry pages using published material and shared site parts."""
from __future__ import annotations

import argparse
from hashlib import sha256
from html import escape, unescape
import re
from string import Template

from render_site_header import current
from site_materials import ROOT, replace_block, validate_url


ASSETS = "/assets/dv2/"
PARTS = ROOT / "_partials/dv2"
PROJECTS = (
    ("metrics", "trusted-metrics", "Trusted Metrics Copilot", "Сверка расчётов",
     "Change one sales figure and see why the reviewer blocks an otherwise valid AI answer.",
     "Python · dbt · DuckDB · Qwen"),
    ("review", "experiment-reviewer", "Experiment Reviewer", "Проверка A/B-теста",
     "Check five claims in an A/B test memo. Change the evidence and see when a rollout still needs to wait.",
     "Python · A/B testing · Evaluation"),
    ("retrieval", "metric-knowledge", "Metric Knowledge MCP", "Поиск определений метрик",
     "Compare four search strategies and find out when an exact quote answers the wrong question.",
     "MCP · SQLite FTS5 · Python"),
    ("recovery", "sourcewatch", "SourceWatch", "Восстановление истории событий",
     "Swap two deliveries and choose a safe place to restart when saved state hides a change in order.",
     "Python · JSON Schema · SHA-256"),
)
RESEARCH = (
    ("experiments", "https://github.com/yzotop/ab-factory-demo/blob/9bc061a1c676453ef7c5d83d404ac42d0b6161da/README.md#reproduce-the-result"),
    ("verification", "/ai-first/workshop/tournament/"),
    ("verification", "/ai-first/workshop/inventory/comparison/"),
    ("experiments", "/ai-first/workshop/projects/upworthy/"),
    ("architecture", "/workspace/articles/harness-by-type/"),
    ("architecture", "/workspace/articles/question-paths/"),
    ("architecture", "/workspace/articles/metrics-layer/"),
    ("verification", "/workspace/articles/quiet-wrong-answers/"),
    ("experiments", "/cases/llm-ab-case/"),
)
TOPICS = {"architecture": "Архитектура", "verification": "Проверка ИИ", "experiments": "Эксперименты"}


def styles():
    return "\n  ".join(
        f'<link rel="stylesheet" href="{ASSETS}{file}.css">'
        for file in ("tokens", "components", "motion", "site")
    ) + f'\n  <script defer src="{ASSETS}motion.js"></script>\n  <script defer src="{ASSETS}research.js"></script>'


def graphic(name, instance):
    svg = (ROOT / f"assets/dv2/svg/{name}.svg").read_text().strip()
    for identifier in re.findall(r' id="([^"]+)"', svg):
        new = f"{instance}-{identifier}"
        svg = svg.replace(f'id="{identifier}"', f'id="{new}"')
        svg = svg.replace(f'#{identifier}"', f'#{new}"').replace(f"#{identifier})", f"#{new})")
    return svg


def project_cards(instance, english=False):
    template = (PARTS / "card.html").read_text().strip()
    result = []
    for art, slug, title, label, description, stack in PROJECTS:
        destination = f"/engineering/{slug}/"
        validate_url(destination)
        if not english and slug == "trusted-metrics":
            destination += "#definitions"
        fields = {
            "href": escape(destination),
            "label": escape(stack if english else label),
            "title": escape(title),
            "question": escape(description) if english else "",
            "graphic": graphic(art, f"{instance}-{art}"),
        }
        card = re.sub(r"{{(\w+)}}", lambda match: fields[match[1]], template)
        if instance == "home" and slug == "trusted-metrics":
            card = card.replace('<h3 lang="en">', '<h3 id="metric-study-title" lang="en">', 1)
        result.append(card.replace("  <p></p>\n", ""))
    return "\n".join(result)


def office_feature():
    return f'''<section class="dv-feature dv-office dv-interact" id="office-entry" aria-labelledby="office-entry-title">
  <div class="dv-figure">{graphic("office", "office-entry")}</div>
  <div>
    <span class="dv-label">Аналитический офис</span>
    <h2 id="office-entry-title">Кого проверить первым?</h2>
    <p>Команда уже проверила магазин №16. Когда пришли новые данные, Офис пересчитал рейтинг и сохранил результат проверки.</p>
    <p class="dv-caption">24 магазина · Синтетические данные</p>
    <a class="dv-button" id="open-office" href="/office/#tour">Экскурсия за 90 секунд <span aria-hidden="true">→</span></a>
  </div>
</section>'''


def title_and_description(url):
    validate_url(url)
    document = (ROOT / url.strip("/") / "index.html").read_text()
    title = re.search(r"<title>(.*?)</title>", document, re.S)[1]
    title = re.split(r"\s+[—·|]\s+(?:Саша Давыдов|davydov\.my)\b", title, maxsplit=1)[0]
    description = re.search(r'<meta name="description" content="([^"]*)"', document)
    return unescape(title.strip()), unescape(description[1]) if description else ""


def research_rows(limit=None):
    rows = []
    for topic, url in RESEARCH[:limit]:
        if url.startswith("/"):
            title, description = title_and_description(url)
        else:
            title, description = "AB Factory · Case 025", "Сравнение правила запуска с эталонным решением."
        rows.append(f'''<a class="dv-row" data-topic="{topic}" href="{escape(url)}">
  <span class="dv-label">{TOPICS[topic]}</span>
  <div><h3>{escape(title)}</h3><p>{escape(description)}</p></div>
  <span aria-hidden="true">→</span>
</a>''')
    return "\n".join(rows)


def home_block():
    return f'''<div class="dv">
  <div class="dv-wrap">
    <section class="dv-hero" aria-labelledby="name">
      <div><span class="dv-label dv-role" lang="en">Applied AI Engineer · Analytics Systems</span>
      <h1 id="name">Саша Давыдов</h1>
      <div class="dv-actions"><a class="dv-link" href="/projects/">Мои проекты →</a>
      <a class="dv-link" href="/engineering/" lang="en">Engineering portfolio →</a></div></div>
      <p>Строю системы, которые проверяют выводы ИИ по данным и показывают, когда решение нужно пересмотреть.</p>
    </section>
    {office_feature()}
    <section class="dv-section" id="projects" aria-labelledby="engineering-title">
      <div class="dv-heading"><h2 id="engineering-title">Инженерные проекты</h2><a class="dv-link" href="/projects/">Все проекты →</a></div>
      <div class="dv-grid">{project_cards("home")}</div>
    </section>
    <section class="dv-section" id="research" aria-labelledby="research-title">
      <div class="dv-heading"><h2 id="research-title">Исследования</h2><a class="dv-link" href="/research/">Все исследования →</a></div>
      <div class="dv-rows">{research_rows(3)}</div>
    </section>
    <section class="dv-section dv-company" aria-labelledby="company-title">
      <div><h2 id="company-title">Для компаний</h2>
      <p>Помогаю командам перевести аналитику на AI-first: разобрать бэклог, записать решения, которые живут в головах, и выстроить проверку, чтобы работе агента можно было доверять.</p></div>
      <a class="dv-button" href="/companies/">Посмотреть форматы работы <span aria-hidden="true">→</span></a>
    </section>
  </div>
</div>'''


def hub_page(url, title, description, content):
    return Template((PARTS / "page.html").read_text()).substitute(
        url=url, title=escape(title), description=escape(description), content=content, styles=styles(),
        stylesheet_version=sha256((ROOT / "style.css").read_bytes()).hexdigest()[:12],
        header=current((ROOT / "_partials/site-header.html").read_text().strip(), url),
        footer=(ROOT / "_partials/site-footer.html").read_text().strip(),
    )


def outputs():
    projects = f'''<header class="dv-page-head"><a class="dv-link" href="/">← Главная</a><h1>Проекты</h1>
    <p>Аналитический офис и инженерные инструменты</p></header>
    {office_feature()}
    <p class="dv-actions dv-route-links">
      <a class="dv-link" href="/office/#welcome">Знакомство с Офисом</a>
      <a class="dv-link" href="/office/#investigate">Начать расследование</a>
      <a class="dv-link" href="/office/#engineering">Как я это построил</a>
      <a class="dv-link" href="/office/overview/">Выпуски и разборы</a>
    </p>
    <section class="dv-section" aria-labelledby="tools-title">
      <div class="dv-heading"><h2 id="tools-title">Инженерные проекты</h2><a class="dv-link" href="/engineering/" lang="en">Engineering portfolio →</a></div>
      <div class="dv-grid">{project_cards("projects")}</div>
    </section>'''
    topics = {"all": "Все", **TOPICS}
    controls = "\n".join(
        f'<button type="button" data-filter="{key}" aria-pressed="{str(key == "all").lower()}">{label}</button>'
        for key, label in topics.items()
    )
    research = f'''<header class="dv-page-head"><a class="dv-link" href="/">← Главная</a><h1>Исследования</h1>
      <a class="dv-link" href="/materials/">Все материалы сайта →</a></header>
    <section class="dv-section dv-research" data-research aria-label="Разборы">
      <div class="dv-actions dv-filters" role="group" aria-label="Фильтр по теме" hidden>{controls}</div>
      <div class="dv-rows">{research_rows()}</div>
    </section>'''
    english = ROOT / "engineering/index.html"
    return {
        ROOT / "projects/index.html": hub_page("/projects/", "Проекты", "Аналитический офис и инженерные инструменты Саши Давыдова.", projects),
        ROOT / "research/index.html": hub_page("/research/", "Исследования", "Разборы по архитектуре аналитики, проверке ИИ и экспериментам.", research),
        english: replace_block(english.read_text(), "dv2:projects", project_cards("english", english=True)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    pages = outputs()
    stale = [path for path, content in pages.items() if not path.exists() or path.read_text() != content]
    if args.check:
        for path in stale:
            print(f"Требуется пересборка: {path.relative_to(ROOT)}")
        return bool(stale)
    for path in stale:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(pages[path])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
