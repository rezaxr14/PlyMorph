"""Run full-plane instantaneous damage on the original aligned meshes."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import json,traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from benchmark import read
from progressive import Coupon

def run(case):
    try:
        data=read(Path(case)/'model.inp')
        result=Coupon(*data).run()
        flags=result.pop('flags')
        result['failed_orientation_modes']=flags.sum(axis=0).tolist()
    except Exception:
        result={'status':'failed','reason':traceback.format_exc()}
    path=Path(case)/'event.json'
    path.with_suffix('.tmp').write_text(json.dumps(result,allow_nan=False))
    path.with_suffix('.tmp').replace(path)
    return case,result['status']

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        for case,status in pool.map(run,['full','single_thick','double','overlap']):
            print(case,status,flush=True)
