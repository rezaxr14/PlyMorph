"""Supplemental onset-only test. Do not replace fixed-grid trajectory errors."""
from step_reference import folder,sample,np,json,root,manifest
from event_pilot import full,IntegratedCoupon
from membrane import indices

def onset(d,ref):
    i=int(ref['index'])
    assert ref['sha256']==d['sha256'][i] and d['split'][i]=='train' and d['load'][i]==0
    model=IntegratedCoupon(*full(d['hole'][i],d['counts'][i],int(d['base_plies'][i])))
    k,stress,_=model.equilibrium(np.zeros((len(model.e),4),bool),np.ones((len(model.e),2),bool))
    # Linear elasticity up to first damage permits reuse of one equilibrium state.
    # Evaluate failure functions on trial stresses without using the event load.
    def hit(tick):
        ff,fi=indices(stress*(3*tick/32000))
        return max(ff.max(),fi.max())>=1-1e-10
    lo,hi=0,32000
    assert not hit(lo) and hit(hi)
    while hi-lo>1:
        mid=(lo+hi)//2
        if hit(mid): hi=mid
        else: lo=mid
    assert not hit(hi-1) and hit(hi)
    event=float(ref['first_N'])
    rows=[]
    for n in (2000,4000,8000,16000,32000):
        stride=32000//n
        j=(hi+stride-1)//stride
        assert not hit((j-1)*stride) and hit(j*stride)
        first=k*3*j/n
        rows.append(dict(steps=n,first_N=first,error_pct=100*(event/first-1),
                         upper_error_bound_pct=100/j))
    return dict(index=i,event_N=event,grid=rows)

def main():
    assert json.loads((folder/'plan.json').read_text())==manifest()
    with np.load(root.parent/'recovery/reproduced/candidates_v1.npz') as d:
        rows=[onset(d,r) for r in sample()]
    for r in rows:
        path=folder/(str(r['index'])+'.json')
        if path.exists():
            data=json.loads(path.read_text())
            if data['status']!='failed':
                np.testing.assert_allclose(r['grid'][0]['first_N'],data['first_N'],rtol=1e-8)
    for j in range(5):
        errors=[abs(r['grid'][j]['error_pct']) for r in rows]
        bounds=[r['grid'][j]['upper_error_bound_pct'] for r in rows]
        assert np.all(np.array(errors)<=np.array(bounds)+1e-8)
        print(rows[0]['grid'][j]['steps'],sum(e<=.1 for e in errors),max(errors),max(bounds))
    (folder/'onset_refinement.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': main()
