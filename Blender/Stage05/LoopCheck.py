"""Read-only verification of a preview, its boundary check and three complete decodes.
No Blender API. Run from project root with Python, NumPy, Pillow and FFmpeg.
"""
from pathlib import Path
from PIL import Image
import numpy as np
import json
import sys
import subprocess
import hashlib

exe,run=sys.argv[1:]
assert run.isalnum()
root=Path('Cache/Stage05')/run
video=Path(f'Previews/Stage05/03_Noon_1080p_Preview_768x432_{run}.mp4')
areas=dict(sky=(424,15,619,63),sea=(398,228,570,309),rock=(148,293,203,328),
           cape=(338,308,386,345),swash=(287,330,349,404),leaves=(3,287,130,402),
           hillside=(273,229,300,262),stone=(322,239,345,267))
def frame(n):
    with Image.open(root/f'Noon_{n:04d}.png') as im:
        assert im.size==(768,432) and im.mode=='RGB'
        return np.asarray(im,dtype='f')
def signal(a):
    return float(a[:,:,0].mean()*.2126+a[:,:,1].mean()*.7152+a[:,:,2].mean()*.0722)
def measure(a,b):
    d=np.abs(a-b)
    out=dict(rgb=float(d.mean()),luma=abs(signal(a)-signal(b)))
    for tag,(x,y,u,v) in areas.items():
        out[tag]=float(d[y:v,x:u].mean())
    return out
def stats(sequence):
    summary={}
    for key in sequence[0]:
        d=np.array([x[key] for x in sequence])
        summary[key]=np.round([d.mean(),np.percentile(d,95),d.max(),d[0]],6).tolist()
    return summary
def raw():
    a=frame(1)
    b=frame(193)
    seam=np.abs(a-b)
    assert np.mean(seam)<.05
    before=frame(192)
    data=[]
    for i in range(1,193):
        nxt=frame(i)
        data.append(measure(before,nxt))
        before=nxt
    return dict(start_vs_8s=[float(seam.mean()),float(seam.max()),abs(signal(a)-signal(b))],
                steps=stats(data))
def decode():
    # Decode three laps and check every frame in order at its real presentation rate.
    args=[exe,'-nostdin','-loglevel','error','-stream_loop','2','-re','-i',str(video),
          '-an','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24',
          '-f','rawvideo','-pix_fmt','rgb24','-']
    hashes=[]
    light=[]
    samples=[]
    with subprocess.Popen(args,stdout=subprocess.PIPE,bufsize=768*432*3*2) as p:
        for i in range(576):
            b=p.stdout.read(768*432*3)
            assert len(b)==768*432*3,(i,len(b))
            digest=hashlib.sha256(b).digest()
            if i<192: hashes.append(digest)
            else: assert hashes[i%192]==digest,i
            a=np.frombuffer(b,dtype=np.uint8).reshape(432,768,3).astype('f')
            if i: samples.append(measure(prev,a))
            light.append(signal(a))
            prev=a
        assert p.stdout.read(1)==b''
        assert p.wait()==0
    assert len(set(hashes))==192 and min(light)>20
    d=stats(samples[191:383])
    assert d['rgb'][3] < d['rgb'][1]*1.12
    return dict(decoded=576,unique=len(set(hashes)),light=[min(light),max(light)],steps=d)
print(json.dumps(dict(raw=raw(),video=decode()),indent=2))
