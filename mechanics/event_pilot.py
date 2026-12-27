"""Full-plane uniaxial progressive screening pilot. Experimental labels only."""
from integrated import IntegratedCoupon
from design import ANGLES,mesh,laminate
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import json

def full(hole,counts,base):
    v,c=mesh(*map(int,hole))
    p=laminate(v,c,counts,base)
    signs=np.array([[1,1],[-1,1],[-1,-1],[1,-1]])
    nodes,ids=np.unique((signs[:,None]*v).reshape(-1,2),axis=0,return_inverse=True)
    cells=np.vstack([block[c[:,::-1] if j%2 else c] for j,block in enumerate(ids.reshape(4,-1))])
    return nodes,cells,ANGLES,np.tile(p,(4,1))

def run(job):
    i,hole,counts,base,sha,linear=job
    args=full(hole,counts,base)
    model=IntegratedCoupon(*args)
    try:
        r=model.run()
        r['failed_modes']=r.pop('flags').sum(axis=0).tolist()
        if not np.isclose(r['first_N'],linear,rtol=1e-7):
            raise ArithmeticError('First event inconsistent with linear model')
    except ArithmeticError as exc:
        r=dict(status='failed',reason=str(exc))
    r.update(index=i,sha256=sha,linear_N=linear,elements=len(args[1]),iterations=model.iterations)
    tmp=Path('event_pilot')/f'{i}.tmp'
    tmp.write_text(json.dumps(r,allow_nan=False))
    tmp.replace(tmp.with_suffix('.json'))
    return i,r['status'],r.get('peak_N')

if __name__=='__main__':
    d=dict(np.load('candidates_v1.npz'))
    rows=[json.loads(line) for line in Path('linear_v1/00000.jsonl').read_text().splitlines()]
    jobs=[]
    for base in (12,16):
        for r in rows:
            i=r['index']
            if d['split'][i]=='train' and d['load'][i]==0 and d['base_plies'][i]==base and r['within_mesh_budget']:
                assert r['sha256']==d['sha256'][i]
                jobs.append((i,d['hole'][i],d['counts'][i],base,r['sha256'],r['linear_fpf_N']))
                if sum(j[3]==base for j in jobs)==2: break
    assert len(jobs)==4
    Path('event_pilot').mkdir(exist_ok=True)
    print([j[0] for j in jobs],flush=True)
    with ProcessPoolExecutor(4) as pool:
        for item in pool.map(run,jobs): print(item,flush=True)
