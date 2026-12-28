"""Internal group holdout for experimental membrane labels. No Abaqus targets."""
import csv,json
from collect import audit,root,np
from scipy.spatial.distance import cdist
from scipy.linalg import solve
from scipy.stats import spearmanr

folder=root/'mechanics'

def main():
    linear=audit(root/'.venv/linear_v1')
    d=np.load(root/'recovery/reproduced/candidates_v1.npz')
    with (folder/'progressive_labels.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['status']=='drop']
    i=np.array([int(r['index']) for r in rows])
    assert len(set(i))==len(i) and all(linear[j]['split']=='train' and
        linear[j]['sha256']==r['sha256'] and linear[j]['load']==0 for j,r in zip(i,rows))
    y=np.array([[float(r[k]) for k in ('fiber_N','peak_N')] for r in rows])
    hole=d['hole'][i]
    groups,g=np.unique(hole,axis=0,return_inverse=True)
    g=g.ravel()
    assignment=np.random.default_rng(14027).permutation(len(groups))[g]%10
    train,cal,val=assignment<6,(assignment>=6)&(assignment<8),assignment>=8
    out={'seed':14027,'groups_rows':{name:[len(np.unique(g[m])),int(m.sum())]
        for name,m in zip(('fit','calibration','validation'),(train,cal,val))}}
    a=d['counts'][i,:,18:,10:].astype(float)
    u,v=np.indices(a.shape[-2:])
    raw=np.column_stack([hole,d['base_plies'][i],d['mass_pct'][i]]+
        [(a*w).sum((2,3)) for w in (1,u,v,np.exp(-np.hypot(u,v)/3))])
    fe=np.array([[linear[j][k] for k in ('linear_fiber_N','linear_fpf_N',
        'stiffness_N_mm','mesh_mass_pct','angle')]+linear[j]['critical_xy_mm'] for j in i])
    predictions=[i[val],g[val],*y[val].T]
    header=['index','geometry','fiber_N','peak_N']
    for name,x,offset in [('constant_ratio',np.zeros((len(y),1)),fe[:,0:1]),
                          ('geometry',raw,np.ones((len(y),1))),
                          ('linear_residual',np.c_[raw,fe],fe[:,0:1])]:
        z=(x-x[train].mean(0))/x[train].std(0).clip(1e-8)
        kernel=np.exp(-cdist(z,z[train],'sqeuclidean')/(2*z.shape[1]))
        target=np.log(y/offset)
        mean=target[train].mean(0)
        coef=solve(kernel[train]+.01*np.eye(train.sum()),target[train]-mean,assume_a='pos')
        pred=offset*np.exp(mean+kernel@coef)
        residual=abs(np.log(pred/y))
        scores=np.array([residual[g==j].max(0) for j in np.unique(g[cal])])
        q=np.sort(scores,axis=0)[int(np.ceil(.9*(len(scores)+1)))-1]
        out[name]={}
        for k,label in enumerate(('fiber','peak')):
            p,t=pred[val,k],y[val,k]
            covered=residual[val,k]<=q[k]
            out[name][label]=dict(mape_pct=100*np.mean(abs(p/t-1)),
                spearman=float(spearmanr(p,t).statistic),
                top10_regret_pct=100*(1-t[np.argsort(p)[-10:]].max()/t.max()),
                interval_factor=np.exp(q[k]),geometry_coverage=np.mean([
                    covered[g[val]==j].all() for j in np.unique(g[val])]))
            predictions.append(p)
            header.append(name+'_'+label+'_N')
    np.savetxt(folder/'progressive_holdout.csv',np.column_stack(predictions),
        fmt=['%d','%d']+['%.8f']*8,delimiter=',',header=','.join(header),comments='')
    report=json.dumps(out,indent=2,allow_nan=False)
    print(report)
    (folder/'progressive_metrics.json').write_text(report+'\n')

if __name__=='__main__': main()
