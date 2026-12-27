from render import *
import numpy as np
F=-8.19
def equip(e,m,S,g):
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
    if k=='bike':
        _,ph,bb,r=e; wh=np.array([0,-5.2,4.3])
        cyl(wh-[.28,0,0],wh+[.28,0,0],2.1,m,64,.1); cyl(wh-[.31,0,0],wh+[.31,0,0],1.72,g,64); cyl(wh-[.33,0,0],wh+[.33,0,0],1.6,m,64); cyl(wh-[.4,0,0],wh+[.4,0,0],.35,g); cyl(bb-[.42,0,0],bb+[.42,0,0],.55,m)
        cyl(bb,(0,-.75,-1.95),.2,m); box((0,-.42,-1.75),(1.5,.4,2.5),g,.2)
        cyl((0,-4.2,-.1),(0,-3.2,3.1),.2,m); cyl((0,F+.4,5.2),(0,1.0,3.2),.2,m); cyl((0,-3.6,4.62),wh,.16,m)
        cyl((-1.9,1.0,3.3),(1.9,1.0,3.3),.16,g)
        for x in (-1.35,1.35): cyl((x,1.0,3.3),(x,1.15,4.9),.16,g)
        cyl(bb,(0,F+.3,-1.9),.2,m); cyl(bb,(0,F+.4,5.0),.16,m)
        for z in (-2.0,5.3): cyl((-2.1,F+.2,z),(2.1,F+.2,z),.2,m)
        for x,a in ((-1,ph),(1,ph+np.pi)):
            p=bb+np.array([x*.6,-r*np.cos(a),r*np.sin(a)]); cyl(bb+[x*.6,0,0],p,.13,m); box(p+[x*.45,0,0],(.9,.18,.8),g,.05)
    if k=='tramp':
        _,y,dip,_s=e; n=48; ang=np.linspace(0,2*np.pi,n,endpoint=False); V=[[0,y+dip,0]];FF=[]
        for j,rr in enumerate((1.4,2.8,4.6)):
            V+=[[rr*np.cos(a),y+dip*[.95,.55,0][j],rr*np.sin(a)] for a in ang]
        FF+=[[0,1+i,1+(i+1)%n] for i in range(n)]
        for j in (0,1): FF+=[[1+j*n+i,1+j*n+n+i,1+j*n+n+(i+1)%n,1+j*n+(i+1)%n] for i in range(n)]
        mesh('mat',np.array(V),FF,m)
        bpy.ops.mesh.primitive_torus_add(major_radius=.48,minor_radius=.022,major_segments=64,location=C((0,y,0))); bpy.context.object.data.materials.append(g)
        for a in np.radians([30,90,150,210,270,330]): cyl((4.7*np.cos(a),y,4.7*np.sin(a)),(4.7*np.cos(a),F,4.7*np.sin(a)),.13,m)
    if k=='mat': box((0,F-.12,.2),(13,.2,5),g,.08)
    if k=='bed':
        lo=min(S[n][:,1].min() if n!='skin' else 99 for n in ('cloth',)); hd=S['hair']
        c=hd.mean(0); box((1.5,lo-.55,.4),(19,1.0,7.5),m,.45)
        q=box((c[0]-.3,(lo+hd[:,1].min())/2+.12,c[2]+.2),(4.2,max(.7,hd[:,1].min()-lo+.45),4.6),g,.4); q.modifiers.new('s','SUBSURF').render_levels=2

    if k=='bed2':
        lo=S['cloth'][:,1].min(); box((0,lo-.5,.1),(7.2,1.2,19.2),m,.5); H=S['hair']; c=H.mean(0)
        q=box((0,(lo+H[:,1].min())/2+.02,c[2]-.1),(5.4,max(.8,H[:,1].min()-lo+.5),3.6),g,.45); q.modifiers.new('s','SUBSURF').render_levels=2
