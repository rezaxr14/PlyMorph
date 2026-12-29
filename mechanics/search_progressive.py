"""Evaluate the best feasible coarse onset per trial under progressive damage."""
from event_pilot import full,IntegratedCoupon,np,Path,json,ProcessPoolExecutor
from nsga import expand
import hashlib

root=Path(__file__).resolve().parent

def simulate(job):
    method,row=job
    seed=row['seed']
    name=str(seed) if method=='nsga' else f"flow_{seed}_{row['scale']}"
    path=root/(method+'_results')/(name+'.npz')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
    with np.load(path) as data:
        y=data['responses']
        j=int(np.argmax(np.where(y[:,2]<=15,y[:,0],-np.inf)))
        assert j==row['index'] and y[j,2]<=15
        counts=expand(data['blocks'][j])
    digest=hashlib.sha256(counts.tobytes()).hexdigest()
    out=Path('progressive_'+name+'.json')
    if out.exists():
        old=json.loads(out.read_text())
        assert old['sha256']==digest and old['source']==row['sha256']
        return name,old['status'],old.get('peak_N')
    m=IntegratedCoupon(*full((10,10,2),counts,12))
    try:
        r=m.run()
        r['failed_modes']=r.pop('flags').sum(axis=0).tolist()
        assert np.isclose(r['first_N'],y[j,0],rtol=1e-7)
        if r['status']=='drop':
            u,f,d=np.array(r['history']).T
            assert np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0)
            assert f.max()==r['peak_N'] and f[-1]<=.9*f.max()
            assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
    except ArithmeticError as e:
        r=dict(status='failed',reason=str(e))
    r.update(seed=seed,scale=row.get('scale'),method=method,index=j,source=row['sha256'],
             sha256=digest,mass_pct=float(y[j,2]),iterations=m.iterations)
    tmp=out.with_suffix('.tmp')
    tmp.write_text(json.dumps(r,allow_nan=False)+'\n')
    tmp.replace(out)
    return name,r['status'],r.get('peak_N')

if __name__=='__main__':
    jobs=[(method,r) for method in ('nsga','flow') for r in
          json.loads((root/(method+'_results')/'audit.json').read_text())]
    jobs.sort(key=lambda job:job[1]['seed'])
    assert len(jobs)==20
    with ProcessPoolExecutor(4) as workers:
        for result in workers.map(simulate,jobs): print(result,flush=True)
