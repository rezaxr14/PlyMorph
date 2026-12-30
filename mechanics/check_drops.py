"""Compare first-drop labels against the highest reaction through 3 mm."""
from compare_inverse import compare, folder, root, read
import numpy as np
import json

def audit(u, f, reference):
    assert u[-1] == 3 and np.all(np.diff(u) >= 0)
    assert np.isfinite(f).all()
    high = np.maximum.accumulate(f)
    row = dict(max_kN=float(high[-1]/1000), end_kN=float(f[-1]/1000),
               work_J=float(np.sum(np.diff(u)*(f[1:]+f[:-1])/2000)), drops={})
    for pct in (5,10,15,20,30,50):
        hits = np.flatnonzero((u>0) & (f <= (1-pct/100)*high))
        if len(hits):
            i = hits[0]
            row['drops'][pct] = dict(mm=float(u[i]), peak_kN=float(high[i]/1000),
                                    missed_pct=float(100*(1-high[i]/high[-1])))
    np.testing.assert_allclose(row['drops'][10]['peak_kN'],reference/1000,rtol=1e-8)
    return row

def collect():
    results = {}
    for seed in range(731,736):
        case = folder/'verified'/str(seed)
        ref = compare(case)
        _,u,f = np.loadtxt(case/'reaction.csv',delimiter=',',skiprows=1).T
        results[str(seed)] = audit(u,f,ref['shell_peak_N'])
    base = root/'coupon_results'
    for level in (1,2,4):
        path = base/f'extended_{level}.json'
        if not path.exists():
            continue
        r = read(path)
        original = read(base/f'coupon_12_{level}.json')
        history = np.array(r['history'])
        prefix = original['history']
        np.testing.assert_allclose(history[:len(prefix)],prefix,rtol=1e-8,atol=1e-9)
        u,f,d = history.T
        np.testing.assert_array_equal(np.sum(r['mode_history'],axis=1),d[np.r_[True,np.diff(d)>0]])
        results[f'thin_{1600*level**2}'] = audit(u,f,original['peak_N'])
    return results

if __name__ == '__main__':
    rows = collect()
    for key,row in rows.items():
        print(key, *(round(row[k],3) for k in ('max_kN','end_kN','work_J')),
              {p:round(v['missed_pct'],3) for p,v in row['drops'].items()})
    (root/'coupon_results'/'drop_audit.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
