"""Turns one averaged, symmetric stride of an Ajian Motion clip (MIT engine) into gait tables for her legs: gait_data.blood."""
import os,sys
os.chdir('/tmp/work/ajian');sys.path.insert(0,'.')
from ext import *
K=32
# her foot, metres, relative to the ankle: (up, forward)
ANK=.1175;BALL=(.0317-ANK,.1333);HEEL=(-ANK,-.091);TIP=(-.0317,.071)
A_ANK=.077;A_BALL=(-.05,.104);A_HEEL=(-.072,-.05)
LEG=.3567+.3899;HIPJ=(.0858,.8633-.8870) # hip joint from pelvis joint x,y
def turn(p,a): # pitch a>0 tips toes down: z'= z cos + ... Rx(a): y'=y c - z s ; z'=y s + z c
    c,s=np.cos(a),np.sin(a);return p[0]*c-p[1]*s,p[0]*s+p[1]*c
def low(a,ball,heel,toe): # ankle height that puts the sole on the floor
    b=-turn(ball,a)[0]+toe;h=-turn(heel,a)[0];return np.maximum(b,h)
def soft(x,most): # keep only the slow waves of a cycle: the source shakes her body several times a stride, which reads as jitter
    F=np.fft.rfft(x,axis=0);F[most+1:]=0;return np.fft.irfft(F,len(x),axis=0)
def relax(x,stance,strength): # smooth the air part of a cycle, leaving every row on the ground exactly as it is
    K_=len(x);D=np.zeros((K_,K_))
    for i in range(K_):
        for j,c in zip((-1,0,1,2),(-1,3,-3,1)): D[i,(i+j)%K_]+=c
    air=np.arange(stance+1,K_);gnd=np.arange(0,stance+1)
    A=strength*D.T@D+np.eye(K_);b=x-strength*(D.T@D)[:,gnd]@x[gnd]
    y=x.copy();y[air]=np.linalg.solve(A[np.ix_(air,air)],b[air]);return y
def build(f,T,v,lean,twist,roll,drop,stance,ease,bounce):
    W,O,n,fps=get(f);a=O['leftFoot'];h=O['hips'];F=W['leftFoot'];tW=W['leftToes']
    sp=np.gradient(a[:,2])*fps;S=sp<(.5 if 'walk' in f else 1.5);e=np.where(S[1:]&~S[:-1])[0];e=e[(e>75)][:-1];m=np.diff(e).mean()
    vz=(h[e[-1],2]-h[e[0],2])/(e[-1]-e[0])
    def cyc(x,half=False):
        u=np.arange(K)/K
        return np.mean([[np.interp(s+(k+(.5 if half else 0))*m,np.arange(n),x) for k in u] for s in e[:-1]],0)
    ang=lambda M:np.unwrap(np.arctan2(-M[:,1,2],M[:,2,2]))  # forward vector pitch down... 
    def pitch(M): f_=M[:,:,2];return np.unwrap(np.arctan2(-f_[:,1],f_[:,2]))
    g=slice(e[0],e[-1]);drift=np.arange(n)*vz;drift=drift+(h[g,2]-drift[g]).mean()
    out={}
    rf=O['rightFoot']
    x=(cyc(a[:,0])-cyc(rf[:,0],True))/2
    y=(cyc(a[:,1])+cyc(rf[:,1],True))/2
    z=(cyc(a[:,2]-drift)+cyc(rf[:,2]-drift,True))/2
    th=(cyc(pitch(F))+cyc(pitch(W['rightFoot']),True))/2
    to=(cyc(pitch(tW))+cyc(pitch(W['rightToes']),True))/2
    th=th-2*np.pi*np.round(th.mean()/2/np.pi);to=to-2*np.pi*np.round(to.mean()/2/np.pi)
    clear=np.maximum(0,y-low(th,A_BALL,A_HEEL,.022)-.004);scale=LEG/.835
    down=np.arange(K)<=stance
    k=v*T/(vz*m)
    zb=z+turn(A_BALL,th)[1]-A_BALL[1]
    # her contact line
    def floor_(th,to): # lowest of heel, ball and toe tip, toes turning about the ball
        b=-turn(BALL,th)[0];return np.maximum.reduce([-turn(HEEL,th)[0],b+.0317*np.cos(to)+.004*np.abs(np.sin(to)),b-turn(TIP,to)[0]])
    u=(np.arange(K)-stance)/(K-stance);keep=np.where(down,0,.024*np.sin(np.pi*np.clip(u,0,1))**.6)
    ya=floor_(th,to)+np.where(down,0,np.maximum(clear*scale,keep))
    za=zb*k-turn(BALL,th)[1]+BALL[1]
    # lock: contact point slides at exactly v
    t=np.arange(K)/K*T
    use_heel=(-turn(HEEL,th)[0]>-turn(BALL,th)[0]+.0317)
    cp=np.where(use_heel,za+turn(HEEL,th)[1]-HEEL[1],za+turn(BALL,th)[1]-BALL[1])
    idx=np.where(down)[0];
    # contiguous stance from the strike on, may begin before index 0
    st=list(range(0,stance+1))
    c0=np.mean([cp[i%K]+v*(i/K*T) for i in st])
    err=np.zeros(K);
    for i in st: err[i%K]=c0-v*(i/K*T)-cp[i%K]
    a0,a1=st[-1],st[0]+K
    for j in range(a0+1,a1):
        u=(j-a0)/(a1-a0);u=u*u*(3-2*u);err[j%K]=err[a0%K]*(1-u)+err[a1%K]*u
    za=za+err
    print(f,'period',T,'k',round(k,3),'stance',st[0]/K,st[-1]/K,'fix',abs(err).max().round(3),'clear',clear.round(3).tolist())
    # body
    H=ypr(W['hips']);C=ypr(W['chest']);H=np.unwrap(H,period=360,axis=0)
    def sym(a_,sgn): return (cyc(a_)+sgn*cyc(a_,True))/2
    hy=sym(h[:,1],1);hy=(hy-hy.mean())*scale
    hx=sym(h[:,0],-1)
    pel=np.stack([sym(H[:,0],-1)*twist,sym(H[:,1],1)-H[60:-30,1].mean(),sym(H[:,2],-1)*roll],1)
    ch=np.stack([sym(C[:,0],-1)*twist*.8,(sym(C[:,1],1)-C[60:-30,1].mean())*.5,sym(C[:,2],-1)*roll*.8],1)
    hx=soft(hx,2);hy=soft(hy,2)*bounce;pel=soft(pel,2);ch=soft(ch,2)
    x=relax(x,stance,ease);za=relax(za,stance,ease);th=relax(th,stance,ease);to=relax(to,stance,ease)
    ya=np.maximum(relax(ya,stance,ease),floor_(th,to)+np.where(down,0,keep*.6))
    # pelvis as high as the legs allow
    need=[]
    for j in range(K):
        R_=Ro.from_euler('YXZ',[pel[j,0],lean*.5+pel[j,1],-pel[j,2]],degrees=True).as_matrix()
        j0=R_@np.array([HIPJ[0],HIPJ[1],-.004])
        dx=x[j]-hx[j]-j0[0];dz=za[j]-j0[2];r=.988*LEG
        if clear[j]<.05: need.append(ya[j]+np.sqrt(r*r-dx*dx-dz*dz)-j0[1]-hy[j])
    print('pelvis ceiling',min(need).__round__(3),'rest .887 ->', 'legs at',(x.min().round(3),x.max().round(3)),'z',za.min().round(3),za.max().round(3))
    base=min(min(need),.887)-drop
    return dict(ankle=np.stack([x,ya,za],1),foot=np.stack([np.degrees(th),np.degrees(np.minimum(to,th) if False else to)],1),hip=np.stack([hx,hy+base-.887,0*hx],1),pelvis=pel,chest=ch)
D={'WALK':build('walk.json',1.,1.45,2,1.25,1.3,.012,18,1.5,1.15),'RUN':build('run.json',38/60,5.,10,.5,.45,.016,8,6.,1.1)}
o=['/// One stride of walking and running, 32 steps from the left heel strike. Made by tools/bake_gait.py from motion generated with','/// Ajian Motion (MIT licence), refitted to her legs so that a planted foot moves back at exactly the ground speed.','namespace bloodshot.sakura','']
for n_,d in D.items():
    v_=np.hstack([d[k_] for k_ in('ankle','foot','hip','pelvis','chest')])
    o.append('/// ankle x y z, foot and toe pitch, hips offset x y z, hips yaw pitch roll, chest yaw pitch roll')
    o.append(f"pub const {n_}_GAIT: [[f32; 14]; {K}] = ["+", ".join("["+", ".join(f"{q:.4f}" for q in r)+"]" for r in v_)+"]")
open('/tmp/bloodshot/src/examples/flagship/sakura/gait_data.blood','w').write('\n'.join(o)+'\n')
for n_,d in D.items(): print(n_,np.hstack([d['ankle'].round(3),d['foot'].round(0),d['hip'].round(3),d['pelvis'].round(0),d['chest'].round(0)]).round(3).tolist()[::3])
