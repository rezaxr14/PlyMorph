"""Evaluate shortlisted designs with the same full-plane instantaneous damage solver."""
from event_pilot import full,IntegratedCoupon,np,Path,json,ProcessPoolExecutor
from screen_pool import pool

def verify(batch):
    seed=batch['report']['seed']
    keys,maps=pool(seed)
    rows=batch['rows']
    assert keys==[r['sha256'] for r in rows]
    ranking=np.argsort([-r['predicted_N'] for r in rows])[:8]
    idx=max(ranking,key=lambda i:rows[i]['first_N'])
    assert idx==batch['report']['selected']
    args=full((10,10,2),maps[idx],12)
    model=IntegratedCoupon(*args)
    try:
        r=model.run()
        r['failed_modes']=r.pop('flags').sum(axis=0).tolist()
        if not np.isclose(r['first_N'],rows[idx]['first_N'],rtol=1e-7):
            raise ArithmeticError('Onset mismatch')
    except ArithmeticError as e:
        r=dict(status='failed',reason=str(e))
    r.update(seed=seed,sha256=keys[idx],iterations=model.iterations)
    tmp=Path(f'inverse_{seed}.tmp')
    tmp.write_text(json.dumps(r,allow_nan=False))
    tmp.replace(tmp.with_suffix('.json'))
    return seed,r['status'],r.get('peak_N')

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool_workers:
        for result in pool_workers.map(verify,json.loads(Path('inverse_screen.json').read_text())):
            print(result,flush=True)
