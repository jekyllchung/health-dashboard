from render import *
import numpy as np
F=-8.19
def smooth(P,n=8,closed=True):
    """通過各點的平滑曲線"""
    P=np.asarray(P,float); N=len(P); o=[]
    for i in range(N if closed else N-1):
        a,b,c,d=[P[(i+k)%N] if closed else P[min(max(i+k,0),N-1)] for k in (-1,0,1,2)]
        for t in np.linspace(0,1,n,endpoint=False): o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o if closed else o+[P[-1]])
def tube(P,r,m,seg=12):
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)
    if np.allclose(P[0],P[-1]): T[0]=T[-1]=(T[0]+T[-1])/np.linalg.norm(T[0]+T[-1])
    n=np.cross(T[0],[0,1,0] if abs(T[0][1])<.9 else [1,0,0]); V=[]
    for p,t in zip(P,T):
        n=n-(n@t)*t; n/=np.linalg.norm(n); b=np.cross(t,n); V+=[p+r*(np.cos(a)*n+np.sin(a)*b) for a in np.linspace(0,2*np.pi,seg,endpoint=False)]
    K=len(P); FF=[[i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j] for i in range(K-1) for j in range(seg)]+[list(range(seg))[::-1],[(K-1)*seg+j for j in range(seg)]]
    o=mesh('tube',np.array(V),FF,m); o.modifiers.clear(); return o
def slab(P,w,m,bevel=.15,x=0):
    """側面輪廓 (z,y) 擠出成左右寬 2w 的實體"""
    P=np.asarray(P,float); n=len(P); V=[(x+s*w,y,z) for s in (-1,1) for z,y in P]
    FF=[list(range(n)),list(range(n,2*n))[::-1]]+[[i,n+i,n+(i+1)%n,(i+1)%n] for i in range(n)]
    o=mesh('slab',np.array(V),FF,m,smooth=False); bpy.context.view_layer.objects.active=o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    q=o.modifiers.new('b','BEVEL'); q.width=bevel*.1; q.segments=4; q.limit_method='ANGLE'; q.angle_limit=.9; return o
def bike(e,m,g,t):
    """飛輪車：飛輪在後方、包覆式車身、銀色立管、橘色調整鈕"""
    _,ph,bb,r=e; wh=np.array([0,-5.15,-2.75])
    cyl(wh-[.24,0,0],wh+[.24,0,0],2.2,t,72,.06); cyl(wh-[.27,0,0],wh+[.27,0,0],1.95,m,72); cyl(wh-[.3,0,0],wh+[.3,0,0],1.5,t,72); cyl(wh-[.33,0,0],wh+[.33,0,0],1.38,m,72)
    body=smooth([(3.95,-1.0),(3.15,-.95),(2.95,-2.0),(2.3,-3.0),(1.25,-3.45),(.2,-3.25),(-.45,-2.55),(-.7,-2.0),(-1.6,-1.95),(-1.75,-2.9),(-2.6,-3.35),(-3.05,-4.0),(-2.75,-5.2),(-2.9,-6.3),(-2.2,-7.0),(-.8,-7.3),(.7,-7.1),(1.6,-6.2),(2.05,-5.0),(2.7,-3.9),(3.5,-2.7)],7); slab(body,.55,m,.2)
    trim=smooth([(1.25,-4.75),(.55,-4.0),(-1.5,-4.05),(-2.15,-5.1),(-1.6,-6.15),(.5,-6.0)],3)
    for x in (-1,1): tube([(x*.57,y,z) for z,y in np.vstack([trim,trim[:1]])],.055,t)
    cyl(bb-[.66,0,0],bb+[.66,0,0],.55,t,40,.05)
    # 座管、滑軌、坐墊
    cyl((0,-2.2,-1.15),(0,-.95,-1.6),.3,t); box((0,-.85,-1.75),(.55,.28,2.3),t,.06); box((0,-.85,-3.0),(.7,.45,.35),m,.1)
    top=[(-3.05,.0),(-2.95,.62),(-2.4,.85),(-1.7,.55),(-1.0,.28),(-.2,.18),(.05,0),(-.2,-.18),(-1.0,-.28),(-1.7,-.55),(-2.4,-.85),(-2.95,-.62)]; P=smooth(top,5); n=len(P)
    V=[(x,-.62,z) for z,x in P]+[(x,-.30+.10*np.clip((-z-1.6),0,1),z) for z,x in P]; mesh('seat',np.array(V),[list(range(n)),list(range(n,2*n))[::-1]]+[[i,n+i,n+(i+1)%n,(i+1)%n] for i in range(n)],m,smooth=False).modifiers.new('b','BEVEL').width=.012
    # 把手
    cyl((0,-1.1,3.55),(0,.75,3.85),.3,t); box((0,.72,3.9),(.75,.35,1.5),m,.12)
    for x in (-1,1):
        tube(smooth([(0,1.0,3.15),(x*1.0,1.0,3.12),(x*1.42,1.02,3.5),(x*1.4,1.05,4.4),(x*1.15,1.35,5.2),(x*.85,2.1,5.7),(x*.45,2.65,5.9),(0,2.75,5.92)],6,False),.17,m); tube(smooth([(x*1.4,1.03,3.9),(x*2.1,1.05,4.1),(x*2.35,1.4,4.35),(x*2.4,2.2,4.6)],6,False),.16,m)
    slab([(4.75,1.05),(5.0,1.0),(5.75,2.25),(5.5,2.35)],.62,m,.08)
    for c in ((.0,.55,3.05),(0,-.85,-3.35)): cyl(np.array(c)-[.32,0,0],np.array(c)+[.32,0,0],.27,g,24,.08)
    for z,y in ((4.1,-1.75),(-1.95,-2.55)): cyl((-.3,y,z),(.3,y,z),.33,g,24,.08); 
    cyl((0,.35,3.2),(0,-.15,2.85),.12,g)
    # 底座與前後腳
    slab([(1.4,-6.6),(.2,-6.9),(4.7,F+.75),(5.1,F+.45),(4.9,F+.22),(0,-7.45),(-1.6,-7.35),(-4.6,F+.22),(-5.0,F+.42),(-4.7,F+.75),(-2.2,-6.8)][2:],.5,m,.1)
    for z in (4.9,-4.8):
        box((0,F+.36,z),(5.0,.5,1.15),m,.16)
        for x in (-1.75,1.75): box((x,F+.6,z),(1.3,.12,.85),t,.05); cyl((x*1.15,F,z),(x*1.15,F+.2,z),.25,m)
    for x,a in ((-1,ph),(1,ph+np.pi)):
        p=bb+np.array([x*.72,-r*np.cos(a),r*np.sin(a)]); q=bb+np.array([x*.72,0,0]); d=(p-q)/r; tube([q-d*.25,q,p,p+d*.2],.17,t); box(p+[x*.45,-.05,0],(.95,.2,.95),m,.06)
def equip(e,m,S,g,t=None):
    k=e[0]
    if k=='bar':
        _,y,z=e; cyl((-7,y,z),(7,y,z),.14,g)
        for x in (-1,1):
            for i,(r,w) in enumerate([(2.25,.5),(2.25,.42),(1.5,.3)]):
                a=5.0+[0,.54,1.0][i]; cyl((x*a,y,z),(x*(a+w),y,z),r,m,64,.08)
            cyl((x*4.8,y,z),(x*7,y,z),.25,g); cyl((x*4.98,y,z),(x*5.52,y,z),1.72,g,64); cyl((x*4.96,y,z),(x*5.55,y,z),1.6,m,64); cyl((x*5.4,y,z),(x*5.99,y,z),1.9,g,64); cyl((x*5.4,y,z),(x*6.0,y,z),1.8,m,64)
    if k=='step':
        _,t,z=e; box((0,t-.3,z),(9,.6,3.6),g,.15)
        for x in (-3.3,3.3): box((x,(F+t-.6)/2,z),(1.7,t-.6-F,3.2),m,.12)
    if k=='bike': bike(e,m,g,t)
    if k=='cushion': box((0,F-.16,.5),(8.6,.26,8.0),g,.12)
    if k=='floor': box((0,F-.12,-1.3),(6,.2,17.5),m,.08)
    if k=='tramp':
        _,y,dip=e; n=60; ang=np.linspace(0,2*np.pi,n,endpoint=False); V=[[0,y+dip,0]];FF=[]
        for j,rr in enumerate((1.4,2.8,3.95)): V+=[[rr*np.cos(a),y+dip*[.95,.5,0][j],rr*np.sin(a)] for a in ang]
        FF+=[[0,1+(i+1)%n,1+i] for i in range(n)]
        for j in (0,1): FF+=[[1+j*n+i,1+j*n+(i+1)%n,1+j*n+n+(i+1)%n,1+j*n+n+i] for i in range(n)]
        mesh('mat',np.array(V),FF,m)
        ring=lambda R,r,yy,mt:tube([(R*np.cos(a),yy,R*np.sin(a)) for a in np.linspace(0,2*np.pi,97)],r,mt)
        ring(3.98,.09,y+.03,g); ring(4.95,.17,y,t)
        for q in range(36):   # 彈力繩
            a=q*np.pi/18; b_=a+.075*(1 if q%2 else -1); tube([(4.0*np.cos(a),y,4.0*np.sin(a)),(4.9*np.cos(b_),y,4.9*np.sin(b_))],.055,t)
        for a in np.radians([30,90,150,210,270,330]): cyl((4.9*np.cos(a),y,4.9*np.sin(a)),(4.9*np.cos(a),F,4.9*np.sin(a)),.14,t); cyl((4.9*np.cos(a),F+.35,4.9*np.sin(a)),(4.9*np.cos(a),F,4.9*np.sin(a)),.2,m)
    if k=='mat': box((0,F-.12,.2),(13,.2,5),g,.08)
    if k=='bed':
        lo=min(S[n][:,1].min() if n!='skin' else 99 for n in ('cloth',)); hd=S['hair']
        c=hd.mean(0); box((1.5,lo-.55,.4),(19,1.0,7.5),m,.45)
        q=box((c[0]-.3,(lo+hd[:,1].min())/2+.12,c[2]+.2),(4.2,max(.7,hd[:,1].min()-lo+.45),4.6),g,.4); q.modifiers.new('s','SUBSURF').render_levels=2

    if k=='bed2':
        lo=S['cloth'][:,1].min(); box((0,lo-.5,.1),(7.2,1.2,19.2),m,.5); H=S['hair']; c=H.mean(0)
        q=box((0,(lo+H[:,1].min())/2+.02,c[2]-.1),(5.4,max(.8,H[:,1].min()-lo+.5),3.6),g,.45); q.modifiers.new('s','SUBSURF').render_levels=2
