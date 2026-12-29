"""Read the terminal accepted mixed-law frame with Abaqus Python."""
from odbAccess import openOdb
import numpy as np
import json
db=openOdb(path='model.odb',readOnly=True)
try:
    frame=list(db.steps.values())[-1].frames[-1]
    fields=frame.fieldOutputs
    report=dict(time=frame.frameValue,status=str(db.diagnosticData.jobStatus),
                errors=db.diagnosticData.numberOfAnalysisErrors,modes=[])
    for m in range(1,5):
        ks=fields['SDV%d'%(4+m)].bulkDataBlocks
        rs=fields['SDV%d'%(8+m)].bulkDataBlocks
        assert len(ks)==len(rs)
        row=dict(mode=m,started=0,points=0)
        for k,r in zip(ks,rs):
            assert np.array_equal(k.elementLabels,r.elementLabels)
            assert np.array_equal(k.integrationPoints,r.integrationPoints)
            assert k.sectionPoint.number==r.sectionPoint.number
            ratio=r.data[:,0]
            vals=k.data[:,0]
            assert np.isfinite(vals).all() and np.isfinite(ratio).all()
            row['points']+=len(vals)
            row['started']+=int(np.count_nonzero(ratio))
            for label,x,mask,sign in [('min_ratio',ratio,ratio>0,1),('max_pending',vals,ratio==0,-1)]:
                if not mask.any(): continue
                i=int(np.argmin(np.where(mask,sign*x,np.inf)))
                if label not in row or sign*x[i]<sign*row[label]['value']:
                    row[label]=dict(value=float(x[i]),element=int(k.elementLabels[i]),
                        ip=int(k.integrationPoints[i]),section=int(k.sectionPoint.number))
        report['modes'].append(row)
    with open('last_modes.json','w') as f: json.dump(report,f,indent=2)
finally:
    db.close()
