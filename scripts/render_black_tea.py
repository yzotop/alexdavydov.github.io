"""Render the archival tea article from its local, link-free content source."""
from pathlib import Path
from html.parser import HTMLParser
import argparse
import re

ROOT = Path(__file__).resolve().parents[1]
START = '<!-- black-tea:content:start -->'
END = '<!-- black-tea:content:end -->'


class TeaContent(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if tag in {"script", "iframe", "embed", "object"}:
            raise ValueError("Executable or embedded transition in tea content")
        for name, value in attrs:
            if not value:
                continue
            if name in {'href', 'xlink:href', 'action', 'formaction', 'data-href', 'data-url'}:
                if re.match(r'[A-Za-z][A-Za-z0-9+.-]*:|//', value):
                    raise ValueError(f'External transition in tea content: {tag}[{name}]')
            if name.startswith('on'):
                raise ValueError('Executable or embedded transition in tea content')


def render(root=ROOT, check=False):
    source = (root / '_partials/black-tea.html').read_text().strip()
    if not source.startswith('<article class="article tea-page">') or not source.endswith('</article>'):
        raise ValueError('Expected the complete tea article')
    TeaContent().feed(source)
    page = root / 'cases/black-tea/index.html'
    current = page.read_text()
    if current.count(START) != 1 or current.count(END) != 1:
        raise ValueError('Expected exactly one generated tea content block')
    before, rest = current.split(START)
    _, after = rest.split(END)
    expected = before + START + '\n' + source + '\n' + END + after
    if check and expected != current:
        raise ValueError('Tea content drift: run scripts/render_black_tea.py')
    if not check and expected != current:
        page.write_text(expected)
    return expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    render(check=parser.parse_args().check)
    print('Tea content: local source, no external transitions PASS')
