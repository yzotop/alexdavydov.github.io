"""Render the Lines entry pages using published material and shared site parts."""
from __future__ import annotations

import argparse
from hashlib import sha256
from html import escape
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
PRACTICE = (
    ("practice-renewals", "Три продления, три разные суммы",
     "Как сверка с эталоном помогла найти ошибку в составе платежей."),
    ("practice-interval", "Интервал включает ноль. Что можно утверждать?",
     "Как проверить вывод аналитика, если расчёт верен, а рекомендация спорная."),
)
PAGES = {
    'analyst-2027': ('/analyst-2027/', 'К вебинару 13 января', 'К вебинару Karpov Courses 13 января 2027 в 19:00 МСК. Саша Давыдов и Саша Манаенков: роль аналитика, делегирование ИИ, выбор проекта и навыки.'),
    'about': ('/about/', 'Обо мне', 'Опыт Саши Давыдова в аналитике, разработке AI-систем и обучении команд.'),
    'case-metrics': ('/projects/trusted-metrics/', 'Trusted Metrics Copilot', 'В исходном отчёте 3 019 заказов. В ответе ИИ указаны число заказов, сумма продаж и средний чек. Проверим, что произойдёт, если подменить только сумму.'),
    'case-office': ('/projects/office/', 'Аналитический офис', 'Как меняется рекомендация после пересчёта возвратов в 24 магазинах. Проверьте три вывода по двум версиям отчёта.'),
    'case-recovery': ('/projects/sourcewatch/', 'SourceWatch', 'Вакансия появилась в выдаче. Затем пришли повторная запись и неполный список вакансий. Неполный список не доказывает, что вакансию сняли. Изменится ли результат, если поменять эти два события местами?'),
    'case-retrieval': ('/projects/metric-knowledge/', 'Metric Knowledge MCP', 'Продакт спрашивает, кто утвердил квартальную цель по дневной аудитории. Поиск находит документ с определением DAU. Формула в нём есть, имени ответственного нет.'),
    'case-review': ('/projects/experiment-reviewer/', 'Experiment Reviewer', 'В записке по A/B-тесту пять утверждений. За первую неделю известен прирост выручки на пользователя. А что с дневной аудиторией?'),
    'companies': ('/companies/', 'Для компаний', 'Рабочая сессия для команд аналитики. Разберём отчёт, A/B-тест или поиск по базе знаний.'),
    'projects': ('/projects/', 'Проекты', 'Аналитический офис и четыре инженерных проекта Саши Давыдова.'),
    'research': ('/research/', 'Исследования', 'Исследования AI-аналитиков, расчёта метрик и интерпретации A/B-тестов.'),
    'study-asos': ('/research/asos/', 'Сколько побед на слайде — 24 или 16?', 'В учебном отчёте по открытым данным ASOS вариант значимо опередил контроль в 24 из 99 сравнений. Я попросил агента восстановить расчёт и показать, где меняется вывод.'),
    'study-check': ('/research/average-check/', 'Стоит ли искать причину падения среднего чека?', 'Средний чек известных клиентов оказался ниже 360 ₽. По моему правилу пора искать причину падения. SQL выполнился без ошибок, а три повтора дали одно число. Я проверил, чьи возвраты попали в расчёт.'),
    'study-paths': ('/research/question-paths/', '105 прогонов, 20 совпадений. Где ошибся ИИ?', 'Я задал 35 вопросов по три раза на синтетических данных. Для 29 вопросов заранее написал эталонные запросы. У остальных шести единственного верного ответа нет.'),
    **{slug: (f"/research/{slug}/", title, description) for slug, title, description in PRACTICE},
}


def styles():
    return "\n  ".join(
        f'<link rel="stylesheet" href="{ASSETS}{file}.css">'
        for file in ("tokens", "components", "motion", "site", "about", "case", "study", "company")
    ) + f'\n  <script defer src="{ASSETS}motion.js"></script>\n  <script defer src="{ASSETS}research.js"></script>\n  <script defer src="{ASSETS}scenarios.js"></script>\n  <script defer src="{ASSETS}company.js"></script>'


def graphic(name, instance):
    svg = (ROOT / f"assets/dv2/svg/{name}.svg").read_text().strip()
    for identifier in re.findall(r' id="([^"]+)"', svg):
        new = f"{instance}-{identifier}"
        svg = svg.replace(f'id="{identifier}"', f'id="{new}"')
        svg = svg.replace(f'#{identifier}"', f'#{new}"').replace(f"#{identifier})", f"#{new})")
    return svg


def project_cards(instance, english=False):
    template = (PARTS / "card.html.tmpl").read_text().strip()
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


def practice_rows(heading):
    return "\n".join(
        f'''<a class="dv-row" data-topic="practice" href="/research/{slug}/">
  <span class="dv-label">Разбор решения</span>
  <div><{heading}>{escape(title)}</{heading}><p>{escape(description)}</p></div>
  <span aria-hidden="true">→</span>
</a>'''
        for slug, title, description in PRACTICE
    )


def fragment(name):
    content = (PARTS / f"{name}.html").read_text().strip()
    if name in {"home", "research"}:
        content = content.replace("{{practice_rows}}", practice_rows("h3" if name == "home" else "h2"))
    return re.sub(r"{{(\w+)}}", lambda m: graphic(m[1], name), content)


def home_block():
    return fragment("home")


def hub_page(url, title, description, content):
    page = Template((PARTS / "page.html.tmpl").read_text()).substitute(
        url=url, title=escape(title), description=escape(description), content=content, styles=styles(),
        stylesheet_version=sha256((ROOT / "style.css").read_bytes()).hexdigest()[:12],
        header=current((ROOT / "_partials/site-header.html").read_text().strip(), url),
        footer=(ROOT / "_partials/site-footer.html").read_text().strip(),
    )
    return page


def outputs():
    pages = {ROOT / url.strip("/") / "index.html": hub_page(url, title, desc, fragment(key))
             for key, (url, title, desc) in PAGES.items()}
    english = ROOT / "engineering/index.html"
    pages[english] = replace_block(english.read_text(), "dv2:projects", project_cards("english", english=True))
    return pages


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
