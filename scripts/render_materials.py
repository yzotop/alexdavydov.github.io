#!/usr/bin/env python3
"""Собрать тематические полки каталога. --check проверяет без записи."""
import argparse
import html
import re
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


def evidence_block(step):
    """Keep the diagram readable without scripts and the labels selectable."""
    e = {key: html.escape(value) for key, value in step["evidence"].items()}
    for key in ("source", "first", "second", "observation", "finding", "action"):
        e[key] = re.sub(r"(?<=\d) (?=\d|₽)", " ", e[key])
    return f"""<div class="dv-proof" id="evidence">
  <div class="dv-proof-kind">{e['kind']}</div>
  <div class="dv-proof-title" role="heading" aria-level="2">{e['title']}</div>
  <div class="dv-proof-source">{e['source']}</div>
  <svg class="dv-proof-fork" aria-hidden="true" viewBox="0 0 320 54" fill="none">
    <g stroke="#575955" stroke-linejoin="round">
      <path d="M160 21v5l-80 15v10m80-25 80 15v10"/>
      <path d="M148 7l12-6 12 6v12l-12 6-12-6Z" fill="#fff"/>
      <path d="M148 7l12 6 12-6-12-6Z" fill="#E63946"/>
      <path d="M160 13v12l12-6V7Z" fill="#e4e5e2"/>
      <path d="M75 48l5 5 5-5m150 0 5 5 5-5"/>
    </g>
  </svg>
  <div class="dv-proof-pair">
    <div>{e['left']}<b>{e['first']}</b></div>
    <div>{e['right']}<b>{e['second']}</b></div>
  </div>
  <div class="dv-proof-note">{e['observation']}</div>
  <details class="dv-proof-detail"><summary>{e['question']}</summary>
    <div class="dv-proof-note">{e['finding']}</div>
    <div class="dv-proof-note">{e['action']}</div>
    <a href="{e['href']}">Перейти к разбору →</a>
  </details>
</div>"""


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
            href = step["evidence"]["href"]
            if href.startswith("#"):
                if old.count(f'id="{href[1:]}"') != 1:
                    raise ValueError(f"Не найден уникальный якорь {href} в {path}")
            elif not (href.startswith("/") and not href.startswith("//") and ".." not in href
                      and href.endswith(".html") and (ROOT / href[1:]).is_file()):
                raise ValueError(f"Неверная ссылка на разбор: {href}")
            new = replace_block(old, "evidence", evidence_block(step))
            yield path, old, replace_block(new, "reading", block)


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
    print(f"Каталог · {len(rows)} материалов, {len(outputs)-1} разборов")
    return 0


if __name__ == "__main__":
    sys.exit(main())
