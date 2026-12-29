"""Conservative diff/dependency browser selection. Unknown changes run the full suite."""
from pathlib import Path
import hashlib,json,re,subprocess
from site_link_policy import pages,resolve,file_for,route
from check_goatcounter import excludes,excluded

IGNORED={'.git','__pycache__','.venv','node_modules','_site'}
def snapshot(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file() and not (set(p.relative_to(root).parts)&IGNORED)}

def changes(root,baseline=None,base_ref='HEAD'):
    if baseline:
        before=json.loads(baseline.read_text());after=snapshot(root)
        return sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
    tracked=subprocess.check_output(['git','diff','--name-only','-z',base_ref,'--'],cwd=root).decode().split('\0')
    untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=root).decode().split('\0')
    return sorted(set(filter(None,tracked+untracked)))

def dependencies(root,docs):
    """Asset transitive closure includes relative CSS/JS imports and JSON fetch literals."""
    reverse={}
    for file in sorted(set(docs)|{str(p.relative_to(root)) for ext in ['*.css','*.js','*.json'] for p in root.rglob(ext)
                                  if not (set(p.relative_to(root).parts)&IGNORED) and not str(p.relative_to(root)).startswith(('scripts/','docs/'))}):
        p=root/file
        values=docs[file].assets if file in docs else []
        if p.suffix in {'.css','.js','.json'}:
            text=p.read_text(errors='replace')
            values+=re.findall(r'''["']([^"'<>\s]+\.(?:css|js|json|svg|png|woff2?)(?:\?[^"']*)?)["']''',text)
            if p.suffix=='.css':values+=re.findall(r'url\(["\']?([^\)"\']+)',text)
        for value in values:
            result=resolve(value,file)
            if result and result[0]=='internal':
                target=file_for(root,result[1])
                if target:reverse.setdefault(str(target.relative_to(root)),set()).add(file)
    return reverse

def plan(root,files,force_full=False,docs=None):
    docs=pages(root) if docs is None else docs
    reasons=[];selected=set();full=force_full
    graph=dependencies(root,docs)
    global_names={'style.css','style.min.css','main.js','main.min.js','_config.yml','index.html','sitemap.xml'}
    for file in files:
        if file in global_names or file.startswith(('_partials/','scripts/','.github/','assets/dv2/','docs/site-checks/')):
            full=True;reasons.append({'file':file,'reason':'shared frame, generator, policy or global asset'});continue
        if file.startswith('docs/') or (file.endswith('.md') and excluded(file,excludes(str(root)))):
            reasons.append({'file':file,'reason':'non-published documentation; static checks still run'});continue
        pending=[file];seen=set()
        while pending:
            item=pending.pop()
            if item in seen:continue
            seen.add(item);pending.extend(graph.get(item,()))
        affected=seen & set(docs)
        if file in docs:affected.add(file)
        if not affected:
            full=True;reasons.append({'file':file,'reason':'unmapped/deleted dependency; conservative full fallback'});continue
        selected.update(affected)
        # Listing/navigation entry points may carry this article title/link.
        urls={route(f) for f in affected}
        for f,p in docs.items():
            if f in {'index.html','materials/index.html','research/index.html','ai-analyst/index.html'}:
                for value in p.links:
                    r=resolve(value,f)
                    if r and r[0]=='internal' and r[1] in urls:selected.add(f)
        reasons.append({'file':file,'reason':'page and reverse asset dependencies plus incoming listing pages','affected':sorted(affected)})
    if any(route(f).startswith(('/office/','/engineering/','/projects/','/ai-first/')) for f in selected):
        full=True;reasons.append({'reason':'interactive/demo family: retain complete interaction contracts'})
    if len(selected)>16:full=True;reasons.append({'reason':'more than 16 affected pages'})
    if not files:full=True;reasons.append({'reason':'no proven change scope; full baseline verification'})
    if full:
        selected.update(f for f in docs if f in {'index.html','projects/index.html','research/index.html','about/index.html','companies/index.html','engineering/index.html','cases/black-tea/index.html','materials/index.html'})
    return {'changed_files':sorted(files),'full':full,'routes':sorted({route(f) for f in selected if not docs[f].redirect}),
            'widths':[390,1440],'reasons':reasons,'full_contracts':['section layout: 320/375/901/1280/1440','tournament history','release demo interactions: 390/1440','office walkthrough: 390/1440'] if full else []}
