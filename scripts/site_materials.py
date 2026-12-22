"""Общие данные каталога и карточек главной, без записи файлов."""
from __future__ import annotations

import html
import json
import re
from datetime import datetime
from pathlib import Path

from render_ai_analyst_hub import collect, collect_base, field

ROOT = Path(__file__).resolve().parent.parent
TOPICS = {"ai": "AI-first аналитика", "ab": "Эксперименты",
          "money": "Монетизация", "everywhere": "Аналитика везде"}
WORKSHOP_MATERIALS = (
    {
        "url": "/ai-first/workshop/sasha/",
        "title": "Саша — AI-система для аналитики розницы",
        "blurb": "Проект Мастерской. Агент готовит отчёт по продажам. На примере магазина №20 видно, как проверяли его вывод.",
        "topic": "ai",
        "format": "Проект",
    },
    {
        "url": "/ai-first/workshop/inventory/",
        "title": "Запасы. Заказ поставщику",
        "blurb": "Проект Мастерской. Слепая закупка показывает, как проверить бюджет заказа, составленного агентом.",
        "topic": "ai",
        "format": "Проект",
    },
    {
        "url": "/ai-first/workshop/inventory/comparison/",
        "title": "Запасы. Один заказ, две модели",
        "blurb": "Сравнение Qwen и Astra. Одна закупка, два ответа на уточнение приоритета и независимая сверка бюджета.",
        "topic": "ai",
        "format": "Разбор",
    },
    {
        "url": "/ai-first/workshop/projects/cookie-cats/",
        "title": "Cookie Cats. От A/B-теста до решения о релизе",
        "blurb": "Один A/B-тест и две записки агентов: по удержанию и выручке. Выберите, что ответить команде, и сравните с решением автора.",
        "topic": "ai",
        "format": "Практикум",
    },
    {
        "url": "/ai-first/workshop/projects/upworthy/",
        "title": "Проверка выводов A/B-тестов перед встречей",
        "blurb": "Как агент исправил цифру для слайда по данным ASOS и зачем ему дали второй набор тестов Upworthy.",
        "topic": "ai",
        "format": "Разбор",
    },
    {
        "url": "/ai-first/workshop/projects/ab-atlas/",
        "title": "Атлас A/B-тестов",
        "blurb": "Подберите эксперимент по задаче пользователя или изменению в продукте. В карточке — результат, расчёт и ограничения первоисточника.",
        "topic": "ab",
        "format": "Проект",
    },
    {
        "url": "/ai-first/workshop/book/",
        "title": "Как строят AI-системы",
        "blurb": "18 историй из практики Рината Абдуллина и сообщества „LLM под капотом“.",
        "topic": "ai",
        "format": "Книга",
    },
)
# Датированные справочники и замороженные исследования сохраняют свои URL,
# но не попадают в витрину. Включение обратно — редакционное решение.
NOT_PROMOTED = {
    "/workspace/articles/analytics-community-map/", "/workspace/articles/tools-map/",
    "/workspace/articles/ab-traps-factory/", "/workspace/articles/ai-evals-production/",
    "/workspace/articles/llm-decisions-two-metrics/",
    "/workspace/articles/sgr-ab-decisions/",
}


# Страницы остаются доступными по прежним адресам.
ARCHIVE_ONLY = {
    "/cases/black-tea/",
    "/cases/industriya/",
    "/cases/lego-octan/",
    "/cases/macbook-market/",
    "/cases/nikifilini/",
    "/cases/telenok/",
    "/cases/ub22/",
    "/workspace/articles/company-brain/",
    "/workspace/articles/devyat-noyabrey/",
    "/workspace/articles/triton-one-cyprus/",
}

# Ссылки из тематических подборок вместо отдельных карточек.
SUPPLEMENTS = {
    "/ai-first/workshop/recipes/accepting-agent-work/": ("workshop", "Рецепты приёмки"),
    "/ai-first/workshop/sasha/": ("workshop", "Розничный прототип"),
    "/workspace/articles/ab-test-lies/": ("ab", "Ошибки A/B-тестов"),
    "/workspace/articles/ai-first-preparation/": ("ai", "Подготовка аналитики"),
    "/workspace/articles/knowledge-across-ai-systems/": ("memory", "Знания между системами"),
    "/workspace/articles/knowledge-for-ai-analysts/": ("memory", "Знания компании"),
    "/workspace/articles/question-paths/": ("ai", "Проверка вопросов · методика"),
}


def validate_url(url: str) -> None:
    if not url.startswith("/") or url.startswith("//") or ".." in url.split("/"):
        raise ValueError(f"Недопустимый внутренний адрес: {url}")
    page = ROOT / url.strip("/") / "index.html"
    if not page.is_file() or re.search(r'http-equiv=["\']refresh', page.read_text(), re.I):
        raise ValueError(f"Материал отсутствует или стал заглушкой: {url}")


def cases() -> list[dict]:
    source = (ROOT / "cases/index.html").read_text(encoding="utf-8")
    out = []
    for block in re.findall(r'<div class="case">(.*?)\n    </div>\n', source, re.S):
        link = re.search(r'<a href="(/cases/([^/\"]+)/)" class="case-link">([^<]+)</a>', block)
        text = re.search(r"<p>(.*?)</p>", block, re.S)
        if not link or not text:
            raise ValueError("Не удалось прочитать карточку /cases/ целиком")
        url, slug, title = link.groups()
        validate_url(url)
        out.append({"url": url, "slug": slug, "title": html.unescape(title),
                    "blurb": html.unescape(re.sub(r"<[^>]+>", "", text.group(1))),
                    "topic": "ab" if slug == "llm-ab-case" else "everywhere",
                    "format": "Разбор"})
    if not out:
        raise ValueError("На /cases/ не найдены карточки")
    return out


def materials() -> list[dict]:
    series = collect()
    out = [{**a, "topic": "ai", "format": "Серия «AI-аналитик»"} for a in series]
    out += [{**a, "topic": "money" if a["rubric"] == "Монетизация" else "ab",
             "format": "Статья"} for a in collect_base()]
    out += cases()
    # Новый самостоятельный AI-first текст не обязан быть частью прежней серии.
    # В его HTML указываются material-topic и description, запись — в поиске.
    known = {a["url"] for a in out}
    independent = []
    for entry in json.loads((ROOT / "assets/search-index.json").read_text()):
        url = entry["url"]
        if entry.get("type") != "article" or url in known or url in NOT_PROMOTED:
            continue
        validate_url(url)
        source = (ROOT / url.strip("/") / "index.html").read_text()
        topic = re.search(r'<meta name="material-topic" content="([^"]+)"', source)
        if not topic:
            continue
        if topic[1] not in TOPICS:
            raise ValueError(f"Неизвестная тема у {url}: {topic[1]}")
        article = {"url": url, "topic": topic[1], "format": "Статья",
                   "title": field(source, r"<h1[^>]*>([^<]+)</h1>", "заголовок", url),
                   "blurb": field(source, r'<meta name="description" content="([^"]+)"', "description", url)}
        if topic[1] == "ai":
            published = field(source, r'property="article:published_time" content="([^"]+)"',
                              "дата публикации", url)
            try:
                article["published_date"] = datetime.fromisoformat(published.replace("Z", "+00:00")).date()
            except ValueError as exc:
                raise ValueError(f"Некорректная дата публикации у {url}: {published}") from exc
        independent.append(article)
    # Самостоятельные AI-first тексты — выше серии. Сравниваем календарные
    # даты публикаций: у части статей время не известно и не добавляется.
    # При одинаковой дате URL даёт устойчивый порядок независимо от индекса.
    ai = sorted((a for a in independent if a["topic"] == "ai"),
                key=lambda a: (-a["published_date"].toordinal(), a["url"]))
    out = ai + list(WORKSHOP_MATERIALS) + out + [a for a in independent if a["topic"] != "ai"]
    urls = [a["url"] for a in out]
    if len(set(urls)) != len(urls):
        raise ValueError("Один материал повторяется в каталоге")
    for a in out:
        validate_url(a["url"])
        if a["url"] in NOT_PROMOTED:
            raise ValueError(f"Скрытый материал попал в каталог: {a['url']}")
    if missing := SUPPLEMENTS.keys() - set(urls):
        raise ValueError(f"Дополнительные материалы отсутствуют: {sorted(missing)}")
    return [a for a in out if a["url"] not in ARCHIVE_ONLY and a["url"] not in SUPPLEMENTS]


def catalog_item(a: dict) -> str:
    e = html.escape
    return (f'        <li class="dv-catalog-item" data-topic="{a["topic"]}">\n'
            f'          <a href="{e(a["url"], quote=True)}">\n'
            f'            <div class="dv-material-copy"><h4>{e(a["title"])}</h4>\n'
            f'              <p>{e(a["blurb"])}</p></div>\n'
            f'            <span class="dv-material-meta">{e(TOPICS[a["topic"]])}</span>\n'
            f'            <span class="dv-material-arrow" aria-hidden="true">↗</span>\n'
            f'          </a>\n        </li>')


def replace_block(source: str, name: str, value: str) -> str:
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError(f"Нужна одна пара маркеров {name}")
    i, j = source.index(start) + len(start), source.index(end)
    if i > j:
        raise ValueError(f"Неверный порядок маркеров {name}")
    return source[:i] + "\n" + value + "\n" + source[j:]


def reading_routes(rows):
    known = {row["url"] for row in rows}
    seen = set()
    routes = json.loads((ROOT / "assets/home-practice.json").read_text())["projects"]
    for route in routes:
        validate_url(route["url"])
        steps = route["steps"]
        if not steps or route["url"] != steps[0]["path"]:
            raise ValueError("Начало маршрута расходится с первым шагом")
        for step in steps:
            url = step["path"]
            if url not in known or url in seen:
                raise ValueError(f"Материал отсутствует в каталоге или повторяется: {url}")
            seen.add(url)
            validate_url(step["project"])
    return routes
