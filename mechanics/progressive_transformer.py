"""Nonlinear transformer ablation on the same grouped split as progressive_surrogate."""
from transformer import torch,nn,F,Surrogate,sha,np,json,Path
from collect import audit,root
from scipy.stats import spearmanr
import csv,sys

folder=root/'mechanics'
work=root/'.venv/progressive_transformer'
seeds=[14027,14028,14029]
epochs=40

class Model(Surrogate):
    def __init__(self,extra):
        super().__init__()
        self.query=nn.Parameter(self.query[:,:2].detach().clone())
        if extra: self.condition[0]=nn.Linear(5+extra,48)

def data():
    lf=audit(root/'.venv/linear_v1')
    d=np.load(root/'recovery/reproduced/candidates_v1.npz')
    with (folder/'progressive_labels.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['status']=='drop']
    ids=np.array([int(r['index']) for r in rows])
    assert len(ids)==len(set(ids))==1773
    assert all(lf[i]['split']=='train' and lf[i]['load']==0 and lf[i]['sha256']==r['sha256']
               for i,r in zip(ids,rows))
    holes=d['hole'][ids]
    groups,g=np.unique(holes,axis=0,return_inverse=True)
    g=g.ravel()
    split=np.random.default_rng(14027).permutation(len(groups))[g]%10
    fit,cal,val=split<6,(split>=6)&(split<8),split>=8
    reference=np.loadtxt(folder/'progressive_holdout.csv',delimiter=',',skiprows=1)
    np.testing.assert_array_equal(reference[:,:2],np.c_[ids[val],g[val]])
    y=np.array([[float(r[k]) for k in ('fiber_N','peak_N')] for r in rows])
    np.testing.assert_allclose(reference[:,2:4],y[val],atol=1e-7,rtol=0)
    counts=d['counts'][ids,:,18:,10:]
    a,b,n=holes.T[:,:,None,None]
    radius=((((np.arange(18)+.5)*2.5)[:,None]/a)**n+(((np.arange(10)+.5)*2.5)/b)**n)**(1/n)
    field=np.concatenate([counts,(radius<1)[:,None],(radius-1).clip(-1,2)[:,None]],axis=1)
    cond=np.c_[holes/[20,14,6],d['base_plies'][ids]==16,d['mass_pct'][ids]/20]
    fe=np.array([[lf[i][k] for k in ('linear_fiber_N','linear_fpf_N','stiffness_N_mm',
        'mesh_mass_pct','angle')]+lf[i]['critical_xy_mm'] for i in ids])
    return ids,g,fit,cal,val,y,torch.tensor(field,dtype=torch.float32),cond,fe

def train(seed,x,c,target,fit,path,meta):
    torch.manual_seed(seed)
    model=Model(c.shape[1]-5)
    opt=torch.optim.AdamW(model.parameters(),lr=.0015)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,epochs,eta_min=.00005)
    train_ids=torch.tensor(np.flatnonzero(fit))
    mu=target[fit].mean(0)
    sd=target[fit].std(0)
    z=torch.tensor((target-mu)/sd,dtype=torch.float32)
    if not path.exists():
        for epoch in range(epochs):
            for ix in train_ids[torch.randperm(len(train_ids))].split(96):
                opt.zero_grad(set_to_none=True)
                loss=F.smooth_l1_loss(model(x[ix],c[ix]),z[ix],beta=.3)
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(),1,error_if_nonfinite=True)
                opt.step()
            sched.step()
            if epoch%10==9: print(path.name,epoch+1,float(loss.detach()),flush=True)
        tmp=path.with_suffix('.tmp')
        torch.save(dict(state=model.state_dict(),meta=meta,seed=seed,mu=mu.tolist(),sd=sd.tolist()),tmp)
        tmp.replace(path)
    saved=torch.load(path,weights_only=True)
    assert saved['meta']==meta and saved['seed']==seed
    model.load_state_dict(saved['state'])
    model.eval()
    with torch.no_grad():
        return torch.cat([model(a,b) for a,b in zip(x.split(96),c.split(96))]).numpy()*sd+mu

def main():
    torch.set_num_threads(2)
    work.mkdir(exist_ok=True)
    ids,g,fit,cal,val,y,x,cond,fe=data()
    results={}
    columns=[ids[val],g[val],*y[val].T]
    header=['index','geometry','fiber_N','peak_N']
    for name in ['direct','residual']:
        offset=fe[:,:1] if name=='residual' else np.ones_like(fe[:,:1])
        raw=np.c_[cond,fe] if name=='residual' else cond
        mean=raw[fit].mean(0)
        std=raw[fit].std(0).clip(1e-8)
        c=torch.tensor((raw-mean)/std,dtype=torch.float32)
        meta=dict(mode=name,epochs=epochs,code=sha(__file__),backbone=sha(folder/'transformer.py'),
                  labels=sha(folder/'progressive_labels.csv'),mean=mean.tolist(),std=std.tolist())
        paths=[work/f'{name}_{seed}.pt' for seed in seeds]
        pred=np.stack([train(seed,x,c,np.log(y/offset),fit,p,meta) for seed,p in zip(seeds,paths)])
        estimate=offset*np.exp(pred.mean(0))
        err=abs(np.log(estimate/y))
        scores=np.stack([err[g==j].max(0) for j in np.unique(g[cal])])
        assert len(scores)==70
        q=np.sort(scores,axis=0)[63]
        results[name]=dict(checkpoints={p.name:sha(p) for p in paths})
        for j,label in enumerate(['fiber','peak']):
            t,p=y[val,j],estimate[val,j]
            results[name][label]=dict(mape_pct=float(100*np.mean(abs(p/t-1))),
                spearman=float(spearmanr(t,p).statistic),interval_factor=float(np.exp(q[j])),
                geometry_coverage=float(np.mean([np.all(err[g==k,j]<=q[j]) for k in np.unique(g[val])])))
            columns.append(p)
            header.append(name+'_'+label+'_N')
        print(name,results[name]['peak'],flush=True)
    np.savetxt(folder/'transformer_holdout.csv',np.column_stack(columns),delimiter=',',
               fmt=['%d','%d']+['%.8f']*6,header=','.join(header),comments='')
    (folder/'transformer_progressive.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': main()
