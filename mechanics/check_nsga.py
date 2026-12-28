"""Audit linear evolutionary runs and re-evaluate selected designs at twice the resolution."""
from nsga import np,Path,expand,rank,project,evaluate
import json,hashlib
folder=Path(__file__).parent/'nsga_results'

def audit(seed):
    path=folder/f'{seed}.npz'
    data=np.load(path)
    blocks,y,ids=data['blocks'],data['responses'],data['parents']
    assert data['seed']==seed and len(blocks)==len(y)==500 and len(ids)==50
    assert np.isfinite(y).all() and (y>0).all()
    assert len(set(b.tobytes() for b in blocks))==500
    for b in blocks: assert np.array_equal(expand(b),project(expand(b)))
    ref=json.loads((folder.parent/'inverse_results/pools.json').read_text())[seed-731]['rows']
    for j in range(50):
        c=expand(blocks[j])
        assert hashlib.sha256(c.tobytes()).hexdigest()==ref[j]['sha256']
        assert np.isclose(y[j,0],ref[j]['first_N'],rtol=1e-7)
    feasible=np.flatnonzero(y[:,2]<=15)
    layers,_=rank(y[feasible]*[-1,-1,1])
    front=feasible[layers==0]
    best=int(feasible[y[feasible,0].argmax()])
    assert best in front
    c=expand(blocks[best])
    check=evaluate((10,10,2),c,12,0.)
    np.testing.assert_allclose(y[best],[check['linear_fpf_N'],check['linear_fiber_N'],check['mesh_mass_pct']],rtol=1e-8)
    fine=evaluate((10,10,2),c,12,0.,refine=2)
    return dict(seed=seed,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),feasible=len(feasible),
                nondominated=len(front),index=best,mass_pct=float(y[best,2]),first_N=float(y[best,0]),
                fiber_N=float(y[best,1]),fine_N=fine['linear_fpf_N'],fine_mass_pct=fine['mesh_mass_pct'],
                best_initial_N=float(y[:50,0].max()),best_at_128_N=float(y[:128,0].max()))

if __name__=='__main__':
    table=[audit(s) for s in range(731,736)]
    for row in table: print(row['seed'],*[round(row[k],2) for k in ['best_initial_N','best_at_128_N','first_N','fine_N','mass_pct']])
    (folder/'audit.json').write_text(json.dumps(table,indent=2)+'\n')
