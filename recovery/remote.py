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
    payload=b''
    if sys.argv[1] in ('--hub','--watch'):
        import gzip
        pdir=Path(__file__).parent
        token=next(line.split('=',1)[1] for line in Path('.env').read_text(encoding='utf-8-sig').splitlines() if line.startswith('HF_TOKEN=')).strip().strip('"').strip("'")

        blob=base64.b64encode(gzip.compress((pdir/'hub_upload.py').read_bytes())).decode()
        setup="Set-Location D:/plymorph-experiments/backup; "+"""$m=[IO.MemoryStream]::new([Convert]::FromBase64String('BLOB'))
$z=[IO.Compression.GzipStream]::new($m,[IO.Compression.CompressionMode]::Decompress)
[IO.File]::WriteAllText("$PWD/hub_upload.py",[IO.StreamReader]::new($z).ReadToEnd())
$rsa=[Security.Cryptography.RSACryptoServiceProvider]::new(2048)
$rsa.ToXmlString($true)|ConvertTo-SecureString -AsPlainText -Force|ConvertFrom-SecureString|Set-Content key.dpapi
$rsa.ToXmlString($false)
""".replace("BLOB",blob)
        if sys.argv[1]=='--watch':
            import hashlib
            expected=hashlib.sha256((pdir/'watch.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
            setup=("Set-Location D:/plymorph-experiments/backup/watch; "
                   f"if((Get-FileHash watch.py).Hash -ne '{expected}'){{throw 'Watcher mismatch'}}; "
                   +"$rsa="+setup.split('$rsa=',1)[1])
        cmd[-1]='powershell.exe -NoProfile -NonInteractive -EncodedCommand '+base64.b64encode(setup.encode('utf-16le')).decode()
        pub=subprocess.check_output(cmd,env=env,input=b'',timeout=60).decode().strip()
        assert pub.startswith('<RSAKeyValue>')
        enc='''$r=[Security.Cryptography.RSACryptoServiceProvider]::new()
$r.FromXmlString($env:PUBLIC_XML)
[Convert]::ToBase64String($r.Encrypt([Text.Encoding]::UTF8.GetBytes($env:HF_TOKEN),$true))'''
        cipher=subprocess.check_output(['powershell','-NoProfile','-Command',enc],
                    env=dict(os.environ,PUBLIC_XML=pub,HF_TOKEN=token)).decode().strip()
        ps=(pdir/'start_hub.ps1').read_text().replace('CIPHER',cipher)
        if sys.argv[1]=='--watch':
            ps=ps.replace('experiments/backup','experiments/backup/watch').replace(
                r'experiments\backup',r'experiments\backup\watch').replace(
                './venv/Scripts/python.exe hub_upload.py','../venv/Scripts/python.exe watch.py')
        cmd[-1]='powershell.exe -NoProfile -NonInteractive -EncodedCommand '+base64.b64encode(ps.encode('utf-16le')).decode()
    r=subprocess.run(cmd,env=env,input=payload,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    msg=r.stdout.decode(errors='replace')
    if sys.argv[1] in ('--hub','--watch'):msg=msg.replace(token,'[redacted]')
    for k in ['IP','PASS','GITHUB_TOKEN']:
        if cfg.get(k):msg=msg.replace(cfg[k],'[redacted]')
    print(msg)
    sys.exit(r.returncode)
