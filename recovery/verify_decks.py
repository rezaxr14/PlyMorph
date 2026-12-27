"""Check regenerated deck bytes against SHA-256 values retained in the project history."""
from aligned_decks import deck, mesh, SPECS
from pathlib import Path
import hashlib, json

expected={
'thin':'034210ceb880d6cb090a11acaaaad450c7d28da588eeb2837210431fc39e07a5',
'single_thick':'c6cff869339eca89a3f7681de002fc4a553984d9ffc115de4b9141507b026ecd',
'overlap':'5c0fdc5ff8c484fd7462a34187a12a83d57b2f8b7f12a4d5fa4ec3353ab20af2',
'fine_thin':'1d9166d62751cce6cee4f32553c1bb424f37cbe4c7965000e8ce35b26b605674',
'quarter_single_thick':'ad0e2882a2da3fc677f8833aca0584cc755eded76fcd3a07d73ca7a47e4afab3',
'quarter_overlap':'7610403607c2e0357915abcfd4e606753f6244421ae55f0c814d0df50159aa60',
'slide_single_thick':'1dffbe6e2b9a375ce0ece11f62a1f02e1e58571acc674a7884bcd6ea66d35b67',
'slide_overlap':'eec17739d1d5ba1d08eed5d63377354f476f4bb147f22195ca2377ff4c7d2536',
'half_thin':'3ac9d25825','half_overlap':'aa7d250e5c','half_single_thick':'36278fb848',
'fine_overlap':'a712414c96','fine_single_thick':'339b4a26f8',
'full_overlap':'67dc0f1e52','full_single_thick':'89128e6cf0',
'angle_overlap':'8363698911','angle_single_thick':'1e71e2ef56'}


def variants(name):
    base=deck(name)
    yield name,base
    yield 'fine_'+name,deck(name,n=40,r=18,m=40)
    yield 'half_'+name,base.replace(b'1.e-9, 0.00125',b'1.e-9, 0.000625').replace(b'frequency=50',b'frequency=100')
    if name=='thin':
        return
    yield 'quarter_'+name,base.replace(b'1.e-9, 0.00125',b'1.e-9, 0.0003125').replace(b'frequency=50',b'frequency=200')
    yield 'full_'+name,base.replace(b'type=S4R,',b'type=S4,')
    yield 'slide_'+name,base.replace(b'GRIP_LEFT, 1, 2, 0.',b'GRIP_LEFT, 1, 1, 0.').replace(b'GRIP_RIGHT, 2, 2, 0.',b'2531, 2, 2, 0.')
    start=base.index(b'*Shell Section, elset=GROUP1') if name=='overlap' else 0
    yield 'angle_'+name,base[:start]+base[start:].replace(b', PUCK, 1\n',b', PUCK, 0\n').replace(b', PUCK, -1\n',b', PUCK, 0\n')


if __name__=='__main__':
    out=Path(__file__).parent/'reproduced'
    out.mkdir(exist_ok=True)
    records={}
    for name in SPECS:
        for label,data in variants(name):
            digest=hashlib.sha256(data).hexdigest()
            if not digest.startswith(expected[label]):
                raise ValueError((label,digest))
            path=out/(label+'.inp')
            path.write_bytes(data)
            assert path.read_bytes()==data
            records[label]=dict(sha256=digest,reference_hex_digits=len(expected[label]))
    assert records.keys()==expected.keys()
    (out/'deck_checks.json').write_text(json.dumps(records,indent=2)+'\n')
    print(len(records),'decks checked,',sum(x['reference_hex_digits']==64 for x in records.values()),'full hashes')
