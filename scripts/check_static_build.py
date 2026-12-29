"""Verify this plain-HTML site's static build and generator reproducibility.

Does not publish. If front matter or Liquid is introduced, fail rather than
pretend this identity build replaces the required Jekyll build.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import shutil
import tempfile
from check_goatcounter import excludes,excluded

ROOT=Path(__file__).resolve().parents[1]

def files(root):
    patterns=excludes(str(root))
    return sorted(p for p in root.rglob('*') if p.is_file()
                  and not any(s.startswith(('.', '_')) for s in p.relative_to(root).parts)
                  and not excluded(str(p.relative_to(root)),patterns))

def snapshot(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files(root)}

def check(root=ROOT):
    before=snapshot(root)
    for p in files(root):
        if p.suffix in {'.html','.css','.js','.md','.markdown'}:
            text=p.read_text(errors='strict')
            if text.startswith('---\n') or '{%' in text:
                raise ValueError(f'Jekyll transformation now required: {p.relative_to(root)}')
    with tempfile.TemporaryDirectory(prefix='davy-build-') as tmp:
        target=Path(tmp)/'site'
        shutil.copytree(root,target,ignore=shutil.ignore_patterns('.git','__pycache__','.venv','node_modules','_site'))
        for name in ['generate_sitemap','render_ai_analyst_hub','render_series_block','render_davydov_v2','render_home','render_site_header','render_black_tea']:
            subprocess.run([sys.executable,str(target/'scripts'/f'{name}.py')],check=True,capture_output=True,text=True,cwd=target)
        after=snapshot(target)
    changed=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
    if changed: raise ValueError('Generated build drift: '+', '.join(changed))
    print(f'Static identity build: {len(after)} publishable files; seven generators reproducible; no Jekyll transforms required PASS')
    return after

if __name__=='__main__': check()
