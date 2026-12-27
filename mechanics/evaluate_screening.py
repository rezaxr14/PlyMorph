"""Evaluate a frozen screening ensemble on validation rows only."""
from transformer import TARGETS,Surrogate,dataset,sha,torch,np,json,Path
from scipy.stats import spearmanr

def metrics(pred,true):
    result={}
    for k,name in enumerate(TARGETS):
        x=pred[:,k]
        y=true[:,k]
        rel=(x/y-1).abs()*100
        top=x.topk(30).indices
        result[name]=dict(mape_pct=rel.mean().item(),p95_pct=rel.quantile(.95).item(),
                          spearman=float(spearmanr(x,y).statistic),
                          top30_recall=len(set(top.tolist())&set(y.topk(30).indices.tolist()))/30)
    return result

@torch.no_grad()
def evaluate():
    torch.set_num_threads(6)
    x,c,y,train,mu,std=dataset()
    labels=(y*std+mu).exp()
    actual=labels[~train]
    # Ridge on material channel fractions, geometry, loading and quadratic interactions.
    z=torch.cat([c,x[:,:5].mean((2,3))],1).double()
    z=(z-z[train].mean(0))/z[train].std(0)
    i,j=torch.triu_indices(z.shape[1],z.shape[1])
    z=torch.cat([torch.ones_like(z[:,:1]),z,z[:,i]*z[:,j]],1)
    a=z[train]
    coef=torch.linalg.solve(a.T@a+torch.eye(a.shape[1])*.01,a.T@y[train].double())
    ridge=(z[~train]@coef*std+mu).exp()
    predictions=[]
    scores={}
    for seed in range(14027,14032):
        folder=Path('screening')/str(seed)
        assert (folder/'finished').read_text()=='30'
        info=json.loads((folder/'best.json').read_text())
        path=folder/'best.pt'
        assert sha(path)==info['checkpoint'] and info['seed']==seed
        assert info['code']==sha('transformer.py') and info['manifest']==sha('linear_v1/manifest.json')
        assert info['checksums']==sha('linear_v1/checksums.json')
        saved=torch.load(path,weights_only=True)
        torch.testing.assert_close(saved['mean'],mu)
        torch.testing.assert_close(saved['std'],std)
        m=Surrogate()
        m.load_state_dict(saved['model'])
        pred=(m.eval()(x[~train],c[~train])*std+mu).exp()
        score=metrics(pred,actual)
        np.testing.assert_allclose([score[k]['mape_pct'] for k in TARGETS],info['validation_mape_pct'],atol=.0001)
        scores[seed]=dict(epoch=info['epoch'],metrics=score,sha256=info['checkpoint'])
        predictions.append(pred)
    ensemble=torch.stack(predictions).mean(0)
    report=dict(train=int(train.sum()),validation=len(actual),ridge=metrics(ridge,actual),
                transformer=metrics(ensemble,actual),members=scores)
    Path('screening/validation.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print(report['transformer'])

if __name__=='__main__': evaluate()
