"""Continue thin reference coupons beyond the first drop without changing archived labels."""
from coupon_refinement import IntegratedCoupon,coupon,np,out,json,ProcessPoolExecutor

class Trace(IntegratedCoupon):
    def __init__(self,*args):
        super().__init__(*args)
        self.trace=[]

    def equilibrium(self,flags,positive):
        result=super().equilibrium(flags,positive)
        self.trace.append(flags.sum(axis=0).tolist())
        return result

def run(level):
    original=json.loads((out/f'coupon_12_{level}.json').read_text())
    model=Trace(*coupon(level,12))
    r=model.run(limit=3.,drop=float(np.nextafter(1.,0.)))
    assert r['status']=='limit' and r['history'][-1][0]==3
    r['failed_modes']=r.pop('flags').sum(0).tolist()
    r.update(mode_history=model.trace,iterations=model.iterations,level=level)
    history=np.array(r['history'])
    prefix=np.array(original['history'])
    np.testing.assert_allclose(history[:len(prefix)],prefix,rtol=1e-8,atol=1e-9)
    u,f,d=history.T
    assert np.isfinite(history).all() and np.all(np.diff(d)>=0) and np.all(np.diff(u)>=0)
    assert (np.array(model.trace).sum(1)==d[np.r_[True,np.diff(d)>0]]).all()
    assert len(model.trace)==r['updates']+1
    events={}
    for pct in [5,10,15,20,30,50]:
        ids=np.flatnonzero((u>0)&(f<=(1-pct/100)*np.maximum.accumulate(f)))
        if len(ids):
            j=int(ids[0])
            events[pct]=dict(peak_N=float(f[:j].max()),drop_mm=float(u[j]),
                             later_max_N=float(f[j:].max()),flags=int(d[j]))
    assert events[10]['peak_N']==original['peak_N']
    r.update(drops=events,maximum_N=float(f.max()),maximum_mm=float(u[f.argmax()]))
    tmp=out/f'extended_{level}.tmp'
    tmp.write_text(json.dumps(r,allow_nan=False)+'\n')
    tmp.replace(tmp.with_suffix('.json'))
    print(level,r['maximum_N'],events[10],r['updates'],flush=True)

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(run,[1,2,4]))
