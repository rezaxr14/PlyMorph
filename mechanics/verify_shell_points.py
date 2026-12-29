"""Run with abaqus python from a completed inverse_shell_v1 seed directory."""
from __future__ import print_function
import json,os,sys

def expected_sections(lines):
    groups={}
    section=None
    group=None
    for line in lines:
        line=line.strip()
        if line.startswith('*'):
            group=section=None
            if line.startswith('*Elset, elset=GROUP'):
                group=line.split('=')[1]
                groups[group]=[[],0]
            elif line.startswith('*Shell Section, elset=GROUP'):
                section=line.split('=')[1].split(',')[0]
        elif group and line:
            groups[group][0].extend(int(i) for i in line.split(',') if i.strip())
        elif section and line:
            groups[section][1]+=int(line.split(',')[1])
    expected={}
    for labels,n in groups.values():
        if not labels or n not in [36,48,60]: raise ValueError('Invalid layup')
        for e in labels:
            if e in expected: raise ValueError('Duplicate element')
            expected[e]=n
    if not expected or set(expected)!=set(range(1,len(expected)+1)):
        raise ValueError('Missing element')
    return expected

def check_points(values,expected,nip):
    seen={}
    for v in values:
        e=v.elementLabel
        s=v.sectionPoint.number
        ip=v.integrationPoint
        if not 1<=ip<=nip or not 1<=s<=expected[e]: raise ValueError('Unexpected point')
        bit=1<<((ip-1)*expected[e]+s-1)
        if seen.get(e,0)&bit: raise ValueError('Duplicate point')
        seen[e]=seen.get(e,0)|bit
    if any(seen.get(e,0)!=(1<<(nip*n))-1 for e,n in expected.items()):
        raise ValueError('Incomplete field output')
    return nip*sum(expected.values())

def run():
    from odbAccess import openOdb
    with open('model.inp') as f:
        lines=f.readlines()
        expected=expected_sections(lines)
        kind,=[line.split('type=')[1].split(',')[0] for line in lines if line.startswith('*Element, type=')]
        nip={'S4R':1,'S4':4}[kind]
    db=openOdb(path='model.odb',readOnly=True)
    try:
        rows=[]
        for frame in list(db.steps.values())[-1].frames:
            fields=frame.fieldOutputs
            key='SDV' if 'SDV' in fields else 'SDV1'
            total=check_points(fields[key].values,expected,nip)
            rows.append(dict(time=frame.frameValue,points=total))
        if len(rows)<2 or abs(rows[-1]['time']-1)>1e-6: raise ValueError('Partial step')
        with open('points.json','w') as f:
            json.dump(rows,f)
    finally:
        db.close()

if __name__=='__main__': run()
