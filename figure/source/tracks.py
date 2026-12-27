import json; from run import CLIPS; from sheet import CAM; from poses import *
import poses
cap={}
_o=Pose.out
def out(s): r=_o(s); cap['P']=s.P; return r
Pose.out=out
def proj(p,cam):
    pos,look,size=[np.array(x,float) if i<2 else x for i,x in enumerate(CAM[cam])]; f=norm(look-pos); r=norm(np.cross(f,[0,1,0])); u=np.cross(r,f); d=p-look
    return [round(float(50+d@r/size*100),2),round(float(50-d@u/size*100),2)]
b.skin=lambda R,P:{'hair':np.zeros((1,3)),'cloth':np.zeros((1,3))} if False else Body.skin(b,R,P)
T={}
for n,(m,cam,fr) in CLIPS.items():
    T[n]={}
    for f,u in fr:
        f(u); P=cap['P']
        mid=lambda a,c,t=.5:P[a]*(1-t)+P[c]*t
        J={'head':P['head']+np.array([0,.6,.3]) if n!='sleep' else P['head']+np.array([-.7,.4,1]),'heart':P['spine01']+np.array([0,-.2,1.0]),'arm':mid('upperarm01.R','lowerarm01.R',.75),'armL':mid('upperarm01.L','lowerarm01.L',.75),'thigh':mid('upperleg01.R','lowerleg01.R',.6),'thighL':mid('upperleg01.L','lowerleg01.L',.6),'hand':P['finger3-1.R'],'belly':P['spine04']+np.array([0,0,1.2])}
        for k,v in J.items(): T[n].setdefault(k,[]).append(proj(v,cam))
json.dump(T,open('tracks.json','w'),separators=(',',':')); print({k:v['arm'][0] for k,v in T.items()})
