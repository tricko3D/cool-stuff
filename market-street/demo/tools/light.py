# Bakes sky and bounced sunlight into a 3D grid (mean colour + direction) with Embree.
import numpy as np, sys, json
from multiprocessing import Pool
from PIL import Image
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
P=np.fromfile('/tmp/all_pos.f32',np.float32).reshape(-1,3);I=np.fromfile('/tmp/all_idx.u32',np.uint32).reshape(-1,3).astype(np.int32);C=np.fromfile('/tmp/all_col.f32',np.float32).reshape(-1,3)
TC=C[I].mean(1);e1=P[I[:,1]]-P[I[:,0]];e2=P[I[:,2]]-P[I[:,0]];N=np.cross(e1,e2);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
LO=np.array([-19,-.25,-42.],np.float32);ST=np.array([.5,.5,.5],np.float32);DIM=(95,20,187)
SUN=np.array([.28,.76,.60]);SUN=(SUN/np.linalg.norm(SUN)).astype(np.float32);SE=np.array([1,.87,.68])*8/np.pi
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
SKY=np.stack([lin(np.array(Image.open(f'/tmp/sky{i}.png').convert('RGB').resize((64,64),3))/255.) for i in range(4)])
def sky(d):
    o=np.zeros((len(d),3));t=np.maximum(np.maximum(abs(d[:,0]),abs(d[:,2])),1e-6);up=d[:,1]>t
    o[up]=np.array([.20,.36,.66])
    f=np.select([-d[:,2]>=t,-d[:,0]>=t,d[:,2]>=t],[0,1,2],3);F=np.array([[0,0,-1],[-1,0,0],[0,0,1],[1,0,0]]);R=np.array([[1,0,0],[0,0,-1],[-1,0,0],[0,0,1]])
    u=(d*R[f]).sum(1)/t;v=d[:,1]/t;x=np.clip((u*.5+.5)*64,0,63).astype(int);y=np.clip((.5-v*.5)*64,0,63).astype(int);s=SKY[f,y,x];o[~up]=s[~up];return o*1.25
def work(zr):
    sc=rs.EmbreeScene();TriangleMesh(sc,P,I);rng=np.random.default_rng(zr[0]);n=56;out=[]
    for z in range(*zr):
        g=np.stack(np.meshgrid(np.arange(DIM[0]),np.arange(DIM[1]),indexing='ij'),-1).reshape(-1,2);o=LO+ST*np.stack([g[:,0],g[:,1],np.full(len(g),z)],1).astype(np.float32)
        k=np.arange(n)+.5;ph=k*2.399963;y=1-2*k/n;r=np.sqrt(1-y*y);a=rng.random(len(g))[:,None]*6.283
        d=np.stack([r*np.cos(ph+a),np.broadcast_to(y,(len(g),n)),r*np.sin(ph+a)],-1).reshape(-1,3).astype(np.float32);O=np.repeat(o,n,0).astype(np.float32)
        q=sc.run(O,d,output=1);h=q['primID'];t=q['tfar'];hit=h>=0;L=sky(d);hh=h[hit];nn=N[hh];back=(nn*d[hit]).sum(1)>0;nn=np.where(back[:,None],-nn,nn)
        p=O[hit]+d[hit]*t[hit][:,None]+nn*.01;sh=sc.run(p.astype(np.float32),np.broadcast_to(SUN,p.shape).astype(np.float32).copy())<0
        c=TC[hh];lit=np.clip((nn*SUN).sum(1),0,1)*sh;L[hit]=np.where(c<0,-c,np.maximum(c,0)*(lit[:,None]*SE+np.array([.20,.24,.30])))
        bk=np.zeros(len(O));bk[hit]=back&(t[hit]<2);bk=bk.reshape(-1,n).mean(1)
        L=L.reshape(-1,n,3);D=d.reshape(-1,n,3);w=np.array([.2126,.7152,.0722]);a0=L.mean(1);l=(L*w).sum(-1);a1=2*(l[...,None]*D).mean(1)/np.maximum((a0*w).sum(1),1e-4)[:,None]
        out.append(np.concatenate([a0,a1,(1-hit.reshape(-1,n).mean(1))[:,None],bk[:,None]],1).reshape(DIM[0],DIM[1],8))
    return np.stack(out,2)
if __name__=='__main__':
    z=np.linspace(0,DIM[2],25).astype(int)
    with Pool(4) as p:V=np.concatenate(p.map(work,[(a,b) for a,b in zip(z,z[1:])],1),2)
    bad=V[...,7]>.22;print('inside',bad.mean(),'mean',V[...,:3].mean((0,1,2)))
    W=(~bad).astype(float);A=V[...,:7]*W[...,None]
    for _ in range(4):
        S=np.zeros_like(A);w=np.zeros_like(W)
        for ax in range(3):
            for s in(1,-1):S+=np.roll(A,s,ax);w+=np.roll(W,s,ax)
        f=(W==0)&(w>0);A[f]=S[f]/w[f][:,None];W[f]=1
    o=np.zeros(A.shape[:3]+(8,),np.uint8);o[...,:3]=np.clip(np.sqrt(A[...,:3]/4)*255,0,255);o[...,3]=A[...,6]*255;o[...,4:7]=np.clip(A[...,3:6]*.25+.5,0,1)*255
    o=o.transpose(2,1,0,3);open('data/light.bin','wb').write(o[...,:4].tobytes()+o[...,4:].tobytes());json.dump(dict(lo=LO.tolist(),step=.5,dim=DIM),open('public/light.json','w'))
