"""Check coupon history, mesh sensitivity and agreement with Table A4 data."""
from coupon_refinement import out,np,json

references={12:([10.01,22.79],[11.33,21.44]),24:([23.70,42.78],[22.65,43.02])}

def audit():
    report={}
    for plies,(test,paper) in references.items():
        rows=[]
        for level in (1,2,4):
            record=json.loads((out/f'coupon_{plies}_{level}.json').read_text())
            assert (record['level'],record['plies'],record['elements'])==(level,plies,1600*level**2)
            assert record['status']=='drop'
            u,f,d=np.asarray(record['history']).T
            assert np.isfinite([u,f,d]).all() and np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0)
            jumps=np.flatnonzero(np.diff(d)>0)
            assert np.all(u[jumps]==u[jumps+1])
            assert max(record['iterations'])<=10 and u[0]==f[0]==d[0]==0
            assert np.isclose(record['linear']['linear_fpf_N'],record['first_N'],rtol=1e-7)
            assert len(jumps)==record['updates']==len(record['iterations'])-1
            assert record['first_N']==f[jumps[0]] and record['peak_N']==f.max()
            assert record['peak_mm']==u[f.argmax()] and d[-1]==sum(record['failed_modes'])
            assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1]) and f[-1]<=.9*f.max()
            loads=np.array([record['first_N'],record['peak_N']])/1000
            rows.append(dict(elements=record['elements'],onset_peak_kN=loads.tolist(),
                onset_mm=float(u[jumps[0]]),fiber_kN=record['fiber_N']/1000,peak_mm=record['peak_mm'],
                test_error_pct=(100*(loads/test-1)).tolist(),paper_error_pct=(100*(loads/paper-1)).tolist()))
        changes=[]
        for coarse,fine in zip(rows,rows[1:]):
            delta=100*(np.array(coarse['onset_peak_kN'])/fine['onset_peak_kN']-1)
            changes.append(dict(elements=[coarse['elements'],fine['elements']],
                coarse_vs_refined_pct=delta.tolist(),onset_pass=bool(abs(delta[0])<3),
                peak_pass=bool(abs(delta[1])<2)))
        report[plies]=dict(meshes=rows,changes=changes)
    for thin,thick in zip(report[12]['meshes'],report[24]['meshes']):
        np.testing.assert_allclose(np.array(thin['onset_peak_kN'])*2,thick['onset_peak_kN'],rtol=1e-7)
    return report

if __name__=='__main__':
    report=audit()
    print(report)
    (out/'audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
