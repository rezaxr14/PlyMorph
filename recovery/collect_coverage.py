"""Collect compact ODB evidence from the two completed all-point runs."""
import base64, gzip, json, hashlib, subprocess, sys
from pathlib import Path

root=Path(__file__).resolve().parent
blob=base64.b64encode(gzip.compress((root/'check_odb.py').read_bytes())).decode()
ps=r"""
Set-Location D:\plymorph-experiments\runs\ply_coverage\allpoints_CASE
$env:TEMP=$PWD.Path
$env:TMP=$PWD.Path
if((Get-Content solver.exit -Raw).Trim() -ne '0' -or !(Select-String 'COMPLETED SUCCESSFULLY' model.sta -Quiet)){throw 'Incomplete'}
$m=[IO.MemoryStream]::new([Convert]::FromBase64String('BLOB'))
$z=[IO.Compression.GzipStream]::new($m,[IO.Compression.CompressionMode]::Decompress)
[IO.File]::WriteAllText("$PWD/check.py",[IO.StreamReader]::new($z).ReadToEnd())
& C:\SIMULIA\Commands\abaqus.bat python check.py
if($LASTEXITCODE){throw 'Extraction'}
'DATA'
foreach($f in 'model.inp','umat.for','results/reaction.csv','coverage.json'){
 (Get-FileHash $f).Hash
}
foreach($f in 'results/reaction.csv','coverage.json'){
 $m=[IO.MemoryStream]::new()
 $g=[IO.Compression.GzipStream]::new($m,[IO.Compression.CompressionMode]::Compress)
 $b=[IO.File]::ReadAllBytes((Resolve-Path $f))
 $g.Write($b,0,$b.Length)
 $g.Close()
 [Convert]::ToBase64String($m.ToArray())
}
"""
for name in sys.argv[1:]:
    assert name in ('single_thick','overlap')
    proc=subprocess.run([sys.executable,str(root/'remote.py'),ps.replace('CASE',name).replace('BLOB',blob)],capture_output=True)
    if proc.returncode: sys.exit(proc.stdout[:600])
    result=proc.stdout
    lines=result.decode().split('DATA')[-1].split()
    deck=(root/'reproduced'/(name+'.inp')).read_bytes().split(b'*Element Output')[0]+b'*Element Output, directions=YES, ALLSECTIONPTS\nSDV\n*End Step\n'
    data=[deck,(root/'reproduced/umat.for').read_bytes()]+[gzip.decompress(base64.b64decode(x)) for x in lines[4:]]
    assert len(data)==4 and [hashlib.sha256(x).hexdigest().upper() for x in data]==lines[:4]
    dest=root/'coverage'/name
    dest.mkdir(parents=True,exist_ok=True)
    for f,x in zip(['reaction.csv','coverage.json'],data[2:]):
        (dest/f).write_bytes(x)
    (dest/'checksums.json').write_text(json.dumps(dict(zip(['model.inp','umat.for','reaction.csv','coverage.json'],lines[:4])),indent=2)+'\n')
    print(name,len(json.loads(data[-1])),flush=True)
