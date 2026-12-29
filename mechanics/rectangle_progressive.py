"""Simulate each distinct rectangular reference selected by screening onset."""
from event_pilot import full,IntegratedCoupon,np,Path,json
from rectangle_reference import candidates,root
import csv,hashlib

def main():
    folder=root/'rectangle_results'
    with (folder/'pairs.csv').open() as f:
        refs={int(r['blocks']):r for r in csv.DictReader(f)}
    hits=set()
    for k,c in candidates(set(refs)):
        area=k[0]
        row=refs[area]
        digest=hashlib.sha256(c.tobytes()).hexdigest()
        if digest!=row['rectangle']: continue
        hits.add(area)
        path=Path(f'rect_{area}.json')
        if path.exists():
            assert json.loads(path.read_text())['sha256']==digest
            continue
        model=IntegratedCoupon(*full((10,10,2),c,12))
        try:
            r=model.run()
            r['failed_modes']=r.pop('flags').sum(axis=0).tolist()
            assert np.isclose(r['first_N'],float(row['rect_first_N']),rtol=1e-7)
        except ArithmeticError as e:
            r=dict(status='failed',reason=str(e))
        r.update(params=k,sha256=digest,iterations=model.iterations)
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(r,allow_nan=False)+'\n')
        tmp.replace(path)
        print(area,r['status'],r.get('peak_N'),flush=True)
    assert hits==set(refs)

if __name__=='__main__': main()
