"""Transversely free grip diagnostic with one rigid translation removed."""
from integrated import IntegratedCoupon
from benchmark import read
from pathlib import Path
import numpy as np
import json
from concurrent.futures import ProcessPoolExecutor

class Sliding(IntegratedCoupon):
    def __init__(self,*args):
        super().__init__(*args)
        nodes=args[0]
        fixed=np.zeros(nodes.size,bool)
        fixed[::2]=np.isclose(abs(nodes[:,0]),100)
        assert np.isclose(nodes[2530,0],-100)
        fixed[2*2530+1]=True
        self.free=np.flatnonzero(~fixed)

def run(case):
    folder=Path(case)
    model=Sliding(*read(folder/'model.inp'))
    try:
        r=model.run()
        r['failed_orientation_modes']=r.pop('flags').sum(axis=0).tolist()
    except ArithmeticError as e:
        r=dict(status='failed',reason=str(e))
    r['iterations']=model.iterations
    (folder/'sliding.json').write_text(json.dumps(r,allow_nan=False))
    return case,r['status']

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        for item in pool.map(run,['single_thick','overlap']):
            print(item,flush=True)
