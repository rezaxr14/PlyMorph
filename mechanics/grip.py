"""Fixed-count grip grading with independent axial and transverse spacing controls."""
from integrated import IntegratedCoupon
from benchmark import read
from membrane import solve,gradients
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

def grade(data,sx,sy):
    original,c,a,p=data
    v=original.copy()
    x,y=np.abs(original).T
    cols=np.unique(x[x>75])
    assert len(cols)>=5
    end=cols[-1]
    assert end==100
    dx=end-cols[-2]
    dy=25-np.unique(y[x==100])[-2]
    # Shift the penultimate axial column, distributing compensation over
    # three adjacent columns. Taper the transverse shift toward the interior.
    w=np.clip((x-cols[-5])/(cols[-2]-cols[-5]),0,1)
    v[:,0]+=np.sign(original[:,0])*(1-sx)*dx*w*(x<end)
    v[:,1]+=np.sign(original[:,1])*(1-sy)*dy*w*np.isclose(y,25-dy)
    assert np.array_equal(v[x<=75],original[x<=75])
    assert np.all(p[w[c].max(axis=1)>0].sum(axis=1)==12)
    for r in [-1,1]:
        for s in [-1,1]: gradients(v[c],r,s)
    return v,c,a,p

def run(job):
    case,sx,sy=job
    src=read(Path(case)/'model.inp')
    data=grade(src,sx,sy)
    linear=solve(*data)
    model=IntegratedCoupon(*data)
    try:
        result=model.run()
        result['failed_modes']=result.pop('flags').sum(axis=0).tolist()
    except ArithmeticError as exc:
        result=dict(status='failed',reason=str(exc))
    result.update(case=case,sx=sx,sy=sy,linear=linear,iterations=model.iterations)
    dest=Path(case)/f'grip_{sx:g}_{sy:g}.json'
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,allow_nan=False))
    tmp.replace(dest)
    return case,sx,sy,result['status'],result.get('peak_N')

if __name__=='__main__':
    jobs=[(case,sx,sy) for sx,sy in [(.5,.5),(1.5,1.5),(.5,1),(1,.5)]
          for case in ['single_thick','overlap']]
    with ProcessPoolExecutor(8) as pool:
        for result in pool.map(run,jobs): print(result,flush=True)
