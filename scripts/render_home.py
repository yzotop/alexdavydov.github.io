#!/usr/bin/env python3
"""Избранное и кейсы — из материалов; проекты — из JSON.

Постоянное представление правится в HTML. --check не пишет файлы.
"""
from __future__ import annotations

import argparse
import html
import json
import sys

from site_materials import ROOT, cases, materials, replace_block, validate_url
from render_davydov_v2 import home_block

SELECTED = [
    ("/workspace/articles/how-agent-sees-decisions/", "Контекст и решения",
     "Где записанное правило теряется по дороге к модели."),
    ("/workspace/articles/harness-by-type/", "Подготовка и приёмка",
     "Почему способ проверки зависит от результата задачи."),
    ("/workspace/articles/two-sided-interference/", "Эксперименты",
     "Что меняется, когда тест и контроль влияют друг на друга."),
    ("/workspace/articles/pctr-calibration/", "Монетизация",
     "Почему качество модели нужно связывать с экономикой продукта."),
]
HOME_CASES = [("ub22", "Кроссовки"), ("menu-check", "Кофейня")]


def selected_block() -> str:
    by_url = {a["url"]: a for a in materials()}
    rows = []
    for url, label, why in SELECTED:
        if url not in by_url:
            raise ValueError(f"Избранного материала нет в каталоге: {url}")
        a = by_url[url]
        rows.append(f'        <a class="dv-work-card" href="{url}">\n'
                    f'          <span class="dv-work-label">{html.escape(label)}</span>\n'
                    f'          <h3>{html.escape(a["title"])}</h3>\n'
                    f'          <p>{html.escape(why)}</p>\n'
                    '          <span class="dv-read">Читать разбор <span aria-hidden="true">↗</span></span>\n'
                    '        </a>')
    return "\n".join(rows)


def curiosity_block() -> str:
    found = {a["slug"]: a for a in cases()}
    rows = []
    for slug, label in HOME_CASES:
        if slug not in found:
            raise ValueError(f"Кейса из HOME_CASES нет на /cases/: {slug}")
        a = found[slug]
        rows.append(f'        <a href="{a["url"]}"><span>{label}</span>'
                    f'<strong>{html.escape(a["title"])}</strong><span class="dv-arrow">↗</span></a>')
    rows.append('        <a href="https://null.davydov.my/"><span>∅ Сад</span>'
                '<strong>Математические объекты и рассуждения</strong><span class="dv-arrow">↗</span></a>')
    return "\n".join(rows)


def projects_block() -> str:
    validate_url("/ai-first/workshop/")
    data = json.loads((ROOT / "assets/home-practice.json").read_text())
    cards = []
    for project in data["projects"]:
        url = project["url"]
        validate_url(url)
        cards.append('        <a class="dv-work-card" href="'+html.escape(url, quote=True)+'">\n'
                     f'          <h3>{html.escape(project["title"])}</h3>\n'
                     f'          <p>{html.escape(project["text"])}</p>\n'
                     '          <span class="dv-read">Открыть проект <span aria-hidden="true">↗</span></span>\n'
                     '        </a>')
    return ('      <div class="dv-section-heading"><h2 id="practice-title">Другие проекты</h2></div>\n'
            '      <div class="dv-work-grid">\n' + "\n".join(cards) + '\n      </div>')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        blocks = {"lines": home_block(), "practice": projects_block(), "selected": selected_block(),
                  "curiosity": curiosity_block()}
        path = ROOT / "index.html"
        old = path.read_text()
        new = old
        for name, block in blocks.items():
            new = replace_block(new, "home:" + name, block)
    except (KeyError, ValueError, OSError) as exc:
        print(f"ОСТАНОВ: {exc}. Ничего не записано.", file=sys.stderr)
        return 1
    if args.check and old != new:
        print("Главная расходится с источниками", file=sys.stderr)
        return 1
    if old != new:
        path.write_text(new)
    print("  главная: проекты, избранное, авторские разборы — " + ("без изменений" if old == new else "обновлены"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
