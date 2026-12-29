"""Pair criterion sensitivity results by exact candidate and verify damage history."""
from pathlib import Path
import numpy as np
import sys,json,hashlib
root=Path(__file__).resolve().parent
source=root/'inverse_results'
out=root/'puck_results'

def compare(r,base):
    assert r['mode']=='consistent' and r['status'] in ['drop','limit']
    assert r['sha256']==base['sha256'] and r['seed']==base['seed']
    assert r['baseline_peak_N']==base['peak_N'] and r['baseline_first_N']==base['first_N']
    u,f,d=np.asarray(r['history']).T
    assert np.isfinite([u,f,d]).all() and u[0]==f[0]==d[0]==0
    assert np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0)
    hits=np.flatnonzero(np.diff(d)>0)
    assert np.all(u[hits]==u[hits+1]) and f[hits[0]]==r['first_N']
    assert len(hits)==r['updates']==len(r['iterations'])-1 and d[-1]==sum(r['failed_modes'])
    assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
    if r['status']=='drop':
        assert f.max()==r['peak_N'] and u[f.argmax()]==r['peak_mm'] and f[-1]<=.9*f.max()
    else:
        assert u[-1]==3 and r['peak_N'] is None
    row=dict(seed=r['seed'],status=r['status'])
    for key in ['first_N','fiber_N','peak_N']:
        row[key]=r[key]
        row[key+'_change_pct']=100*(r[key]/base[key]-1) if r[key] is not None else None
    return row

if __name__=='__main__':
    rows=[]
    out.mkdir(exist_ok=True)
    with np.load(source/'selected.npz') as designs:
        for seed,counts in zip(designs['seed'],designs['counts']):
            base=json.loads((source/f'event_{seed}.json').read_text())
            assert base['sha256']==hashlib.sha256(counts.tobytes()).hexdigest()
            dst=out/f'consistent_{seed}.json'
            path=root.parent/'.venv/puck'/dst.name if '--collect' in sys.argv else dst
            if not path.exists(): path=dst
            if not path.exists(): continue
            r=json.loads(path.read_text())
            rows.append(compare(r,base))
            print(rows[-1])
            if dst.exists(): assert json.loads(dst.read_text())==r
            else: dst.write_text(path.read_text())
    if rows: (out/'comparison.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
