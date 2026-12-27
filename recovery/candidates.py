"""Generate replacement candidate maps, without simulation labels."""
import hashlib
from pathlib import Path
import numpy as np

ANGLES=(0,15,30,45,60)
SEED=14027
N=16384

def generate():
    rng=np.random.default_rng(SEED)
    x,y=np.meshgrid((np.arange(36)-17.5)*2.5,(np.arange(20)-9.5)*2.5,indexing='ij')
    hashes=set()
    records=[]
    while len(records)<N:
        a,b,n=int(rng.integers(6,21)),int(rng.integers(6,15)),int(rng.integers(2,7))
        hole=(abs(x)/a)**n+(abs(y)/b)**n<1
        budget=int(rng.choice([5,10,15,20]))
        base=int(rng.choice([12,16]))
        c=np.zeros((5,36,20),dtype=np.uint8)
        w,h=int(rng.integers(2,10)),int(rng.integers(2,6))
        gap=int(rng.integers(h)) if rng.random()<.5 else 0
        for level in range(2):
            if level:
                if h-gap<3 or rng.random()<.35: break
                w=int(rng.integers(1,w))
                gap=gap+1 if gap else 0
                h=int(rng.integers(gap+1,h))
            mask=(abs(x)<5*w)&(abs(y)<5*h)&(abs(y)>5*gap)&~hole
            if not mask.any(): break
            c[int(rng.integers(5)),mask]+=1
        mass=100*4*6.25*c.sum()/(base*(10000-6.25*hole.sum()))
        if mass<=0 or mass>budget: continue
        key=hashlib.sha256(bytes([a,b,n,base])+c.tobytes()).hexdigest()
        if key in hashes: continue
        hashes.add(key)
        load=float(rng.choice([0,.25,.5,1]))
        split=('ood_shape' if n>=5 or 1.8<=a/b<=2.2 else 'ood_load' if load==.5
               else ['train']*8+['val','test'])
        if isinstance(split,list): split=split[int(key[:8],16)%10]
        records.append((c,(a,b,n),base,budget,mass,load,split,key))
    return dict(zip(('counts','hole','base_plies','budget_pct','mass_pct','load','split','sha256'),
                    map(np.asarray,zip(*records))))

def check(d):
    c=d['counts']
    assert c.shape==(N,5,36,20) and len(set(d['sha256']))==N
    assert np.array_equal(c,c[:,:,::-1,:]) and np.array_equal(c,c[:,:,:,::-1])
    assert c.sum(axis=1).max()<=2 and np.all(d['mass_pct']<=d['budget_pct'])
    a,b,n=d['hole'].T[:,:,None,None]
    x,y=np.ogrid[-17.5:18,-9.5:10]
    hole=(abs(x)*2.5/a)**n+(abs(y)*2.5/b)**n<1
    assert not c.sum(axis=1)[hole].any()
    shape=(n.ravel()>=5)|((a/b>=1.8)&(a/b<=2.2)).ravel()
    assert np.array_equal(shape,d['split']=='ood_shape')
    assert np.array_equal(~shape&(d['load']==.5),d['split']=='ood_load')
    print(np.unique(d['split'],return_counts=True))

if __name__=='__main__':
    data=generate()
    check(data)
    dest=Path(__file__).parent/'reproduced/candidates_v1.npz'
    np.savez_compressed(dest,**data)
    print(dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())
