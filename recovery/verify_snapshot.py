"""Compare the original server inventory with pinned Hub LFS metadata."""
from huggingface_hub import HfApi
from pathlib import Path
import json

revision='aef60926a859317ef2965daa52d693208c32e367'
root=Path(__file__).resolve().parents[1]

def main():
    files=HfApi().dataset_info('Reza-Nadimi/polymorph',revision=revision,files_metadata=True).siblings
    odb={f.rfilename:dict(bytes=f.size,sha256=f.lfs.sha256)
         for f in files if f.rfilename.endswith('.odb')}
    old=json.loads((root/'.venv/verified/checksums.json').read_text())
    bad=[k for k,v in old.items() if odb.get(k)!=v]
    if bad or len(old)!=117:
        raise ValueError((len(old),bad))
    report=dict(revision=revision,matched=len(old),total=len(odb),
                bytes=sum(v['bytes'] for v in odb.values()),
                additional={k:odb[k] for k in sorted(odb.keys()-old.keys())})
    Path(__file__).with_name('odb_snapshot.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['matched'],report['total'],report['bytes'])

if __name__=='__main__': main()
