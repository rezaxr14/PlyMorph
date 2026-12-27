"""Conditioned spatial transformer for low-fidelity pretraining on balanced maps."""
import os
os.environ['OMP_NUM_THREADS']='6'
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

TARGETS=['stiffness_N_mm','linear_fpf_N','linear_fiber_N']

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dataset():
    source=Path('candidates_v1.npz')
    data=dict(np.load(source))
    folder=Path('linear_v1')
    meta=json.loads((folder/'manifest.json').read_text())
    assert sha(source)==meta['source'] and meta['refine']==1
    rows=[]
    for name,digest in sorted(json.loads((folder/'checksums.json').read_text()).items()):
        shard=folder/name
        assert sha(shard)==digest
        rows.extend(json.loads(line) for line in shard.read_text().splitlines())
    assert len(rows)==len(data['sha256'])==meta['count']
    assert len(set(data['sha256']))==len(rows)
    for i,r in enumerate(rows):
        assert (i,data['sha256'][i],data['split'][i],data['load'][i])==(r['index'],r['sha256'],r['split'],r['load'])
    # Use only training and validation partitions. No test/OOD metrics during development.
    ids=[i for i,r in enumerate(rows) if r['within_mesh_budget'] and r['split'] in ('train','val')]
    counts=torch.tensor(data['counts'][ids,:,18:,10:],dtype=torch.float32)
    hole=torch.tensor(data['hole'][ids],dtype=torch.float32)
    a,b,n=hole[:,:,None,None].unbind(1)
    x=(torch.arange(18)+.5)*2.5
    y=(torch.arange(10)+.5)*2.5
    radius=((x[:,None]/a)**n+(y/b)**n)**(1/n)
    field=torch.cat([counts,(radius<1).float()[:,None],(radius-1).clamp(-1,2)[:,None]],1)
    cond=torch.cat([hole/torch.tensor([20.,14.,6.]),torch.tensor(data['load'][ids,None]).float(),
                    torch.tensor(data['base_plies'][ids,None]==16).float()],1)
    target=torch.tensor([[rows[i][k] for k in TARGETS] for i in ids],dtype=torch.float64).log()
    train=torch.tensor(data['split'][ids]=='train')
    mean,std=target[train].mean(0),target[train].std(0)
    assert torch.isfinite(target).all() and (std>0).all()
    return field,cond,((target-mean)/std).float(),train,mean,std

class Block(nn.Module):
    def __init__(self,d):
        super().__init__()
        self.mod=nn.Sequential(nn.SiLU(),nn.Linear(d,6*d))
        self.norm=nn.LayerNorm(d,elementwise_affine=False)
        self.attn=nn.MultiheadAttention(d,4,batch_first=True)
        self.in_proj=nn.Linear(d,4*d)
        self.out=nn.Linear(2*d,d)

    def forward(self,x,c):
        s,b,g,t,h,k=self.mod(c)[:,None].chunk(6,-1)
        z=self.norm(x)*(1+s)+b
        x=x+g.sigmoid()*self.attn(z,z,z,need_weights=False)[0]
        left,right=self.in_proj(self.norm(x)*(1+t)+h).chunk(2,-1)
        return x+k.sigmoid()*self.out(F.silu(left)*right)

class Surrogate(nn.Module):
    def __init__(self,d=48,depth=3):
        super().__init__()
        self.stem=nn.Sequential(nn.Conv2d(7,d,3,padding=1),nn.GELU(),nn.Conv2d(d,d,2,stride=2))
        self.pos=nn.Parameter(torch.randn(1,45,d)*.02)
        self.condition=nn.Sequential(nn.Linear(5,d),nn.SiLU(),nn.Linear(d,d))
        self.layers=nn.ModuleList(Block(d) for _ in range(depth))
        self.query=nn.Parameter(torch.randn(1,3,d)*.02)
        self.pool=nn.MultiheadAttention(d,4,batch_first=True)
        self.head=nn.Sequential(nn.LayerNorm(d),nn.Linear(d,d),nn.SiLU(),nn.Linear(d,1))

    def forward(self,x,cond):
        c=self.condition(cond)
        z=self.stem(x).flatten(2).transpose(1,2)+self.pos
        for layer in self.layers:
            z=layer(z,c)
        q=self.query+c[:,None]
        return self.head(q+self.pool(q,z,z,need_weights=False)[0]).squeeze(-1)

def train(seed,epochs):
    torch.manual_seed(seed)
    torch.set_num_threads(6)
    x,c,y,mask,mu,std=dataset()
    ids=torch.where(mask)[0]
    dest=Path('screening')/str(seed)
    dest.mkdir(exist_ok=True,parents=True)
    model=Surrogate()
    opt=torch.optim.AdamW(model.parameters(),lr=.0015,weight_decay=.01)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,epochs,eta_min=.00005)
    best=float('inf')
    for epoch in range(epochs):
        model.train()
        for ix in ids[torch.randperm(len(ids))].split(96):
            opt.zero_grad(set_to_none=True)
            loss=F.smooth_l1_loss(model(x[ix],c[ix]),y[ix],beta=.3)
            if not torch.isfinite(loss): raise ArithmeticError('Divergence')
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        schedule.step()
        model.eval()
        with torch.no_grad():
            pred=model(x[~mask],c[~mask])
            errors=((pred-y[~mask])*std).expm1().abs().mean(0)*100
            score=errors.mean().item()
            record=dict(epoch=epoch+1,seed=seed,validation_mape_pct=errors.tolist(),targets=TARGETS,
                        train=len(ids),validation=len(pred),torch=str(torch.__version__),code=sha(__file__),
                        manifest=sha('linear_v1/manifest.json'),checksums=sha('linear_v1/checksums.json'))
            print(seed,epoch+1,errors.tolist(),flush=True)
            if score<best:
                best=score
                tmp=dest/'best.tmp'
                torch.save(dict(model=model.state_dict(),mean=mu,std=std,record=record),tmp)
                check=Surrogate()
                check.load_state_dict(torch.load(tmp,weights_only=True)['model'])
                torch.testing.assert_close(check.eval()(x[~mask],c[~mask]),pred)
                tmp.replace(dest/'best.pt')
                record['checkpoint']=sha(dest/'best.pt')
                (dest/'best.json').write_text(json.dumps(record,indent=2))
    (dest/'finished').write_text(str(epochs))

if __name__=='__main__':
    for seed in sys.argv[1:]:
        train(int(seed),30)
