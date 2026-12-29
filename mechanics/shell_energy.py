"""Check reaction work and report artificial energy separately before and after peak."""
from compare_inverse import folder,read,compare,np,json

def energy(case):
    result=compare(case)
    t,u,f=np.loadtxt(case/'reaction.csv',delimiter=',',skiprows=1).T
    fields=read(case/'summary.json')['energies']
    def series(name):
        times,values=np.asarray(fields[name]).T
        assert np.array_equal(times,t) and np.isfinite(values).all()
        return values
    sd,ae,ie,wk=map(series,['ALLSD','ALLAE','ALLIE','ALLWK'])
    work=np.r_[0,np.cumsum(.5*(f[1:]+f[:-1])*np.diff(u))]
    residual=float(abs(wk-work).max())
    assert residual<1e-5*abs(wk).max()
    assert np.all(ie[1:]>0)
    ratio=100*ae[1:]/ie[1:]
    peak=f.argmax()
    drop=np.flatnonzero(u==result['drop10_mm'])[0]
    largest=int(ratio.argmax()+1)
    def point(i):
        return dict(displacement_mm=float(u[i]),reaction_N=float(f[i]),
                    artificial_Nmm=float(ae[i]),internal_Nmm=float(ie[i]),
                    external_Nmm=float(wk[i]),artificial_pct=float(ratio[i-1]))
    return dict(seed=result['seed'],max_work_discrepancy_Nmm=residual,
                max_abs_stabilization_Nmm=float(abs(sd).max()),
                max_through_peak_pct=float(ratio[:peak].max()),
                peak=point(peak),drop10=point(drop),maximum_ratio=point(largest),final=point(len(t)-1))

if __name__=='__main__':
    rows=[energy(case) for case in sorted((folder/'verified').iterdir()) if case.is_dir()]
    assert rows
    for r in rows:
        print(r['seed'],r['max_work_discrepancy_Nmm'],r['max_through_peak_pct'],
              r['drop10']['artificial_pct'],r['maximum_ratio'],r['final']['artificial_pct'])
    (folder/'shell_energy.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
