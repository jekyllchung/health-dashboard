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
    def arm(s,side,wrist,pole,hand=None,curl=None,twist=0):
        s.r=b.ik(s.r,(f'upperarm01.{side}',f'lowerarm01.{side}',f'wrist.{side}'),wrist,pole,root=s.root,rootR=s.rR)
        if twist: s.add(f'lowerarm02.{side}',('twist',twist))
        if hand is not None: s.add(f'wrist.{side}',('dir',hand,f'finger3-1.{side}'))
        if curl: s.r=b.curl(s.r,side,curl)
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
    hip=(0,.05,-1.55); p=Pose(hip,33,0,1.2*np.sin(ph)); p.spine(13); p.head(-34)
    bb=np.array([0,-4.75,.3]); r=1.7
    for q,x,a in (('R',-1,ph),('L',1,ph+np.pi)):
        ped=bb+np.array([x*1.0,-r*np.cos(a),r*np.sin(a)])      # clockwise as seen from the right side
        ti=.28+.22*np.sin(a+2.2); p.leg(q,ped+np.array([0,ANK*.98,-1.0]),pole=(x*.05,.2,1),toe=(0,-ti,1),flat=False)
    for q,x in (('L',1),('R',-1)): p.arm(q,(x*1.35,1.45,4.05),(x*.7,-1,-.2),hand=(-x*.1,-.35,1),curl=52)
    return p.out(),[('bike',ph,bb,r)]
def ubound(ph):
    # knee lift alternates; the mat dips under the standing leg
    k=np.sin(ph); air=abs(np.cos(ph)); y=FLOOR+1.95-.32*abs(k)+.35*air
    p=Pose((0,y+8.05+.25*air,0),4,0,0); p.spine(2,10*k); p.head(-3)
    for q,x,w in (('L',1,max(0,k)),('R',-1,max(0,-k))):
        g=np.array([x*1.0,y+ANK+.1*air,.1]); up=np.array([x*1.0,y+4.0,2.2]); e=ease(w)
        p.leg(q,lerp(g,up,e)+np.array([0,0,-1.0*np.sin(np.pi*w)*.5]),toe=(0,-.35*air-.5*e,1),flat=False)
    p.out(); c=p.P
    for q,x,w in (('R',-1,.5+.5*k),('L',1,.5-.5*k)):
        p.arm(q,c['upperarm01.'+q]+lerp((x*.6,-3.0,-1.3),(-x*.1,.9,2.6),w),(x*.8,-.6,-.8),hand=lerp((0,-1,.1),(0,1,.3),w),curl=58)
    return p.out(),[('tramp',FLOOR+1.95,-.42*abs(k)*(1-air*.5),(1.0 if k<0 else 1.0)*(-1 if k>0 else 1))]
def strong(u):
    e=ease(u); yaw=lerp(-38,24,e)
    p=Pose(lerp((0,-.35,-.6),(0,-.15,.55),e),lerp(6,8,e),yaw); p.spine(5,lerp(-16,30,e)); p.head(0,lerp(44,-42,e))
    p.leg('L',(1.0,FLOOR+ANK,2.2),pole=(.15,0,1),toe=(.1,0,1))
    p.leg('R',(-1.0,FLOOR+ANK+lerp(.05,.75,e),lerp(-2.3,-1.9,e)),pole=(-.3,0,1),toe=(-.45,-lerp(.05,.9,e),1),flat=False)
    p.out(); hd=p.P['head']
    p.arm('L',hd+lerp((.9,-.75,2.35),(1.15,-.9,1.35),e),(.6,-1,.1),hand=(-.15,.8,.35),curl=78)
    s=p.P['upperarm01.R']; p.arm('R',lerp(hd+np.array([-.95,-.85,1.5]),s+np.array([.95,.35,4.75]),e),lerp((-.7,-1,.1),(-.9,-.6,-.2),e),hand=lerp((.15,.8,.35),(.12,.02,1),e),curl=78)
    return p.out(),[]
def tree(u):
    e=ease(u); p=Pose((-.12*e-.0,hipL[1],hipL[2])); 
    p.leg('R',(-.95+.15*e,FLOOR+ANK,.08),toe=(-.12,0,1))
    f=lerp((1.3,FLOOR+ANK,.08),(-.02,-3.75,.62),e)+np.array([1.4,.2,.4])*np.sin(np.pi*u)*.7
    p.leg('L',f,pole=lerp((.15,0,1),(1,.05,.28),min(1,u*1.5)),toe=(.2,0,1))
    if u>0: p.r['foot.L']=p.r['foot.L'][:-1]+[('abs',rot(Z,lerp(0,-62,e))@rot(Y,lerp(10,60,e))@rot(X,lerp(0,48,e)))]
    p.out(); c=p.P
    for q,x in (('L',1),('R',-1)):
        w=np.array([[x*3.3,-.1,.4],[x*6.3,5.6,.3],[x*.18,9.5,.55]]); t=e; pos=(1-t)**2*w[0]+2*t*(1-t)*w[1]+t*t*w[2]
        p.arm(q,pos,(x,.1,-.25),hand=lerp((x*.1,-1,.1),(-x*.02,1,.0),e) if e<.4 or e>.6 else (x,.3,0),curl=6)
    return p.out(),[('mat',)]
def warrior(u=1):
    e=ease(u); hip=lerp((0,hipL[1]-.15,0),(.55,-2.75,0),e); p=Pose(hip,0,0); p.head(0,lerp(0,78,e))
    p.leg('L',lerp((1.6,FLOOR+ANK,0),(4.35,FLOOR+ANK,.05),e),pole=(1,.1,.25),toe=lerp((.2,0,1),(1,0,.06),e))
    p.leg('R',lerp((-1.6,FLOOR+ANK,0),(-4.7,FLOOR+ANK,-.1),e),pole=(-.4,.2,1),toe=(-.1,0,1))
    p.out(); c=p.P
    for q,x in (('L',1),('R',-1)): s=c['upperarm01.'+q]; p.arm(q,lerp(s+np.array([x*1.6,-4.4,.3]),s+np.array([x*4.85,.12,.0]),e),(0,-.4,-1),hand=lerp((x*.1,-1,.1),(x,0,.05),e),curl=5)
    return p.out(),[('mat',)]
def sleep(u=0):
    Rb=rot(X,-6)@rot(Z,90)            # on the right side of the picture: head to the left, face to the viewer
    p=Pose((1.2,0,0),R=Rb); br=1.2*np.sin(u); p.spine(16+br); p.head(16)
    p.out(); c=p.P; h=(c['upperleg01.L']+c['upperleg01.R'])/2
    p.leg('L',h+np.array([4.7,-.25,-.1]),pole=(.5,0,1)); p.leg('R',h+np.array([5.6,-.95,-.9]),pole=(.5,0,1))
    for q in 'LR': p.r['foot.'+q]=p.r['foot.'+q][:-1]+[('loc',X,35)]
    hd=(p.P['head']+p.out()['hair'].mean(0))/2
    p.arm('R',hd+np.array([3.3,-1.35,3.1]),(1,-.2,.5),hand=(-.75,.0,.65),curl=16)
    p.arm('L',hd+np.array([2.5,-.75,2.7]),(1,.5,.9),hand=(-1,-.25,.1),curl=18)
    return p.out(),[('bed',c)]
