import sys; from sheet import *; from scape import *; from PIL import Image
def emis(M,cols):
    for n,m in M.items():
        nt=m.node_tree; out=nt.nodes['Material Output']; e=nt.nodes.get('E') or nt.nodes.new('ShaderNodeEmission'); e.name='E'; e.inputs[0].default_value=(*cols.get(n,(0,0,0)),1)
        a=[x for x in nt.nodes if x.type=='TEX_IMAGE']
        if a:
            mx=nt.nodes.get('X') or nt.nodes.new('ShaderNodeMixShader'); mx.name='X'; tr=nt.nodes.get('T') or nt.nodes.new('ShaderNodeBsdfTransparent'); tr.name='T'
            nt.links.new(a[0].outputs['Alpha'],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(e.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],out.inputs[0])
        else: nt.links.new(e.outputs[0],out.inputs[0])
def rd(p,lin=False):
    return np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)/255
def passes(res,cam,w,h,samples,tmp):
    M=build(res,cam,w,h,samples); s=bpy.context.scene; shoot(tmp+'a.png')
    s.cycles.samples=6; s.cycles.use_denoising=False; s.view_settings.view_transform='Raw'
    emis(M,{'skin':(1,0,0),'cloth':(0,1,0),'hair':(0,0,1)}); shoot(tmp+'b.png')
    emis(M,{'shoes':(1,0,0),'eq':(0,1,0),'acc':(0,0,1)}); shoot(tmp+'c.png')
    return rd(tmp+'a.png'),rd(tmp+'b.png'),rd(tmp+'c.png')
SK={'strength':('#cfdcd8','#5f8a90'),'cardio':('#c9dfe2','#4f8894'),'mind':('#d5e4da','#5b9088'),'sleep':('#c6d0ef','#5468a8')}
EQ={'strength':('#4d7682','#0b2631'),'cardio':('#4d7682','#0b2631'),'mind':('#4d7f78','#0b3433'),'sleep':('#5f74c4','#18245c')}
AC={'strength':('#e8bb72','#8a5a1c'),'cardio':('#e8bb72','#8a5a1c'),'mind':('#e6c98a','#a9823c'),'sleep':('#c9d3f6','#5a6cb4')}
_T={}
def compose(a,b,c,mode):
    h,w=a.shape[:2]; T=_T.setdefault((mode,w,h),np.asarray(Image.fromarray(scape(**PAL[mode]).astype('uint8')).resize((w,h),Image.LANCZOS)).astype(np.float32)/255)
    sh=np.clip(a[...,:3].mean(-1),0,1)/np.maximum(a[...,3],.02); sh=np.clip(sh,0,1)[...,None]
    s=np.clip((sh-.42)/.5,0,1)
    A=np.maximum(b[...,3:],1e-3); skin,cloth,hair=[b[...,i:i+1]/A for i in range(3)]; A2=np.maximum(c[...,3:],1e-3); shoe,eq,acc=[c[...,i:i+1]/A2 for i in range(3)]
    H=lambda q:hexc(q)/255
    two=lambda p:H(p[1])*(1-s)+H(p[0])*s
    tex=T*(.62+.5*s)+.04*s
    pal=PAL[mode]['pal']; dark=H(pal[0])*(.45+1.0*s)
    col=cloth*tex+skin*(two(SK[mode])*.72+T*.28)+hair*(dark+.55*np.clip(T-.62,0,1))+shoe*(tex*.55+two(SK[mode])*.4)+eq*two(EQ[mode])+acc*two(AC[mode])
    tot=np.maximum(cloth+skin+hair+shoe+eq+acc,.3); col=np.clip(col/tot,0,1)
    return Image.fromarray((np.dstack([col,a[...,3]])*255).astype('uint8'),'RGBA')
if __name__=='__main__':
    J=eval('['+sys.argv[1]+']'); ims=[]
    for f,cam,mode in J:
        im=compose(*passes(f,cam,620,620,10,'/tmp/k'),mode); bg=(13,22,56) if mode=='sleep' else (251,252,251)
        q=Image.new('RGB',im.size,bg); q.paste(im,(0,0),im); ims.append(q)
    W=Image.new('RGB',(620*len(ims),620)); [W.paste(q,(i*620,0)) for i,q in enumerate(ims)]; W.save(sys.argv[2])
