"""Собрать главную из проектов и маршрутов чтения."""
from __future__ import annotations

import argparse
import html
import sys

from site_materials import ROOT, reading_routes, materials, replace_block, validate_url
from render_davydov_v2 import home_block


def projects_block() -> str:
    validate_url("/ai-first/workshop/")
    cards = []
    for i, route in enumerate(reading_routes(materials()), 1):
        cards.append(
            f'<a href="/materials/#{html.escape(route["id"])}">'
            f'<small>0{i}　→</small><strong>{html.escape(route["title"])}</strong>'
            f'<span>{html.escape(route["text"])}</span></a>'
        )
    return '<div class="reading-grid">' + "\n".join(cards) + '</div>'


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        blocks = {"lines": home_block(), "practice": projects_block()}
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
    print("  главная: проекты и материалы — " + ("без изменений" if old == new else "обновлены"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
