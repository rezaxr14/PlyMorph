"""Run from D:/plymorph-experiments/backup. Publish only project ODBs."""
from pathlib import Path
import os,json,time,hashlib
os.environ.update(HF_HOME=str(Path.cwd()/'cache'),HF_HUB_DISABLE_PROGRESS_BARS='1',
                  HF_HUB_DISABLE_XET='1', HF_HUB_DISABLE_TELEMETRY='1')
from huggingface_hub import HfApi

repo='Reza-Nadimi/polymorph'
api=HfApi(token=os.environ.pop('HF_TOKEN'))
root=Path.cwd().parent
assert root==Path('D:/plymorph-experiments')
state=Path('status.json')
def save():
    tmp=state.with_suffix('.tmp')
    tmp.write_text(json.dumps(status,indent=2))
    tmp.replace(state)

def digest(f):
    h=hashlib.sha256()
    with f.open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):
            h.update(block)
    return h.hexdigest()

def verified(path,sha):
    files=api.get_paths_info(repo_id=repo,paths=[path],repo_type='dataset')
    return bool(files and files[0].lfs and files[0].lfs.sha256==sha)

files={}
for folder in [root/'archive/runs',root/'runs']:
    for p in folder.rglob('*.odb'):
        if not p.resolve().is_relative_to(folder) or p.stat().st_size==0:
            continue
        files['abaqus/'+p.relative_to(root).as_posix()]=p
status=dict(pid=os.getpid(),total=len(files),bytes=sum(f.stat().st_size for f in files.values()),
            verified={},errors={},current=None)
save()
for attempt in range(6):
    for path,f in sorted(files.items(),key=lambda kv:kv[1].stat().st_size):
        if path in status['verified']:
            continue
        status['current']=path
        save()
        try:
            if f.with_suffix('.lck').exists():
                raise RuntimeError('Locked')
            sha=digest(f)
            if not verified(path,sha):
                api.upload_file(path_or_fileobj=str(f),path_in_repo=path,repo_id=repo,
                                repo_type='dataset',commit_message='Archive '+path)
            if not verified(path,sha):
                raise RuntimeError('Digest mismatch')
            status['verified'][path]=dict(sha256=sha,bytes=f.stat().st_size)
            status['errors'].pop(path,None)
        except Exception as exc:
            status['errors'][path]=[type(exc).__name__,getattr(getattr(exc,'response',None),'status_code',None)]
        save()
    if not status['errors']:
        break
    time.sleep(60*(attempt+1))
status['current']=None
save()
api.upload_file(path_or_fileobj=json.dumps(status['verified'],indent=2).encode(),path_in_repo='checksums.json',repo_id=repo,repo_type='dataset')
