"""Join only audited histories. The same rectangle may be reused across trials."""
from nsga import expand,Path,np
import csv,hashlib,json,sys

root=Path(__file__).resolve().parent
dest=root/'search_results'
work=root.parent/'.venv'

def check(filename,key,onset,rect=False):
    saved=dest/filename
    src=work/('rectangles' if rect else 'search')/filename
    if '--collect' not in sys.argv or not src.exists(): src=saved
    if not src.exists(): return 'pending',None
    r=json.loads(src.read_text())
    assert r['sha256']==key
    status=r['status']
    assert status in ('drop','limit','failed')
    if status=='failed':
        assert r['reason']
    else:
        u,f,d=np.array(r['history']).T
        assert np.isfinite([u,f,d]).all() and u[0]==f[0]==d[0]==0
        assert np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0)
        assert np.isclose(r['first_N'],float(onset),rtol=1e-7)
        assert d[-1]==sum(r['failed_modes'])
        assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
        if status=='drop':
            assert f[-1]<=.9*f.max()==.9*r['peak_N'] and u[f.argmax()]==r['peak_mm']
        else:
            assert u[-1]==3 and f[-1]>.9*f.max() and r['peak_N'] is None
    if saved.exists(): assert json.loads(saved.read_text())==r
    elif '--collect' in sys.argv: saved.write_text(src.read_text())
    return status,r.get('peak_N')

def main():
    with (root/'rectangle_results/pairs.csv').open() as f:
        pairs=list(csv.DictReader(f))
    assert len(set(r['name'] for r in pairs))==len(pairs)==20
    rows=[]
    for p in pairs:
        name=p['name']
        base=root/('nsga_results' if name.isdigit() else 'flow_results')
        with np.load(base/(name+'.npz')) as data:
            y=data['responses']
            j=np.argmax(np.where(y[:,2]<=15,y[:,0],-np.inf))
            b=data['blocks'][j]
            assert b.sum()==int(p['blocks']) and y[j,0]==float(p['free_first_N'])
        key=hashlib.sha256(expand(b).tobytes()).hexdigest()
        fs,fp=check('progressive_'+name+'.json',key,p['free_first_N'])
        rs,rp=check('rect_'+p['blocks']+'.json',p['rectangle'],p['rect_first_N'],True)
        gain=100*(fp/rp-1) if fp and rp else None
        rows.append(dict(name=name,blocks=p['blocks'],free_status=fs,rect_status=rs,
                         free_peak_N=fp,rect_peak_N=rp,peak_gain_pct=gain))
        if fp or rp: print(name,fp,rp,gain)
    path=dest/'comparison.csv'
    if '--collect' in sys.argv:
        with path.open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    with path.open() as f:
        assert list(csv.DictReader(f))==[{k:str(v) if v is not None else '' for k,v in r.items()} for r in rows]
    if '--collect' in sys.argv:
        from area_summary import write_summary
        write_summary()
    print('Matched peaks',sum(r['peak_gain_pct'] is not None for r in rows),'of',len(rows))

if __name__=='__main__': main()
