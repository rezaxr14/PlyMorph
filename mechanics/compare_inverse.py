"""Audit matched inverse curves and bracket the first recorded damage flag."""
from pathlib import Path
import json
import numpy as np

root=Path(__file__).resolve().parent
folder=root/'inverse_results'

def read(path):
    return json.loads(path.read_text())

def compare(case):
    seed=case.name
    info=read(folder/'shell/manifest.json')['cases'][seed]
    m=read(folder/f'event_{seed}.json')
    assert m['seed']==int(seed) and m['sha256']==info['candidate'] and m['status']=='drop'
    key=f'abaqus/inverse_shell_v1/{seed}/model.odb'
    source=read(root.parent/'recovery/odb_snapshot.json')['additional'][key]
    assert read(case/'verified_source.json')==dict(source,source=key)
    status=read(case/'status.json')
    assert status['status']=='JOB_STATUS_COMPLETED_SUCCESSFULLY'
    assert status['time']==status['period']==1
    points=read(case/'points.json')
    s=read(case/'summary.json')
    damage=s['damage_samples']
    bulk=case/'bulk_counts.json'
    if bulk.exists(): assert read(bulk)==damage
    assert len(points)==len(damage)==status['frames']
    assert all(p['points']==info['section_points'] and p['time']==d['time']
               for p,d in zip(points,damage))
    t,u,f=np.loadtxt(case/'reaction.csv',delimiter=',',skiprows=1).T
    assert len(t)==s['history_points'] and np.all(np.diff(t)>0)
    np.testing.assert_allclose(u,3*t,atol=1e-6)
    assert t[0]==0 and t[-1]==1 and f.max()==s['peak_reaction_N']
    drop=np.flatnonzero((u>0)&(f<=.9*np.maximum.accumulate(f)))[0]
    peak=f[:drop].argmax()
    assert f[peak]==f.max(), 'Later higher peak requires separate reporting'
    j=next(i for i,d in enumerate(damage) if sum(d['counts']))
    assert j>0
    bounds=[d['time'] for d in damage[j-1:j+1]]
    return dict(seed=int(seed),shell_peak_N=float(f[peak]),peak_mm=float(u[peak]),
                drop10_mm=float(u[drop]),final_N=float(f[-1]),
                membrane_peak_N=m['peak_N'],difference_pct=float(100*(m['peak_N']/f[peak]-1)),
                membrane_first_N=m['first_N'],flag_window_mm=[3*x for x in bounds],
                flag_endpoint_forces_N=np.interp(bounds,t,f).tolist())

if __name__=='__main__':
    cases=sorted(p for p in (folder/'verified').iterdir() if p.is_dir())
    rows=[compare(c) for c in cases]
    assert rows
    print(rows)
    (folder/'shell_comparison.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
