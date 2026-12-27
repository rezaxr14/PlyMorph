"""Audit a nested-mesh study using only the original training split."""
from collect import root,audit
import numpy as np
import subprocess,sys,json,base64

def summarize():
    cmd="""Set-Location D:/plymorph-experiments/labels
[Convert]::ToBase64String([IO.File]::ReadAllBytes("$PWD/nested.jsonl"))"""
    data=base64.b64decode(subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),cmd]).strip(),validate=True)
    nested=[json.loads(line) for line in data.splitlines()]
    coarse=audit(root/'.venv/linear_v1')
    fine=audit(root/'.venv/refine_v1')
    assert [r['index'] for r in nested]==[r['index'] for r in fine if r['split']=='train']
    for r in nested:
        assert r['sha256']==fine[r['index']]['sha256']
        r['coarse']=coarse[r['index']]
        r['rebuilt']=fine[r['index']]
    report={'n':len(nested),'reassigned':sum(r['changed']>0 for r in nested)}
    for a,b in [('coarse','fixed'),('fixed','remap'),('remap','rebuilt'),('coarse','rebuilt')]:
        report[a+'_'+b]={}
        for k in ['linear_fpf_N','linear_fiber_N','stiffness_N_mm']:
            delta=np.array([100*abs(r[a][k]/r[b][k]-1) for r in nested])
            report[a+'_'+b][k]=np.round(np.percentile(delta,[50,95,100]),4).tolist()
    out=root/'mechanics'
    (out/'nested.jsonl').write_bytes(data)
    text=json.dumps(report,indent=2,allow_nan=False)
    (out/'nested_summary.json').write_text(text+'\n')
    print(report)

if __name__=='__main__': summarize()
