"""Check accepted displacement grids, common prefixes and rejected mixed-law trials."""
from coupon_refinement import out, np, json, coupon
from membrane import Q, G, indices

def inspect(path):
    r = json.loads(path.read_text())
    level = r['level']
    h = np.array(r['history'])
    u,f,it = h.T
    assert r['peak_N'] is None and np.isfinite(h).all()
    assert (f>0).all() and (np.diff(u)>0).all()
    cap = r.get('max_iter',100)
    assert ((it>=0)&(it<cap)&(it==np.floor(it))).all()
    columns = r.get('arm_columns')
    if columns is None:
        ref = json.loads((out/f'extended_{level}.json').read_text())
    else:
        from membrane import solve
        args = coupon(level,12,arm_columns=columns)
        assert len(args[1])==r['elements']
        ref = dict(first_N=solve(*args)['linear_fpf_N'])
    np.testing.assert_allclose(f[0],ref['first_N'],rtol=1e-8)
    grid = np.linspace(u[0],3,1+int(np.ceil((3-u[0])/r['du'])))
    np.testing.assert_allclose(u,grid[:len(u)],rtol=1e-12)
    row = dict(status=r['status'],accepted_points=len(h),last_mm=float(u[-1]),
               last_kN=float(f[-1]/1000),max_updates=int(it.max()))
    if cap!=100 and columns is None:
        base = json.loads((out/f"mixed_{level}_{r['du']}.json").read_text())
        n = len(base['history'])
        np.testing.assert_allclose(h[:n],base['history'],rtol=1e-10)
        assert base['status']=='iteration_limit'
        row.update(shared_points=n,extra_points=len(h)-n)
        if len(h)>n:
            row['updates_at_old_limit']=int(it[n])
            assert it[n]>=100
    if r['status']=='limit':
        assert u[-1]==3
        return row
    if r['status']=='iteration_limit':
        assert r['error']>1e-7
        rejected = r['trial_mm']
    else:
        assert r['status']=='inadmissible_trial'
        bad = r['failure']
        rejected = bad['trial_mm']
        nodes,cells,angles,_=coupon(level,12,arm_columns=columns)
        cell,a = divmod(bad['site'],len(angles))
        xy = nodes[cells[cell]]
        np.testing.assert_allclose(xy.mean(0),bad['center_mm'])
        assert angles[a]==bad['angle']
        x,y = xy.T
        length = np.sqrt(.5*abs(x@np.roll(y,-1)-y@np.roll(x,-1)))
        np.testing.assert_allclose(length,bad['length_mm'])
        stress = np.array(bad['stress_MPa'])
        m = bad['mode']
        index = indices(stress)[m//2]
        np.testing.assert_allclose(index,bad['index'])
        assert index>=1 and int(stress[m//2]<0)==m%2
        sx,sy,t = stress/index
        normal = (sx,sy)[m//2]
        normal_G = [81.5,106.3,.277,.5][m]
        shear_G = normal_G if m<2 else .788
        inv_length = .5*(normal**2/(Q[m//2,m//2]*normal_G)+t*t/(G*shear_G))
        np.testing.assert_allclose(1/inv_length,bad['critical_mm'])
        ratio = 1/(length*inv_length)
        np.testing.assert_allclose(ratio,bad['ratio'])
        assert 0<ratio<=1
        row.update(ratio=float(ratio),mode=m,cell=cell)
    np.testing.assert_allclose(rejected,grid[len(u)],rtol=1e-12)
    row['rejected_mm']=rejected
    return row

if __name__=='__main__':
    rows={p.stem:inspect(p) for p in sorted(out.glob('mixed_[124]_*.json'))}
    assert rows
    (out/'mixed_audit.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
    for key,row in rows.items():
        print(key,row['status'],row['accepted_points'],row.get('updates_at_old_limit'))
