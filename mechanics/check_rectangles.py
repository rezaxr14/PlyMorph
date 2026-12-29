"""Audit the full centered rectangle sweep and pair by nominal reinforcement area."""
from rectangle_reference import candidates,targets,root,json,hashlib,np,evaluate
from pathlib import Path
import csv,sys

def collect(folder):
    designs=list(targets())
    rows=[]
    best={}
    for k,c in candidates({a for _,a,_ in designs}):
        r=json.loads((folder/('_'.join(map(str,k))+'.json')).read_text())
        assert r['params']==list(k) and hashlib.sha256(c.tobytes()).hexdigest()==r['sha256']
        assert 0<r['mesh_mass_pct']<=15 and 0<r['linear_fpf_N']<=r['linear_fiber_N']
        rows.append(r)
        area=k[0]
        if area not in best or best[area][0]['linear_fpf_N']<r['linear_fpf_N']:
            best[area]=(r,c)
    assert len(rows)==len({r['sha256'] for r in rows})==885
    refs={}
    for area,(r,c) in sorted(best.items()):
        fine=evaluate((10,10,2),c,12,0.,refine=2)
        assert fine['mesh_mass_pct']<=15
        refs[area]=(r,fine)
    search={}
    for method in ['nsga','flow']:
        for r in json.loads((root/(method+'_results')/'audit.json').read_text()):
            name=str(r['seed']) if method=='nsga' else 'flow_%d_%d'%(r['seed'],r['scale'])
            search[name]=r
    pairs=[]
    for name,a,m in designs:
        r,f=refs[a]
        s=search[name]
        pairs.append(dict(name=name,blocks=a,rectangle=r['sha256'],
            free_mass_pct=m,rect_mass_pct=r['mesh_mass_pct'],
            free_first_N=s['first_N'],rect_first_N=r['linear_fpf_N'],
            free_fine_mass_pct=s['fine_mass_pct'],rect_fine_mass_pct=f['mesh_mass_pct'],
            free_fine_N=s['fine_N'],rect_fine_N=f['linear_fpf_N'],
            fine_gain_pct=100*(s['fine_N']/f['linear_fpf_N']-1)))
    output=root/'rectangle_results'
    output.mkdir(exist_ok=True)
    (output/'linear.jsonl').write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows))
    with (output/'pairs.csv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(pairs[0]))
        writer.writeheader()
        writer.writerows(pairs)
    gains=[p['fine_gain_pct'] for p in pairs]
    print(len(rows),len(pairs),sum(x>0 for x in gains),min(gains),max(gains),
          max(abs(p['free_fine_mass_pct']-p['rect_fine_mass_pct']) for p in pairs))

if __name__=='__main__': collect(Path(sys.argv[1]))
