"""Read-only production scheduling and disk estimate. No Blender entry point."""
from statistics import mean
from pathlib import Path
import json


def plan(first, last, composites):
    if not 1 <= first <= last <= 192 or composites not in ('proofs','all'):
        raise ValueError('Invalid frame range or composite policy')
    return [(f,i) for f in range(first,last+1) for i in range(7)
            if i<6 or composites=='all' or (f-1)%24==0 or f==192]


def forecast(budget):
    checks = [f for f,i in plan(1,192,'proofs') if i==6]
    t = budget['tests']
    assert len(t)==3
    def weight(fn):
        return mean(mean(fn(f) for f in test['frames']) for test in t)
    omitted = 960-len(checks)*5
    total = budget['forecast']
    saved_time = weight(lambda f:f['layer_sec'][6])*omitted/3600
    saved_disk = weight(lambda f:f['seven_mib']-f['six_mib'])*omitted/1024
    return dict(proof_frames=checks,files=len(plan(1,192,'proofs'))*5,
                estimated_hours=total['seconds']['by_period']-saved_time,
                saved_hours=saved_time,saved_gib=saved_disk,
                estimated_gib=total['seven_mib']['by_period']-saved_disk,
                high_gib=(total['six_mib']['max']*omitted+total['seven_mib']['max']*(960-omitted))/960)


if __name__=='__main__':
    budget = json.loads(Path('Cache/Stage07/Budget.json').read_text(encoding='utf8'))
    print(json.dumps(forecast(budget),indent=2))
