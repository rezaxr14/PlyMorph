"""Verify archived binaries before local Abaqus extraction. Never modify the snapshot."""
import json,hashlib,os,subprocess,sys,time,shutil,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
work=root/'.venv/odb_work'
extract=root/'recovery/server/plymorph/runs/aligned/full/extract_progressive.py'

def process(key,metadata,source):
    with source.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=metadata['sha256']:
            raise ValueError('Invalid database hash')
    name=source.parent.name
    folder=Path(tempfile.mkdtemp(prefix=name+'_',dir=work))
    def run(script,*args):
        with (folder/'run.log').open('ab') as log:
            subprocess.run(['C:/SIMULIA/Commands/abaqus.bat','python',str(script),*args],
                cwd=folder,env=dict(os.environ,TMP=str(folder),TEMP=str(folder)),
                stdout=log,stderr=subprocess.STDOUT,check=True)
    run(here/'open_snapshot.py',str(source))
    status=json.loads((folder/'status.json').read_text())
    print(name,status,flush=True)
    run(extract,'model.odb','results')
    if 'inverse_shell_v1' in key:
        shutil.copyfile(here/'inverse_results/shell'/(name+'.inp'),folder/'model.inp')
        run(here/'verify_shell_points.py')
    (folder/'verified_source.json').write_text(json.dumps(dict(source=key,**metadata)))
    (folder/'model.odb').unlink()

def main():
    work.mkdir(exist_ok=True)
    files=json.loads((root/'recovery/odb_snapshot.json').read_text())['additional']
    pending={k for k in files if 'mixed_v1' not in k or '1650_half' in k}
    for item in work.glob('*/verified_source.json'):
        pending.discard(json.loads(item.read_text())['source'])
    failed=[]
    deadline=time.monotonic()+(14400 if '--wait' in sys.argv else 0)
    while pending:
        for key in sorted(pending):
            source=root/'.venv/verified'/key
            if not source.is_file() or source.stat().st_size!=files[key]['bytes']:
                continue
            try:
                process(key,files[key],source)
            except Exception as exc:
                print(key,repr(exc),flush=True)
                failed.append(key)
            pending.remove(key)
        if not pending or time.monotonic()>=deadline: break
        time.sleep(15)
    if failed or pending: raise SystemExit(str((failed,sorted(pending))))

if __name__=='__main__': main()
