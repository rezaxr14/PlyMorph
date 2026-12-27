"""Retry the double-strip benchmark without changing degradation or sign tolerance."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from benchmark import ROOT,read
from progressive import Coupon
import json
from pathlib import Path

if __name__=='__main__':
    model=Coupon(*read(ROOT/'double/model.inp'),pivot=True)
    result=model.run()
    result['failed_orientation_modes']=result.pop('flags').sum(axis=0).tolist()
    result['pivots']=model.pivots
    target=Path(__file__).resolve().parents[1]/'.venv/double_pivot.json'
    target.write_text(json.dumps(result,allow_nan=False))
    print(result['status'],result['peak_N'],model.pivots)
