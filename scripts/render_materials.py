#!/usr/bin/env python3
"""Собрать тематические полки каталога. --check проверяет без записи."""
import argparse
import html
import sys

from render_shared_memory_hub import READING_ORDER
from site_materials import ROOT, SUPPLEMENTS, reading_routes, TOPICS, catalog_item, materials, replace_block, validate_url


SHELVES = {
    "workshop": ("Проекты и практика", "Заказ поставщику, эксперименты и книга о разработке AI-систем.",
                 "/ai-first/workshop/", "Открыть AI-мастерскую →"),
    "ai": ("AI в работе аналитика", "Постановка задачи, контекст, метрики и приёмка результата.",
           "/ai-analyst/", "Читать серию «AI-аналитик» →"),
    "memory": ("Общая память агентов", "Разборы экспериментов Рината Абдуллина и сообщества BitGN.",
               "/shared-memory/", "Читать подборку по порядку →"),
    "ab": (TOPICS["ab"], "Дизайн A/B-тестов, ошибки и интерпретация результатов.", "", ""),
    "money": (TOPICS["money"], "Доход продукта, рекламные аукционы и экономика решений.", "", ""),
    "everywhere": (TOPICS["everywhere"], "Как рассчитать средний чек кофейни.", "", ""),
}


def shelf_key(row):
    if row["url"].startswith("/ai-first/workshop/"):
        return "workshop"
    if row["url"] in READING_ORDER:
        return "memory"
    return row["topic"]


def grouped_items(rows):
    shelves = {key: [] for key in SHELVES}
    for row in rows:
        shelves[shelf_key(row)].append(row)

    blocks = []
    for key, (title, description, url, label) in SHELVES.items():
        entries = shelves[key]
        if not entries:
            continue
        link = ""
        if url:
            validate_url(url)
            link = f'<p class="shelf-link"><a href="{url}">{html.escape(label)}</a></p>'
        related = [f'<a href="{path}">{html.escape(name)}</a>'
                   for path, (group, name) in SUPPLEMENTS.items() if group == key]
        if related:
            link += '<p class="shelf-link" data-related>' + ' · '.join(related) + '</p>'
        if key == "workshop":
            entries.sort(key=lambda entry: entry["format"] == "Статья")
        if key == "memory":
            entries.sort(key=lambda entry: READING_ORDER.index(entry["url"]))
        items = "\n".join(catalog_item(entry) for entry in entries)
        topic = entries[0]["topic"]
        blocks.append(
            f'<details class="material-shelf" data-catalog-topic="{topic}" id="topic-{key}">\n'
            f'  <summary><strong>{html.escape(title)}</strong><span>{html.escape(description)}</span></summary>\n'
            f'{link}\n  <ul class="dv-catalog-list">\n{items}\n  </ul>\n</details>')
    return "\n".join(blocks)


def route_blocks(routes):
    blocks = []
    for i, route in enumerate(routes, 1):
        links = "".join(f'<li><a href="{step["path"]}">{html.escape(step["label"])}</a></li>'
                        for step in route["steps"])
        blocks.append(f'<div id="{html.escape(route["id"])}"><small>0{i}</small>'
                      f'<h2>{html.escape(route["title"])}</h2><ol>{links}</ol></div>')
    return '<div class="reading-grid">' + "\n".join(blocks) + '</div>'


def reading_pages(routes):
    for route in routes:
        steps = route["steps"]
        for i, step in enumerate(steps):
            following = (f'<a href="{steps[i+1]["path"]}">Дальше · {html.escape(steps[i+1]["label"])} →</a>'
                         if i + 1 < len(steps) else '<a href="/materials/">Другие темы →</a>')
            block = (f'<aside class="reading-check" aria-label="Самопроверка">\n'
                     f'  <a href="/materials/#{html.escape(route["id"])}">{html.escape(route["title"])}</a>'
                     f' · {i+1} из {len(steps)}\n'
                     f'  <p>{html.escape(step["check"])}</p>\n'
                     f'  <div><a href="{step["project"]}">{html.escape(step["target"])}</a>{following}</div>\n'
                     '</aside>')
            path = ROOT / step["path"].strip("/") / "index.html"
            old = path.read_text()
            yield path, old, replace_block(old, "reading", block)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        rows = materials()
        page = ROOT / "materials/index.html"
        old = page.read_text()
        new = replace_block(old, "catalog", grouped_items(rows))
        routes = reading_routes(rows)
        new = replace_block(new, "routes", route_blocks(routes))
        outputs = [(page, old, new), *reading_pages(routes)]
    except (KeyError, ValueError, OSError) as exc:
        print(f"ОСТАНОВ: {exc}. Ничего не записано.", file=sys.stderr)
        return 1
    for path, before, after in outputs:
        if before == after:
            continue
        if args.check:
            print(f"Страница расходится с источниками: {path}", file=sys.stderr)
            return 1
        path.write_text(after)
    print(f"  /materials/: {len(rows)} материалов; " + ("без изменений" if old == new else "обновлён"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
