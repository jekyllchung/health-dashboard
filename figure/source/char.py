"""把「關於」頁的人物拆成可以套到各種動作的素材：頭、衣服與褲子的風景、去背全身、手臂遮罩"""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
SRC=sys.argv[1] if len(sys.argv)>1 and __name__=='__main__' else '/tmp/portrait.png'
I=np.asarray(Image.open(SRC).convert('RGB')); H,W=I.shape[:2]
def poly(pts,blur=0):
    m=Image.new('L',(W,H)); ImageDraw.Draw(m).polygon([tuple(p) for p in pts],fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)) if blur else m).astype(np.float32)/255
def matte():
    """從外圍的白底往內找背景；邊緣像素還原成半透明"""
    lo=I.min(2); bg=(lo>225).astype('uint8'); n,l=cv2.connectedComponents(bg,connectivity=4)
    keep=np.isin(l,[l[5,5]]+[k for k in range(1,n) if (l==k).sum()>2500 and k!=l[5,5]])&(bg>0)
    d=cv2.distanceTransform((~keep).astype('uint8'),cv2.DIST_L2,5)
    a=np.where(keep,np.clip((255-lo.astype(np.float32))/160,0,1)*0,1.).astype(np.float32)
    band=(d>0)&(d<=3); inner=cv2.erode(lo,np.ones((7,7),'uint8')).astype(np.float32)
    a[band]=np.clip((250-lo[band])/np.maximum(250-inner[band],20),0,1)
    # 髮絲間的白縫也要透明
    near=cv2.distanceTransform((~keep).astype('uint8'),cv2.DIST_L2,5)<17
    hair=(poly([(360,0),(560,0),(566,60),(540,62),(515,60),(470,120),(462,215),(430,232),(360,150)])>.5)&near
    a=np.where(hair,np.minimum(a,np.clip((215-lo.astype(np.float32))/110,0,1)),a)
    c=(I-255*(1-a[...,None]))/np.maximum(a[...,None],.08)
    return np.clip(c,0,255),a
def main():
    global I
    C,a=matte()
    rgba=lambda m:Image.fromarray(np.dstack([C,m*255]).round().astype('uint8'),'RGBA')
    # 頭和脖子
    hm=poly([(360,0),(640,0),(640,200),(560,215),(549,272),(540,286),(520,280),(490,266),(458,246),(443,234),(420,225),(360,150)])
    rgba(a*hm).save('head.png')
    # 睡覺時閉眼：蓋掉眼睛再畫一道睫毛
    m=np.zeros((H,W),'uint8'); cv2.ellipse(m,(553,103),(15,8),-12,0,360,255,-1); E=cv2.inpaint(C.astype('uint8'),m,5,cv2.INPAINT_TELEA)
    big=Image.fromarray(E).resize((W*4,H*4),Image.LANCZOS).crop((480*4,60*4,640*4,140*4)); d=ImageDraw.Draw(big)
    p=[((x-480)*4,(y-60)*4) for x,y in [(541,102),(546,106),(552,107.5),(558,106),(563,103)]]; d.line(p,fill=(28,48,62),width=7,joint='curve')
    E=np.asarray(E).copy(); E[60:140,480:640]=np.asarray(big.resize((160,80),Image.LANCZOS))
    C0=C; C=E.astype(np.float32); rgba(a*hm).save('head_sleep.png'); C=C0
    # 全身與手臂
    rgba(a).save('full.png')
    arms=np.maximum(poly([(288,474),(330,482),(384,497),(372,540),(352,620),(345,740),(358,800),(360,895),(270,895),(270,700),(275,560)],.8),poly([(601,512),(622,502),(660,600),(725,780),(725,875),(645,875),(652,760),(604,640)],.8))
    Image.fromarray((arms*a*255).astype('uint8')).save('armmask.png')
    # 衣服與褲子的風景：取沒有縫線的窗口，左右鏡射延伸
    def tile(src,center,half,rows,clean,width=900):
        out=np.zeros((rows[1]-rows[0],width,3),np.uint8)
        for y in range(*rows):
            x=np.arange(width)-width/2; h=half(y); t=np.abs((x+h)%(4*h)-2*h)*-1+h; xs=center(y)+t   # 三角波：來回鏡射
            row=(src if False else src)[y]; xs=np.clip(xs,0,W-2); i=xs.astype(int); f=(xs-i)[:,None]
            r=row[i]*(1-f)+row[i+1]*f; q=clean[y][i]*(1-f)+clean[y][i+1]*f; out[y-rows[0]]=np.where((np.abs(x)<h)[:,None],r,q)
        return out
    m=np.zeros((H,W),'uint8')
    for p,q in [((381,305),(439,299)),((439,299),(474,319)),((474,319),(504,357)),((504,357),(558,397))]: cv2.line(m,p,q,255,5)
    cv2.circle(m,(558,397),30,255,-1); I=np.where((a<1)[...,None],0,I).astype('uint8'); m=np.maximum(m,cv2.dilate((a<1).astype('uint8')*255,np.ones((9,9)))*(np.abs(np.arange(W)-498)<110).astype('uint8')*(np.arange(H)[:,None]<760).astype('uint8')); m2=m.copy(); cv2.circle(m2,(558,397),30,0,-1); clean=cv2.inpaint(I,m,5,cv2.INPAINT_TELEA); I=cv2.inpaint(I,m2,5,cv2.INPAINT_TELEA)
    J=np.where((a<1)[...,None]|(cv2.erode((a>=1).astype('uint8'),np.ones((9,9)))==0)[...,None],clean,I); sh=tile(J,lambda y:498,lambda y:94,(306,742),clean); top=sh[:64][::-1]; sh=np.vstack([top,sh])          # 領口上緣
    xr=np.array([np.where(a[y,:700]>.98)[0].max() if (a[y,:700]>.98).any() else 0 for y in range(H)])
    xr=np.minimum(np.convolve(np.pad(xr,20,'edge'),np.ones(41)/41,'valid')-9,np.interp(np.arange(H),[770,850,930],[528,545,700])); ph=lambda y:np.interp(y,[770,900,1060,1390],[78,72,50,34]); pc=lambda y:xr[y]-ph(y)
    gap=cv2.dilate((a<1).astype('uint8'),np.ones((11,11)))*255; gap[:, :380]=0; gap[:,720:]=0; K=cv2.inpaint(I,gap,4,cv2.INPAINT_TELEA); pt=tile(K,pc,ph,(775,1385),K)
    Image.fromarray(sh).save('shirt.png'); Image.fromarray(pt).save('pants.png'); print(sh.shape,pt.shape)
    for n,(x0,y0,x1,y1) in dict(armN=(295,620,330,720),armF=(620,560,650,660),face=(520,110,560,180)).items(): q=I[y0:y1,x0:x1].reshape(-1,3); print(n,np.percentile(q,[8,50,92],axis=0).astype(int).tolist())
    s=Image.new('RGB',(1500,900),(233,214,180))
    for f,x,k in [('head.png',0,1),('head_sleep.png',300,1)]: q=Image.open(f).crop((360,0,640,310)).resize((560,620)); s.paste(q,(x*2 if x else 0,0),q) if x==0 else s.paste(q,(480,0),q)
    q=Image.open('full.png').resize((300,450)); s.paste(q,(1000,0),q); g=Image.merge('RGBA',[Image.new('L',(300,450),v) for v in (230,150,30)]+[Image.open('armmask.png').resize((300,450))]); s.paste(q,(1220,0),q); s.paste(g,(1220,0),g)
    s.paste(Image.open('shirt.png').resize((450,250)),(0,640)); s.paste(Image.open('pants.png').resize((450,305)),(500,595)); s.save('/tmp/c.png')

if __name__=='__main__': main()
