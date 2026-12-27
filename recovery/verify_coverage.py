from pathlib import Path
import json,hashlib,csv
root=Path(__file__).parent
for case,n in [('overlap',60672),('single_thick',62720)]:
    d=root/'coverage'/case
    sums=json.loads((d/'checksums.json').read_text())
    for name in ['reaction.csv','coverage.json']:
        assert hashlib.sha256((d/name).read_bytes()).hexdigest().upper()==sums[name]
    old=root/'server/plymorph/runs/aligned'/case/'results/reaction.csv'
    def rows(f):
        return [row for row in csv.reader(f.read_text().splitlines()) if row]
    assert rows(old)==rows(d/'reaction.csv')
    frames=json.loads((d/'coverage.json').read_text())
    maps=json.loads((root/'server/rectangle_check/maps'/case/'damage.json').read_text())
    assert len(frames)==len(maps)==18
    for a,b in zip(frames,maps):
        assert a['time']==b['time'] and a['points']==n*3
        for mode in ['fiber','matrix']:
            legacy=set(a['legacy'][mode])
            assert legacy=={x[1] for x in b[mode]}
            assert legacy<=set(a['midpoints'][mode])<=set(a['all_points'][mode])
    print(case,len(rows(old))-1)
    for mode in ['fiber','matrix']:
        for k in ['legacy','midpoints','all_points']:
            print(mode,k,len(frames[-1][k][mode]),max(len(set(a[k][mode])-set(a['legacy'][mode])) for a in frames))
