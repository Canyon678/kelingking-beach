"""Read-only checks. Use Python with Pillow and NumPy from the project root."""
from pathlib import Path
from unittest.mock import patch
import json
import numpy as np
from PIL import Image
from Plates import PILOT, PERIODS, WORK_SHA, filename, sha, receipt
from Plan import plan
from Budget import summarize

base = Path('Cache/Stage07')
proof = Path('Previews/Stage07')
runs = {3:'NoonA',2:'SunriseA',5:'NightA'}


def image(path):
    with path.open('rb') as fp:
        assert fp.read(26)[16:26] == bytes.fromhex('00000780000004381002'),path
    with Image.open(path) as im:
        im.load()
        assert im.size==(1920,1080) and im.mode=='RGB'
        return np.array(im,dtype='f')


def delta(reference,other):
    d = np.abs(reference-other)
    return dict(mean=float(d.mean()),p99=float(np.percentile(d,99)),peak=int(d.max()),
                above10_pct=float(100*(d.max(axis=2)>10).mean()))


def checks():
    slim = plan(1,192,'proofs')
    assert slim == [job for start in range(1,193,24) for job in plan(start,start+23,'proofs')]
    assert [f for f,i in slim if i==6]==[1,25,49,73,97,121,145,169,192]
    assert len(plan(1,192,'all'))==192*7
    assert [(f,i) for f,i in slim if i<6]==[(f,i) for f in range(1,193) for i in range(6)]
    assert sha(Path('Blender/Kelingking_Cliff_Stage06.blend'))=='c01fe43365e7934892fa8d0b9c91d7eb57a13e13e2f7588ab02e4a1842de72eb'
    assert sha(Path('Blender/Kelingking_Cliff_Stage06_Perf07.blend'))==WORK_SHA
    assert len({filename(p,f,'Full') for p in range(1,6) for f in range(1,193)})==960
    for n in [0,193]:
        try:
            filename(3,n,'Ocean')
        except ValueError:
            continue
        raise AssertionError('Loop boundary')
    folder = base/runs[3]/PERIODS[2]
    name = filename(3,192,'Full')
    path,digest = receipt(folder,name,[])
    assert path.is_file() and len(digest)==64
    assert receipt(folder,name,['stale']) is None
    assert receipt(folder,filename(3,192,'Composite'),['changed']*5) is None
    with patch('Plates.sha',return_value='bad'):
        assert receipt(folder,name,[]) is None
    assert receipt(folder,filename(3,99,'Full'),[]) is None
    events = [json.loads(x) for x in (folder.parent/'samples.jsonl').read_text(encoding='utf8').splitlines()]
    assert sum(r['event']=='skip' for r in events)>=9
    # Production and trial manifests are independent.
    for run in runs.values():
        assert json.loads((base/run/'settings.json').read_text(encoding='utf8'))['mode']=='pilot'
    for stem in PERIODS:
        image(Path('Previews/Stage04')/(stem+'.png'))
    results = {}
    for p,run in runs.items():
        directory = base/run
        stats = json.loads((directory/'compare.json').read_text(encoding='utf8'))
        assert stats['period']==PERIODS[p-1]
        assert [r['frame'] for r in stats['measurements']]==list(PILOT[p])
        for item in stats['measurements']:
            png = proof/item['png']
            assert sha(png)==item['sha256'] and item['alpha_min']>=.999
            full = image(png)
            frame = item['frame']
            if p==3 and frame==1:
                results['vs_stage05'] = delta(full,image(Path('Previews/Stage05/03_Noon_1080p_Pilot_0001.png')))
                results['noon_step'] = delta(full,image(proof/stats['measurements'][0]['png']))
            if (p,frame) in ((3,1),(5,146)):
                variant = directory/'Test96'
                trial = json.loads((variant/'trial.json').read_text(encoding='utf8'))
                path = variant/filename(p,frame,'Full')
                assert sha(path)==trial['sha256']
                results[run+'_96'] = delta(full,image(path.with_suffix('.png')))
    assert 'forecast' in summarize(runs.values())
    return results


if __name__=='__main__':
    print(json.dumps(checks(),indent=2))
