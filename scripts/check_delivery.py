"""Read-only built-artifact identity and post-deploy availability checks. No deployment."""
from pathlib import Path
from urllib.request import urlopen
import argparse,hashlib,json,time

def digest(data):return hashlib.sha256(data).hexdigest()
def manifest(root):return {str(p.relative_to(root)):digest(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def verify(root,expected):
    actual=manifest(root)
    changed=sorted(k for k in set(expected)|set(actual) if expected.get(k)!=actual.get(k))
    if changed:raise ValueError('Built artifact differs from checked source: '+', '.join(changed))
def live(origin,expected,paths,deadline=180):
    pending=set(paths);errors={};end=time.monotonic()+deadline
    while pending and time.monotonic()<end:
        for path in sorted(pending):
            try:
                with urlopen(origin.rstrip('/')+'/'+path,timeout=min(10,max(.1,end-time.monotonic()))) as r:
                    if r.status!=200 or digest(r.read())!=expected[path]:raise ValueError('HTTP/body mismatch')
                pending.remove(path);errors.pop(path,None)
            except Exception as e:errors[path]=str(e)
        if pending and time.monotonic()<end:time.sleep(min(5,max(0,end-time.monotonic())))
    if pending:raise ValueError('Public availability unverified: '+json.dumps(errors))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['manifest','verify','live']);p.add_argument('--root',type=Path);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--origin',default='https://davydov.my');p.add_argument('--paths',nargs='+',default=['index.html','office/index.html','office/year/index.html','office/sas02-demo/index.html','projects/trusted-metrics/index.html','engineering/index.html','cases/black-tea/index.html'])
    a=p.parse_args()
    if a.mode=='manifest':a.manifest.write_text(json.dumps(manifest(a.root),indent=2)+'\n')
    elif a.mode=='verify':verify(a.root,json.loads(a.manifest.read_text()))
    else:live(a.origin,json.loads(a.manifest.read_text()),a.paths)
    print(a.mode+' PASS')
