"""Separate first-grid crossing error from a disagreement about the elastic failure load."""
from step_reference import folder,sample,np,json,root
from design import evaluate

def main():
    rows=[]
    with np.load(root.parent/'recovery/reproduced/candidates_v1.npz') as d:
        for ref in sample():
            i=int(ref['index'])
            path=folder/f'{i}.json'
            if not path.exists(): continue
            record=json.loads(path.read_text())
            if record['status']=='failed': continue
            u,f,count=np.array(record['history']).T
            j=np.flatnonzero(count>0)[0]-1
            assert count[j]==0 and u[j]==u[j+1] and u[j]>u[j-1]
            r=evaluate(d['hole'][i],d['counts'][i],int(d['base_plies'][i]),0.)
            event=float(ref['first_N'])
            linear=r['linear_fpf_N']
            assert np.isclose(linear,event,rtol=1e-7)
            expected=linear/r['stiffness_N_mm']
            np.testing.assert_allclose(f[:j+1],r['stiffness_N_mm']*u[:j+1],rtol=1e-7)
            rows.append(dict(index=i,grid_before_mm=float(u[j-1]),grid_first_mm=float(u[j]),
                             predicted_crossing_mm=expected,inside_interval=bool(u[j-1]<expected<=u[j]+1e-10),
                             raw_error_pct=100*(event/record['first_N']-1),
                             elastic_error_pct=100*(event/linear-1)))
    print(len(rows),sum(r['inside_interval'] for r in rows),max(abs(r['elastic_error_pct']) for r in rows))
    (folder/'onset_intervals.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': main()
