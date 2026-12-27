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
        saved={}
        groups=[dict(fiber=set(),matrix=set(),counts=[0]*4) for _ in range(3)]
        packed='SDV' in fields
        for mode in range(1 if packed else 4):
            field=fields['SDV' if packed else 'SDV%d'%(mode+1)]
            for v in field.values:
                e,s=v.elementLabel,v.sectionPoint.number
                if mode==0:
                    saved.setdefault(e,set()).add(s)
                data=v.data
                for j in (range(4) if packed else [mode]):
                    if (data[j] if packed else data)<0.5:
                        continue
                    for g in groups[:(3 if s%3==2 and s<=47 else 2 if s%3==2 else 1)]:
                        g['counts'][j]+=1
                        g['fiber' if j<2 else 'matrix'].add(e)
        if saved!=expected:
            raise ValueError('Section coverage mismatch')
        for g in groups:
            for k in ('fiber','matrix'):
                g[k]=sorted(g[k])
        results.append(dict(time=frame.frameValue,points=sum(map(len,saved.values())),
                            all_points=groups[0],midpoints=groups[1],legacy=groups[2]))
    with open('coverage.json','w') as f:
        json.dump(results,f,separators=(',',':'))
    print(len(results),results[-1]['points'])
finally:
    db.close()
