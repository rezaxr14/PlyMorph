"""NSGA-II for the fixed circle screening task. Strength objectives are linear proxies."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
from pathlib import Path
import numpy as np
from projection import project
from screen_pool import pool
from design import evaluate

def rank(values):
    """Minimize each column. Return nondomination layer and normalized crowding."""
    a=np.asarray(values,float)
    if a.ndim!=2 or not np.isfinite(a).all(): raise ValueError('Invalid objective vectors')
    beats=(a[:,None]<=a[None]).all(2)&(a[:,None]<a[None]).any(2)
    losses=beats.sum(0)
    levels=np.full(len(a),-1)
    distance=np.zeros(len(a))
    for level in range(len(a)):
        ids=np.flatnonzero((losses==0)&(levels<0))
        if not len(ids): break
        levels[ids]=level
        losses-=beats[ids].sum(0)
        for col in a.T:
            order=ids[np.argsort(col[ids],kind='stable')]
            z=col[order]
            if z[-1]==z[0]: continue
            distance[order[[0,-1]]]=np.inf
            distance[order[1:-1]]+=(z[2:]-z[:-2])/(z[-1]-z[0])
    assert np.all(levels>=0)
    return levels,distance

def expand(blocks):
    q=blocks.repeat(2,1).repeat(2,2)
    half=np.concatenate([q[:,::-1],q],1)
    return np.concatenate([half[:,:,::-1],half],2)

def mutate(left,right,rng):
    z=left.copy()
    x,y=rng.integers([9,5])
    sx,sy=rng.integers([1,1],[10-x,6-y])
    z[:,x:x+sx,y:y+sy]=right[:,x:x+sx,y:y+sy]
    for _ in range(rng.integers(1,6)):
        i,j=rng.integers([9,5])
        z[:,i,j]=0
        if rng.random()<.8:
            z[rng.integers(5),i,j]=1
            if rng.random()<.25: z[rng.integers(5),i,j]+=1
    return project(expand(z))[:,18::2,10::2].copy()

def optimize(seed,budget=500,size=50):
    if not 2<=size<=min(128,budget) or budget%size: raise ValueError('Incomplete generation')
    rng=np.random.default_rng(seed)
    maps=[m[:,18::2,10::2].copy() for m in pool(seed)[1][:size]]
    seen={m.tobytes() for m in maps}
    rows=[]
    parents=np.array([],int)
    for start in range(0,budget,size):
        if start:
            levels,distance=rank(obj[parents])
            def tournament():
                pair=rng.choice(len(parents),2,replace=False)
                return maps[parents[min(pair,key=lambda i:(levels[i],-distance[i]))]]
            for attempt in range(10000):
                child=mutate(tournament(),tournament(),rng)
                key=child.tobytes()
                if key in seen or not child.any(): continue
                seen.add(key)
                maps.append(child)
                if len(maps)==start+size: break
            else: raise RuntimeError('Could not fill population')
        for m in maps[start:]:
            r=evaluate((10,10,2),expand(m),12,0.)
            rows.append([r['linear_fpf_N'],r['linear_fiber_N'],r['mesh_mass_pct']])
        obj=np.asarray(rows)*[-1,-1,1]
        joint=np.r_[parents,np.arange(start,start+size)]
        joint=joint[obj[joint,2]<=15]
        if len(joint)<2: raise ValueError('Insufficient feasible designs')
        level,crowd=rank(obj[joint])
        parents=joint[np.lexsort((-crowd,level))[:size]]
        print(seed,start+size,-obj[parents,0].min(),flush=True)
    return dict(blocks=np.stack(maps),responses=np.array(rows),parents=parents,seed=seed)

if __name__=='__main__':
    out=Path('nsga_linear')
    out.mkdir(exist_ok=True)
    for seed in range(731,736):
        path=out/f'{seed}.npz'
        if path.exists(): continue
        result=optimize(seed)
        tmp=path.with_suffix('.tmp.npz')
        np.savez_compressed(tmp,**result)
        tmp.replace(path)
