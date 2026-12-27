import numpy as np
from PIL import Image, ImageDraw, ImageFilter
def hexc(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],float)
def ridge(rng,n,rough,octaves=8,base=2):
    x=np.linspace(0,1,n); y=np.zeros(n)
    for o in range(octaves):
        k=base*2**o; p=rng.random(k+2); y+=(np.interp(x*k,np.arange(k+2),p)-.5)*rough**o
    return y/np.abs(y).max()
def scape(seed,pal,W=1100,H=1100,horizon=.30,layers=6,trees=2,stars=260,amp=.16,moon=None,mistiness=.8):
    """layered misty ridges: pal=(sky top, sky low, far ridge, near ridge, mist)"""
    rng=np.random.default_rng(seed); top,low,far,near,mist=map(hexc,pal)
    v=np.linspace(0,1,H)[:,None,None]; t=np.clip(v/(horizon+.12),0,1)**1.2
    im=(top*(1-t)+low*t)*np.ones((H,W,3))
    base=Image.fromarray(im.astype('uint8')); d=ImageDraw.Draw(base)
    for _ in range(stars):
        x,y=rng.random()*W,rng.random()**1.4*H*horizon*1.1; r=rng.choice([.8,1.2,2.1],p=[.6,.32,.08]); d.ellipse((x-r,y-r,x+r,y+r),fill=tuple(int(c) for c in low*.25+np.array([190,190,190])*.95-0*top))
    if moon: x,y,r=moon; d.ellipse((x*W-r,y*H-r,x*W+r,y*H+r),fill=(246,236,205))
    im=np.asarray(base).astype(np.float32).copy(); yy=np.arange(H)[:,None]
    ys=np.linspace(horizon,1.0,layers)
    for i in range(layers):
        q=i/(layers-1); c=far*(1-q)+near*q; y0=H*ys[i]
        r=ridge(rng,W,.55,base=5+2*i); line=y0-(r*.75+.25)*H*amp*(1-.35*q)
        if i>=layers-trees:
            tr=np.zeros(W)
            for _ in range(int(W/5)):
                x=int(rng.random()*W); h=rng.uniform(16,44)*(.7+.5*q); w=max(3,h*.2)
                xs=np.arange(max(0,int(x-w)),min(W,int(x+w)+1)); dd=np.abs(xs-x)/w
                tr[xs]=np.maximum(tr[xs],(1-dd)*h*(1-.22*((dd*4)%1)))
            line=line-tr
        m=np.clip(yy-line[None,:],0,1)[...,None]
        span=H*(ys[1]-ys[0])*1.25
        depth=(np.clip((yy-line[None,:])/span,0,1)**1.3)[...,None]*mistiness*(1-.35*q)
        side=(np.gradient(np.convolve(r,np.ones(9)/9,'same'))*W*.10).clip(-1,1)[None,:,None]*np.exp(-np.clip(yy-line[None,:],0,None)/(H*.05))[...,None]
        im=im*(1-m)+((c*(1+.13*side))*(1-depth)+mist*depth)*m
    n=Image.fromarray((rng.random((H//2,W//2))*255).astype('uint8')).resize((W,H)).filter(ImageFilter.GaussianBlur(.7)); n=(np.asarray(n).astype(np.float32)-127)[...,None]
    return np.clip(im+n*.045,0,255)
TEAL=('#082936','#5d9aa8','#4c8794','#062a37','#dcecee')
PAL={'strength':dict(seed=11,pal=('#0c2c38','#b98a4e','#6d8a8c','#082733','#efe0c4'),horizon=.27,amp=.13,trees=2,layers=7),
 'cardio':dict(seed=5,pal=TEAL,horizon=.25,amp=.11,trees=2,layers=8),
 'mind':dict(seed=23,pal=('#0f4648','#d9c48a','#5d9a86','#0b3b3c','#eef0d8'),horizon=.27,amp=.10,trees=2,layers=8),
 'sleep':dict(seed=8,pal=('#070f30','#3c55a4','#4a63ab','#0a1643','#a9b8ea'),horizon=.60,amp=.06,trees=2,layers=7,stars=1500)}
