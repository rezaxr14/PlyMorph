"""Verify and package a server-trained screening ensemble for off-host backup."""
import base64,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ps="""Set-Location D:/plymorph-experiments/labels/screening
Add-Type -AssemblyName System.IO.Compression
$m=[IO.MemoryStream]::new()
$z=[IO.Compression.ZipArchive]::new($m,[IO.Compression.ZipArchiveMode]::Create,$true)
$names=@('validation.json')
foreach($seed in 14027..14031){$names+=@("$seed/best.pt","$seed/best.json","$seed/finished")}
foreach($name in $names){
 $b=[IO.File]::ReadAllBytes("$PWD/$name")
 $o=$z.CreateEntry($name).Open()
 $o.Write($b,0,$b.Length)
 $o.Close()
}
$z.Dispose()
[Convert]::ToBase64String($m.ToArray())"""
raw=subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),ps])
source=zipfile.ZipFile(io.BytesIO(base64.b64decode(raw.strip(),validate=True)))
report=json.loads(source.read('validation.json'))
out=root/'.venv/screening_v1.zip'
with zipfile.ZipFile(out,'w') as z:
    z.writestr(zipfile.ZipInfo('validation.json'),source.read('validation.json'))
    for seed in map(str,range(14027,14032)):
        meta=json.loads(source.read(seed+'/best.json'))
        state=source.read(seed+'/best.pt')
        assert hashlib.sha256(state).hexdigest()==meta['checkpoint']==report['members'][seed]['sha256']
        assert meta['code']==hashlib.sha256((root/'mechanics/transformer.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        assert source.read(seed+'/finished')==b'30'
        for name in ('best.pt','best.json','finished'):
            key=seed+'/'+name
            z.writestr(zipfile.ZipInfo(key),source.read(key),compress_type=zipfile.ZIP_DEFLATED)
report['zip_sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
(root/'mechanics/screening_validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['train'],report['validation'],report['transformer'],report['ridge'])
