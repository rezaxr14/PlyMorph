"""Frozen transformer evaluation on optimizer layouts and matched Abaqus cases."""
from progressive_transformer import Model,torch,np,sha,json,folder,work,root,seeds
from design import evaluate
from search_shell import layouts
import hashlib,csv

def cases():
    base=folder/'inverse_results'
    with np.load(base/'selected.npz') as d:
        for seed,c in zip(d['seed'],d['counts']):
            yield 'inverse_'+str(seed),c,base/f'event_{seed}.json'
    for name,area,c in layouts():
        path=name.replace('free_','progressive_')+'.json'
        yield name,c,folder/'search_results'/path

@torch.no_grad()
def predict(mode,x,cond,fe):
    metrics=json.loads((folder/'transformer_progressive.json').read_text())[mode]
    raw=np.c_[cond,fe] if mode=='residual' else cond
    members=[]
    for seed in seeds:
        p=work/f'{mode}_{seed}.pt'
        assert sha(p)==metrics['checkpoints'][p.name]
        saved=torch.load(p,weights_only=True)
        meta=saved['meta']
        assert meta['mode']==mode and saved['seed']==seed
        assert meta['code']==sha(folder/'progressive_transformer.py')
        assert meta['backbone']==sha(folder/'transformer.py')
        model=Model(raw.shape[1]-5)
        model.load_state_dict(saved['state'])
        c=torch.tensor((raw-meta['mean'])/meta['std'],dtype=torch.float32)
        members.append(model.eval()(x,c).numpy()*saved['sd']+saved['mu'])
    return np.exp(np.mean(members,axis=0))[:,1]*(fe[:,0] if mode=='residual' else 1)

def main():
    torch.set_num_threads(2)
    items=list(cases())
    maps=np.stack([c for _,c,_ in items])
    assert len(items)==33 and maps.dtype==np.uint8
    training=set(np.load(root/'recovery/reproduced/candidates_v1.npz')['sha256'])
    assert all(hashlib.sha256(bytes([10,10,2,12])+c.tobytes()).hexdigest() not in training for c in maps)
    x,y=np.ogrid[-17.5:18,-9.5:10]
    radius=np.hypot(x,y)*.25
    mass=100*4*6.25*maps.sum((1,2,3))/(12*(10000-6.25*(radius<1).sum()))
    radius=np.broadcast_to(radius[18:,10:],(len(items),18,10))
    field=np.concatenate([maps[:,:,18:,10:],(radius<1)[:,None],(radius-1).clip(-1,2)[:,None]],axis=1)
    cond=np.c_[np.tile([10/20,10/14,2/6,0],(len(items),1)),mass/20]
    rows=[evaluate((10,10,2),c,12,0.) for c in maps]
    fe=np.array([[r[k] for k in ('linear_fiber_N','linear_fpf_N','stiffness_N_mm',
             'mesh_mass_pct','angle')]+r['critical_xy_mm'] for r in rows])
    preds={k:predict(k,torch.tensor(field,dtype=torch.float32),cond,fe) for k in ['direct','residual']}
    shells=json.loads((folder/'inverse_results/shell_comparison.json').read_text())
    shell={'inverse_'+str(r['seed']):r['shell_peak_N'] for r in shells}
    result=[]
    for i,(name,c,path) in enumerate(items):
        ref=json.loads(path.read_text())
        assert ref['status']=='drop' and ref['sha256']==hashlib.sha256(c.tobytes()).hexdigest()
        assert np.isclose(ref['first_N'],fe[i,1],rtol=1e-7)
        result.append(dict(name=name,membrane=ref['peak_N'],shell=shell.get(name),
                           **{k:float(p[i]) for k,p in preds.items()}))
    for prefix in ['inverse','free','rect']:
        subset=[r for r in result if r['name'].startswith(prefix)]
        for target in (['membrane','shell'] if prefix=='inverse' else ['membrane']):
            print(prefix,target,len(subset),{k:round(100*np.mean([abs(r[k]/r[target]-1) for r in subset]),3) for k in preds})
    with (folder/'transformer_search_N.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(result[0]))
        writer.writeheader()
        writer.writerows(result)

if __name__=='__main__': main()
