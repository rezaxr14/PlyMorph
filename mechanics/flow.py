"""Fixed-circle conditional rectified flow. Conditioning is linear onset rank only."""
from transformer import torch,np,nn,F,Block,sha,Path,json
from nsga import expand,project,evaluate
import hashlib

class Flow(nn.Module):
    def __init__(self,d=48):
        super().__init__()
        self.inp=nn.Linear(5,d)
        self.position=nn.Parameter(torch.randn(1,45,d)*.1)
        self.cond=nn.Sequential(nn.Linear(11,d),nn.SiLU(),nn.Linear(d,d))
        self.blocks=nn.ModuleList(Block(d) for _ in range(3))
        self.out=nn.Sequential(nn.LayerNorm(d),nn.Linear(d,5))

    def forward(self,z,t,q):
        theta=t*torch.tensor([1,2,4,8],device=t.device)*torch.pi
        c=self.cond(torch.cat([theta.sin(),theta.cos(),t,q,q.square()],1))
        x=self.inp(z)+self.position
        for block in self.blocks:
            x=block(x,c)
        return self.out(x)

def population():
    rows={}
    manifest=json.loads(Path('nsga_results/audit.json').read_text())
    for r in manifest:
        path=Path('nsga_results')/(str(r['seed'])+'.npz')
        assert sha(path)==r['sha256']
        data=np.load(path)
        for b,y in zip(data['blocks'],data['responses']):
            if y[2]<=15: rows[b.tobytes()]=(b,y[0])
    maps,y=zip(*rows.values())
    # The rank is relative to the pooled feasible evolutionary population.
    ranks=np.argsort(np.argsort(y,kind='stable'),kind='stable')/(len(y)-1)
    target=torch.tensor(np.stack(maps)).float().flatten(2).transpose(1,2)
    return target,torch.tensor(ranks,dtype=torch.float32)[:,None],set(rows)

def train(target,q):
    torch.manual_seed(1183)
    net=Flow()
    opt=torch.optim.AdamW(net.parameters(),lr=.0015)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,40,eta_min=.0001)
    mean=target.mean((0,1))
    std=target.std((0,1)).clamp_min(.1)
    z=(target-mean)/std
    history=[]
    for epoch in range(40):
        total=0.
        for ids in torch.randperm(len(z)).split(96):
            x=z[ids]
            noise=torch.randn_like(x)
            t=torch.rand(len(ids),1)
            label=torch.where(torch.rand_like(t)<.15,-1.,q[ids])
            velocity=net(noise+t[:,:,None]*(x-noise),t,label)
            loss=F.mse_loss(velocity,x-noise)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            total+=loss.item()*len(ids)
        sched.step()
        history.append(total/len(z))
        print(epoch+1,history[-1],flush=True)
    path=Path('flow_v1.pt')
    torch.save(dict(state=net.state_dict(),mean=mean,std=std,loss=history,
                    source=sha('nsga_results/audit.json'),code=sha(__file__)),path)
    loaded=torch.load(path,weights_only=True)
    check=Flow()
    check.load_state_dict(loaded['state'])
    torch.testing.assert_close(net(x,t,label),check(x,t,label))
    return check.eval(),mean,std

@torch.no_grad()
def sample(net,mean,std,noise,guidance):
    z=noise.clone()
    n=len(z)
    q=torch.cat([-torch.ones(n,1),torch.full((n,1),.98)])
    def velocity(z,t):
        u,v=net(torch.cat([z,z]),torch.full((2*n,1),float(t)),q).chunk(2)
        return u+guidance*(v-u)
    for i in range(24):
        k=velocity(z,i/24)
        z=z+velocity(z+k/48,(i+.5)/24)/24
    scores=(z*std+mean).transpose(1,2).reshape(n,5,9,5).numpy()
    return np.stack([project(expand(b))[:,18::2,10::2] for b in scores])

if __name__=='__main__':
    torch.set_num_threads(2)
    x,q,seen=population()
    net,mean,std=train(x,q)
    for seed in range(731,736):
        noise=torch.randn(64,45,5,generator=torch.Generator().manual_seed(seed+30000))
        for scale in [0,1,2]:
            maps=sample(net,mean,std,noise,scale)
            stats=[]
            for b in maps:
                c=expand(b)
                assert np.array_equal(project(c),c)
                r=evaluate((10,10,2),c,12,0.)
                stats.append([r['linear_fpf_N'],r['linear_fiber_N'],r['mesh_mass_pct'],b.tobytes() in seen])
            np.savez_compressed(f'flow_{seed}_{scale}.npz',blocks=maps,responses=np.array(stats))
            print(seed,scale,len(set(b.tobytes() for b in maps)),max(r[0] for r in stats),flush=True)
