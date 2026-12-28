"""Check generated maps against the entire feasible training pool."""
from nsga import Path,np,expand,project,evaluate
import json,hashlib,sys

def audit(folder):
    seen=set()
    for seed in range(731,736):
        with np.load(Path(__file__).parent/'nsga_results'/f'{seed}.npz') as d:
            seen.update(b.tobytes() for b,y in zip(d['blocks'],d['responses']) if y[2]<=15)
    results=[]
    for scale in range(3):
        unique=set()
        for seed in range(731,736):
            path=folder/f'flow_{seed}_{scale}.npz'
            with np.load(path) as d:
                maps,y=d['blocks'],d['responses']
            assert maps.shape==(64,5,9,5) and maps.dtype==np.uint8
            assert y.shape==(64,4) and np.isfinite(y).all() and (y[:,:2]>0).all()
            keys=set()
            for b,r in zip(maps,y):
                c=expand(b)
                assert np.array_equal(c,project(c))
                assert r[3]==int(b.tobytes() in seen)
                keys.add(b.tobytes())
            unique.update(keys)
            ok=np.flatnonzero(y[:,2]<=15)
            row=dict(seed=seed,scale=scale,unique=len(keys),novel_unique=len(keys-seen),
                     feasible=len(ok),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            if len(ok):
                j=int(ok[y[ok,0].argmax()])
                c=expand(maps[j])
                direct=evaluate((10,10,2),c,12,0.)
                np.testing.assert_allclose(y[j,:3],[direct[k] for k in
                    ('linear_fpf_N','linear_fiber_N','mesh_mass_pct')],rtol=1e-8)
                fine=evaluate((10,10,2),c,12,0.,refine=2)
                row.update(index=j,first_N=float(y[j,0]),mass_pct=float(y[j,2]),
                           trained=bool(y[j,3]),fine_N=fine['linear_fpf_N'],
                           fine_mass_pct=fine['mesh_mass_pct'])
            results.append(row)
        print(scale,len(unique),len(unique-seen),flush=True)
    (folder/'audit.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':
    audit(Path(sys.argv[1]))
