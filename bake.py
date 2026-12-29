"""Pack Blender renders. Uses only numpy and Pillow."""
from PIL import Image,ImageFilter
import numpy as np
from pathlib import Path
out=Path('puppets');out.mkdir(exist_ok=True)
def clean(im):
 # Smooth indirect light noise, retain silhouette edges
 a=np.asarray(im,dtype='float32')
 for radius in (2,1.3):
  b=np.asarray(Image.fromarray(a.astype('uint8')).filter(ImageFilter.GaussianBlur(radius)),dtype='float32')
  a+=(b-a)*np.exp(-np.mean((b-a)**2,axis=2,keepdims=True)/2200)
 return Image.fromarray(a.astype('uint8'))
for g in 'fm':
 for i in range(30):
  im=Image.open('frames/%s%02d.png'%(g,i)).convert('RGB')
  if 0<i%6<5: im=im.crop((205,340,515,520))
  clean(im).save(out/f'{g}{i:02}.webp',quality=90)

import zipfile
with zipfile.ZipFile('puppets.zip','w') as archive:
    for frame in sorted(out.glob('*.webp')):
        archive.write(frame,frame.name)
