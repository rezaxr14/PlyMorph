"""Archive finished experimental outputs directly from the D drive."""
from pathlib import Path
import json,hashlib,os,time,zipfile,math

def digest(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(4194304),b''):
            h.update(block)
    return h.hexdigest()

def audit(row,ref):
    if row['sha256']!=ref['sha256'] or row['index']!=ref['index'] or ref['load']!=0 or ref['split']!='train':
        raise ValueError('identity')
    status=row['status']
    if status not in ('failed','limit','drop'): raise ValueError('status')
    if status!='drop': return
    if not math.isclose(row['first_N'],ref['linear_fpf_N'],rel_tol=1e-7): raise ValueError('onset')
    history=row['history']
    u=peak=count=0
    for j,(x,f,d) in enumerate(history):
        if not all(map(math.isfinite,(x,f,d))) or x<u or d<count: raise ValueError('history')
        u,count,peak=x,d,max(peak,f)
        if bool(peak and f<=.9*peak)!=(j==len(history)-1): raise ValueError('first drop')
    if not peak or peak!=row['peak_N'] or max(row['iterations'])>10: raise ValueError('peak')

def save():
    tmp=Path('status.tmp')
    tmp.write_text(json.dumps(state,indent=2))
    tmp.replace('status.json')

def publish(key,path,extra=None):
    sha=digest(path)
    state['current']=key
    save()
    if extra:
        ops=[CommitOperationAdd(key,str(path)),CommitOperationAdd(key[:-4]+'.json',str(extra))]
        api.create_commit(repo_id=repo,repo_type='dataset',operations=ops,commit_message='Archive '+key)
    else:
        api.upload_file(repo_id=repo,repo_type='dataset',path_or_fileobj=str(path),path_in_repo=key,commit_message='Archive '+key)
    remote=api.get_paths_info(repo_id=repo,repo_type='dataset',paths=[key])[0]
    if not remote.lfs or remote.lfs.sha256!=sha: raise ValueError('remote digest')
    state['verified'][key]=sha
    state['current']=None
    state['error']=None
    save()

def group():
    done=set(state['indices'])
    files=sorted((p for p in (labels/'event_pilot').glob('*.json') if int(p.stem) not in done),
                 key=lambda p:(p.stat().st_mtime_ns,p.name))
    count=min(32,len(refs)-len(done))
    if not count or len(files)<count: return False
    archive=Path(f'events_{len(done):05}.zip')
    records={}
    with zipfile.ZipFile(archive,'w') as z:
        for p in [labels/'event_manifest.json',*files[:count]]:
            if p.resolve().parent!=p.parent or p.is_symlink(): raise ValueError('path')
            data=p.read_bytes()
            if p.stem.isdigit():
                i=int(p.stem)
                row=json.loads(data)
                audit(row,refs[i])
                records[i]=dict(sha256=hashlib.sha256(data).hexdigest(),status=row['status'],peak_N=row.get('peak_N'))
            z.writestr(zipfile.ZipInfo(p.name),data,compress_type=zipfile.ZIP_DEFLATED)
    meta=archive.with_suffix('.json')
    meta.write_text(json.dumps(dict(sha256=digest(archive),records=records),indent=2))
    publish('experimental/'+archive.name,archive,meta)
    state['indices'].extend(records)
    save()
    return True

def main():
    global api,repo,state,refs,labels,CommitOperationAdd
    if Path.cwd()!=Path('D:/plymorph-experiments/backup/watch'): raise ValueError('working folder')
    os.environ.update(HF_HOME=str(Path.cwd()/'cache'),HF_HUB_DISABLE_XET='1',
                      HF_HUB_DISABLE_PROGRESS_BARS='1',HF_HUB_VERBOSITY='error')
    from huggingface_hub import HfApi,CommitOperationAdd
    api=HfApi(token=os.environ.pop('HF_TOKEN'))
    repo='Reza-Nadimi/polymorph'
    root=Path.cwd().parents[1]
    labels=root/'labels'
    manifest=json.loads((labels/'event_manifest.json').read_text())
    linear=labels/'linear_v1'
    if digest(linear/'checksums.json')!=manifest['labels']: raise ValueError('linear manifest')
    refs={}
    for name,h in json.loads((linear/'checksums.json').read_text()).items():
        if digest(linear/name)!=h: raise ValueError('linear file')
        for line in (linear/name).read_text().splitlines():
            r=json.loads(line)
            if r['split']=='train' and r['load']==0 and r['within_mesh_budget']: refs[r['index']]=r
    if list(refs)!=manifest['ids']: raise ValueError('population')
    initial=[]
    for offset in [0,32]:
        m=json.loads(Path(f'events_{offset:05}.json').read_text())
        for key,v in m['records'].items():
            if digest(labels/'event_pilot'/(key+'.json'))!=v['sha256']: raise ValueError('prior group')
            initial.append(int(key))
    if len(set(initial))!=64: raise ValueError('overlap')
    state=json.loads(Path('status.json').read_text()) if Path('status.json').exists() else dict(indices=initial,verified={})
    state.update(pid=os.getpid(),current=None,error=None,total=len(refs))
    save()
    jobs={'mixed_v1':['1650','3300','4000','6600','1650_half'],'bounded_v1':['bounded'],
          'inverse_shell_v1':[str(i) for i in range(731,736)]}
    for _ in range(4320):
        try:
            while group(): pass
            for study,cases in jobs.items():
                for case in cases:
                    path=root/study/case/'model.odb'
                    key='abaqus/'+path.relative_to(root).as_posix()
                    marker='runner.exit' if study=='inverse_shell_v1' else 'extract.exit'
                    if key in state['verified'] or not (path.parent/marker).exists(): continue
                    if path.with_suffix('.lck').exists() or not path.is_file() or path.resolve()!=path: continue
                    publish(key,path)
                    while group(): pass
            state['checked']=time.time()
            save()
            if len(state['indices'])==len(refs) and sum(k.endswith('.odb') for k in state['verified'])==11: break
        except Exception as err:
            state['error']=type(err).__name__
            save()
        time.sleep(120)
    state['stopped']=time.time()
    save()

if __name__=='__main__': main()
