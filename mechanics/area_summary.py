"""Descriptive comparison with equal weight per nominal area and explicit missingness."""
import csv,json
from pathlib import Path
from statistics import mean
from collections import defaultdict

root=Path(__file__).resolve().parent
def read(path):
    with path.open() as f: rows=list(csv.DictReader(f))
    assert len(rows)==len({r['name'] for r in rows})==20
    return {r['name']:r for r in rows}

def summary():
    linear=read(root/'rectangle_results/pairs.csv')
    peaks=read(root/'search_results/comparison.csv')
    assert linear.keys()==peaks.keys()
    groups=defaultdict(list)
    for name,r in peaks.items():
        ref=linear[name]
        assert ref['blocks']==r['blocks']
        groups[int(r['blocks'])].append(name)
    assert set(groups)==set(range(36,44))
    table=[]
    changes=[]
    for size,names in sorted(groups.items()):
        keys={linear[n]['rectangle'] for n in names}
        assert len(keys)==1
        rect={peaks[n]['rect_peak_N'] for n in names}
        assert len(rect)==1
        reference,=rect
        gains=[]
        for name in names:
            p=peaks[name]
            valid=p['free_status']==p['rect_status']=='drop'
            assert bool(p['peak_gain_pct'])==valid
            if valid:
                gain=100*(float(p['free_peak_N'])/float(p['rect_peak_N'])-1)
                assert abs(gain-float(p['peak_gain_pct']))<1e-9
                gains.append(gain)
                if (gain>0)!=(float(linear[name]['fine_gain_pct'])>0):
                    changes.append(name)
        table.append(dict(blocks=size,planned=len(names),matched=len(gains),
            rectangle_peak_N=float(reference) if reference else None,
            higher_peak=sum(x>0 for x in gains),
            mean_gain_pct=mean(gains) if gains else None))
    complete=[r for r in table if r['matched']==r['planned']]
    result=dict(groups=table,matched=sum(r['matched'] for r in table),
        reversed_from_refined_onset=changes,complete_groups=len(complete))
    if len(complete)==8:
        result['equal_area_mean_gain_pct']=mean(r['mean_gain_pct'] for r in complete)
        result['pair_mean_gain_pct']=mean(float(r['peak_gain_pct']) for r in peaks.values())
    return result

def write_summary():
    report=summary()
    for r in report['groups']:
        print(r['blocks'],r['matched'],r['planned'],r['mean_gain_pct'])
    (root/'search_results/area_summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': write_summary()
