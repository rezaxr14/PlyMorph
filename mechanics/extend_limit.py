"""Independent limit-extension sensitivity for the sole censored uniaxial case."""
from event_pilot import full,IntegratedCoupon,Path,np,json
import zipfile
root=Path(__file__).resolve().parents[1]

def main():
    with zipfile.ZipFile(root/'.venv/verified/experimental/events_01696.zip') as z:
        prior=json.loads(z.read('15751.json'))
    assert prior['status']=='limit' and prior['history'][-1][0]==3
    d=dict(np.load(root/'recovery/reproduced/candidates_v1.npz'))
    i=prior['index']
    assert d['sha256'][i]==prior['sha256'] and d['load'][i]==0
    m=IntegratedCoupon(*full(d['hole'][i],d['counts'][i],int(d['base_plies'][i])))
    r=m.run(limit=6.)
    r['failed_modes']=r.pop('flags').sum(axis=0).tolist()
    r.update(index=i,sha256=prior['sha256'],iterations=m.iterations,limit_mm=6.)
    states=np.array(r['history'])
    early=states[states[:,0]<3]
    before=np.array(prior['history'])[:-1]
    r['same_prefix']=early.shape==before.shape and bool(np.allclose(early,before,rtol=1e-6))
    r['force_at_3mm_N']=float(early[-1,1]*3/early[-1,0])
    r['force_at_3mm_original_N']=prior['history'][-1][1]
    print(r['status'],r['peak_N'],r['same_prefix'],r['force_at_3mm_N'],r['force_at_3mm_original_N'])
    Path(__file__).with_name('extension_15751.json').write_text(json.dumps(r,allow_nan=False)+'\n')

if __name__=='__main__': main()
