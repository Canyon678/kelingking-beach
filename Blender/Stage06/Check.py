"""Run from the project root with the current Python runtime. No Blender operations.
python Check.py ffmpeg_path LoopA 04_Sunset   or   python Check.py ffmpeg_path LoopA Review
"""
import sys
import json
import hashlib
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image

exe,run,job=sys.argv[1:]
labels=['01_Dawn','02_Sunrise','03_Noon','04_Sunset','05_Night']
assert run.isalnum() and job in labels+['Review']
cache=Path('Cache/Stage06')/run
review=Path('Previews/Stage06')
def source(i):
    if i==2:
        return Path('Cache/Stage05/LoopB'),'Noon'
    return cache/labels[i],labels[i]
def movie(i):
    if i==2: return Path('Previews/Stage05/03_Noon_1080p_Preview_768x432_LoopB.mp4')
    return review/f'{labels[i]}_1080p_Preview_768x432_{run}.mp4'

def period(i):
    # Share the approved measurements, crop regions, and 3-lap decoder.
    script=Path('Blender/Stage05/LoopCheck.py')
    text=script.read_text(encoding='utf-8-sig')
    functions=text[text.index('areas=dict('):text.index('print(json.dumps(')]
    root,stem=source(i)
    scope=dict(globals(),root=root,video=movie(i))
    functions=functions.replace("f'Noon_{n:04d}.png'","f'"+stem+"_{n:04d}.png'")
    exec(compile(functions,str(script),'exec'),scope)
    result=dict(raw=scope['raw'](),video=scope['decode']())
    return result

def full():
    # Check sync against the numbered Cycles sources throughout the whole strip.
    # Compare luminance per pixel in all five time slots and measure directional light.
    args=[exe,'-nostdin','-loglevel','error','-i',str(review/f'Review_{run}.mp4'),
          '-an','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24',
          '-pix_fmt','rgb24','-f','rawvideo','-']
    errors=[]
    light=[]
    signatures=[set() for name in labels]
    regions={'crown':(292,212,22,18),'limestone':(325,224,33,16),'beach':(273,342,15,24),
            'sun':(465,172,21,79),'moon':(202,184,21,44),'sea':(396,182,26,43),'stars':(15,6,735,108)}
    with subprocess.Popen(args,stdout=subprocess.PIPE,bufsize=3840*432*6) as p:
        for n in range(1,193):
            data=p.stdout.read(3840*432*3)
            assert len(data)==3840*432*3,n
            frame=np.frombuffer(data,np.uint8).reshape(432,3840,3)
            line=[]
            readings=[]
            for i in range(5):
                cut=frame[:,i*768:(i+1)*768]
                signatures[i].add(hashlib.sha256(cut.tobytes()).digest())
                cut=cut.astype('f')
                d,stem=source(i)
                with Image.open(d/f'{stem}_{n:04d}.png') as im:
                    ref=np.asarray(im,'f')
                line.append(float(np.abs(cut-ref).mean()))
                gray=.2126*cut[:,:,0]+.7152*cut[:,:,1]+.0722*cut[:,:,2]
                readings.append([gray[y:y+h,x:x+w].mean() for x,y,w,h in regions.values()])
            errors.append(line)
            light.append(readings)
        assert p.stdout.read(1)==b'' and p.wait()==0
    assert all(len(h)==192 for h in signatures)
    assert np.max(errors)<6
    light=np.array(light)
    assert (light[:,1,1]>light[:,3,1]).all()
    assert (light[:,3,3]>light[:,1,3]).all()
    assert (light[:,4,4]>light[:,4,5]).all()
    return dict(frames=192,unique=[len(s) for s in signatures],
                rgb_mae=np.round(np.mean(errors,axis=0),4).tolist(),
                regions=list(regions),light_mean=np.round(light.mean(axis=0),3).tolist(),
                light_sd=np.round(light.std(axis=0),3).tolist())
out=cache/f'{job}_check.json'
assert not out.exists()
info=full() if job=='Review' else period(labels.index(job))
with out.open('x',encoding='utf8') as f:
    json.dump(info,f,indent=2)
print(json.dumps(info if job=='Review' else dict(start=info['raw']['start_vs_8s'],
    unique=info['video']['unique'],steps=info['video']['steps']['rgb'],luma=info['video']['steps']['luma'])))
