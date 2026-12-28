"""脖子：把人像的下巴到衣領這一段當成有彈性的皮，上端跟著頭、下端貼著衣領前後兩點，中間平順彎曲"""
import numpy as np, cv2
JB,JF=np.array([447.,225]),np.array([554.,202])      # 髮尾到下巴底的線，以上跟著頭
BB,BF=np.array([446.,237]),np.array([538.,276])      # 衣領線，以下跟著身體
X0,X1,Y0,Y1=380,620,150,345
_A={}
def _n(a,c): d=(c-a)/np.linalg.norm(c-a); return np.array([-d[1],d[0]])
def extend(hi):
    """原圖在衣領處被切斷，往下補一段同樣膚質，藏進衣服裡"""
    k=id(hi)
    if k in _A: return _A[k]
    o=hi.copy(); h,w=o.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype('f4'); nb=_n(BB,BF); db=(xx-BB[0])*nb[0]+(yy-BB[1])*nb[1]
    o[...,3]=np.where(db>-3,0,o[...,3]); ax=np.array([-.12,.99])
    po=np.array([BB-nb*6,BF-nb*6+[1,0],BF+ax*62-[10,0],BB+ax*62-[8,0]]); mk=np.zeros((h,w),'uint8'); cv2.fillPoly(mk,[(po*16).round().astype('int32')],255,cv2.LINE_AA,4)
    nj=_n(JF,JB)*-1; dj=(xx-JB[0])*nj[0]+(yy-JB[1])*nj[1]; src=((o[...,3]>250)&(dj>0)&(xx>462)&(xx<540)).astype('f4')
    acc=0;wt=1e-6
    for s,g in ((6,1),(14,.05),(40,.002)): acc=acc+g*cv2.GaussianBlur(o[...,:3]*src[...,None],(0,0),s); wt=wt+g*cv2.GaussianBlur(src,(0,0),s)[...,None]
    gr=np.random.default_rng(4).normal(size=(h,w)).astype('f4'); fill=acc/wt*(1+gr*.035+cv2.GaussianBlur(gr,(0,0),5)*.5)[...,None]
    a0=np.clip((-3-db)/9,0,1)*(o[...,3]/255); a0=a0[...,None]; m=mk[...,None]/255.
    al=np.maximum(o[...,3:]/255*(db<-3)[...,None],m); col=np.where(m>0,o[...,:3]*a0+fill*(1-a0),o[...,:3]); r=np.dstack([np.clip(col,0,255),al*255]).astype('f4'); _A[k]=r; return r
def sim(p,q):
    """兩點對兩點的相似變換"""
    a=complex(*(q[1]-q[0]))/complex(*(p[1]-p[0])); M=np.array([[a.real,-a.imag],[a.imag,a.real]]); return M,q[0]-M@p[0]
def layer(hi,Mx,b2,f2,w,h):
    """回傳彎好的脖子（預乘透明度）"""
    e=extend(hi); st=.5; xs,ys=np.meshgrid(np.arange(X0,X1,st),np.arange(Y0,Y1,st)); p=np.stack([xs,ys],-1)
    nj=-_n(JF,JB); nb=_n(BB,BF); dj=(p-JB)@nj; db=-((p-BB)@nb); t=np.clip(dj/np.maximum(dj+np.maximum(db,0),1e-3),0,1)*(dj>0); t=t*t*(3-2*t)
    H=p@Mx[:,:2].T+Mx[:,2]; M,c=sim((BB,BF),(np.array(b2),np.array(f2))); B=p@M.T+c; q=H*(1-t[...,None])+B*t[...,None]
    a=cv2.remap(e[...,3],xs.astype('f4'),ys.astype('f4'),1)
    ok=(a>1)&(dj>-26)&(q[...,0]>1)&(q[...,1]>1)&(q[...,0]<w-2)&(q[...,1]<h-2); q=q[ok]; pm=np.c_[cv2.remap(e[...,:3],xs.astype('f4'),ys.astype('f4'),1)[ok]/255,np.ones(ok.sum())]*(a[ok]/255)[:,None]
    i=np.floor(q).astype(int); fr=q-i; S=np.zeros((h*w,4)); W=np.zeros(h*w)
    for dx in (0,1):
        for dy in (0,1):
            g=(fr[:,0] if dx else 1-fr[:,0])*(fr[:,1] if dy else 1-fr[:,1]); k=(i[:,1]+dy)*w+i[:,0]+dx
            W+=np.bincount(k,g,h*w)
            for j in range(4): S[:,j]+=np.bincount(k,g*pm[:,j],h*w)
    dens=1/(st*st)*0+np.percentile(W[W>0],35); S=S/np.maximum(W,dens)[:,None]; return S.reshape(h,w,4).astype('f4')
def above(sx,sy,soft=7):
    """頭那層只留到下巴線，往下淡出"""
    nj=-_n(JF,JB); d=(sx-JB[0])*nj[0]+(sy-JB[1])*nj[1]; return np.clip(-d/soft+.0,0,1)
