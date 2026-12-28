"""Audit the complete experimental archive against immutable input and code revisions."""
import hashlib,zipfile,json,csv,subprocess
from pathlib import Path
from collections import Counter
import numpy as np
from collect import root,audit

REV='aef60926a859317ef2965daa52d693208c32e367'
def digest(data): return hashlib.sha256(data).hexdigest()

def validate(r,ref):
    assert r['index']==ref['index'] and r['sha256']==ref['sha256']
    assert r['linear_N']==ref['linear_fpf_N']
    assert r['status'] in ['drop','limit','failed']
    assert r['elements']==4*ref['quarter_elements']
    if r['status']=='failed':
        assert r['reason']
        return
    u,f,d=np.array(r['history']).T
    assert np.isfinite([u,f,d]).all() and u[0]==f[0]==d[0]==0
    assert np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0)
    jumps=np.flatnonzero(np.diff(d)>0)
    assert np.all(u[jumps]==u[jumps+1])
    assert r['updates']==len(jumps)==len(r['iterations'])-1
    assert min(r['iterations'])>=1 and max(r['iterations'])<=10
    assert sum(r['failed_modes'])==d[-1]
    if len(jumps):
        assert r['first_N']==f[jumps[0]] and np.isclose(r['first_N'],r['linear_N'],rtol=1e-7)
    if r['fiber_N'] is not None: assert r['fiber_N'] in f[jumps]
    drops=np.flatnonzero((u>0)&(f<=.9*np.maximum.accumulate(f)))
    if r['status']=='drop':
        assert list(drops)==[len(f)-1] and f.max()==r['peak_N'] and u[f.argmax()]==r['peak_mm']
    else: assert not len(drops) and r['peak_N'] is None and u[-1]==3

def main():
    folder=root/'.venv/verified/experimental'
    linear=root/'.venv/linear_v1'
    refs=audit(linear)
    expected=[r['index'] for r in refs if r['split']=='train' and r['load']==0 and r['within_mesh_budget']]
    results={}
    groups={}
    manifest=None
    for i in range(0,len(expected),32):
        stem=folder/f'events_{i:05}'
        info=json.loads(stem.with_suffix('.json').read_text())
        path=stem.with_suffix('.zip')
        assert digest(path.read_bytes())==info['sha256']
        groups[path.name]=info['sha256']
        with zipfile.ZipFile(path) as z:
            m=json.loads(z.read('event_manifest.json'))
            if manifest is None:
                assert m['ids']==expected and m['labels']==digest((linear/'checksums.json').read_bytes())
                assert m['source']==digest((root/'recovery/reproduced/candidates_v1.npz').read_bytes())
                assert set(m['code'])==set('event_batch event_pilot progressive integrated design membrane'.split())
                for key,h in m['code'].items():
                    rev='cffe60f' if key=='progressive' else 'd47481b'
                    assert digest(subprocess.check_output(['git','show',rev+':mechanics/'+key+'.py'],cwd=root))==h
                manifest=m
            assert m==manifest
            assert len(info['records'])==min(32,len(expected)-i)
            assert sorted(z.namelist())==sorted(['event_manifest.json']+[key+'.json' for key in info['records']])
            for key,record in info['records'].items():
                idx=int(key)
                assert idx not in results
                data=z.read(key+'.json')
                assert digest(data)==record['sha256']
                r=json.loads(data)
                assert record['status']==r['status'] and record['peak_N']==r.get('peak_N')
                validate(r,refs[idx])
                results[idx]={k:r.get(k) for k in ['index','sha256','status','first_N','fiber_N','peak_N','peak_mm','updates','elements','reason']}
    assert sorted(results)==expected
    dest=root/'mechanics'
    with (dest/'progressive_labels.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(next(iter(results.values()))))
        w.writeheader()
        w.writerows(results[k] for k in expected)
    counts=Counter(r['status'] for r in results.values())
    report=dict(revision=REV,counts=counts,groups=groups,labels_sha256=digest((dest/'progressive_labels.csv').read_bytes()))
    (dest/'progressive_audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(counts)

if __name__=='__main__': main()
