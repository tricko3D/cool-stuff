import json,numpy as np
from PIL import Image
T=json.load(open('/tmp/tufts.json'));S=512;A=np.zeros((3*S,4*S,4))
sun=np.array([.28,.76,.6]);sun/=np.linalg.norm(sun);R=.2
for t,parts in enumerate(T):
  for v,(ax,ay,ad) in enumerate([(0,2,1),(0,1,2),(2,1,0)]):
    im=np.zeros((S,S,4));zb=np.full((S,S),-9.)
    for g in parts:
      P=np.array(g['pos']).reshape(-1,3);C=np.array(g['col']).reshape(-1,3) if g['col'] else np.ones_like(P)
      for a,b,c in np.array(g['idx']).reshape(-1,3):
        q=P[[a,b,c]];x=(q[:,ax]/R*.5+.5)*S;y=(.5-q[:,ay]/R*.5)*S if ay!=2 else (q[:,ay]/R*.5+.5)*S
        x0,x1,y0,y1=int(max(0,x.min())),int(min(S-1,x.max()+1)),int(max(0,y.min())),int(min(S-1,y.max()+1))
        X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);D=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(D)<1e-6:continue
        w0=((y[1]-y[2])*(X-x[2])+(x[2]-x[1])*(Y-y[2]))/D;w1=((y[2]-y[0])*(X-x[2])+(x[0]-x[2])*(Y-y[2]))/D;w2=1-w0-w1
        z=w0*q[0,ad]+w1*q[1,ad]+w2*q[2,ad];m=(w0>=0)&(w1>=0)&(w2>=0)&(z>zb[y0:y1+1,x0:x1+1])
        n=np.cross(q[1]-q[0],q[2]-q[0]);n/=np.linalg.norm(n)+1e-9;sh=.78+.22*abs(n@sun)
        col=(w0[...,None]*C[a]+w1[...,None]*C[b]+w2[...,None]*C[c])*sh*(np.clip(.72+z/.14*.28,.5,1))[...,None]
        im[y0:y1+1,x0:x1+1][m]=np.concatenate([col,np.ones(col.shape[:2]+(1,))],-1)[m];zb[y0:y1+1,x0:x1+1][m]=z[m]
    # Bleed colour into the empty pixels so edges stay pink.
    f=im.copy()
    for _ in range(24):
      s=sum(np.roll(f,d,a) for a in(0,1) for d in(1,-1));e=(f[...,3]==0)&(s[...,3]>0);f[e]=s[e]/s[e][:,3:4]
    f[...,3]=im[...,3];A[v*S:v*S+S,t*S:t*S+S]=f
rgb=np.where(A[...,:3]<=.0031308,A[...,:3]*12.92,1.055*np.clip(A[...,:3],1e-6,1)**(1/2.4)-.055)
o=np.dstack([rgb,A[...,3]]);Image.fromarray((np.clip(o,0,1)*255).astype('uint8')).resize((1024,768),3).save('public/tex/blossom.webp',quality=90,exact=True)
print(A[...,3].mean(),A[A[...,3]>0][:,:3].mean(0))
