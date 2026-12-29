"""Centered rectangular envelopes on the same lattice as the fixed-circle search."""
from nsga import np,Path,expand,project,evaluate
import json,hashlib,itertools
root=Path(__file__).resolve().parent

def targets():
    for method in ['nsga','flow']:
        base=root/(method+'_results')
        for r in json.loads((base/'audit.json').read_text()):
            name=str(r['seed']) if method=='nsga' else 'flow_%d_%d'%(r['seed'],r['scale'])
            path=base/(name+'.npz')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']
            with np.load(path) as d:
                blocks=d['blocks'][r['index']]
            yield name,int(blocks.sum()),r['mass_pct']

def shapes():
    x,y=np.ogrid[:9,:5]
    for w,h in itertools.product(range(2,10),range(2,6)):
        # Same conservative square clearance as project for this radius.
        outer=(x<w)&(y<h)&(x*x+y*y>=4)
        if not outer.any(): continue
        yield (w,h,0,0),outer,np.zeros_like(outer)
        for u,v in itertools.product(range(1,w),range(1,h)):
            # Require a full block of underlying reinforcement at both edges.
            inner=(x<u)&(y<v)&(np.maximum(x-1,0)**2+np.maximum(y-1,0)**2>=4)
            if inner.any(): yield (w,h,u,v),outer,inner

def candidates(areas):
    seen=set()
    for dims,outer,inner in shapes():
        area=int(outer.sum()+inner.sum())
        if area not in areas: continue
        for i,j in itertools.product(range(5),range(5) if inner.any() else [-1]):
            b=np.zeros((5,9,5),np.uint8)
            b[i]+=outer
            if j>=0: b[j]+=inner
            if b.tobytes() in seen: continue
            seen.add(b.tobytes())
            c=expand(b)
            assert np.array_equal(c,project(c))
            yield (area,*dims,i,j),c

if __name__=='__main__':
    import sys
    from collections import Counter
    targets_list=list(targets())
    areas=Counter(a for _,a,_ in targets_list)
    jobs=list(candidates(areas))
    counts=Counter(k[0] for k,c in jobs)
    print(dict(areas),dict(counts),flush=True)
    if '--solve' in sys.argv:
        for k,c in jobs:
            path=Path('_'.join(map(str,k))+'.json')
            digest=hashlib.sha256(c.tobytes()).hexdigest()
            if path.exists():
                assert json.loads(path.read_text())['sha256']==digest
                continue
            r=evaluate((10,10,2),c,12,0.)
            r.update(params=k,sha256=digest)
            temp=path.with_suffix('.tmp')
            temp.write_text(json.dumps(r,allow_nan=False)+'\n')
            temp.replace(path)
