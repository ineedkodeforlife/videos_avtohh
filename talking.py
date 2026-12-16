"""Audio-driven mouth sprites for the two portraits in hosts.webp."""
import subprocess

import numpy as np
from PIL import Image

import config


def levels(ffmpeg, audio, seconds):
    rate = config.FPS * 800
    pcm = subprocess.check_output([
        ffmpeg, "-v", "error", "-i", str(audio), "-ac", "1",
        "-ar", str(rate), "-f", "f32le", "-"
    ])
    samples = np.frombuffer(pcm, dtype="<f4")
    frames = int(np.ceil(seconds * config.FPS))
    samples = np.pad(samples, (0, max(0, frames * 800 - samples.size)))
    rms = np.sqrt(np.mean(samples[:frames * 800].reshape(frames, 800) ** 2, axis=1))
    peak = max(0.01, np.percentile(rms, 95))
    blocks = samples[:frames*800].reshape(frames,800)
    rough = np.sqrt(np.mean(np.diff(blocks,axis=1)**2,axis=1))/(rms+1e-6)
    strength = np.clip((rms/peak-.04)*1.08,0,1)**.7
    opening = strength * np.clip(1.24-rough*1.6,.16,1)
    rounding = np.clip((.28-rough)*5,0,1)*strength
    def smooth(x):
        return np.convolve(np.pad(x,2),[.12,.29,.34,.20,.05],mode="valid")
    opening = smooth(opening)
    rounding = smooth(smooth(rounding))
    # Word boundaries only give approximate onset cues, not phoneme alignment.
    import json
    timings = audio.with_name('words.json')
    if timings.exists():
        words = json.loads(timings.read_text(encoding='utf8'))['words']
        t = (np.arange(frames)+.5)/config.FPS
        for w in words:
            first = w['text'].lower().strip(' «"(-')[:1]
            if first and first in 'мбпmbp':
                center = w['start'] + (.018 if first in 'мm' else -.022)
                opening *= np.clip((abs(t-center)-.018)/.065,0,1)
    for i in range(1,frames):
        opening[i] = np.clip(opening[i],opening[i-1]-.35,opening[i-1]+.28)
    return list(zip(np.rint(opening*18).astype(int),np.rint(rounding*6).astype(int)))


def mouth(face, female, pose):
    level, curve = pose
    if not level:
        return face
    cx,cy,tilt = (411,300,1) if female else (310,281,-3)
    box = (cx-72,cy-35,cx+72,cy+95)
    src = np.asarray(face.crop(box),dtype=np.float32)
    y,x = np.indices(src.shape[:2],dtype=np.float32)
    u = (x-72)/42
    a = level/18
    r = curve/6
    # Pull both corners inward for rounded vowels. Preserve the original lip texture.
    sx = x + (x-72)*(.16*r+.025*a)*np.exp(-((y-35)/21)**2-(u/1.16)**6)
    v = (sx-72)/42
    seam = 35+tilt*v-6*v*v
    gap = 16*a*np.maximum(0,1-(v/(.94-.14*r))**2)**1.24
    top = seam-.19*gap + a*2*np.exp(-((abs(v)-.88)/.4)**2)
    depth = y-top
    jaw = 5*a*np.maximum(0,1-(u/1.6)**2)
    blend = np.clip((y-52)/28,0,1)
    offset = np.where(depth<0,(top-seam)*np.clip(y/23,0,1),
                      (top+gap-seam)*(1-blend)+jaw*blend)
    sy = y-offset*np.clip((129-y)/37,0,1)
    def split(z,n):
        z = np.clip(z,0,n-1.001)
        i = z.astype(int)
        return i,(z-i)[...,None]
    i,fx = split(sx,144)
    j,fy = split(sy,130)
    result = ((1-fy)*((1-fx)*src[j,i]+fx*src[j,i+1])+
              fy*((1-fx)*src[j+1,i]+fx*src[j+1,i+1]))
    # Soft edge, shaded tooth row and tongue.
    clip = lambda z: np.clip(z,0,1)
    mask = clip(depth+.5)*clip(gap-depth+.5)*clip(gap)
    inner = np.array([49,19,25])+clip((depth-.58*gap)/4)[...,None]*[67,31,31]
    teeth = clip(4.6-2*r-depth-3*v*v)*clip((gap-2)/6)*clip((.75-abs(v))*7)
    enamel = (1-.35*v*v-.22*clip(1-depth/2)-.05*np.cos(v*22))[...,None]*[219,197,178]
    inner += (enamel-inner)*teeth[...,None]
    result[:,:,:3] += (inner-result[:,:,:3])*mask[...,None]
    sprite = face.copy()
    sprite.paste(Image.fromarray(result.astype('uint8')),box)
    return sprite


def blink(face, female, amount):
    if not amount:
        return face
    face = face.copy()
    eyes = [(370,209,3),(458,214,-1)] if female else [(261,195,-1),(349,189,-2)]
    for cx,cy,slope in eyes:
        box = (cx-30,cy-17,cx+30,cy+18)
        patch = np.array(face.crop(box))
        y,x = np.indices(patch.shape[:2])
        u = (x-30)/26
        mask = np.clip((1-u*u)*3,0,1)
        line = 17+slope*u
        cut = line+amount*5
        delta = (y-cut)/(1-.96*amount)
        source = np.clip(line+delta,line-12,line+10)
        weight = np.clip((15-abs(y-line))/5,0,1)*mask
        pos = np.clip(np.rint(y+(source-y)*weight),0,34).astype(int)
        lid = patch[pos,x]
        lash = np.clip(1.6-abs(y-cut+2*u*u),0,1)*amount*mask
        lid[:,:,:3] = lid[:,:,:3]*(1-.77*lash[:,:,None])
        face.paste(Image.fromarray(lid),box)
    return face


def animate(ffmpeg, job, voice, seconds):
    import json, math
    from functools import lru_cache
    path = job / "timeline.json"
    words = json.loads(path.read_text(encoding="utf8")) if path.exists() else []
    dual = len({w["voice"] for w in words})>1
    with Image.open(config.ROOT / "hosts.webp") as sheet:
        faces = {v:sheet.crop((x,0,x+700,700)).convert("RGBA") for v,x in [('m',0),('f',700)]}
    @lru_cache(maxsize=48)
    def portrait(v,pose):
        return mouth(faces[v],v=='f',pose)
    frames = levels(ffmpeg,job/"voice.mp3",seconds)
    target = job/"speaker.mov"
    cmd = [ffmpeg,"-y","-v","error","-f","rawvideo","-pix_fmt","rgba","-s","1080x780",
           "-r",str(config.FPS),"-i","-","-c:v","qtrle",str(target)]
    idx = 0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for n,pose in enumerate(frames):
            t = n/config.FPS
            while idx+1<len(words) and words[idx+1]["start"]<=t:
                idx+=1
            active = words[idx]["voice"] if words else voice
            canvas = Image.new("RGBA",(1080,780))
            for v in (('f','m') if dual else (active,)):
                speaking = v==active
                phase = t + (1.17 if v=='m' else 0)
                amount = max(0,1-abs((phase+1.31)%3.83-1.915)/.104)
                face = blink(portrait(v,pose if speaking else (0,0)),v=='f',amount)
                zoom = .5-.5*math.cos(t*math.pi/3.7)
                size = int((475+48*speaking+15*zoom) if dual else 634+94*zoom)
                cx = (280 if v=='f' else 800) if dual else 540
                cy = 400 + round(4*math.sin(phase*2.7)+2*math.sin(phase*5.3))
                img = face.resize((size,size),Image.Resampling.BILINEAR)
                angle = 1.15*math.sin(phase*1.63)+.38*math.sin(phase*3.75)
                img = img.rotate(angle,resample=Image.Resampling.BILINEAR,expand=True)
                canvas.alpha_composite(img,(cx-img.width//2,cy-img.height//2))
            proc.stdin.write(canvas.tobytes())
    if proc.returncode:
        raise RuntimeError("Ошибка анимации")
    return target
