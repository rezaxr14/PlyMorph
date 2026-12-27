"""Separate fixed geometry subdivision from centroid reassignment."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import numpy as np
from design import ANGLES,mesh,laminate
from membrane import solve

def subdivide(nodes,conn):
    edges=np.stack([conn,np.roll(conn,-1,axis=1)],axis=2).reshape(-1,2)
    pairs,rev=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True)
    mid=rev.reshape(-1,4)+len(nodes)
    center=len(nodes)+len(pairs)+np.arange(len(conn))
    verts=np.vstack([nodes,nodes[pairs].mean(1),nodes[conn].mean(1)])
    cells=np.stack([conn,mid,np.broadcast_to(center[:,None],conn.shape),
                    np.roll(mid,1,axis=1)],axis=2).reshape(-1,4)
    return verts,cells

def compare(job):
    i,hole,counts,base,load,key=job
    v,c=mesh(*map(int,hole))
    p=laminate(v,c,counts,base)
    vf,cf=subdivide(v,c)
    carry=np.repeat(p,4,axis=0)
    remap=laminate(vf,cf,counts,base)
    def predict(layers):
        return solve(vf,cf,ANGLES,layers,float(load),quarter=True)
    fixed=predict(carry)
    changed=int(np.any(carry!=remap,axis=1).sum())
    return dict(index=i,sha256=str(key),fixed=fixed,changed=changed,
                remap=predict(remap) if changed else fixed)

if __name__=='__main__':
    d=dict(np.load('candidates_v1.npz'))
    idx=np.flatnonzero(d['split'][:1024]=='train')
    jobs=((int(i),*(d[k][i] for k in ['hole','counts','base_plies','load','sha256'])) for i in idx)
    with ProcessPoolExecutor(8) as pool,open('nested.tmp','w') as out:
        for row in pool.map(compare,jobs):
            print(json.dumps(row,allow_nan=False),file=out,flush=True)
    Path('nested.tmp').replace('nested.jsonl')
