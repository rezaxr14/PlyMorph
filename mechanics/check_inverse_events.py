"""Check the five full-plane selected histories and link them to screening records."""
import sys,subprocess,json,hashlib
from pathlib import Path
import numpy as np
folder=Path(__file__).parent/'inverse_results'
if '--fetch' in sys.argv:
    ps="""Set-Location D:/plymorph-experiments/labels
foreach($i in 731..735){Get-Content "inverse_$i.json" -Raw}"""
    raw=subprocess.check_output([sys.executable,str(folder.parents[1]/'recovery/remote.py'),ps])
    runs=[json.loads(line) for line in raw.splitlines() if line.strip()]
    assert len(runs)==5
    for i,r in enumerate(runs,731):
        assert r['seed']==i
        (folder/f'event_{i}.json').write_text(json.dumps(r,allow_nan=False)+'\n')
maps=np.load(folder/'selected.npz')
selected=json.loads((folder/'selected.json').read_text())
assert len(selected)==len(maps['counts'])==5
for i,ref in enumerate(selected):
    seed=731+i
    r=json.loads((folder/f'event_{seed}.json').read_text())
    assert maps['seed'][i]==r['seed']==ref['seed']==seed
    assert r['sha256']==ref['sha256']==hashlib.sha256(maps['counts'][i].tobytes()).hexdigest()
    assert r['status']=='drop' and max(r['iterations'])<=10
    u,f,d=np.array(r['history']).T
    assert np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0)
    assert np.isclose(r['first_N'],ref['selected_first_N'],rtol=1e-7)
    assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1]) and f[-1]<=.9*f.max()
    assert f.max()==r['peak_N'] and u[f.argmax()]==r['peak_mm']
    print(seed,r['first_N'],r['fiber_N'],r['peak_N'],r['peak_mm'])
