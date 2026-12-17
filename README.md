# Alex Davydov · Applied AI Engineer · Analytics Systems

[Engineering portfolio in English](https://davydov.my/engineering/) · [Main site in Russian](https://davydov.my/) · [GitHub profile](https://github.com/yzotop)

I build tools that check AI-generated claims against source data. This repository contains the static site and the interactive examples you can inspect in your browser.

## Try a failure case

| Project | What to try | Browser source |
| --- | --- | --- |
| [Trusted Metrics Copilot](https://davydov.my/engineering/trusted-metrics/#receipt) | Change a sales figure. Why does a well-formed answer fail verification? | [Value check](engineering/trusted-metrics/index.html) |
| [Metric Knowledge MCP](https://davydov.my/engineering/metric-knowledge/) | Compare four search strategies. When does an exact quote answer the wrong question? | [Search comparison](engineering/metric-knowledge/index.html) |
| [SourceWatch](https://davydov.my/engineering/sourcewatch/) | Swap two deliveries. How far back should the pipeline restart? | [Recovery exercise](engineering/sourcewatch/index.html) |

The examples use synthetic data and recorded results. The [benchmark explorer](engineering/benchmarks.js) runs locally in the browser. For a Python evaluation you can run from a clean checkout, see [AB Factory](https://github.com/yzotop/ab-factory-demo).

## Analytics Office · interactive tour in Russian

[Take the 90-second tour](https://davydov.my/office/#tour). A team has checked store 16. Fifteen late records put store 17 at the top of the ranking. Which parts of the previous review still hold?

The [browser demo](office/index.html) uses synthetic data from 24 stores and runs on rules. [Explore the implementation](https://davydov.my/office/#engineering) or [follow the team’s day](https://davydov.my/office/#workday-example).

## Explore the site

- [AI workshop](https://davydov.my/ai-first/workshop/) — exercises and interactive examples
- [Writing](https://davydov.my/materials/) — analytics, experiments, monetization and AI
- [About](https://davydov.my/about/) · [Teaching](https://davydov.my/teaching/) · [Work with me](https://davydov.my/companies/)

## Local development

From the repository root, serve the static files with Python 3.

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the homepage](http://127.0.0.1:8000/). Internal links and assets use root-relative URLs.

Edit workshop selections in [assets/home-practice.json](assets/home-practice.json), then run `python3 scripts/render_home.py`. The script refreshes the marked blocks on the homepage.

```bash
python3 scripts/render_home.py --check
python3 scripts/test_site_structure.py
```

See [Site QA](.github/workflows/site-qa.yml) for layout, link and publication checks.

## Архитектурные принципы

В проекте зафиксированы архитектурные паттерны,
определяющие работу с данными, графиками, глоссарием и Decision-блоками.

Подробности см. в:
[`ARCHITECTURE_PATTERNS.md`](./ARCHITECTURE_PATTERNS.md)

## Technologies

- **HTML5**: Semantic markup
- **CSS3**: Minimal, clean styling
- **JavaScript**: Vanilla JS
- **D3.js v7**: Data visualization (loaded via CDN)

## UI / UX Style Guide

Все калькуляторы, графики и интерактивные страницы в проекте должны соответствовать единому стиль-гайду для обеспечения консистентности и читаемости.

См. [`STYLE_GUIDE_CURSOR.md`](./STYLE_GUIDE_CURSOR.md) для детальных правил по:
- Визуальному стилю (цвета, типографика, отступы)
- Паттернам калькуляторов и графиков
- Семантике цветов (зелёный/красный/серый)
- Sanity-checks и критериям готовности

## Design Patterns

Все новые калькуляторы и интерактивные страницы должны следовать установленным дизайн-паттернам для обеспечения единообразия и предсказуемости интерфейса.

См. [`DESIGN_PATTERNS.md`](./DESIGN_PATTERNS.md) для описания паттернов:
- Общая структура страницы-калькулятора (две колонки)
- Паттерн «Главная метрика»
- Паттерн «Текст-интерпретация»
- Паттерн «Сколько стоит +1 шаг»
- Паттерн «Контроль vs тест»
- Паттерн «Сравнение сценариев»
- Паттерн «Детали расчёта»

## Glossary

Единый язык проекта: определения терминов аналитики и монетизации. На страницах курса и в калькуляторах используются ссылки на [`GLOSSARY.md`](./GLOSSARY.md) вместо дублирования определений.

## Redirects

When pages are moved or deleted, add redirect rules to
[`assets/redirects.json`](./assets/redirects.json). The custom
[`404.html`](./404.html) fetches this file and automatically redirects
matching paths. Format: `{ "/old/path/": "/new/target/" }`.
Supports trailing-slash and `/index.html` normalization.

## Large file guard

A pre-commit hook blocks files larger than 10 MB from being committed.
Data files belong in `~/data/`, not in this repo.

```bash
# Install the hook (one-time, from repo root):
ln -sf ../../scripts/hooks/pre-commit .git/hooks/pre-commit

# Audit existing files manually:
scripts/check_large_files.sh --all
```

To allowlist a file, edit the `ALLOWLIST` array in
`scripts/check_large_files.sh`.

## Maintenance (internal)

Internal maintainer notes (deploy checklist, private materials policy, `real_tests/` workflow) are documented in [`INTERNALS.md`](./INTERNALS.md).

## Architecture Navigation (2026)

Current architecture baseline and canonical/legacy decisions are documented in:

- [`docs/site/SITE_MAP_DAVYDOVMY.md`](./docs/site/SITE_MAP_DAVYDOVMY.md) — краткий справочник (calculators vs simulators vs courses vs cases)
- [`site-map/`](./site-map/) — **интерактивная карта сайта** (аналог System Map для davydov.my)
- [`docs/site/ARCHITECTURE_MODEL_DAVYDOVMY.md`](./docs/site/ARCHITECTURE_MODEL_DAVYDOVMY.md)
- [`docs/site/ENTITY_REGISTRY_CANONICAL_2026-03.md`](./docs/site/ENTITY_REGISTRY_CANONICAL_2026-03.md)
- [`docs/site/LEGACY_COMPATIBILITY_AUDIT_2026-03.md`](./docs/site/LEGACY_COMPATIBILITY_AUDIT_2026-03.md)
- [`docs/meta/ROOT_MARKDOWN_GOVERNANCE_INDEX.md`](./docs/meta/ROOT_MARKDOWN_GOVERNANCE_INDEX.md)

These docs are additive and do not change public URLs by themselves.
