"""四種運動各自的衣服圖案。底稿是「關於」頁人物衣服上的風景，換色後再加上各自的主題"""
import numpy as np, cv2
from PIL import Image, ImageDraw
from scape import hexc
G=lambda f:np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
SH,PT=G('shirt.png'),G('pants.png')
_m=np.zeros(SH.shape[:2],'uint8'); cv2.circle(_m,(511,155),27,255,-1); cv2.line(_m,(511,155),(480,132),255,6); SH=cv2.inpaint(SH.astype('uint8'),_m,5,cv2.INPAINT_TELEA).astype(np.float32)   # 拿掉胸口的星星
def grad(im,stops):
    L=im@np.array([.3,.59,.11]); L=np.clip((L-22)/205,0,1); xs=[s[0] for s in stops]; return np.dstack([np.interp(L,xs,[hexc(s[1])[k] for s in stops]) for k in range(3)])
K=3
def draw(im,fn):
    h,w=im.shape[:2]; o=Image.new('RGBA',(w*K,h*K),(0,0,0,0)); fn(ImageDraw.Draw(o),w,h); o=np.asarray(o.resize((w,h),Image.LANCZOS)).astype(np.float32); a=o[...,3:]/255
    grain=im.mean(-1,keepdims=True); grain=1+(grain-cv2.GaussianBlur(grain,(0,0),4)[...,None])/255*.8
    return np.clip(im*(1-a)+o[...,:3]*grain*a,0,255)
P=lambda pts:[(x*K,y*K) for x,y in pts]
def disc(d,x,y,r,c): d.ellipse(((x-r)*K,(y-r)*K,(x+r)*K,(y+r)*K),fill=c)
def waves(im,base,cols,step,amp,lw,crest,seed=2,start=0):
    """流動的波浪：一層一層往下，浪頭描白線"""
    h,w=im.shape[:2]; rng=np.random.default_rng(seed)
    def f(d,w,h):
        n=int((h-start)/step)+2
        for i in range(n):
            y0=start+i*step; ph=rng.random()*6.28; x=np.arange(-10,w+12,3); u=x/150*2*np.pi+ph
            y=y0-amp*(np.sin(u)+.35*np.sin(2*u+.8)); c=tuple(int(v) for v in hexc(cols[i%len(cols)])); a=235
            d.polygon(P(list(zip(x,y))+[(w+12,h+90),(-10,h+90)]),fill=(*c,a)); d.line(P(zip(x,y)),fill=crest,width=int(lw*K))
            for k in (5,10): d.line(P(zip(x,y+k)),fill=(*crest[:3],90),width=K)
    return draw(im,f)
def strength():
    st=[(0,'#14100e'),(.25,'#33241b'),(.5,'#7d4a26'),(.75,'#cf8c45'),(1,'#f6dcae')]
    s=grad(SH,st); p=grad(PT,[(0,'#0f0f10'),(.4,'#292726'),(.75,'#54483f'),(1,'#a98f74')])
    def sun(d,w,h):
        for x in (470,):
            for r,a in ((44,40),(37,70),(30,255)): disc(d,x,118,r,(246,190,96,a))
    return draw(s,sun),p
def aerobic():
    s=grad(SH,[(0,'#0a5a78'),(.35,'#1490a8'),(.7,'#6fd0d2'),(1,'#f2fbf8')]); s[:]=cv2.GaussianBlur(s,(0,0),30)*.35+s*.65
    s=waves(s,None,['#5cc6cc','#29a5b8','#ff8a5c','#0f7f9b','#0b5f80'],56,15,2.2,(250,253,250,255),start=205)
    p=grad(PT,[(0,'#062b42'),(.5,'#0c4460'),(1,'#1c6a86')]); return s,p
def mind():
    s=grad(SH,[(0,'#2f5a45'),(.35,'#5f8f6f'),(.7,'#aecbab'),(1,'#f7f5e4')]); p=grad(PT,[(0,'#2b5140'),(.45,'#5b8a6c'),(.8,'#a5c5a3'),(1,'#eef0da')])
    def lotus(d,w,h):
        cx,cy=450,185
        for sc,c,ln in ((1.0,(240,196,186),(176,110,108)),(.72,(250,224,212),(190,128,122))):
            for a in (78,-78,52,-52,26,-26,0):
                L=(62-abs(a)*.16)*sc; W=17*sc; t=np.linspace(0,1,24); wd=W*np.sin(np.pi*t**.8); th=np.radians(a)
                q=[(L*k,z) for k,z in zip(t,wd)]+[(L*k,-z) for k,z in zip(t[::-1],wd[::-1])]
                pts=[(cx+l*np.sin(th)+z*np.cos(th),cy+18-l*np.cos(th)+z*np.sin(th)) for l,z in q]; d.polygon(P(pts),fill=(*c,245)); d.line(P(pts+pts[:1]),fill=(*ln,255),width=int(1.3*K))
        disc(d,cx,cy+12,5,(214,170,92,255))
        for k,wx in ((30,62),(38,42)): d.arc(((cx-wx)*K,(cy+k-7)*K,(cx+wx)*K,(cy+k+7)*K),10,170,fill=(247,245,228,230),width=2*K)
    return draw(s,lotus),p
def night():
    c=[(0,'#101b4d'),(.35,'#26398a'),(.7,'#6479cf'),(1,'#d5dcff')]; s,p=grad(SH,c),grad(PT,c)
    def moons(seed):
        def f(d,w,h):
            rng=np.random.default_rng(seed); k=0
            for y in range(30,h+40,62):
                for x in range(-10,w+40,66):
                    X=x+(33 if (y//62)%2 else 0)+rng.uniform(-5,5); Y=y+rng.uniform(-5,5); k+=1
                    if k%3==1:   # 彎月
                        t=np.linspace(-2.2,2.2,30); o=[(X+13*np.cos(q),Y+13*np.sin(q)) for q in t]; i=[(X-6.5+11.6*np.cos(q)*1.02+0,Y+11.0*np.sin(q)) for q in np.linspace(1.9,-1.9,30)]; d.polygon(P(o+i),fill=(250,222,150,255))
                    else:        # 四角星
                        r=8.5 if k%3 else 5.5; q=[(X+(r if j%2==0 else r*.28)*np.cos(j*np.pi/4),Y+(r if j%2==0 else r*.28)*np.sin(j*np.pi/4)) for j in range(8)]; d.polygon(P(q),fill=(232,238,255,240))
        return f
    s=s*.8+cv2.GaussianBlur(s,(0,0),14)*.2; return draw(s,moons(1)),draw(p,moons(2))
WEAR={'strength':strength,'aerobic':aerobic,'mind':mind,'sleep':night}
if __name__=='__main__':
    W=Image.new('RGB',(4*460,1130))
    for i,(k,f) in enumerate(WEAR.items()):
        s,p=f(); W.paste(Image.fromarray(s.astype('uint8')).crop((220,0,680,500)),(i*460,0)); W.paste(Image.fromarray(p.astype('uint8')).crop((220,0,680,610)),(i*460,505))
    W.save('/tmp/w.png')
