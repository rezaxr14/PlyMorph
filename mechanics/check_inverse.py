from pathlib import Path
from screen_pool import pool
from design import evaluate
from scipy.stats import spearmanr
import numpy as np
import subprocess,sys,json

root=Path(__file__).resolve().parents[1]
out=root/'mechanics/inverse_results'
out.mkdir(exist_ok=True)
if '--fetch' in sys.argv:
    cmd='Get-Content D:/plymorph-experiments/labels/inverse_screen.json -Raw'
    data=subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),cmd])
    (out/'pools.json').write_text(json.dumps(json.loads(data))+'\n')
data=json.loads((out/'pools.json').read_text())
assert len(data)==5
designs=[]
summary=[]
for seed,batch in enumerate(data,731):
    info=batch['report']
    keys,c=pool(seed)
    rows=batch['rows']
    assert [r['sha256'] for r in rows]==keys and len(set(keys))==128
    assert info['seed']==seed and all(r['mass_pct']<=15 for r in rows)
    pred=np.array([r['predicted_N'] for r in rows])
    truth=np.array([r['first_N'] for r in rows])
    top=np.argsort(-pred)[:8]
    opt=np.argsort(-truth)[:8]
    best=top[np.argmax(truth[top])]
    assert info['selected']==best and opt[0]==info['oracle']
    assert np.isclose(info['rho'],spearmanr(pred,truth).statistic)
    assert info['top8_recall']==len(set(top)&set(opt))/8
    assert np.isclose(info['regret_pct'],100*(1-truth[best]/truth.max()))
    designs.append(c[best])
    check=evaluate((10,10,2),c[best],12,0)
    assert np.isclose(check['linear_fpf_N'],truth[best],rtol=1e-8)
    fine=evaluate((10,10,2),c[best],12,0,refine=2)
    summary.append(dict(**info,sha256=keys[best],mass_pct=check['mesh_mass_pct'],
                        fine_mass_pct=fine['mesh_mass_pct'],fine_N=fine['linear_fpf_N']))
    print(seed,info['rho'],info['top8_recall'],info['regret_pct'],truth[best],fine['linear_fpf_N'])
(out/'selected.json').write_text(json.dumps(summary,indent=2)+'\n')
np.savez_compressed(out/'selected.npz',counts=np.stack(designs),seed=np.arange(731,736))
