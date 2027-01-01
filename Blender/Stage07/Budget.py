"""Read-only. From project root: python -B Blender/Stage07/Budget.py NoonA SunriseA NightA"""
import csv
import datetime
import json
from pathlib import Path
from statistics import mean
import sys
from Plates import LAYERS, PILOT, PERIODS, check_exr, filename, receipt

ROOT = Path('Cache/Stage07')
MIB = 2**20
GIB = 2**30


def trial(run):
    folder = ROOT/run
    rows = [json.loads(x) for x in (folder/'samples.jsonl').read_text(encoding='utf8').splitlines()]
    assert rows[0]['event']=='ready' and rows[-1]['event']=='done'
    period = rows[0]['period']
    p = PERIODS.index(period)+1
    assert rows[0]['frames']==list(PILOT[p])
    gpu,mem,gaps,intervals = [],[],[],[]
    for path in ROOT.glob(f'{run}.*csv'):
        if path.name.endswith('.gpu.csv'):
            with path.open(encoding='utf-8-sig') as fp:
                segment = [(datetime.datetime.strptime(row[0],'%Y/%m/%d %H:%M:%S.%f').timestamp(),int(row[1]))
                           for row in csv.reader(fp) if len(row)==4]
            gpu.extend(segment)
            gaps.extend(b[0]-a[0] for a,b in zip(segment,segment[1:]))
        elif path.name.endswith('.memory.csv'):
            with path.open(encoding='utf-8-sig') as fp:
                segment = [{k:int(v) for k,v in row.items()} for row in csv.DictReader(fp)]
            mem.extend(segment)
            intervals.extend((b['epoch_ms']-a['epoch_ms'])/1000 for a,b in zip(segment,segment[1:]))
    gpu.sort()
    mem.sort(key=lambda x:x['epoch_ms'])
    measurements = json.loads((folder/'compare.json').read_text(encoding='utf8'))['measurements']
    frames = []
    for f in PILOT[p]:
        # Only count completed attempts. Keep inter-layer time within each uninterrupted session.
        spans, ends = [],[]
        for i,r in enumerate(rows):
            if r['event']!='end' or r['frame']!=f:
                continue
            previous = rows[i-1]
            assert previous['event']=='begin' and previous['layer']==r['layer']
            if ends and rows[i-2] is ends[-1]:
                spans[-1][1]=r['time']
            else:
                spans.append([previous['time'],r['time']])
            ends.append(r)
        assert [r['layer'] for r in ends]==list(LAYERS)
        deps = []
        for i,item in enumerate(ends):
            name = filename(p,f,item['layer'])
            file,digest = receipt(folder/period,name,deps if i==6 else [])
            assert file.stat().st_size==item['size'] and check_exr(file,item['layer'])==digest
            if 1<=i<=5:
                deps.append(digest)
        for a,b in spans:
            assert min(abs(ts-a) for ts,_ in gpu)<1.5 and min(abs(ts-b) for ts,_ in gpu)<1.5
            assert min(abs(x['epoch_ms']/1000-a) for x in mem)<3 and min(abs(x['epoch_ms']/1000-b) for x in mem)<3
        plate = sum(r['size'] for r in ends[1:6])
        frames.append(dict(period=period,frame=f,seconds=round(sum(b-a for a,b in spans),3),
            segments=len(spans),excluded=round(spans[-1][1]-spans[0][0]-sum(b-a for a,b in spans),3),
            layer_sec=[r['seconds'] for r in ends],full_sec=ends[0]['seconds'],
            full_mib=ends[0]['size']/MIB,plates_mib=plate/MIB,six_mib=(plate+ends[0]['size'])/MIB,
            seven_mib=sum(r['size'] for r in ends)/MIB,
            png_mib=next(r['png_bytes'] for r in measurements if r['frame']==f)/MIB,
            board_mib=max(v for ts,v in gpu if any(a<=ts<=b for a,b in spans)),
            blender_mib=max(r['dedicated_bytes'] for r in mem if any(a<=r['epoch_ms']/1000<=b for a,b in spans))/MIB))
    return dict(run=run,frames=frames,board_start_mib=gpu[0][1],app_start_mib=mem[0]['dedicated_bytes']/MIB,
                temp_max_bytes=max(r['temp_bytes'] for r in mem),private_gib=max(r['private_bytes'] for r in mem)/GIB,
                c_start=mem[0]['free_c']/GIB,c_min=min(r['free_c'] for r in mem)/GIB,
                d_start=mem[0]['free_d']/GIB,d_min=min(r['free_d'] for r in mem)/GIB,
                gpu_max_gap=max(gaps),mem_max_gap=max(intervals))


def summarize(runs):
    tests = [trial(name) for name in runs]
    frames = [r for test in tests for r in test['frames']]
    periods = {r['period'] for r in frames}
    def measure(k):
        obs = [r[k] for r in frames]
        return dict(min=min(obs),mean=mean(obs),max=max(obs),
                    by_period=mean(mean(r[k] for r in frames if r['period']==p) for p in periods))
    keys = ('seconds','full_sec','full_mib','plates_mib','six_mib','seven_mib','png_mib','board_mib','blender_mib')
    summary = {k:measure(k) for k in keys}
    result = dict(tests=tests,summary=summary)
    if periods=={PERIODS[p-1] for p in PILOT}:
        result['forecast'] = {k:{q:v*960/(3600 if k.endswith(('seconds','sec')) else 1024)
                                for q,v in summary[k].items()} for k in keys[:-2]}
    return result


if __name__=='__main__':
    print(json.dumps(summarize(sys.argv[1:]),indent=2))
