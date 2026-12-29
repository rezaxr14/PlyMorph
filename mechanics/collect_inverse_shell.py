"""Promote compact matched histories after validating the snapshot and reaction work."""
from shell_energy import energy,folder,read,np,json,compare
import hashlib,tempfile,shutil

def collect():
    out=folder/'verified'
    work=folder.parents[1]/'.venv/odb_work'
    cases=read(folder/'shell/manifest.json')['cases']
    for seed,info in cases.items():
        dest=out/seed
        if dest.exists(): continue
        for record in work.glob(seed+'_*/verified_source.json'):
            src=record.parent
            assert hashlib.sha256((src/'model.inp').read_bytes()).hexdigest()==info['deck']
            with tempfile.TemporaryDirectory(dir=work) as tmp:
                candidate=type(folder)(tmp)/seed
                candidate.mkdir()
                for name in ['verified_source.json','status.json','points.json',
                             'results/reaction.csv','results/summary.json']:
                    shutil.copyfile(src/name,candidate/(src/name).name)
                if (src/'bulk_counts.json').exists():
                    shutil.copyfile(src/'bulk_counts.json',candidate/'bulk_counts.json')
                energy(candidate)
                candidate.rename(dest)
            break
    rows=[]
    audit=[]
    for seed in cases:
        case=out/seed
        if not case.exists(): continue
        rows.append(compare(case))
        audit.append(energy(case))
        print(seed,*[round(rows[-1][k],3) for k in ['shell_peak_N','difference_pct']],
              round(audit[-1]['maximum_ratio']['artificial_pct'],3))
    for name,data in [('shell_comparison',rows),('shell_energy',audit)]:
        (folder/(name+'.json')).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(len(rows),'verified of',len(cases))

if __name__=='__main__': collect()
