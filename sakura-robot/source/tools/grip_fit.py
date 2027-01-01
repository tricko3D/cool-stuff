"""Fits the trigger hand's fingers around the MPX grip, palm held fixed, and prints the curl angles used by hold_grip in poses.blood.
Millimetres, gun frame: +X muzzle, +Y up, +Z the shooter's right. Run: python3 tools/grip_fit.py (needs numpy)"""
import numpy as np
rng=np.random.default_rng(3);U=1.32
def digit(f):
    if f==4: return [np.array(p,float) for p in((513,774,174),(503,797,157),(497,819,149),(496,839,150))],9.6
    z=170+17.6*f-.5*f*f;y=821-.0016*(z-190)**2+2;s=[.95,1.03,.96,.78][f];lean=(f-1.3)*.05;c=.05+.035*f
    e=lambda p,l,a:np.array([p[0]-np.sin(a)*l,p[1]+np.cos(a)*l,p[2]+lean*l])
    a=np.array([527.,y,z]);b=e(a,24.5*s,.1+c);d=e(b,18*s,.42+c*1.6);g=e(d,15*s,.78+c*2);return [a,b,d,g],(7. if f==3 else 8.2)
K0=digit(1)[0][0]
loc=lambda p:np.array([p[1]-K0[1],-(p[0]-K0[0]),-(p[2]-K0[2])])*U
D=[([loc(p) for p in digit(f)[0]],[digit(f)[1]*U*m for m in((1,.95,.9))]) for f in range(5)]
def rot(ax,d):
    ax=ax/np.linalg.norm(ax);t=np.radians(d);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def box(q,c,h,r):
    a=np.abs(q-np.array(c))-np.array(h)+r;return np.linalg.norm(np.maximum(a,0),axis=-1)+np.minimum(a.max(-1),0)-r
PG=np.array([(14,-152),(0,-147),(-19,-135),(-19,-127),(-12.4,-110),(-6,-98),(1.6,-86),(9.6,-74),(17.8,-60),(13,-50),(5,-38),(5,-26),(30,-26),(61,-48),(61,-84),(54,-92),(47.5,-104),(42,-116),(37,-128),(32,-140),(32,-152)],float)
def poly(p):
    a=PG;b=np.roll(PG,-1,0);e=b-a;w=p[:,None]-a[None];t=np.clip((w*e).sum(-1)/(e*e).sum(-1),0,1);d=np.linalg.norm(w-e*t[...,None],axis=-1).min(1)
    y=p[:,1:2];c=((a[:,1]>y)!=(b[:,1]>y))&(p[:,0:1]<(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1]+1e-12)+a[:,0]);return np.where(c.sum(1)%2==1,-d,d)
def gap(P):
    x,y,z=P[:,0],P[:,1],P[:,2]
    q=np.stack([poly(P[:,:2])+6,np.abs(z)-15.7+6],1);d=np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-6
    for c,h,r in(((60,-21,0),(62,21,18),4),((94,-64,0),(34,20,6),3),((162,-57,0),(38,38,19.5),4),((-75,0,0),(62,20,17),6)): d=np.minimum(d,box(P,c,h,r))
    w=np.abs(z);sh=np.maximum.reduce([y-39,-27-y,w-23,(w-y-38)*.707,.909*w+.417*y-27.8]);return np.minimum(d,np.maximum(sh,np.abs(x-188)-188))
F0,N0,T0=np.eye(3)
S=np.linspace(.2,1,5)[:,None]
F=np.array([.775,-.269,.572]);N=np.array([.536,-.2,-.82]);F/=np.linalg.norm(F);N-=F*(N@F);N/=np.linalg.norm(N)
R=np.stack([F,N,np.cross(F,N)],1);o=np.array([18.3,-78.4,44.6])
def chain(f,t):
    pts,rs=D[f]
    if f==4:
        al=pts[2]-pts[1];al/=np.linalg.norm(al);fold=np.cross(al,N0);A=[rot(np.cross(T0,N0),t[0])@rot(np.cross(F0,T0),t[3]),rot(fold,t[1]),rot(fold,t[2])]
    else:
        ax=np.cross(F0,N0);A=[rot(np.cross(F0,T0),t[3])@rot(ax,t[0]),rot(ax,t[1]),rot(ax,t[2])]
    M=np.eye(3);p=pts[0];G=[];P=[]
    for s in range(3):
        M=M@A[s];v=M@(pts[s+1]-pts[s]);G.append(gap((p+v*S)@R.T+o).min()-rs[s]);p=p+v;P.append(R@p+o)
    return np.array(G),np.array(P)
def cost(f,t):
    G,P=chain(f,t);c=8*np.maximum(0,-G).sum()+np.maximum(0,G)@[.3,.7,1.5]
    if f==4: c+=.25*np.linalg.norm(P[2]-np.array([66,-34,-27]))+.02*abs(t).sum()
    elif f==0: c+=.25*np.linalg.norm(P[2]-np.array([88,-40,27]))+.02*abs(t).sum()
    else: c+=.03*(abs(t[0]-50)+abs(t[1]-40)+abs(t[2]-30))+.5*max(0,P[2][2]+4)
    return c
LIM={4:((-10,0,0,-50),(110,60,50,60)),0:((-10,0,0,-5),(60,45,35,26))}
for f in range(5):
    lo,hi=map(np.array,LIM.get(f,((0,5,5,-4),(95,100,75,4))));best,s=None,1e9
    for _ in range(4000):
        t=lo+(hi-lo)*rng.random(4);c=cost(f,t)
        if c<s: best,s=t,c
    for k in range(1500):
        t=np.clip(best+rng.normal(size=4)*12*.996**k,lo,hi);c=cost(f,t)
        if c<s: best,s=t,c
    G,P=chain(f,best);print(f,best.round(),'gaps',G.round(1),'tip',P[2].round(),round(s,1))
