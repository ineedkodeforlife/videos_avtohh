"""Vertical shot/reverse-shot compositor for Blender pose sheets."""
from pathlib import Path
from functools import lru_cache
import io, zipfile
import math, subprocess, re
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import config
from render import _ffmpeg

ROOT=Path(__file__).resolve().parent
FPS=24
GOLD='#ffcb59'
PAPER='#fff9ef'

@lru_cache(None)
def font(size):
    return ImageFont.truetype(str(ROOT/'Montserrat_700Bold.ttf'),size)

@lru_cache(60)
def pose(g,n,k):
    def load(j):
        with zipfile.ZipFile(ROOT/'puppets.zip') as archive:
            data = archive.read(f'{g}{j:02}.webp')
        with Image.open(io.BytesIO(data)) as im:
            return im.convert('RGB')
    if k in (0,5):
        return load(n*6+k)
    im=pose(g,n,0).copy()
    im.paste(load(n*6+k),(205,340))
    return im

def typeset(d,text,y,size,width=600,lines=2,color=PAPER):
    for pt in range(size,9,-1):
        f=font(pt)
        rows=['']
        for token in text.split():
            test=(rows[-1]+' '+token).strip()
            if f.getlength(test)>width and rows[-1]:
                rows.append(token)
            else:
                rows[-1]=test
        if len(rows)<=lines and max(f.getlength(row) for row in rows)<=width:
            break
    for i,row in enumerate(rows):
        d.text((347,y+(i-(len(rows)-1)/2)*pt*1.14),row,font=f,anchor="mm",
               fill=color if isinstance(color,str) else color[min(i,len(color)-1)],stroke_width=1)

def captions(words):
    groups=[]
    for w in words:
        if not groups or groups[-1][-1]['turn']!=w['turn'] or len(groups[-1])>=4 or sum(len(a['text'])+1 for a in groups[-1])+len(w['text'])>21 or groups[-1][-1]['text'].endswith(('.',',','?','!')):
            groups.append([])
        groups[-1].append(w)
    return groups

def viseme(w,t,level):
    if level<.055 or not w['start']<=t<=w['end']+.04:
        return 0
    letters=w['text'].lower()
    ch=letters[min(len(letters)-1,int((t-w['start'])*len(letters)/max(.04,w['end']-w['start'])))]
    if ch in 'мбп' and level<.65:
        return 0
    if ch in 'оуёю': return 3
    if ch in 'иеыэ': return 4
    return 2 if level>.42 else 1

def audio(job,cut,pause):
    pcm=np.frombuffer(subprocess.check_output([_ffmpeg(),'-v','error','-i',str(job/'voice.mp3'),
        '-ar','48000','-ac','1','-f','s16le','-']),dtype='<i2').astype(float)
    i=int(cut*48000)
    sound=np.concatenate([pcm[:i],np.zeros(int(pause*48000)),pcm[i:],np.zeros(24000)])
    levels=np.array([np.sqrt(np.mean(a*a)) for a in np.array_split(sound,max(1,len(sound)//2000))])
    levels=np.convolve(levels,[.2,.6,.2],'same')/max(1,np.percentile(levels,92))
    if pause:
        # A single mechanical camera click on the cutaway.
        t=np.arange(3600)/48000
        sound[i:i+len(t)]+=np.random.default_rng(42).normal(size=len(t))*3500*np.exp(-80*t)
    return sound.clip(-32767,32767).astype('<i2'),levels

def render(job,draft,words):
    later=draft.get('later')
    cut=0
    if later:
        a=max(w["end"] for w in words if w["turn"]==2)
        b=min(w["start"] for w in words if w["turn"]==3)
        cut=(a+b)/2
    pause=1.6 if later else 0
    pcm,levels=audio(job,cut,pause)
    if later:
        words=[dict(w,start=w['start']+pause,end=w['end']+pause) if w['turn']>=3 else w for w in words]
        pcm=np.pad(pcm,(0,16800))
        for j in range(1,7):
            x=np.arange(3600)/48000
            off=int((cut+j*.185)*48000)
            pcm[off:off+len(x)]=(np.random.default_rng(j).normal(size=len(x))*2900*np.exp(-95*x)).astype('<i2')
    groups=captions(words)
    length=len(pcm)/48000
    tone=np.interp(np.arange(1280),[0,300,900,1280],[0,1,.75,0])[:,None,None]
    bg=Image.fromarray(np.tile(([16,14,29]+tone*[36,12,15]).astype('uint8'),(1,720,1)))
    d=ImageDraw.Draw(bg)
    typeset(d,draft['title'],166,44,602,3,[PAPER,GOLD,GOLD])
    raw=job/'puppet.pcm'
    raw.write_bytes(pcm.tobytes())
    cmd=[_ffmpeg(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280',
         '-r',str(FPS),'-i','-','-f','s16le','-ar','48000','-ac','1','-i',str(raw),
         '-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18',
         '-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(job/'partial.mp4')]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(math.ceil(length*FPS)):
            t=i/FPS
            if later and cut<=t<cut+pause:
                card=bg.copy()
                pen=ImageDraw.Draw(card)
                pen.rectangle((0,259,720,980),fill="#172032")
                for j in (3,2,1,0):
                    off=j*8
                    pen.rounded_rectangle((160+off,400+off,534+off,777+off),radius=27,fill="#69637a",outline="#121626",width=4)
                pen.rounded_rectangle((160,400,534,777),radius=27,fill=PAPER)
                pen.rounded_rectangle((160,400,534,511),radius=27,fill="#ed6249")
                pen.rectangle((160,465,534,511),fill="#ed6249")
                friday="пятниц" in draft["title"].lower() and "три месяца" in later.lower()
                typeset(pen,"ПЯТНИЦА" if friday else "ВРЕМЯ ИДЁТ",455,37,342,1)
                elapsed=(t-cut)/pause
                count=min(13,1+int(elapsed*16))
                if friday:
                    typeset(pen,str(count),615,135,320,1,"#1b2234")
                    typeset(pen,"по счёту",725,26,300,1,"#625775")
                else:
                    pen.ellipse((250,545,444,739),outline="#272340",width=8)
                    for size,speed in [(67,4),(48,1)]:
                        phi=elapsed*speed*6.28
                        pen.line((347,642,347+size*math.sin(phi),642-size*math.cos(phi)),fill="#272340",width=10)
                typeset(pen,later,886,41,620,2,GOLD)
                proc.stdin.write(card.tobytes())
                continue
            group=next((x for x in reversed(groups) if x[0]['start']<=t+.03),groups[0])
            w=next((x for x in reversed(group) if x['start']<=t+.01),group[0])
            g=w["voice"]
            beat=max(0,t-next(x["start"] for x in words if x["turn"]==w["turn"]))
            n=[0,1,3,0,2,4,0][int(beat*2)%7]
            k=viseme(w,t,levels[min(i,len(levels)-1)])
            if .56<beat%2.55<.67 and k==0:k=5
            z=1+.036*min(beat,3)+.04*math.exp(-beat*8)
            if w["kind"] in ("reaction","punchline"):
                z+=.14
            if later and t>length-.74:
                g,n,k,z="f",2,0,1.22
            edge=360/z
            face=pose(g,n,k).resize((720,720),Image.Resampling.BICUBIC,
                                    box=(360-edge,360-edge,360+edge,360+edge))
            im=bg.copy()
            im.paste(face,(0,260))
            d=ImageDraw.Draw(im)
            if (not later or t<length-.74) and (t<=group[-1]['end']+.25 or group is groups[-1]):
                typeset(d,' '.join(x['text'] for x in group).upper(),1050,43,595,2,
                        GOLD if g=='m' else PAPER)
            if t>length-2.3 or w['kind']=='cta':
                d.rounded_rectangle((102,878,593,940),radius=29,fill='#1d1829')
                typeset(d,'Автоотклик  •  ссылка в профиле',907,24,455,1,PAPER)
            proc.stdin.write(im.tobytes())
    finally:
        proc.stdin.close()
        status=proc.wait()
        raw.unlink(missing_ok=True)
    if status:raise RuntimeError('Ошибка сборки 3D-сцены')
    return (job/'partial.mp4').replace(job/'video.mp4')
