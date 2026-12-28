import json, numpy as np
MH='/home/user/mh/mhsrc/makehuman/data/'; PX='/home/user/mh/package/public/data/proxies/'
def norm(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def rotv(a,b):
    a,b=norm(a),norm(b); v=np.cross(a,b); c=a@b
    if c<-.99999:
        x=norm(np.cross(a,[1,0,0] if abs(a[0])<.9 else [0,1,0])); return 2*np.outer(x,x)-np.eye(3)
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def rot(axis,deg):
    x=norm(axis);t=np.radians(deg);K=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def load_obj(p):
    V=[];UV=[];F=[];FU=[];G=[];g=''
    for l in open(p):
        s=l.split()
        if not s: continue
        if s[0]=='v':V.append([float(x) for x in s[1:4]])
        elif s[0]=='vt':UV.append([float(x) for x in s[1:3]])
        elif s[0]=='g':g=s[1]
        elif s[0]=='f':
            t=[q.split('/') for q in s[1:]];F.append([int(q[0])-1 for q in t]);G.append(g)
    return np.array(V),F,G
class Body:
    def __init__(s,muscle=.5):
        V,F,G=load_obj(MH+'3dobjs/base.obj')
        for t in ['asian-male-young','universal-male-young-averagemuscle-averageweight']:
            for l in open(MH+f'targets/macrodetails/{t}.target'):
                q=l.split()
                if len(q)==4 and q[0][0]!='#': V[int(q[0])]+=[float(x) for x in q[1:]]
        s.V=V; s.F=[f for f,g in zip(F,G) if g=='body']
        sk=json.load(open(MH+'rigs/default.mhskel')); J={k:V[i].mean(0) for k,i in sk['joints'].items()}
        s.bones={}; todo=dict(sk['bones'])
        while todo:
            for k in list(todo):
                p=todo[k]['parent']
                if p is None or p in s.bones:
                    b=todo.pop(k); s.bones[k]=(p,J[b['head']],J[b['tail']])
        s.idx={k:i for i,k in enumerate(s.bones)}
        W=np.zeros((len(V),len(s.bones)))
        for b,l in json.load(open(MH+'rigs/default_weights.mhw'))['weights'].items():
            for v,w in l: W[int(v),s.idx[b]]=w
        z=W.sum(1)==0; W[z,s.idx['root']]=1; s.W=W/W.sum(1,keepdims=True)
        s.meshes={'skin':[V,s.F,s.W,None]}
        dele=np.zeros(len(V),bool)
        for name,path in [('cloth','clothes/male_casualsuit06/male_casualsuit06'),('shoes','clothes/shoes05/shoes05'),('hair','hair/short02/short02')]:
            d=json.load(open(PX+path+'.json')); R=np.array(d['ref_vIdxs']); w=np.array(d['weights']); o=np.array(d['offsets'])
            P=(V[R]*w[:,:,None]).sum(1)+o
            PW=np.clip((s.W[R]*w[:,:,None]).sum(1),0,None); PW/=PW.sum(1,keepdims=True)
            f=d['faces']; faces=[];uvf=[];i=0;U=np.array(d['uvs'][0]).reshape(-1,2)
            while i<len(f):   # three.js JSON v3 faces
                t=f[i];i+=1;n=4 if t&1 else 3
                faces.append(f[i:i+n]);i+=n
                if t&2:i+=1
                if t&8:uvf.append(U[f[i:i+n]]);i+=n
                if t&16:i+=1
                if t&32:i+=n
                if t&64:i+=1
                if t&128:i+=n
            s.meshes[name]=[P,faces,PW,uvf]
            dv=d['metadata'].get('deleteVerts') or []
            print(name,len(dv),sum(map(bool,dv)))
            if len(dv)==len(V) and name=='cloth': dele|=np.array(dv,bool)
        s.meshes['skin'][1]=[f for f in s.F if not all(dele[v] for v in f)]
        s.dele=dele
        ft=W[:,[i for k,i in s.idx.items() if k.startswith(('foot','toe'))]].sum(1)>.35
        s.bare=s.meshes['skin'][1]; s.shod=[f for f in s.bare if not all(ft[v] for v in f)]
    def solve(s,rules,root=(0,0,0),rootR=np.eye(3)):
        """rules: bone -> list of (kind,...) ; kinds: dir(vec,end) aim chain to end bone head; rot(axis,deg) in world; loc(axis,deg) in the parent's rest frame"""
        R={};P={};B=s.bones
        for k,(p,h,t) in B.items():
            if p is None: r=rootR; pos=h+np.asarray(root,float)
            else: r=R[p]; pos=P[p]+R[p]@(h-B[p][1])
            for q in rules.get(k,[]):
                if q[0]=='dir':
                    rest=(B[q[2]][1] if len(q)>2 and q[2] else t)-h
                    r=rotv(r@rest,q[1])@r
                elif q[0]=='rot': r=rot(q[1],q[2])@r
                elif q[0]=='loc': r=r@rot(q[1],q[2])
                elif q[0]=='abs': r=q[1]
                elif q[0]=='twist':
                    rest=(B[q[2]][1] if len(q)>2 and q[2] else t)-h; r=rot(r@rest,q[1])@r
            R[k]=r;P[k]=pos
        return R,P
    def ik(s,rules,chain,target,pole,**kw):
        """two-bone reach: chain=(upper,lower,end)"""
        u,l,e=chain; B=s.bones
        R,P=s.solve(rules,**kw); a=P[u]
        L1=np.linalg.norm(B[l][1]-B[u][1]);L2=np.linalg.norm(B[e][1]-B[l][1])
        d=np.asarray(target,float)-a; D=min(np.linalg.norm(d),(L1+L2)*.9995); n=norm(d)
        x=(L1**2-L2**2+D**2)/(2*D); h=np.sqrt(max(L1**2-x**2,0)); pv=np.asarray(pole,float); pv=norm(pv-(pv@n)*n)
        knee=a+n*x+pv*h; end=a+n*D
        rules=dict(rules); rules[u]=rules.get(u,[])+[('dir',knee-a,l)]; rules[l]=rules.get(l,[])+[('dir',end-knee,e)]
        return rules
    def skin(s,R,P):
        A=np.array([np.c_[R[k],P[k]-R[k]@b[1]] for k,b in s.bones.items()])
        out={}
        for n,(V,F,W,uv) in s.meshes.items():
            M=np.tensordot(W,A,1); out[n]=np.einsum('nij,nj->ni',M,np.c_[V,np.ones(len(V))])
        return out
    def close(s,rules,side,k=.85):
        """四指併攏"""
        rules=dict(rules); d=lambda f:norm(s.bones[f'finger{f}-1.{side}'][2]-s.bones[f'finger{f}-1.{side}'][1])
        for f in (2,4,5):
            ax=np.cross(d(f),d(3)); a=np.degrees(np.arcsin(np.clip(np.linalg.norm(ax),0,1))); n=f'finger{f}-1.{side}'; rules[n]=[('loc',ax,a*k)]+rules.get(n,[])
        return rules
    def curl(s,rules,side,deg,thumb=30):
        rules=dict(rules)
        for f in range(2,6):
            m=s.bones[f'metacarpal{f-1}.{side}'];b=s.bones[f'finger{f}-1.{side}']
            d=norm(b[2]-b[1]); across=norm(s.bones['finger5-1.'+side][1]-s.bones['finger2-1.'+side][1])
            sg=1 if side=='L' else -1
            for j in (1,2,3): rules[f'finger{f}-{j}.{side}']=[('loc',across*sg*s.cs,deg)]
        return rules
    cs=1
