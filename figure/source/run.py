import sys,os; from comp import *
N=800
CLIPS={'deadlift':('strength','side',[(deadlift,ease(i/13)) for i in range(14)]),
'step':('cardio','sideR',[(step,i/8) for i in range(9)]),
'bike':('cardio','sideR',[(bike,2*np.pi*i/12) for i in range(12)]),
'ubound':('cardio','sideR',[(ubound,2*np.pi*i/14) for i in range(14)]),
'strong':('cardio','sideR',[(strong,i/7) for i in range(8)]),
'tree':('mind','front',[(tree,i/9) for i in range(10)]),
'warrior':('mind','front',[(warrior,i/7) for i in range(8)]),
'sleep':('sleep','bed',[(sleep,-np.pi/2+np.pi*i/4) for i in range(5)]),
'stand':('cardio','front',[(lambda u:stand(),0)])}
def segpass(M,S):
    seg=[('upperarm','lowerarm','wrist','finger','metacarpal','shoulder01'),('spine','clavicle','breast','root','pelvis'),('upperleg','lowerleg','foot','toe')]
    cols=np.stack([b.W[:,[i for k,i in b.idx.items() if k.startswith(g)]].sum(1) for g in seg],1)
    for n in ('skin','cloth','shoes','hair'):
        W=b.meshes[n][2]; c=np.stack([W[:,[i for k,i in b.idx.items() if k.startswith(g)]].sum(1) for g in seg],1)
        if n=='hair': c*=0
        me=bpy.data.objects[n].data; a=me.color_attributes.new('seg','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[c,np.ones(len(c))].astype('f').ravel())
        nt=M[n].node_tree; v=nt.nodes.new('ShaderNodeVertexColor'); v.layer_name='seg'; nt.links.new(v.outputs[0],nt.nodes['E'].inputs[0])
    shoot('/tmp/seg.png'); return rd('/tmp/seg.png')
if __name__=='__main__':
    th=int(sys.argv[1]); only=sys.argv[3].split(',') if len(sys.argv)>3 and sys.argv[3]!='-' else None
    import sheet
    for name in sys.argv[2].split(','):
        mode,cam,fr=CLIPS[name]; os.makedirs('out/'+name,exist_ok=True)
        for i,(f,u) in enumerate(fr):
            if only and str(i) not in only: continue
            o=f'out/{name}/{i:02d}.png'
            if os.path.exists(o): continue
            res=f(u); tmp=f'/tmp/{name}'
            im=compose(*passes(res,cam,N,N,10,tmp),mode); 
            if name=='stand':
                M={m.name:m for m in bpy.data.materials}; Image.fromarray((segpass(M,res[0])*255).astype('uint8'),'RGBA').save('out/stand/seg.png')
            im.save(o); print('DONE',name,i,flush=True)
