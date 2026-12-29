"""Frozen random comparison of event stepping and a uniform 2000-step grid."""
from event_pilot import IntegratedCoupon,full,np,Path,json
import hashlib,csv,sys

root=Path(__file__).resolve().parent
folder=root/'step_results'
def sample():
    with (root/'progressive_labels.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['status']=='drop']
    assert len(rows)==1773
    return [rows[i] for i in np.random.default_rng(14027).choice(len(rows),20,replace=False)]

def manifest():
    return dict(seed=14027,steps=2000,limit_mm=3.,first_tolerance_pct=.1,peak_tolerance_pct=1.,
                cases=[int(r['index']) for r in sample()],
                hashes={name:hashlib.sha256((root/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
                        for name in ['progressive.py','integrated.py','membrane.py','design.py',
                                     'event_pilot.py','progressive_labels.csv','step_reference.py']})

def compare(r,ref):
    assert r['index']==int(ref['index']) and r['sha256']==ref['sha256'] and r['steps']==2000
    assert r['status'] in ('drop','limit','failed')
    out=dict(index=r['index'],status=r['status'],passed=False)
    if r['status']=='failed':
        out['reason']=r['reason']
        return out
    u,f,d=np.array(r['history']).T
    assert np.isfinite([u,f,d]).all() and u[0]==f[0]==d[0]==0
    assert np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0)
    np.testing.assert_allclose(u/.0015,np.rint(u/.0015),atol=1e-9,rtol=0)
    jumps=np.flatnonzero(np.diff(d)>0)
    assert len(jumps)==r['updates']==len(r['iterations'])-1
    assert d[-1]==sum(r['failed_modes']) and f[jumps[0]]==r['first_N']
    assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
    out['first_error_pct']=100*(float(ref['first_N'])/r['first_N']-1)
    if r['status']=='drop':
        assert f.max()==r['peak_N'] and f[-1]<=.9*f.max() and u[f.argmax()]==r['peak_mm']
        out['peak_error_pct']=100*(float(ref['peak_N'])/r['peak_N']-1)
        out['passed']=abs(out['first_error_pct'])<=.1 and abs(out['peak_error_pct'])<=1
    else:
        assert u[-1]==3 and r['peak_N'] is None
    return out

def main():
    plan=folder/'plan.json'
    if '--plan' in sys.argv:
        folder.mkdir(exist_ok=True)
        with plan.open('x') as f: f.write(json.dumps(manifest(),indent=2)+'\n')
    assert json.loads(plan.read_text())==manifest()
    d=dict(np.load(root.parent/'recovery/reproduced/candidates_v1.npz'))
    reports=[]
    for ref in sample():
        i=int(ref['index'])
        assert d['split'][i]=='train' and d['load'][i]==0 and d['sha256'][i]==ref['sha256']
        path=folder/f'{i}.json'
        if not path.exists() and '--run' in sys.argv:
            m=IntegratedCoupon(*full(d['hole'][i],d['counts'][i],int(d['base_plies'][i])))
            try:
                r=m.run(steps=2000)
                r['failed_modes']=r.pop('flags').sum(axis=0).tolist()
            except ArithmeticError as exc:
                r=dict(status='failed',reason=str(exc))
            r.update(index=i,steps=2000,sha256=ref['sha256'],iterations=m.iterations)
            compare(r,ref)
            tmp=path.with_suffix('.tmp')
            tmp.write_text(json.dumps(r,allow_nan=False)+'\n')
            tmp.replace(path)
        if path.exists():
            reports.append(compare(json.loads(path.read_text()),ref))
            print(reports[-1],flush=True)
    print('Pass',sum(row['passed'] for row in reports),'completed',len(reports),'planned',20)
    if reports:
        (folder/'report.json').write_text(json.dumps(reports,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': main()
