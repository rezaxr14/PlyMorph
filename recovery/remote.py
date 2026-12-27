import os,base64,subprocess,sys,tempfile
from pathlib import Path
cfg=dict(line.split('=',1) for line in (Path.home()/'Desktop/plymorph/.env').read_text(encoding='utf-8-sig').splitlines() if '=' in line)
cfg={k.strip():v.strip().strip('"').strip("'") for k,v in cfg.items()}
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
    ask=Path(tmp).resolve()/'ask.cmd'
    ask.write_text('@echo off\n@echo %PLY_SSH_PASS%\n')
    env=dict(os.environ,SSH_ASKPASS=str(ask),SSH_ASKPASS_REQUIRE='force',DISPLAY='dummy',PLY_SSH_PASS=cfg['PASS'])
    ps="$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';Set-Location $env:USERPROFILE/Desktop/plymorph; "+sys.argv[1]
    cmd=['ssh','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=15','-o','NumberOfPasswordPrompts=1',cfg['USER']+'@'+cfg['IP'],'powershell.exe -NoProfile -NonInteractive -EncodedCommand '+base64.b64encode(ps.encode('utf-16le')).decode()]
    r=subprocess.run(cmd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    msg=r.stdout.decode(errors='replace')
    for k in ['IP','PASS','GITHUB_TOKEN']:
        if cfg.get(k):msg=msg.replace(cfg[k],'[redacted]')
    print(msg)
    sys.exit(r.returncode)
