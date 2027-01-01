"""Summarise Monitor.ps1 and Samples.py from the project root. Standard library only."""
import csv
import datetime
import json
from pathlib import Path
import statistics
import sys

run=sys.argv[1]
assert run.isalnum()
root=Path('Cache/Stage05')
records=[json.loads(line) for line in (root/run/'samples.jsonl').read_text(encoding='utf8').splitlines()]
gpu=[]
with (root/f'{run}.gpu.csv').open(encoding='utf-8-sig') as src:
    for row in csv.reader(src):
        if len(row)==4:
            t=datetime.datetime.strptime(row[0],'%Y/%m/%d %H:%M:%S.%f').timestamp()
            gpu.append((t,int(row[1])))
with (root/f'{run}.memory.csv').open(encoding='utf-8-sig') as src:
    process=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(src)]
mib=2**20
print('baseline MiB',gpu[0][1],process[0]['dedicated_bytes']/mib)
print('max temporary bytes',max(x['temp_bytes'] for x in process))
print('min free GiB',*[round(min(x[k] for x in process)/2**30,3) for k in ('free_c','free_d')])
print('peak private bytes GiB',max(x['private_bytes'] for x in process)/2**30)
totals=[]
for f in records[0]['frames']:
    ends=[r for r in records if r['event']=='end' and r['frame']==f]
    if not ends: continue
    start=next(r['time'] for r in records if r['event']=='begin' and r['frame']==f)
    def peaks(a,b):
        values=[r['dedicated_bytes'] for r in process if a<=r['epoch_ms']/1000<=b]
        return [max((m for t,m in gpu if a<=t<=b),default=None),
                round(max(values)/mib,1) if values else None]
    for x in ends:
        print(f,x['layer'],x['seconds'],x['size'],*peaks(x['time']-x['seconds'],x['time']))
    if len(ends)==7:
        end=ends[-1]['time']
        line=[end-start,sum(x['size'] for x in ends),sum(x['size'] for x in ends[1:6]),
              ends[0]['seconds'],end-start-ends[0]['seconds'],*peaks(start,end)]
        totals.append(line)
        print('seconds, bytes, 5 plates bytes, full seconds, plates + comp seconds, board and app MiB',line)
if totals:
    mean=[statistics.mean(col) for col in zip(*totals)]
    print('mean',mean)
    print('192 total hours, EXR GiB, full alone hours, five + comp hours',
          mean[0]*192/3600,mean[1]*192/2**30,mean[3]*192/3600,mean[4]*192/3600)
    print('192 conservative hours / GiB',max(t[0] for t in totals)*192/3600,max(t[1] for t in totals)*192/2**30)
