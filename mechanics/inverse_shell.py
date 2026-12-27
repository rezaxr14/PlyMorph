"""Export symmetric S4R verification decks for the five selected count maps."""
from pathlib import Path
import hashlib,json
import numpy as np
from benchmark import ROOT,read
from event_pilot import full
from membrane import gradients

folder=Path(__file__).parent/'inverse_results'
out=folder/'shell'
source=ROOT/'full'

def stack(angles,counts):
    n=dict(zip(angles,counts))
    for angle in [0,45,-45]: n[angle]-=4
    assert n[0]%4==0 and n[90]==0 and min(n.values())>=0
    face=[0]*(n[0]//2)
    for angle in [15,30,45,60]:
        assert n[angle]==n[-angle] and n[angle]%2==0
        face.extend([angle,-angle]*(n[angle]//2))
    half=[0,0,45,45,-45,-45]+face
    return half+half[::-1]

def groups(lines,labels):
    for i in range(0,len(labels),12):
        lines.append(', '.join(map(str,labels[i:i+12])))

def export(seed,data):
    nodes,cells,angles,counts=data
    template=(source/'model.inp').read_text()
    lines=['*Heading',f'PlyMorph inverse screening verification {seed}','*Node, nset=ALL_NODES']
    lines.extend(f'{i}, {x:.12f}, {y:.12f}, 0.' for i,(x,y) in enumerate(nodes,1))
    lines.append('*Element, type=S4R, elset=PLATE')
    lines.extend(', '.join(map(str,[i,*cell])) for i,cell in enumerate(cells+1,1))
    for x,name in [(-100,'LEFT'),(100,'RIGHT')]:
        lines.append('*Nset, nset=GRIP_'+name)
        labels=np.flatnonzero(nodes[:,0]==x)+1
        assert len(labels)==41
        groups(lines,labels)
    lines.append(template[template.index('*Material,'):template.index('*Elset,')].rstrip())
    unique,idx=np.unique(counts,axis=0,return_inverse=True)
    for i,values in enumerate(unique):
        lines.append(f'*Elset, elset=GROUP{i}')
        groups(lines,np.flatnonzero(idx==i)+1)
        lines.append(f'*Shell Section, elset=GROUP{i}, composite, orientation=GLOBAL_PLY_AXES')
        lines.extend(f'0.125, 3, PUCK, {a}' for a in stack(angles,values))
        lines.extend(['*Transverse Shear Stiffness','5312.5, 5312.5, 0.'])
    lines.append(template[template.index('*Boundary'):template.index('*Element Output')].rstrip())
    lines.extend(['*Element Output, directions=YES, ALLSECTIONPTS','SDV','*End Step'])
    return ('\n'.join(lines)+'\n').encode('ascii')

def check(path,data):
    n,c,a,p=read(path)
    nodes,cells,angles,counts=data
    np.testing.assert_allclose(n,nodes,atol=1e-10)
    np.testing.assert_array_equal(c,cells)
    recovered=np.zeros_like(counts)
    recovered[:,np.searchsorted(angles,a)]=p
    np.testing.assert_array_equal(recovered,counts)
    for r in [-1,1]:
        for s in [-1,1]: gradients(n[c],r,s)
    return len(c),int(p.sum()*3)

def build(write=False):
    maps=np.load(folder/'selected.npz')
    selected=json.loads((folder/'selected.json').read_text())
    out.mkdir(exist_ok=True)
    manifest={}
    for seed,counts,ref in zip(maps['seed'],maps['counts'],selected):
        assert seed==ref['seed'] and hashlib.sha256(counts.tobytes()).hexdigest()==ref['sha256']
        data=full((10,10,2),counts,12)
        path=out/f'{seed}.inp'
        deck=export(seed,data)
        if write: path.write_bytes(deck)
        assert path.read_bytes()==deck
        elements,points=check(path,data)
        manifest[str(seed)]=dict(deck=hashlib.sha256(deck).hexdigest(),candidate=ref['sha256'],
                                 elements=elements,section_points=points)
    assert len(manifest)==5
    hashes={name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in
            ['umat.for','run_reinforced.cmd','extract_progressive.py']}
    meta=dict(cases=manifest,source=hashes)
    if write: (out/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    assert json.loads((out/'manifest.json').read_text())==meta
    return meta

if __name__=='__main__':
    import sys
    print(build('--write' in sys.argv))
