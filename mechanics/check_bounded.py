"""Admissible characteristic length on matrix loading rays in mixed.for."""
import json,hashlib
from pathlib import Path
from bounded import geometry,np
from membrane import indices,Q,G

root=Path(__file__).resolve().parent
out=root/'energy_results/partial_bounded'

def limits():
    # Normalized transverse stresses from pure shear to pure transverse loading.
    angle=np.linspace(0,np.pi/2,100001)
    table={}
    for sign,strength,gc in [(1,47,.277),(-1,235,.5)]:
        normal=sign*strength*np.sin(angle)
        shear=79*np.cos(angle)
        _,fi=indices(np.stack([np.zeros_like(normal),normal,shear],axis=1))
        wm=.5*(normal**2/Q[1,1]+shear**2/G*gc/.788)
        critical=gc*fi**2/wm
        assert np.isclose(critical[0],2*G*.788/79**2)
        assert np.isclose(critical[-1],2*Q[1,1]*gc/strength**2)
        i=critical.argmin()
        table['tension' if sign>0 else 'compression']=dict(
            pure_normal_mm=float(critical[-1]),pure_shear_mm=float(critical[0]),
            sampled_min_mm=float(critical[i]),onset_normal_MPa=float(normal[i]/fi[i]),
            onset_shear_MPa=float(shear[i]/fi[i]))
    return table

def audit():
    read=lambda p:json.loads(p.read_text())
    key='abaqus/bounded_v1/bounded/model.odb'
    meta=read(root.parent/'recovery/odb_snapshot.json')['additional'][key]
    odb=root.parent/'.venv/verified'/key
    if odb.exists():
        with odb.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==meta['sha256']
    status=read(out/'status.json')
    report=read(out/'last_modes.json')
    assert status['status']==report['status']=='JOB_STATUS_EXITED_WITH_ERROR'
    t,u,f=np.loadtxt(out/'reaction.csv',delimiter=',',skiprows=1).T
    assert t[-1]==report['time']==status['time']<1 and np.all(np.diff(t)>0)
    np.testing.assert_allclose(u,t*3,atol=1e-6)
    nodes,cells=geometry()
    assert len(cells)==12700 and len(report['modes'])==4
    for i,row in enumerate(report['modes'],1):
        assert row['points']==len(cells)*4*12 and row['mode']==i
        if row['started']: assert row['min_ratio']['value']>1
        for field in ['min_ratio','max_pending']:
            if field in row:
                p=row[field]
                p['centroid_mm']=nodes[cells[p['element']-1]].mean(0).tolist()
    report.update(source=key,sha256=meta['sha256'],terminal_mm=float(u[-1]),
        terminal_N=float(f[-1]),ultimate_N=None,critical_lengths=limits())
    print(report['critical_lengths'])
    (out/'audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': audit()
