"""Unreinforced Schlaepfer-Kress coupons. Equal spacing in parameter space at successive resolutions."""
from integrated import IntegratedCoupon,np,json,Path
from membrane import solve,gradients
from time import perf_counter
from concurrent.futures import ProcessPoolExecutor
import sys

out=Path(__file__).parent/'coupon_results'

def coupon(level,plies,*,arm_columns=None):
    assert level in (1,2,4) and plies in (12,24)
    m=10*level
    t=np.linspace(0,25,m+1)
    theta=np.linspace(0,np.pi/2,2*m+1)
    inner=10*np.column_stack((np.cos(theta),np.sin(theta)))
    inner[-1,0]=0
    outer=np.column_stack((np.r_[np.full(m,25),t[::-1]],np.r_[t,np.full(m,25)]))
    ring=np.linspace(inner,outer,m+1)
    k=2*m+1
    i=np.arange(k*m).reshape(m,k)[:,:-1].ravel()
    conn=i[:,None]+[0,k,k+1,1]
    columns = 2*m if arm_columns is None else arm_columns
    assert columns>0
    x=np.linspace(25,100,columns+1)[1:]
    wing=np.stack(np.meshgrid(x,t,indexing='ij'),axis=-1).reshape(-1,2)
    ids=np.r_[m*k+np.arange(m+1),ring.size//2+np.arange(len(wing))].reshape(-1,m+1)
    arm=np.stack([ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]],axis=-1)
    v=np.vstack((ring.reshape(-1,2),wing))
    c=np.vstack((conn,arm.reshape(-1,4)))
    signs=np.array([[1,1],[-1,1],[-1,-1],[1,-1]])
    nodes,ix=np.unique((v*signs[:,None]).reshape(-1,2),axis=0,return_inverse=True)
    cells=np.vstack([block[c[:,::-1] if j%2 else c] for j,block in enumerate(ix.reshape(4,-1))])
    assert len(cells)==4*m*(2*m+columns)
    for r in [-1,1]:
        for s in [-1,1]: gradients(nodes[cells],r,s)
    area=4*gradients(nodes[cells],0,0)[1].sum()
    np.testing.assert_allclose(area,10000-400*m*np.sin(np.pi/(4*m)),rtol=1e-10)
    return nodes,cells,[-45,0,45],np.full((len(cells),3),plies//3)

def run(job):
    level,plies=job
    path=out/f'coupon_{plies}_{level}.json'
    if path.exists(): return path.name
    args=coupon(level,plies)
    linear=solve(*args)
    start=perf_counter()
    model=IntegratedCoupon(*args)
    try:
        r=model.run(limit=3.)
        r['failed_modes']=r.pop('flags').sum(axis=0).tolist()
        assert np.isclose(r['first_N'],linear['linear_fpf_N'],rtol=1e-7)
    except ArithmeticError as e:
        r=dict(status='failed',reason=str(e))
    r.update(plies=plies,level=level,elements=len(args[1]),seconds=perf_counter()-start,
             linear=linear,iterations=model.iterations)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(r,allow_nan=False)+'\n')
    tmp.replace(path)
    return path.name,r['status'],r.get('peak_N'),r['seconds']

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    jobs=[(level,plies) for level in (1,2) for plies in (12,24)]
    if '--fine' in sys.argv:
        jobs=[(4,12),(4,24)]
    if '--run' in sys.argv:
        with ProcessPoolExecutor(2) as pool:
            for result in pool.map(run,jobs): print(result,flush=True)
    else:
        for job in jobs: print(job,solve(*coupon(*job)),flush=True)
