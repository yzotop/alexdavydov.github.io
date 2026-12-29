"""Opt-in local gate and independent external diagnostics; installs no workflows."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import argparse,json,os,subprocess,sys,time
from urllib.parse import urlsplit
from site_link_policy import (external_occurrences,external_scope,internal_errors,classify,
                              with_core_resources,pages,data_links)
ROOT=Path(__file__).resolve().parents[1]

def check_url(url, timeout=20, delays=(2, 8)):
    attempts = []
    for index in range(len(delays) + 1):
        if index: time.sleep(delays[index - 1])
        result = subprocess.run(['curl', '--http1.1', '--silent', '--show-error', '--location',
                                 '--proto', '=http,https', '--proto-redir', '=http,https',
                                 '--max-redirs', '10', '--max-time', str(timeout),
                                 '--output', '/dev/null', '--write-out', '%{http_code}', '--url', url],
                                capture_output=True, text=True, timeout=timeout + 5)
        code = int(result.stdout) if result.stdout.isdigit() else 0
        attempts.append({'code':code, 'transport_exit':result.returncode,
                         'error':result.stderr.strip()[:500] if result.returncode else ''})
        if result.returncode == 0 and 200 <= code < 300: break
        if code == 429:
            # Never spend immediate retries inside a server's rate-limit window.
            attempts[-1]['retry_deferred_seconds'] = 60
            break
    return {'url':url, 'status':classify(attempts), 'attempts':attempts}

def probe_groups(urls, probe=check_url):
    groups = {}
    for url in sorted(set(urls)): groups.setdefault(urlsplit(url).netloc, []).append(url)
    def group(values):
        out = []
        deferred = False
        for i, url in enumerate(values):
            if deferred:
                out.append({'url':url,'status':'unverified','attempts':[],
                            'reason':'deferred_after_host_429','retry_deferred_seconds':60})
                continue
            if i: time.sleep(1)
            result = probe(url)
            out.append(result)
            deferred = bool(result.get('attempts') and result['attempts'][-1].get('code') == 429)
        return out
    with ThreadPoolExecutor(max_workers=4) as pool:
        return [r for result in pool.map(group, groups.values()) for r in result]


def decide_external(required, archive, observations):
    """Return confirmed defects separately; neither group gates the offline release."""
    byurl={row['url']:row for row in observations}
    rows=[{**row,**byurl.get(row['url'],{'status':'not_checked','attempts':[]}),
           'release_blocking':False} for row in required+archive]
    return [r for r in rows if r['status']=='confirmed_broken'], rows

STATIC=[['scripts/render_davydov_v2.py','--check'],['scripts/render_materials.py','--check'],
        ['scripts/render_shared_memory_hub.py','--check'],['scripts/render_black_tea.py','--check'],
        ['scripts/test_black_tea.py'],['scripts/test_site_structure.py'],
        ['scripts/check_redirects.py'],['scripts/check_meta_css_refs.py'],
        ['scripts/check_goatcounter.py'],['scripts/check_class_collisions.py']]

def command(root, args):
    start=time.perf_counter()
    r=subprocess.run([sys.executable,*args],cwd=root,capture_output=True,text=True,timeout=240)
    return {'command':args,'exit':r.returncode,'seconds':time.perf_counter()-start,
            'output':(r.stdout+r.stderr)[-20000:]}

def quick(root):
    # Generator writers are isolated and finish before independent readers start.
    result=[command(root,['scripts/check_static_build.py'])]
    import hashlib
    verification=root/'google9b84a06f40ea405c.html'
    valid=verification.is_file() and hashlib.sha256(verification.read_bytes()).hexdigest()=='ddcd5ce0ab04a37986ed1edaaa1b7ce1ea764c806a52f85fdc1e21af264578c1'
    result.append({'command':['Google ownership verification SHA256'],'exit':0 if valid else 1,'output':'Protected verification file intact' if valid else 'Changed or missing Google verification file'})
    with ThreadPoolExecutor(max_workers=4) as pool:
        result.extend(pool.map(lambda args:command(root,args),STATIC))
    return result

def syntax_errors(occurrences):
    errors=[]
    for source,url in occurrences:
        try:
            u=urlsplit(url); port=u.port
            valid=(u.scheme in {'http','https'} and u.hostname and not u.username and not u.password
                   and not any(c.isspace() or ord(c)<32 for c in url)
                   and all(label for label in u.hostname.split('.')))
            if not valid: raise ValueError('invalid HTTP URL')
            u.hostname.encode('idna')
        except (ValueError,UnicodeError) as e: errors.append({'source':source,'url':url,'error':str(e)})
    return errors

def main(argv=None):
    from site_change_plan import changes,plan,snapshot
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['quick','release','full','external','archive','internal','plan','snapshot'],default='release')
    p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--baseline',type=Path,help='Trusted previous source hash manifest; otherwise use actual Git diff including untracked files')
    p.add_argument('--base-ref',default='HEAD')
    a=p.parse_args(argv);root=a.root.resolve();start=time.perf_counter()
    if a.mode=='snapshot': report=snapshot(root);failed=False
    else:
        docs=pages(root);data=data_links(root)
        cfg=with_core_resources(root,json.loads((root/'docs/site-checks/policy.json').read_text()),docs)
        errors,dynamic=internal_errors(root,cfg,docs,data)
        occ=external_occurrences(root,docs,data)
        required,archive=external_scope(occ,cfg,json.loads((root/'docs/site-checks/legacy-external.json').read_text()))
        raw=[(f,v) for f,p in docs.items() for v in p.links+p.assets]+data
        syntax=syntax_errors(occ+[(f,v) for f,v in raw if v.startswith(('http://','https://'))])
        for f,v in raw:
            try: scheme=urlsplit(v).scheme
            except ValueError: scheme='invalid'
            if scheme and scheme not in {'http','https','mailto','tel','data','blob','javascript'}:
                syntax.append({'source':f,'url':v,'error':'unsupported or mistyped scheme'})
        report={'time_utc':datetime.now(timezone.utc).isoformat(),'mode':a.mode,'internal_errors':errors,
                'url_errors':syntax,'dynamic_anchors':dynamic,'required_external_count':len(required),
                'archive_external_count':len(archive),'suite':[],'observations':[],
                'external_availability':'not_checked_in_offline_gate'}
        failed=bool(errors or syntax)
        if a.mode in {'quick','release','full'}:
            report['suite']=quick(root);failed |= any(r['exit'] for r in report['suite'])
        if a.mode in {'release','full','plan'}:
            files=changes(root,a.baseline,a.base_ref)
            report['browser_plan']=plan(root,files,force_full=a.mode=='full',docs=docs)
            if a.mode!='plan' and not failed:
                args=['scripts/check_changed_pages.py','--plan-json',json.dumps(report['browser_plan'],ensure_ascii=False)]
                report['suite'].append(command(root,args));failed |= bool(report['suite'][-1]['exit'])
            # Checker/framework regressions stay mandatory when their code changes.
            if a.mode!='plan' and report['browser_plan']['full']:
                for name in ['test_site_link_policy.py','test_fast_reliable.py','test_retry_link_check.py']:
                    report['suite'].append(command(root,['scripts/'+name]));failed |= bool(report['suite'][-1]['exit'])
        if a.mode in {'external','archive'}:
            selected=required if a.mode=='external' else archive
            report['observations']=probe_groups([r['url'] for r in selected])
            defects,rows=decide_external(selected,[],report['observations'])
            report['occurrences']=rows;report['confirmed_defects']=defects
            report['external_availability']='verified' if all(r['status']=='ok' for r in rows) else 'incomplete_or_defective'
            # Distinct diagnostic exit codes: 1 confirmed defect, 2 unverified. Never success-by-timeout.
            failed=1 if defects else (2 if any(r['status']!='ok' for r in rows) else 0)
        report['seconds']=time.perf_counter()-start
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(f'{a.mode}: exit={int(failed)}, seconds={time.perf_counter()-start:.3f}; report={a.output}')
    return int(failed)
if __name__=='__main__':raise SystemExit(main())
