"""go.py render <動作>：算資料圖並存檔；go.py paint：全部上色，輸出 webp 與標籤位置"""
import sys, os, json
from person import *
CLIPS={'deadlift':('strength','side',[(deadlift,ease(i/13)) for i in range(14)]),
'step':('aerobic','sideR',[(step,i/8) for i in range(9)]),
'bike':('aerobic','sideR',[(bike,2*np.pi*i/12) for i in range(12)]),
'ubound':('aerobic','sideU',[(ubound,2*np.pi*i/14) for i in range(14)]),
'strong':('aerobic','sideB',[(strong,i/30) for i in range(30)]),
'sit':('mind','sit',[(sit,-np.pi/2+np.pi*i/5) for i in range(6)]),
'sleep':('sleep','bed2',[(sleep,-np.pi/2+np.pi*i/4) for i in range(5)])}
def tracks():
    T={}
    for n,(mode,cam,fr) in CLIPS.items():
        look,size,f,r,u=frame(cam); T[n]={}
        for fn,v in fr:
            p=posed(fn,v); P=p.P; R=p.lastR; mid=lambda a,c,t=.5:P[a]*(1-t)+P[c]*t
            J={'head':P['head']+R['head']@np.array([0,.75,.1]),'heart':P['spine01']+R['spine01']@np.array([-.2,-.2,.9]),'arm':mid('upperarm01.R','lowerarm01.R',.75),'thigh':mid('upperleg01.R','lowerleg01.R',.6),'thighL':mid('upperleg01.L','lowerleg01.L',.6)}
            for k,q in J.items(): T[n].setdefault(k,[]).append([round(float(50+(q-look)@r/size*100),2),round(float(50-(q-look)@u/size*100),2)])
    return T
if __name__=='__main__':
    if sys.argv[1]=='render':
        for n in sys.argv[2].split(','):
            mode,cam,fr=CLIPS[n]; os.makedirs('data2/'+n,exist_ok=True)
            for i,(fn,v) in enumerate(fr):
                o=f'data2/{n}/{i:02d}.npz'
                if os.path.exists(o): continue
                d=passes(posed(fn,v),cam,N,10,f'/tmp/g{n}',mode); np.savez_compressed(o,**{k:x.astype('f2') if k not in('head','map','side') else x.astype('f4') for k,x in d.items()}); print('DONE',n,i,flush=True)
    else:
        os.makedirs('new',exist_ok=True); only=sys.argv[2].split(',') if len(sys.argv)>2 else CLIPS
        for n in only:
            for i in range(len(CLIPS[n][2])): compose(dict(np.load(f'data2/{n}/{i:02d}.npz')),CLIPS[n][0],n in('sleep','sit'),gear=n,col=collar(posed(*CLIPS[n][2][i]),CLIPS[n][1],N)).save(f'new/{n}-{i:02d}.webp',quality=86,alpha_quality=94,method=5)
        if len(sys.argv)<4: json.dump(tracks(),open('new/tracks.json','w'),separators=(',',':'))
