from odbAccess import openOdb
import json,sys
db=openOdb(path='model.odb',readOnly=True)
try:
    counts={}
    bounds={}
    group=None
    for line in open('model.inp'):
        if line.startswith('*Elset, elset=GROUP'):
            group=line.split(',')[1].split('=')[1]
            counts[group]=0
        elif group and counts[group]==0 and line[0].isdigit() and ',' in line and 'PUCK' not in line:
            bounds[group]=list(map(int,line.split(',')))
        if line.startswith('0.125, 3, PUCK,'):
            counts[group]+=1
    expected={}
    for name,count in counts.items():
        start,end,step=bounds[name]
        for i in range(start,end+1,step):
            expected[i]=set(range(1,3*count+1))
    assert len(expected)==4032
    results=[]
    for frame in list(db.steps.values())[-1].frames:
        fields=frame.fieldOutputs
        field=fields['SDV'] if 'SDV' in fields else fields['SDV1']
        saved={}
        for v in field.values:
            saved.setdefault(v.elementLabel,set()).add(v.sectionPoint.number)
        results.append([frame.frameValue,sum(map(len,saved.values())),sum(saved.get(i)!=pts for i,pts in expected.items())])
    print(counts,results)
    with open('coverage.json','w') as f:
        json.dump(results,f)
finally:
    db.close()
