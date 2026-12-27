"""Fixed-condition 128-design inverse screening benchmark, independent of test partitions."""
from transformer import torch,np,Surrogate,sha,Path,json
from design import evaluate
from projection import project
from scipy.stats import spearmanr
from scipy.ndimage import gaussian_filter
import hashlib

def pool(seed):
    rng=np.random.default_rng(seed)
    unique={}
    for _ in range(2048):
        scores=gaussian_filter(rng.normal(size=(5,9,5)),(0,1.3,1.3))
        scores=scores/scores.std()*.65+.65
        q=scores.repeat(2,1).repeat(2,2)
        half=np.concatenate([q[:,::-1],q],1)
        c=project(np.concatenate([half[:,:,::-1],half],2))
        if c.any(): unique[hashlib.sha256(c.tobytes()).hexdigest()]=c
        if len(unique)==128: break
    assert len(unique)==128
    return list(unique),np.stack(list(unique.values()))

@torch.no_grad()
def predict(maps):
    x=(torch.arange(18)+.5)*.25
    y=(torch.arange(10)+.5)*.25
    r=torch.sqrt(x[:,None]**2+y**2)
    z=torch.tensor(maps[:,:,18:,10:]).float()
    field=torch.cat([z,torch.stack([(r<1).float(),(r-1).clamp(-1,2)])[None].expand(len(z),-1,-1,-1)],1)
    cond=torch.tensor([.5,10/14,2/6,0.,0.]).expand(len(z),-1)
    preds=[]
    for seed in range(14027,14032):
        path=Path('screening')/str(seed)/'best.pt'
        assert sha(path)==json.loads(path.with_suffix('.json').read_text())['checkpoint']
        state=torch.load(path,weights_only=True)
        net=Surrogate()
        net.load_state_dict(state['model'])
        preds.append((net.eval()(field,cond)*state['std']+state['mean']).exp().numpy())
    return np.mean(preds,axis=0)

def run(seed):
    hashes,maps=pool(seed)
    pred=predict(maps)
    truth=[evaluate((10,10,2),c,12,0.) for c in maps]
    valid=np.array([r['mesh_mass_pct']<=15 for r in truth])
    scores=np.array([r['linear_fpf_N'] for r in truth])
    ranking=np.argsort(-pred[:,1])
    best=ranking[valid[ranking]][:8]
    top=np.argsort(-scores[valid])[:8]
    oracle=np.flatnonzero(valid)[top]
    selected=int(best[np.argmax(scores[best])])
    report=dict(seed=seed,eligible=int(valid.sum()),selected=selected,
                oracle=int(oracle[0]),top8_recall=len(set(best)&set(oracle))/8,
                rho=float(spearmanr(pred[valid,1],scores[valid]).statistic),
                regret_pct=float(100*(1-scores[selected]/scores[oracle[0]])),
                selected_first_N=float(scores[selected]),oracle_first_N=float(scores[oracle[0]]),
                best_of_first_eight_N=float(scores[np.flatnonzero(valid)[:8]].max()))
    print(report,flush=True)
    rows=[dict(sha256=h,predicted_N=float(pred[i,1]),first_N=float(scores[i]),
               mass_pct=truth[i]['mesh_mass_pct']) for i,h in enumerate(hashes)]
    return dict(report=report,rows=rows)

if __name__=='__main__':
    torch.set_num_threads(2)
    results=[run(seed) for seed in [731,732,733,734,735]]
    Path('inverse_screen.json').write_text(json.dumps(results,allow_nan=False))
