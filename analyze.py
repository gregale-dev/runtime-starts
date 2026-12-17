"""Validate completed captures, then regenerate tables and an all-pairs plot."""
import csv
import json
import math
import statistics
from pathlib import Path
import sys

out = Path(sys.argv[1]) if len(sys.argv)>1 else Path('data')
names = dict(node='Node.js',python='Python',go='Go',rust='Rust')

def rows(name):
    with (out/name).open(newline='') as f:
        return list(csv.DictReader(f))

def stats(values):
    assert values and all(math.isfinite(x) and x>0 for x in values)
    return {k:round(v,3) for k,v in [('min',min(values)),('median',statistics.median(values)),('max',max(values))]}

local = rows('local.csv')
rounds = json.loads((out/'local.json').read_text())['rounds']
assert len(local)==rounds*4
for n in range(1,rounds+1):
    block=[r for r in local if int(r['round'])==n]
    assert sorted(int(r['order']) for r in block)==[1,2,3,4]
    assert {r['runtime'] for r in block}==set(names)
pairs=[]
summary={}
for key in names:
    p=rows(key+'.csv')
    assert [int(x['pair']) for x in p]==list(range(1,len(p)+1))
    assert len(p)==8 and all(x['runtime']==key and x['before']=='0' and x['after']=='1' for x in p)
    assert all(x[k] in ('True','False') for x in p for k in ('prior_stamp_preserved','pair_stamp_equal'))
    sample=[r for r in local if r['runtime']==key]
    assert all(float(x['first_body_ms'])>=float(x['listen_ms']) for x in sample)
    changes=[float(x['parked_ms'])-float(x['running_ms']) for x in p]
    summary[key]=dict(local_runs=rounds,pairs=len(p),
        **{k:stats([float(r[k]) for r in sample]) for k in ['listen_ms','first_body_ms']},
        **{k:stats([float(r[k]) for r in p]) for k in ['parked_ms','running_ms']},
        median_pair_difference_ms=round(statistics.median(changes),3),
        first_slower=sum(d>0 for d in changes),
        prior_stamp_preserved=sum(x['prior_stamp_preserved']=='True' for x in p),
        pair_stamp_equal=sum(x['pair_stamp_equal']=='True' for x in p))
    pairs.extend(p)
assert len(set(x['pairs'] for x in summary.values()))==1
with (out/'hosted.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(pairs[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(pairs)
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')

# Each thin horizontal line is a single pair. Axis values are total client times.
times=[float(r[k]) for r in pairs for k in ('parked_ms','running_ms')]
tick=math.ceil(max(times)/5/100)*100
width=880
height=162+len(pairs)*12+4*22
axis=height-66
x=lambda v:round(145+float(v)*(width-185)/(tick*5),2)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="t d">',
     '<title id="t">First request after explicit parking and next running request</title>',
     '<desc id="d">One row per pair, grouped by server. Each point measures a fresh HTTPS connection until the full response arrives. See the data table for medians.</desc>',
     '<rect width="100%" height="100%" rx="12" fill="#f3f7fb"/>',
     '<g font-family="system-ui,sans-serif" fill="#132e49">',
     '<text x="24" y="35" font-size="23" font-weight="700">Time to receive the complete response</text>',
     '<circle cx="31" cy="66" r="5" fill="#bd480c"/><text x="45" y="72" font-size="17">First after parking</text>',
     '<rect x="247" y="61" width="10" height="10" fill="#096591"/><text x="265" y="72" font-size="17">Next while running</text>']
for k in range(6):
    px=x(tick*k)
    svg.append(f'<path d="M{px} 90V{axis}" stroke="#cfdae5"/><text x="{px}" y="{axis+24}" text-anchor="middle" font-size="15">{tick*k:,}</text>')
y=93
for key,label in names.items():
    p=[r for r in pairs if r['runtime']==key]
    y+=15
    svg.append(f'<text x="24" y="{y+len(p)*6}" font-weight="600" font-size="18">{label}</text>')
    for r in p:
        a,b=x(r['parked_ms']),x(r['running_ms'])
        svg.append(f'<path d="M{a} {y}H{b}" stroke="#71869d" stroke-width="1.5"/><rect x="{b-4:.2f}" y="{y-4}" width="8" height="8" fill="#096591"/><circle cx="{a}" cy="{y}" r="4.5" fill="#bd480c"/>')
        y+=12
    y+=7
svg.append(f'<text x="498" y="{height-12}" text-anchor="middle" font-size="16">Milliseconds from the client</text></g></svg>')
(out/'pairs.svg').write_text('\n'.join(svg)+'\n')
for k,s in summary.items():
    print(k,*[s[t]['median'] for t in ('listen_ms','first_body_ms','parked_ms','running_ms')],s['median_pair_difference_ms'],s['prior_stamp_preserved'])
