"""Abaqus Python bulk check of all four flag fields, with per-point coverage."""
from __future__ import print_function
import json,sys,os
import numpy as np
from odbAccess import openOdb
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from verify_shell_points import expected_sections

def audit(field,offsets,nip,width):
    seen=np.zeros(int(offsets[-1]),dtype=np.int32)
    counts=np.zeros(width,dtype=np.int64)
    for block in field.bulkDataBlocks:
        labels=np.asarray(block.elementLabels,dtype=np.int64)
        ips=np.asarray(block.integrationPoints,dtype=np.int64)
        section=block.sectionPoint.number
        if np.any(labels<1) or np.any(labels>=len(offsets)) or np.any(ips<1) or np.any(ips>nip):
            raise ValueError('Unexpected location')
        idx=offsets[labels-1]+(section-1)*nip+ips-1
        if section<1 or np.any(idx>=offsets[labels]):
            raise ValueError('Unexpected ply section')
        data=block.data[:,:width]
        if data.shape!=(len(labels),width) or not np.isfinite(data).all():
            raise ValueError('Invalid state variables')
        np.add.at(seen,idx,1)
        counts+=(data>.5).sum(axis=0)
    if not np.all(seen==1): raise ValueError('Missing or duplicate material points')
    return counts.tolist()

def run():
    with open('model.inp') as f: lines=f.readlines()
    sections=expected_sections(lines)
    element,=[line.split('type=')[1].split(',')[0] for line in lines if line.startswith('*Element, type=')]
    nip={'S4':4,'S4R':1}[element]
    offsets=np.cumsum([0]+[sections[e]*nip for e in range(1,len(sections)+1)])
    db=openOdb(path='model.odb',readOnly=True)
    try:
        rows=[]
        for frame in list(db.steps.values())[-1].frames:
            fields=frame.fieldOutputs
            if 'SDV' in fields:
                counts=audit(fields['SDV'],offsets,nip,4)
            else:
                counts=[audit(fields['SDV%d'%i],offsets,nip,1)[0] for i in range(1,5)]
            rows.append(dict(time=frame.frameValue,counts=counts))
        if len(rows)<2 or abs(rows[-1]['time']-1)>1e-6: raise ValueError('Partial history')
        with open('bulk_counts.json','w') as f: json.dump(rows,f)
        print(len(rows),int(offsets[-1]),rows[-1])
    finally:
        db.close()

if __name__=='__main__': run()
