import sys; from poses import *; from render import *
A=PX+'hair/short02/textures/short02_diffuse.png'
CAM={'side':((-60,14,30),(0,.5,.6),20.5),'sideR':((-60,12,16),(0,.6,.8),20.5),'front':((0,6,60),(0,.9,0),20.5),'q':((-34,8,50),(0,-.5,0),20),'bed':((0,24,60),(1.45,1.6,.5),21)}
def build(res,cam,w=700,h=700,samples=16):
    S,eq=res; s=reset(w,h,samples); M={n:mat(n,c,A if n=='hair' else None) for n,c in [('skin',(.8,.8,.8)),('cloth',(.8,.8,.8)),('shoes',(.8,.8,.8)),('hair',(.8,.8,.8)),('eq',(.6,.6,.6)),('acc',(.8,.8,.8))]}
    bare=cam in('front','bed') and len(eq)>0
    for n in ('skin','cloth','shoes','hair'):
        if n=='shoes' and bare: continue
        mesh(n,S[n],(b.bare if bare else b.shod) if n=='skin' else b.meshes[n][1],M[n],b.meshes[n][3])
    pos,look,size=CAM[cam]; camera(pos,look,size); 
    from equip import equip
    for e in eq: equip(e,M['eq'],S,M['acc'])
    p=np.array(pos,float); side=np.cross([0,1,0],p); side/=np.linalg.norm(side)
    light(np.array(look)+p*.6+side*45+np.array([0,40,0]),look,260,2.5); light(np.array(look)-p*.5-side*30+np.array([0,30,0]),look,200,2)
    return M
if __name__=='__main__':
    from PIL import Image
    J=eval('['+sys.argv[1]+']'); ims=[]
    for f,cam in J:
        build(f,cam,380,380,6); shoot('/tmp/s.png'); im=Image.open('/tmp/s.png'); q=Image.new('RGB',im.size,(20,60,75)); q.paste(im,(0,0),im); ims.append(q)
    n=min(5,len(ims)); W=Image.new('RGB',(380*n,380*((len(ims)+n-1)//n)))
    for i,q in enumerate(ims): W.paste(q,(i%n*380,i//n*380))
    W.save(sys.argv[2])
