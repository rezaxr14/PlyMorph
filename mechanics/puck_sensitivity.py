"""Separate Puck B/C sensitivity. The archived baseline implementation stays frozen."""
from event_pilot import IntegratedCoupon,full,np,Path,json
from membrane import indices as baseline
from unittest.mock import patch
import hashlib,sys

S,YC,P=79.,235.,.30
MODES={'paper':.25,'consistent':(np.sqrt(1+2*P*YC/S)-1)/2}
root=Path(__file__).resolve().parent

def indices(stress,mode='paper'):
    if mode=='paper': return baseline(stress)
    q=MODES[mode]
    x,y,t=np.moveaxis(stress,-1,0)
    ff=np.maximum(x/2330,-x/1500)
    a=np.hypot(t/S,(1/47-.35/S)*y)+.35*y/S
    b=(np.hypot(t,P*y)+P*y)/S
    c=((t/(2*(1+q)*S))**2+(y/YC)**2)*YC/np.where(y<0,-y,1)
    return ff,np.where(y>=0,a,np.where(abs(y)*np.sqrt(1+2*q)<=abs(t)*q/P,b,c))

def audit():
    rng=np.random.default_rng(14027)
    stress=rng.normal(size=(1000,3))*[1800,140,79]
    factors=np.exp(rng.uniform(-4,4,(1000,1)))
    results={}
    for mode,q in MODES.items():
        r=S*q/P
        tau=S*np.sqrt(1+2*q)
        test=np.array([[2330,0,0],[-1500,0,0],[0,47,0],[0,-235,0],[0,0,79]])
        np.testing.assert_allclose(np.maximum(*indices(test,mode)),1,atol=1e-12,rtol=0)
        original=np.asarray(indices(stress,mode))
        scaled=np.asarray(indices(stress*factors,mode))
        residual=float(np.max(abs(scaled/(original*factors.T)-1)))
        assert residual<1e-12
        b=(np.hypot(tau,P*r)-P*r)/S
        c=((tau/(2*(1+q)*S))**2+(r/YC)**2)*YC/r
        ray=np.array([[0,-r,tau*(1+1e-10)],[0,-r,tau*(1-1e-10)]])
        np.testing.assert_allclose(indices(ray,mode)[1],[b,c],rtol=1e-9)
        assert abs(b-1)<1e-12
        if mode=='consistent': assert abs(c-b)<1e-12
        results[mode]=dict(p_perp=q,R_MPa=r,tau_MPa=tau,B=b,C=c,
                           jump_pct=100*(c/b-1),max_homogeneity_relative_error=residual)
    print(results,flush=True)
    return results

def run(seed):
    base=root/'inverse_results'
    previous=json.loads((base/f'event_{seed}.json').read_text())
    with np.load(base/'selected.npz') as data:
        j,=np.flatnonzero(data['seed']==seed)
        counts=data['counts'][j]
    assert previous['sha256']==hashlib.sha256(counts.tobytes()).hexdigest()
    model=IntegratedCoupon(*full((10,10,2),counts,12))
    # Single-process CLI only. Bind the alternate criterion during this trajectory.
    with patch('progressive.indices',lambda stress:indices(stress,'consistent')):
        result=model.run()
    result['failed_modes']=result.pop('flags').sum(axis=0).tolist()
    result.update(seed=seed,mode='consistent',sha256=previous['sha256'],iterations=model.iterations,
                  baseline_peak_N=previous['peak_N'],baseline_first_N=previous['first_N'])
    path=Path(f'consistent_{seed}.json')
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,allow_nan=False)+'\n')
    tmp.replace(path)
    print(seed,result['status'],result['peak_N'],previous['peak_N'],flush=True)

if __name__=='__main__':
    values=audit()
    if '--report' in sys.argv:
        (root/'puck_transition.json').write_text(json.dumps(values,indent=2)+'\n')
    if '--run' in sys.argv:
        for seed in range(731,736):
            if not Path(f'consistent_{seed}.json').exists(): run(seed)
