from cyc import *
from scipy.spatial.transform import Rotation as Ro
rest=np.array(R['rest']);M=np.diag([-1.,1,1])
ix={n:i for i,n in enumerate(names)}
def fk(p,q):
    W={};O={}
    for i,id_ in enumerate(ids):
        pa=par[id_];loc=rest[id_]-(rest[pa] if pa>=0 else 0)
        if pa in O: W[id_]=W[pa]@q[:,i];O[id_]=O[pa]+(W[pa]@(loc))
        else: W[id_]=q[:,i];O[id_]=p
    return {n:M@W[ids[i]]@M for n,i in ix.items()},{n:O[ids[i]]*[-1,1,1] for n,i in ix.items()}
def ypr(m): # tilt(yaw,pitch,roll)= Ry(yaw) Rx(pitch) Rz(-roll)
    a=Ro.from_matrix(m).as_euler('YXZ',degrees=True);a[:,2]*=-1;return a
def get(f):
    p,q,d=load(f);W,O=fk(p,q);n=len(p);fps=(n-1)/d['duration'];return W,O,n,fps
if __name__=='__main__':
    W,O,n,fps=get('walk.json')
    o=rest[[ids[ix[k]] for k in('leftUpperLeg','leftLowerLeg','leftFoot','leftToes')]];print('leg',np.linalg.norm(o,axis=1).round(3),o.round(3).tolist())
    for f in('walk.json','run.json'):
        W,O,n,fps=get(f)
        a=O['leftFoot'];print(f,'ankle min',a[:,1].min().round(3),'x',a[:,0].mean().round(3))
        sp=np.gradient(a[:,2])*fps;st=sp<.5;e=np.where(st[1:]&~st[:-1])[0];print('strikes',e,'duty',st.mean().round(2),'T',np.diff(e).mean()/fps)
        for k in('hips','spine','chest','neck','head'):
            v=np.unwrap(ypr(W[k]),period=360,axis=0)[60:-30];print(k,'mean',v.mean(0).round(1),'amp',((v.max(0)-v.min(0))/2).round(1))
        h=O['hips'];print('hip y',h[:,1].min().round(3),h[:,1].max().round(3),'sway',h[60:-30,0].min().round(3),h[60:-30,0].max().round(3))
        m=int(round(np.diff(e).mean()));s=e[2]
        v=h[-1,2]/6
        for t in range(0,m,3):
            i=s+t;fp=ypr(W['leftFoot'])[i];tp=ypr(W['leftToes'])[i]
            print(t/m.__float__().__round__(2) if 0 else round(t/m,2),'ankle',(a[i]-h[i]*[0,0,1]).round(3),'foot',fp.round(0),'toe',tp.round(0),'hip',h[i,1].round(3),'hipyaw',ypr(W['hips'])[i].round(0))
