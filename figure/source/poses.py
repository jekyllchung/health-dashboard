from body import *
b=Body(); B=b.bones
FLOOR=-8.19; ANK=B['foot.L'][1][1]-FLOOR   # ankle height over the sole
hipL=B['upperleg01.L'][1]; rootH=B['root'][1]
X=[1,0,0];Y=[0,1,0];Z=[0,0,1]
def lerp(a,c,t): return np.asarray(a,float)*(1-t)+np.asarray(c,float)*t
def ease(t): return t*t*(3-2*t)
class Pose:
    def __init__(s,hip,lean=0,yaw=0,roll=0,R=None):
        """hip: centre between hip joints"""
        s.rR=R if R is not None else rot(Y,yaw)@rot(X,lean)@rot(Z,roll)
        c=np.array([0,hipL[1],hipL[2]]); s.root=np.asarray(hip,float)-(rootH+s.rR@(c-rootH)); s.r={}
        s.f=s.rR
    def add(s,k,*q): s.r[k]=s.r.get(k,[])+list(q); return s
    def spine(s,bend=0,twist=0,side=0):
        for k in ['spine04','spine03','spine02','spine01']: s.add(k,('loc',X,bend/4),('loc',Y,twist/4),('loc',Z,side/4))
        return s
    def head(s,nod=0,turn=0,tilt=0):
        for k in ['neck01','neck02','head']: s.add(k,('loc',X,nod/3),('loc',Y,turn/3),('loc',Z,tilt/3))
        return s
    def leg(s,side,ankle,pole=(0,0,1),toe=(0,-.35,1),flat=True):
        s.r=b.ik(s.r,(f'upperleg01.{side}',f'lowerleg01.{side}',f'foot.{side}'),ankle,pole,root=s.root,rootR=s.rR)
        # aim the foot like at rest (sole flat) turned to toe direction
        t=np.asarray(toe,float); y=np.degrees(np.arctan2(t[0],t[2])); pitch=0 if flat else np.degrees(np.arctan2(-t[1],np.hypot(t[0],t[2])))
        s.add(f'foot.{side}',('abs',rot(Y,y-(0 if side=='L' else 0))@rot(X,pitch))); return s
    def arm(s,side,wrist,pole,hand=None,curl=None,twist=0,close=False):
        s.r=b.ik(s.r,(f'upperarm01.{side}',f'lowerarm01.{side}',f'wrist.{side}'),wrist,pole,root=s.root,rootR=s.rR)
        if twist: s.add(f'lowerarm02.{side}',('twist',twist))
        if hand is not None: s.add(f'wrist.{side}',('dir',hand,f'finger3-1.{side}'))
        if curl: s.r=b.curl(s.r,side,curl)
        if close: s.r=b.close(s.r,side)
        return s
    def out(s):
        R,P=b.solve(s.r,s.root,s.rR); s.P=P; return b.skin(R,P)
STAND_HIP=np.array([0,hipL[1],hipL[2]])
def stand():
    p=Pose(STAND_HIP)
    for q,x in (('L',1),('R',-1)): p.leg(q,(x*1.35,FLOOR+ANK,.08),toe=(x*.18,0,1)); p.arm(q,(x*3.35,-.1,.55),(x,0,-1),hand=(x*.12,-1,.12),curl=14)
    return p.out(),[]
def deadlift(u):
    bz=1.05; by=lerp(FLOOR+2.25,-1.02,u); lean=float(np.interp(u,[0,.45,.8,1],[52,46,14,-1]))
    L=4.36; a=np.radians(lean); sh=np.array([by+5.62,lerp(bz+.15,.1,ease(max(0,(u-.5)*2)))])
    hip=(0,sh[0]-L*np.cos(a),sh[1]-L*np.sin(a)-.15)
    p=Pose(hip,lean); p.spine(-3*(1-u)); p.head(-26*(1-u))
    for q,x in (('L',1),('R',-1)):
        p.leg(q,(x*1.35,FLOOR+ANK,.1),pole=(x*.18,0,1),toe=(x*.2,0,1)); p.arm(q,(x*2.25,by+.83,bz-.02),(x,0,-.6),hand=(0,-1,.02),curl=62)
    return p.out(),[('bar',by,bz)]
def step(u):
    top=FLOOR+1.55; e=ease(u)
    hip=lerp((0,-.62,.0),(0,1.62,2.35),e); p=Pose(hip,lerp(17,2,e)); p.spine(4*(1-e),lerp(-9,9,e)); p.head(-8*(1-e))
    p.leg('R',(-1.0,top+ANK,2.45),pole=(-.05,0,1),toe=(-.1,0,1))
    k=np.array([[1.05,FLOOR+ANK+.42,-2.55],[1.05,-4.9,-.4],[1.05,-2.1,3.0]]); foot=(1-u)**2*k[0]+2*u*(1-u)*k[1]+u*u*k[2]
    p.leg('L',foot,toe=(.05,-lerp(.75,.45,u),1),flat=False)
    p.out(); c=p.P
    for q,x,s in (('R',-1,1),('L',1,-1)):
        sh=c['upperarm01.'+q]; w=(e if q=='R' else 1-e)
        p.arm(q,sh+lerp((x*.35,-3.1,-1.5),(-x*.25,-.55,2.75),w),(x*.5,-.6,-1),hand=lerp((0,-1,.1),(0,.9,.4),w),curl=55)
    return p.out(),[('step',top,2.55)]
def bike(ph):
    ph=-ph   # 往前踩：腳在最高點時往前、往下
    hip=(0,.05,-1.55); p=Pose(hip,33,0,1.2*np.sin(ph)); p.spine(13); p.head(-34)
    bb=np.array([0,-4.75,.3]); r=1.7
    for q,x,a in (('R',-1,ph),('L',1,ph+np.pi)):
        ped=bb+np.array([x*1.0,-r*np.cos(a),r*np.sin(a)])      # clockwise as seen from the right side
        ti=.28+.22*np.sin(a+2.2); p.leg(q,ped+np.array([0,ANK*.98,-1.0]),pole=(x*.05,.2,1),toe=(0,-ti,1),flat=False)
    for q,x in (('L',1),('R',-1)): p.arm(q,(x*1.35,1.45,4.05),(x*.7,-1,-.2),hand=(-x*.1,-.35,1),curl=52)
    return p.out(),[('bike',ph,bb,r)]
def ubound(ph):
    """頭只跟著跳躍小幅上下、上身前傾；騰空時收腿、臀部往後上方壓縮，落下時雙腳把床面往下踩"""
    t=(ph/(2*np.pi))%1; M=FLOOR+1.5; c=.40
    if t<c: k=0; air=0; dip=-.75*np.sin(np.pi*t/c)
    else: v=(t-c)/(1-c); air=4*v*(1-v); k=ease(min(1,1.12*air)); dip=0
    HEAD=np.array([0,5.95+1.15*air+.35*dip,2.75])        # 騰空時略升、踩下時略降，幅度比腳小很多
    lean=lerp(24,43,k); hip=np.array([0,M+7.2,-.6])
    for _ in range(3):
        p=Pose(hip,float(lean)); p.spine(float(lerp(6,16,k))); p.head(float(lerp(-18,-42,k))); p.out(); hip=hip+(HEAD-p.P['head'])*[0,1,1]
    for q,x in (('L',1),('R',-1)):
        dn=np.array([x*1.15,M+dip*.9+ANK+.08,.1]); up=np.array([x*1.0,hip[1]-4.05,hip[2]+1.75])
        p.leg(q,lerp(dn,up,k),pole=(x*.12,.35,1),toe=lerp((x*.12,0,1),(x*.1,-.5,1),k),flat=False)
    p.out()
    for q,x,o in (('R',-1,0),('L',1,.35)):
        sh=p.P['upperarm01.'+q]; p.arm(q,sh+lerp((x*.35,-3.0,1.1-o),(-x*.25,-1.35,2.55+o),k),(x*.55,-.5,-1),hand=lerp((0,-.5,1),(-x*.1,.75,.55),k),curl=62,close=True)
    return p.out(),[('tramp',M,dip)]
def _K(hip,lean,sp,nod,ank,ax,toe,wr,hand,pole,curl): return dict(hip=hip,lean=lean,sp=sp,nod=nod,ank=ank,ax=ax,toe=toe,wr=wr,hand=hand,pole=pole,curl=curl)
G=FLOOR+ANK; Z0=1.9; HZ=4.3
_st=_K((hipL[1],Z0),0,0,0,(G,Z0+.1),1.15,(0,0,1),(2.75,-.2,Z0+.7),(0,-1,.15),(1,0,-1),22)
_sq=_K((-4.55,Z0-1.35),60,14,-46,(G,Z0+.1),1.45,(0,0,1),(1.75,FLOOR+.62,HZ),(0,-.12,1),(.8,.2,-.7),4)
_pl=_K((-4.25,.05),72,0,-34,(FLOOR+1.35,-7.25),1.0,(0,-1,.32),(1.75,FLOOR+.62,HZ),(0,-.12,1),(.7,.1,-1),4)
_lo=_K((-5.75,.05),84,0,-34,(FLOOR+1.35,-7.35),1.0,(0,-1,.32),(1.95,FLOOR+.62,HZ),(0,-.12,1),(.7,.5,-1),4)
_ld=_K((hipL[1]-1.9,Z0-.75),27,4,-14,(G,Z0+.1),1.25,(0,0,1),(2.2,-2.2,Z0+1.0),(0,-.8,.5),(1,0,-1),20)
_ju=_K((hipL[1]+1.4,Z0+.1),-3,-5,-6,(G+1.2,Z0-.25),1.05,(0,-1,.55),(1.35,hipL[1]+11.3,Z0+.7),(0,1,.05),(1,0,-.2),8)
BURPEE=[(0,_st),(.05,_st),(.19,_sq),(.24,_sq),(.34,_pl),(.38,_pl),(.46,_lo),(.54,_pl),(.57,_pl),(.67,_sq),(.70,_sq),(.75,_ld),(.84,_ju),(.93,_ld),(1,_st)]
def strong(u):
    """波比跳：站立、下蹲撐地、雙腳後跳成棒式、伏地挺身、收腳、舉手跳起"""
    u=u%1
    for (a,A),(c,C) in zip(BURPEE,BURPEE[1:]):
        if a<=u<=c: break
    w=ease((u-a)/(c-a)); k={n:lerp(A[n],C[n],w) for n in A}
    hop=.9*np.sin(np.pi*w) if (A is _sq and C is _pl) or (A is _pl and C is _sq) else 0   # 雙腳同時跳
    p=Pose((0,k['hip'][0]+hop*.35,k['hip'][1]),float(k['lean'])); p.spine(float(k['sp'])); p.head(float(k['nod']))
    for q,x in (('L',1),('R',-1)):
        p.leg(q,(x*k['ax'],k['ank'][0]+hop,k['ank'][1]),pole=(x*.25,.15,1),toe=(x*.12+k['toe'][0],k['toe'][1],k['toe'][2]),flat=False)
        wx,wy,wz=k['wr']; px,py,pz=k['pole']; p.arm(q,(x*wx,wy,wz),(x*px,py,pz),hand=k['hand'],curl=float(k['curl']),close=True)
    return p.out(),[('floor',)]
def sit(u=0):
    """盤腿、雙手合掌在胸前；u 是呼吸的相位"""
    br=np.sin(u); hy=FLOOR+1.2; p=Pose((0,hy,0),2); p.spine(-1-1.3*br); p.head(5+1.0*br)
    for q,x in (('L',1),('R',-1)):
        p.leg(q,(-x*.25,FLOOR+(.62 if q=='R' else .95),2.35 if q=='R' else 1.75),pole=(x,.12,.35),toe=(-x,-.25,.35),flat=False)
    p.out(); c=p.P['spine01']
    for q,x in (('L',1),('R',-1)): p.arm(q,c+np.array([x*.33,-.55+.10*br,2.35+.08*br]),(x,-.75,-.25),hand=(-x*.05,1,.22),curl=2,close=True)
    return p.out(),[('cushion',)]
def sleep(u=0):
    # 仰睡：頭在畫面左邊、臉朝上；u 是呼吸的相位
    br=np.sin(u); p=Pose((0,0,1.0),R=rot(X,-90)); p.spine(5-1.6*br); p.head(20+1.6*br)
    p.leg('R',(-.95,-.62,5.2),pole=(-.12,1,0),toe=(-.1,0,1)); p.leg('L',(1.0,-.55,8.9),pole=(.1,1,0),toe=(.25,1,.5),flat=False)
    p.out(); c=p.P; t=c['spine04']
    p.arm('R',t+np.array([-.95,2.15+.10*br,.35]),(-1,.35,.2),hand=(.85,-.1,.35),curl=14)
    p.arm('L',t+np.array([2.6,-.2,1.6]),(1,.1,-.3),hand=(.1,-.1,1),curl=12)
    return p.out(),[('bed2',)]
