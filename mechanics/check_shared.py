"""Compare the two fixed-parent experiments at the same applied displacements."""
from pathlib import Path
import json
import numpy as np
folder=Path(__file__).parent/'coupon_results'

def read(name,children):
    r=json.loads((folder/f'shared_{name}.json').read_text())
    assert r['elements']==1600*children and r['status']=='drop'
    u,f,d=np.array(r['history']).T
    assert np.isfinite([u,f,d]).all() and np.all(np.diff(u)>=0)
    assert np.all(np.diff(d)>=0) and np.all(d%children==0)
    assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
    assert f.max()==r['peak_N'] and f[-1]<=.9*f.max()
    jumps=np.flatnonzero(np.diff(d)>0)
    assert np.all(u[jumps]==u[jumps+1]) and len(jumps)==r['updates']
    assert r['first_N']==f[jumps[0]] and sum(r['failed_modes'])==d[-1]
    # Last equilibrated reaction at each event. Between events force scales
    # linearly from that state. Do not interpolate across a force jump.
    def at(x):
        ix=np.searchsorted(u,x,side='right')-1
        if ix==0: return x*f[1]/u[1]
        return x*f[ix]/u[ix]
    return r,u,at

def compare(mode):
    a,x,coarse=read(mode,4)
    b,y,fine=read(mode+'_16',16)
    assert a['average_stress']==b['average_stress']==(mode=='mean')
    stop=min(x[-1],y[-1])
    knots=np.unique(np.r_[x[x<stop],y[y<stop],stop])
    right=np.array([coarse(t) for t in knots])
    ref=np.array([fine(t) for t in knots])
    mid=(knots[:-1]+knots[1:])/2
    work=[float(np.dot(np.diff(knots),[fn(t) for t in mid])) for fn in [coarse,fine]]
    diff=abs(right-ref)/b['peak_N']
    report=dict(coarse_vs_fine_pct={k:100*(a[k]/b[k]-1) for k in
                ['first_N','fiber_N','peak_N','peak_mm']},common_end_mm=float(stop),
                common_work_Nmm=work,first_event_above_threshold_mm={})
    for pct in (1,5,10):
        idx=np.flatnonzero(diff>pct/100)
        report['first_event_above_threshold_mm'][pct]=float(knots[idx[0]]) if len(idx) else None
    return report

if __name__=='__main__':
    results={mode:compare(mode) for mode in ('any','mean')}
    print(results)
    (folder/'shared_comparison.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
