"""Proposed link policy; importing this module never changes CI or a schedule."""
from __future__ import annotations
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
import hashlib
import json
import re
from check_goatcounter import excluded, excludes

ORIGIN = 'https://davydov.my'

@dataclass
class Page:
    file: str
    links: list[str] = field(default_factory=list)
    assets: list[str] = field(default_factory=list)
    ids: set[str] = field(default_factory=set)
    redirect: str = ''

class Parser(HTMLParser):
    def __init__(self, file, text):
        super().__init__(); self.page = Page(file); self.feed(text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'): self.page.ids.add(a['id'])
        if tag == 'a' and a.get('name'): self.page.ids.add(a['name'])
        if tag in {'a', 'area'} and a.get('href'): self.page.links.append(a['href'])
        if tag in {'img', 'script', 'link', 'source', 'iframe', 'object'}:
            for k in ('src', 'href', 'data'):
                if a.get(k): self.page.assets.append(a[k])
        if tag in {'form', 'button', 'input'}:
            for k in ('action', 'formaction'):
                if a.get(k): self.page.links.append(a[k])
        if tag == 'meta' and a.get('http-equiv', '').lower() == 'refresh':
            m = re.search(r'url\s*=\s*(.*)', a.get('content', ''), re.I)
            if m: self.page.redirect = m[1].strip(' \"\'')

def route(file):
    return '/' + (file[:-10] if file.endswith('index.html') else file)

def discover(root):
    patterns = excludes(str(root))
    return sorted(str(p.relative_to(root)) for p in root.rglob('*.html')
                  if not any(s.startswith(('.', '_')) for s in p.relative_to(root).parts)
                  and not excluded(str(p.relative_to(root)), patterns))

def pages(root):
    return {f: Parser(f, (root / f).read_text(errors='replace')).page for f in discover(root)}

def resolve(value, source):
    u = urlsplit(urljoin(ORIGIN + route(source), value))
    if u.scheme in {'mailto', 'tel', 'data', 'javascript', 'blob'}: return None
    if u.scheme not in {'http', 'https'}: return None
    if u.netloc != 'davydov.my': return ('external', u.geturl(), '')
    return ('internal', unquote(u.path), unquote(u.fragment).split(':~:text=')[0])

def file_for(root, path):
    file = root / path.lstrip('/')
    if file.is_dir(): file /= 'index.html'
    try: file.resolve().relative_to(root.resolve())
    except ValueError: return None
    return file if file.is_file() else None

def data_links(root):
    """References in data and scripts; no glob exclusion for archival directories."""
    found = []
    for suffix in ('*.json', '*.js', '*.css'):
        for p in root.rglob(suffix):
            rel = str(p.relative_to(root))
            if any(s.startswith(('.', '_')) for s in p.relative_to(root).parts) or excluded(rel, excludes(str(root))): continue
            text = p.read_text(errors='replace')
            if p.suffix == '.css':
                values = re.findall(r'url\([\"\']?([^\)\"\']+)', text)
                values += re.findall(r'@import\s+[\"\']([^\"\']+)', text)
                for value in values:
                    result = resolve(value, rel)
                    if result and result[0] == 'external': found.append((rel, value))
                continue
            # Exact literal routes used by scripts, including relative HTML references.
            for value in re.findall(r'["\']((?:https://davydov\.my)?/[^"\'<>\s]+|(?:\.{0,2}/)?[\w./-]+\.html(?:#[^"\'\s]+)?)["\']', text):
                result = resolve(value, rel)
                if result and result[0] == 'internal' and file_for(root, result[1]): found.append((rel, value))
            if p.suffix == '.json':
                try: data = json.loads(text)
                except ValueError: continue
                def walk(obj, context='/' + rel):
                    if isinstance(obj, dict):
                        own = obj.get('path') or obj.get('url')
                        if isinstance(own, str) and own.startswith('/') and not own.startswith('//'):
                            context = own
                        for k, v in obj.items():
                            if k in {'href', 'url', 'practice_url'} and isinstance(v, str):
                                found.append((rel, urljoin(ORIGIN + context, v)))
                            elif k == 'source' and isinstance(v, str) and v.startswith(('http://', 'https://')):
                                found.append((rel, v))
                            walk(v, context)
                    elif isinstance(obj, list):
                        for v in obj: walk(v, context)
                walk(data)
    return sorted(set(found))

def dynamic_target(root, path, fragment, config):
    item = config.get('dynamic_anchors', {}).get(path)
    if not item: return None
    router = root / item['router']
    if hashlib.sha256(router.read_bytes()).hexdigest() != item['router_sha256']:
        raise ValueError(f'Dynamic router changed; revalidate {path}')
    if fragment in item.get('aliases', {}): return item['aliases'][fragment]
    if fragment in item.get('states', []): return True
    if item.get('ids_json'):
        data = json.loads((root / item['ids_json']).read_text())
        ids = {x['id'] for x in data}
        suffix = item.get('reply_suffix', '')
        key = fragment[:-len(suffix)] if suffix and fragment.endswith(suffix) else fragment
        if key in ids: return True
    return None

def internal_errors(root, config, docs=None, data=None):
    docs = pages(root) if docs is None else docs; errors = []; dynamic = []
    refs = [(f, value) for f, p in docs.items() for value in p.links + p.assets + ([p.redirect] if p.redirect else [])]
    refs += data_links(root) if data is None else data
    for source, value in refs:
        result = resolve(value, source)
        if not result or result[0] != 'internal': continue
        _, path, fragment = result; seen = set(); error = None
        for _ in range(12):
            target = file_for(root, path)
            if not target: error = 'missing_target'; break
            rel = str(target.relative_to(root))
            if any(part.startswith(('.', '_')) for part in target.relative_to(root).parts) or excluded(rel, excludes(str(root))):
                error = 'unpublished_target'; break
            if rel in seen: error = 'redirect_cycle'; break
            seen.add(rel)
            page = docs.get(rel)
            if page and page.redirect:
                nxt = resolve(page.redirect, rel)
                if not nxt or nxt[0] != 'internal': break
                path = nxt[1]; fragment = nxt[2] or fragment; continue
            if fragment:
                if page and fragment in page.ids: break
                if target.suffix == '.svg' and re.search(r'\bid=["\']'+re.escape(fragment)+r'["\']', target.read_text()): break
                alt = dynamic_target(root, route(rel), fragment, config)
                if alt is True: dynamic.append({'source':source,'url':route(rel)+'#'+fragment}); break
                if isinstance(alt, str):
                    nxt = resolve(alt, rel); path = nxt[1]; fragment = nxt[2]; continue
                error = 'missing_anchor'
            break
        else: error = 'redirect_depth'
        if error: errors.append({'source':source, 'href':value, 'target':path, 'fragment':fragment, 'error':error})
    return errors, dynamic

def external_occurrences(root, docs=None, data=None):
    docs = pages(root) if docs is None else docs
    refs = [(f, value) for f, p in docs.items() for value in p.links + p.assets]
    refs += data_links(root) if data is None else data
    out = set()
    for source, value in refs:
        r = resolve(value, source)
        if r and r[0] == 'external': out.add((source, r[1]))
    return sorted(out)

def is_core(file, config):
    url = route(file)
    return file in config.get('core_resource_files', []) or url in config['core_urls'] or any(url.startswith(p) for p in config['core_prefixes'])

def with_core_resources(root, config, docs=None):
    # An archived stylesheet reused by core cannot downgrade its external resources.
    docs = pages(root) if docs is None else docs
    selected = {file for file in docs if is_core(file, config)}
    pending = list(selected)
    while pending:
        file = pending.pop()
        values = docs[file].assets if file in docs else []
        path = root / file
        if path.suffix == '.css':
            values = re.findall(r'url\([\"\']?([^\)\"\']+)', path.read_text()) + re.findall(r'@import\s+[\"\']([^\"\']+)', path.read_text())
        for value in values:
            result = resolve(value, file)
            if not result or result[0] != 'internal': continue
            target = file_for(root, result[1])
            if target:
                name = str(target.relative_to(root))
                if name not in selected: selected.add(name); pending.append(name)
    return {**config, 'core_resource_files':sorted(selected)}

def external_scope(occurrences, config, baseline):
    frozen = {(x['source'], x['url']) for x in baseline['occurrences']}
    core_urls = {url for source, url in occurrences if is_core(source, config)}
    required, archive = [], []
    for source, url in occurrences:
        row = {'source':source, 'url':url}
        if url in core_urls or (source, url) not in frozen: required.append(row)
        else: archive.append(row)
    return required, archive

def classify(attempts):
    if attempts and attempts[-1].get('code', 0) in range(200, 300) and attempts[-1].get('transport_exit',0)==0: return 'ok'
    broken = [a.get('code') in {404, 410} and a.get('transport_exit',0)==0 for a in attempts]
    if len(broken) >= 2 and broken[-1] and broken[-2]: return 'confirmed_broken'
    if any(a.get('code') in {404, 410} for a in attempts): return 'unconfirmed_broken'
    return 'unverified'
