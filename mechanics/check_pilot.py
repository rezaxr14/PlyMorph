"""Collect experimental training pilots and recompute their first major drops."""
from pathlib import Path
import json,sys,subprocess
import numpy as np

root=Path(__file__).resolve().parents[1]
out=root/'mechanics/pilot_results'
out.mkdir(exist_ok=True)
if '--fetch' in sys.argv:
    cmd="""Set-Location D:/plymorph-experiments/labels/event_pilot
foreach($i in 29,39,0,2){Get-Content "$i.json" -Raw}"""
    data=subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),cmd])
    for line in data.splitlines():
        if not line.strip(): continue
        r=json.loads(line)
        i=int(r['index'])
        assert i in [29,39,0,2]
        (out/f'{i}.json').write_text(json.dumps(r,allow_nan=False)+'\n')
d=dict(np.load(root/'recovery/reproduced/candidates_v1.npz'))
for i in [29,39,0,2]:
    r=json.loads((out/f'{i}.json').read_text())
    assert r['sha256']==d['sha256'][i] and r['index']==i
    assert d['split'][i]=='train' and d['load'][i]==0
    assert r['status']=='drop' and max(r['iterations'])<=10
    u,f,count=np.array(r['history']).T
    assert np.all(np.diff(u)>=0) and np.all(np.diff(count)>=0)
    assert np.isclose(r['first_N'],r['linear_N'],rtol=1e-7)
    assert f.max()==r['peak_N'] and f[-1]<=.9*f.max()
    assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
    print(i,r['elements'],r['updates'],r['first_N'],r['peak_N'])
