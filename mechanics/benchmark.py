"""Check the membrane approximation against original S4R initial reactions."""
from pathlib import Path
import json
import numpy as np
from membrane import solve

ROOT=Path(__file__).resolve().parents[1]/'recovery/server/plymorph/runs/aligned'

def read(path):
    cards={}
    for line in path.read_text().splitlines():
        if line.startswith('**') or not line.strip(): continue
        if line.startswith('*'):
            key=line
            cards[key]=[]
        else:
            cards[key].append([x.strip() for x in line.split(',') if x.strip()])
    def block(prefix):
        return next(v for k,v in cards.items() if k.startswith(prefix))
    nodes=np.array(block('*Node,'),float)
    elems=np.array(block('*Element,'),int)
    for arr in [nodes,elems]:
        assert np.array_equal(arr[:,0],np.arange(1,len(arr)+1))
    groups={}
    for k,v in cards.items():
        if not k.startswith('*Elset,'): continue
        group=k.split('elset=')[1].split(',')[0]
        ids=[int(x) for row in v for x in row]
        if 'generate' in k:
            start,end,step=ids
            ids=range(start,end+1,step)
        layers=block('*Shell Section, elset='+group+',')
        assert all(float(row[0])==.125 for row in layers)
        groups[group]=(np.array(ids)-1,[float(row[-1]) for row in layers])
    angles=sorted(set(a for _,layers in groups.values() for a in layers))
    counts=np.zeros((len(elems),len(angles)),int)
    for ids,layers in groups.values():
        assert not counts[ids].any()
        counts[ids]=[layers.count(a) for a in angles]
    assert counts.sum(axis=1).min()>=12
    return nodes[:,1:3],elems[:,1:]-1,np.array(angles),counts

def benchmark():
    results={}
    for case in ['full','single_thick','double','overlap']:
        folder=ROOT/case
        data=read(folder/'model.inp')
        row=solve(*data)
        u,f=np.loadtxt(folder/'results/reaction.csv',delimiter=',',skiprows=1,usecols=(1,2),unpack=True)
        mask=(u>.01)&(u<.1)
        ref=float(np.median(f[mask]/u[mask]))
        row.update(abaqus_N_mm=ref,error_pct=100*(row['stiffness_N_mm']/ref-1))
        results[case]=row
    return results

if __name__=='__main__':
    text=json.dumps(benchmark(),indent=2,allow_nan=False)
    print(text)
    Path(__file__).with_name('benchmark.json').write_text(text+'\n')
