"""把 3D 動作算成幾張資料圖（明暗、材質、貼圖座標與深度），再套上「關於」頁人物的頭、衣服和膚色"""
import sys, os, cv2
from comp import *
import sheet
from cloth import WEAR
CUT=-3.05   # 短褲褲口（膝上）
SPORT=('strength','aerobic')
N=800
CAM.update({'q3':((-40,7,46),(0,.9,0),20.5),'warr':((0,6,60),(0,.9,0),20.5),'sideU':((-60,11,14),(0,.15,.4),19.6),'sit':((-57,9,20),(0,-3.1,.6),13.6),'sideB':((-60,12,10),(0,2.2,.1),23),'bed2':((-60,17,.55),(0,1.0,.55),22.5)})
SEG=('upperarm','lowerarm','wrist','finger','metacarpal')
def frame(cam):
    pos,look,size=CAM[cam]; pos,look=np.array(pos,float),np.array(look,float); f=norm(look-pos); r=norm(np.cross(f,[0,1,0])); return look,size,f,r,np.cross(r,f)
def attr(o,name,vals):
    a=o.data.color_attributes.new(name,'FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[vals,np.ones(len(vals))].astype('f').ravel())
def use(M,name,only=None):
    for n,m in M.items():
        nt=m.node_tree; e=nt.nodes.get('E') or nt.nodes.new('ShaderNodeEmission'); e.name='E'; v=nt.nodes.get('V') or nt.nodes.new('ShaderNodeVertexColor'); v.name='V'; v.layer_name=name
        [nt.links.remove(l) for l in list(e.inputs[1].links)]; e.inputs[1].default_value=1; nt.links.new(v.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs[0])
def shoetex(m):
    """鞋子的明暗花紋放進 id 圖的藍色通道"""
    nt=m.node_tree; e=nt.nodes['E']; [nt.links.remove(l) for l in list(e.inputs[0].links)]; e.inputs[0].default_value=(0,0,1,1)
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(PX+'clothes/shoes05/textures/shoes05_diffuse.png'); t.image.colorspace_settings.name='Non-Color'; nt.links.new(t.outputs['Color'],e.inputs[1])
def shoot16(p):
    s=bpy.context.scene; s.render.image_settings.color_depth='16'; shoot(p); s.render.image_settings.color_depth='8'
    x=cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32)/65535; return x[...,[2,1,0,3]]
def passes(pose,cam,n,samples,tmp,mode):
    S,eq=pose.result; look,size,f,r,u=frame(cam); bare=cam in('sit','bed2')
    s=reset(n,n,samples); M={k:mat(k,c) for k,c in [('skin',(.8,)*3),('cloth',(.8,)*3),('shoes',(.8,)*3),('eq',(.6,)*3),('acc',(.8,)*3),('met',(.8,)*3)]}
    hb=b.W[:,[i for k,i in b.idx.items() if k=='head' or k.startswith(('jaw','eye','orbic','oculi','levator','temporal','oris','risorius','special','tongue'))]].sum(1)
    armw=b.W[:,[i for k,i in b.idx.items() if k.startswith(SEG)]].sum(1)
    # 貼圖座標：站立時的位置，從同一個方向看過去
    az=np.arctan2(CAM[cam][0][0],CAM[cam][0][2]) if cam!='bed2' else -np.pi/2; ax=np.array([np.cos(az),0,-np.sin(az)])
    for k in ('skin','cloth','shoes'):
        if k=='shoes' and bare: continue
        F=(b.bare if bare else b.shod) if k=='skin' else b.meshes[k][1]
        rest=b.meshes[k][0]; ca=b.meshes['cloth'][2][:,[i for q,i in b.idx.items() if q.startswith('upperarm')]].sum(1)
        if k=='skin':
            if mode in SPORT:   # 短褲露小腿；槓鈴穿無袖
                F=F+[q for q in b.F if all(b.dele[v] for v in q) and rest[q,1].mean()<CUT+.5 and rest[q,1].mean()>-7.3]
                if mode=='strength': F=F+[q for q in b.F if all(b.dele[v] for v in q) and armw[q].mean()>.12]
            F=[q for q in F if np.mean(hb[q])<.6]
        if k=='cloth' and mode in SPORT: F=[q for q in F if rest[q,1].mean()>CUT and not(mode=='strength' and ca[q].mean()>.42)]
        o=mesh(k,S[k],F,M[k],b.meshes[k][3] if k=='shoes' else None)
        a=armw if k=='skin' else b.meshes[k][2][:,[i for q,i in b.idx.items() if q.startswith(SEG)]].sum(1)
        attr(o,'map',np.c_[rest@ax/24+.5,rest[:,1]/24+.5,((S[k]-look)@f)/40+.5]); attr(o,'id',np.c_[{'skin':(1,0),'cloth':(0,1),'shoes':(0,0)}[k][0]*np.ones(len(a)),{'skin':0,'cloth':1,'shoes':0}[k]*np.ones(len(a)),a])
    camera(*CAM[cam]); from equip import equip
    for e in eq: equip(e,M['eq'],S,M['acc'],M['met'])
    for o in bpy.data.objects:
        if o.type=='MESH' and 'map' not in o.data.color_attributes:
            V=np.array([o.matrix_world@v.co for v in o.data.vertices]); V=np.stack([V[:,0],V[:,2],-V[:,1]],1)*10
            attr(o,'map',np.c_[V*0,((V-look)@f)/40+.5][:,1:]); attr(o,'id',np.zeros((len(V),3)))
    p=np.array(CAM[cam][0],float); side=np.cross([0,1,0],p); side/=np.linalg.norm(side)
    light(look+p*.6+side*45+np.array([0,40,0]),look,300,2.0); light(look-p*.5-side*30+np.array([0,30,0]),look,200,2)
    shoot(tmp+'a.png'); a=rd(tmp+'a.png'); s.cycles.samples=8; s.cycles.use_denoising=False; s.view_settings.view_transform='Raw'
    use(M,'id'); shoetex(M['shoes']); c=shoot16(tmp+'b.png'); s.cycles.samples=1; s.cycles.pixel_filter_type='BOX'; s.cycles.filter_width=.01; use(M,'map'); m=shoot16(tmp+'m.png')
    s.cycles.samples=8; s.cycles.pixel_filter_type='BLACKMAN_HARRIS'; s.cycles.filter_width=1.5; emis_flat(M); e=rd_(tmp+'c.png')
    P,R=pose.P,pose.lastR; q=P['head']-look; up=R['head']@np.array([0,1.,0])
    head=(n/2+q@r/size*n,n/2-q@u/size*n,np.degrees(np.arctan2(up@r,up@u)),q@f/40+.5,n/size)
    return dict(side=np.array(cam in('side','sideR','sideB','sideU'),float),a=a,id=c,map=m,kind=e,head=np.array(head))
def emis_flat(M):
    for n,m in M.items():
        nt=m.node_tree; e=nt.nodes['E']; [nt.links.remove(l) for l in list(e.inputs[1].links)]; e.inputs[1].default_value=1; [nt.links.remove(l) for l in list(e.inputs[0].links)]; e.inputs[0].default_value=(*{'shoes':(1,0,0),'eq':(0,1,0),'acc':(0,0,1)}.get(n,(0,0,0)),1)
def rd_(p): shoot(p); return rd(p)
A_=lambda p:np.asarray(Image.open(p)).astype(np.float32)
_K={}
def art(k):
    if not _K: _K.update(shirt=A_('shirt.png')[...,:3],pants=A_('pants.png')[...,:3],head=A_('head.png'),head_sleep=A_('head_sleep.png'))
    return _K[k]
EQC={'strength':(('#5a5350','#141110'),('#e8b060','#8a5116')),'aerobic':(('#3f7f95','#07293a'),('#ffa57c','#c0532e')),'mind':(('#7fa58a','#24443a'),('#dcc79a','#94784a')),'sleep':(('#5b78b8','#142552'),('#c3d0ee','#5a72b0'))}
GEAR={'bike':(('#59646a','#0e1417'),('#ffb052','#c8701a'),('#eef2f3','#5f6d74')),'ubound':(('#46565e','#0c161b'),('#ff7a4d','#b8401c'),('#eef2f3','#66757c')),'strong':(('#3f7f95','#07293a'),('#ffa57c','#c0532e'),('#eef2f3','#66757c'))}
TRIM={'strength':'#e0963f','aerobic':'#ff7f50','mind':'#f3ead0','sleep':'#f3d58f'}
SHOE={'strength':((0,'#e29a45'),(.3,'#c17a30'),(.5,'#4a413d'),(1,'#2a2523')),'aerobic':((0,'#e2562f'),(.2,'#ff8157'),(.27,'#eef5f4'),(1,'#ffffff'))}
_W={}
def wear(mode):
    if mode not in _W: _W[mode]=[cv2.GaussianBlur(x.astype(np.float32),(0,0),.9) for x in WEAR[mode]()]
    return _W[mode]
def tint(c,mode):
    """同一個人，只讓夜晚偏靛藍、瑜珈偏青綠"""
    if mode=='sleep': M=np.array([[.84,.07,.02],[.05,.84,.05],[.0,.22,1.02]]); return np.clip(c@M.T*1.12+np.array([.02,.02,.06]),0,1)
    return c
CAL=dict(base=20,k=1.1,dn=.105,ear=(486,168))   # k：頭的大小；dn：頭往衣領靠近多少分米（頭放大時同步調整，維持脖子長度）
def cam_side(d): return float(d.get('side',0))
_ci={}
def collar(pose,cam,n):
    """衣領後緣與前緣的中點在畫面上的位置"""
    if not _ci:
        q=b.meshes['cloth'][0]; m=np.abs(q[:,0])<.3; o=np.arange(len(q))
        for k,z in (('b',-1),('f',1)): c=o[m&(q[:,2]*z>0)]; _ci[k]=c[np.argsort(-q[c,1])[:8]]
    look,size,f,r,u=frame(cam); S=pose.result[0]['cloth']; g=lambda k:S[_ci[k]].mean(0)-look
    B,F=[np.array([n/2+g(k)@r/size*n,n/2-g(k)@u/size*n]) for k in 'bf']; return B,F+(F-B)*.05
def compose(d,mode,sleep=False,cal=CAL,gear=None,col=None):
    a,c,m,e=[d[k].astype('f4') for k in ('a','id','map','kind')]; h,w=a.shape[:2]; H=lambda q:hexc(q)/255
    sh=np.clip(a[...,:3].mean(-1)/np.maximum(a[...,3],.02),0,1)[...,None]; s=np.clip((sh-.40)/.52,0,1); s2=np.clip((sh-.50)/.46,0,1)
    A=np.maximum(c[...,3:],1e-3); skin,cloth=c[...,:1]/A,c[...,1:2]/A; A2=np.maximum(e[...,3:],1e-3); shoe,eq,acc=[e[...,i:i+1]/A2 for i in range(3)]
    n_,L_,st,_c=cv2.connectedComponentsWithStats((skin[...,0]>.2).astype('uint8')); tiny=np.isin(L_,[k for k in range(1,n_) if st[k,4]<260 and cloth[max(0,st[k,1]-3):st[k,1]+st[k,3]+3,max(0,st[k,0]-3):st[k,0]+st[k,2]+3].mean()>.45])[...,None]
    cloth=np.where(tiny,1,cloth); skin=np.where(tiny,0,skin); mp=m[...,:3]; mp=np.where(m[...,3:]>.5,mp,cv2.dilate(mp,np.ones((3,3)))); X,Y=(mp[...,0]-.5)*24,(mp[...,1]-.5)*24
    # 衣服：原圖每 dm 約 90 px；領口在 y=250，褲腳在 y=1390
    py=np.interp(Y,[-7.6,-.55,5.35],[1385,750,252]).astype(np.float32); px=(X*90+450).astype(np.float32)
    sm=lambda T,x,y:cv2.remap(T,x,y,cv2.INTER_AREA,borderMode=cv2.BORDER_REFLECT)
    k=2 # 縮小前先模糊，避免鋸齒
    T1,T2=wear(mode)
    t=np.where((py<744)[...,None],sm(T1,px-20,py-242),sm(T2,px,py-775))/255
    tr=np.abs(X)*0
    if mode in SPORT:
        tr=np.maximum(np.clip((CUT+.24-Y)/.05,0,1)*(Y<0),np.clip((.17-np.abs(X))/.04,0,1)*(Y<-.55)*(cam_side(d)))
        if mode=='aerobic': tr=np.maximum(tr,0)
    t=t*(1-tr[...,None])+H(TRIM[mode])*tr[...,None]
    cl=t*(.66+.52*s)
    sk=H('#33586a')*(1-s2)+H('#c6d2d0')*s2; rng=np.random.default_rng(3); g=cv2.GaussianBlur(rng.normal(size=(h,w)).astype('f'),(0,0),1.1)[...,None]; g2=cv2.GaussianBlur(rng.normal(size=(h,w)).astype('f'),(0,0),4)[...,None]
    sk=sk*(1+g*.10+g2*.35)
    l=cv2.GaussianBlur(c[...,2]*shoe[...,0],(0,0),.8)/np.maximum(cv2.GaussianBlur((A*shoe)[...,0],(0,0),.8),.02); l=np.where(Y>-7.15,.97 if mode=='aerobic' else .55,l); st=SHOE.get(mode,SHOE['aerobic']); so=np.dstack([np.interp(l,[q[0] for q in st],[H(q[1])[k] for q in st]) for k in range(3)])*(.80+.28*s)
    met=np.clip(1-(skin+cloth+shoe+eq+acc),0,1)*(a[...,3:]>.5); q=GEAR.get(gear) or EQC[mode]+(('#eef2f3','#66757c'),); two=lambda p:H(p[1])*(1-s)+H(p[0])*s
    tot=np.maximum(skin+cloth+shoe+eq+acc+met,.3); body=tint(np.clip(skin*sk/tot,0,1),mode)+np.clip((cloth*cl+shoe*so)/tot,0,1)+np.clip((eq*two(q[0])+acc*two(q[1])+met*two(q[2]))/tot,0,1)
    # 材質交界與輪廓壓一條深線，接近原圖的筆觸
    lab=np.dstack([skin,cloth,shoe,eq,acc,met]); dep=np.where(m[...,3]>.5,m[...,2]*40,99).astype('f')
    ed=np.maximum((cv2.dilate(lab,np.ones((3,3)))-cv2.erode(lab,np.ones((3,3)))).max(-1),np.clip((dep-cv2.erode(dep,np.ones((3,3)))-.35)*2,0,1)*(dep<50))
    nk=(Y>4.6)&(skin[...,0]>.4)&(c[...,2]/A[...,0]<.3)&(np.abs(X)<1.9)
    ed=cv2.GaussianBlur(ed.astype('f'),(0,0),.6)[...,None]; body=body*(1-.42*np.clip(ed,0,1)); al=a[...,3:]
    # 頭
    hx,hy,ang,hd,ppd=d['head']; tc=(np.array(col[0])+col[1])/2-(hx,hy); hx,hy=np.array([hx,hy])+tc/np.linalg.norm(tc)*cal['dn']*ppd; hs=ppd/90*1.0*cal['k']; th=np.radians(ang+cal['base']); ex,ey=cal['ear']
    co,si=np.cos(th)*hs,np.sin(th)*hs; Mx=np.array([[co,-si,hx-(co*ex-si*ey)],[si,co,hy-(si*ex+co*ey)]])
    hi=art('head_sleep' if sleep else 'head').copy(); al0=hi[...,3:]/255; pm=np.dstack([hi[...,:3]/255*al0,al0]); pm=cv2.GaussianBlur(pm,(0,0),.75)
    hw=cv2.warpAffine(pm,Mx,(w,h),flags=cv2.INTER_AREA)
    yy,xx=np.mgrid[0:h,0:w]; iv=cv2.invertAffineTransform(Mx); sy=iv[1,0]*xx+iv[1,1]*yy+iv[1,2]; sx=iv[0,0]*xx+iv[0,1]*yy+iv[0,2]
    import neck as N_
    hw=hw*N_.above(sx,sy)[...,None]; nl=N_.layer(art('head_sleep' if sleep else 'head'),Mx,*col,w,h); hw=hw+nl*(1-hw[...,3:]); ha=hw[...,3:]; hc=tint(hw[...,:3]/np.maximum(ha,1e-3),mode)
    neck=N_.above(sx,sy)<.5; arm=c[...,2]/A[...,0]
    nk2=nk&(cv2.blur(nk.astype('f'),(9,9))>.15); near=(m[...,3]>.5)&(m[...,2]<hd-.95/40)&((arm>.4)|(eq[...,0]+acc[...,0]>.5)); near=cv2.morphologyEx(near.astype('uint8'),cv2.MORPH_OPEN,np.ones((7,7),'uint8'))>0; cc=(cloth[...,0]>.5).astype('uint8'); _,cl_,cs,_=cv2.connectedComponentsWithStats(cc,connectivity=4); big=cs[cl_,4]>500; cover=near|(neck&(cc>0)&big)
    cov=cv2.GaussianBlur(cover.astype('f'),(0,0),.55)[...,None]; ha=ha*(1-cov)
    # 模型自己的脖子換成人像的膚色；衣領加一圈羅紋
    wn=(nl[...,3]>.9).astype('f'); g=lambda z:cv2.GaussianBlur(z,(0,0),6); nt=g(hc*wn[...,None])/np.maximum(g(wn),1e-3)[...,None]; kk=(nk&(g(wn)>2e-3)).astype('f'); kk=cv2.GaussianBlur(kk,(0,0),.5)[...,None]; body=body*(1-kk)+nt*(.96+g2*.3)*kk
    vis=((nl[...,3]>.5)|nk)&(cloth[...,0]<.5)&(m[...,3]>.5); rad=max(3,round(.13*ppd)); K_=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*rad+1,)*2); band=cv2.dilate(vis.astype('uint8'),K_).astype('f')*(cloth[...,0]>.5)*(c[...,2]/A[...,0]<.6); inn=cv2.erode(band,np.ones((3,3)))
    band=cv2.GaussianBlur(band,(0,0),.6)[...,None]; line=cv2.GaussianBlur(np.clip(band[...,0]-inn,0,1),(0,0),.6)[...,None]; body=body*(1-.20*band-.22*line)
    # 下巴在脖子和衣領上的影子
    shd=cv2.GaussianBlur((ha*(~neck)[...,None]).astype('f'),(0,0),7); shd=np.roll(shd,6,0)[...,None]*(1-cover[...,None]); 
    out=al+ha*(1-al); col=(hc*ha+body*al*(1-ha))/np.maximum(ha+al*(1-ha),1e-3)
    return Image.fromarray((np.clip(np.dstack([col,np.maximum(out,0)]),0,1)*255).round().astype('uint8'),'RGBA')
_so=b.solve
def _solve(*q,**k):
    r=_so(*q,**k); b.lastR=r[0]; return r
b.solve=_solve
LAST={}
_out=Pose.out
def out(s): r=_out(s); s.lastR=b.lastR; LAST['p']=s; return r
Pose.out=out
def posed(f,u): r=f(u); p=LAST['p']; p.result=r; return p
if __name__=='__main__':
    J=eval('['+sys.argv[1]+']'); ims=[]
    for i,(f,u,cam,mode) in enumerate(J):
        d=passes(posed(f,u),cam,N,8,f'/tmp/p{os.getpid()}',mode); np.savez(f'/tmp/P_{f.__name__}.npz',**d); im=compose(d,mode,f.__name__ in('sleep','sit'),gear=f.__name__); q=Image.new('RGB',im.size,(13,22,56) if mode=='sleep' else (234,244,244)); q.paste(im,(0,0),im); ims.append(q)
    W=Image.new('RGB',(N*len(ims),N)); [W.paste(q,(i*N,0)) for i,q in enumerate(ims)]; W.save(sys.argv[2])
