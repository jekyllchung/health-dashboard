import glob,os,shutil; from PIL import Image; import numpy as np
D='/home/user/health-dashboard/figure/'; os.makedirs(D,exist_ok=True); t=0
for p in sorted(glob.glob('out/*/[0-9]*.png')):
    n,i=p.split('/')[1:]; o=D+(f'{n}-{i[:-4]}.webp' if n!='stand' else 'stand.webp')
    if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(p): Image.open(p).save(o,quality=84,alpha_quality=92,method=5)
    t+=os.path.getsize(o)
a=np.asarray(Image.open('out/stand/00.png')).astype(float)/255; g=np.asarray(Image.open('out/stand/seg.png')).astype(float)/255
m=np.clip((g[...,0]-g[...,1]*.6)*1.6-.25,0,1)*(g[...,0]>.3); L=a[...,:3].mean(-1,keepdims=True); L=np.clip((L-.25)/.6,0,1)
c=np.array([.47,.25,.05])*(1-L)+np.array([1,.84,.5])*L
Image.fromarray((np.dstack([c,m*a[...,3]*.92])*255).astype('uint8'),'RGBA').save(D+'arms.webp',quality=82,alpha_quality=90)
shutil.copy('tracks.json',D+'tracks.json'); print(t//1024,'KB',len(os.listdir(D)))
