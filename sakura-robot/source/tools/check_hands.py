# check_hands.py <target/sakura_game>: how far hands and forearms stay from the gun in every clip, in mm. Below about -3 they go through it.
# A hand on its grip reads 0 to 3.
import json,sys,numpy as np
s=sys.argv[1] if len(sys.argv)>1 else 'target/sakura_game';J=json.load(open(s+'.json'));B=np.memmap(s+'.bin','<f4','r');NJ=len(J['joints']);N=[j['name'] for j in J['joints']];AT=np.array([j['at'] for j in J['joints']])
def box(x,y,z,hx,hy,hz,r):
    a=np.abs(np.stack([x,y,z],-1))-np.array([hx,hy,hz])+r;return np.linalg.norm(np.maximum(a,0),axis=-1)+np.minimum(a.max(-1),0)-r
def gap(q,mag=True,guard=True):
    x,y,z=(q*1000).T;u=(x-16)*.25+(y+98)*.968;v=(x-16)*.968-(y+98)*.25
    d=box(v,u,z,23,56,16,11);d=np.minimum(d,box(x-60,y+21,z,62,21,18,4));d=np.minimum(d,box(x-94,y+64,z,34,20,6,3)) if guard else d;d=np.minimum(d,box(x-162,y+57,z,38,38,19.5,4))
    if mag:d=np.minimum(d,box(x-170,y+156,z,44,66,13,4))
    w=np.abs(z);sh=np.maximum(np.maximum(y-39,-27-y),np.maximum(w-23,np.maximum((w-y-38)*.707,.909*w+.417*y-27.8)));d=np.minimum(d,np.maximum(sh,np.abs(x-188)-188))
    d=np.minimum(d,box(x-394,y,z,20,11,11,8))
    return np.minimum(d,box(x+75,y,z,62,20,17,6))
def samples(side):
    """points on the hand with a radius in mm, as (joint, rest point, r)"""
    o=[];idx=lambda n:N.index(side+n)
    for f in('Index','Middle','Ring','Little'):
        a,b,c=(idx(f+k) for k in('Proximal','Intermediate','Distal'));tip=AT[c]+(AT[c]-AT[b])*.9
        for j,p,q in((a,AT[a],AT[b]),(b,AT[b],AT[c]),(c,AT[c],tip)):
            for t in(0,.33,.66,1):o.append((j,p+(q-p)*t,7.5))
        w=AT[idx('Hand')]
        for t in(.45,.7,.9):o.append((idx('Hand'),w+(AT[a]-w)*t,10))
    a,b,c=(idx('Thumb'+k) for k in('Metacarpal','Proximal','Distal'));tip=AT[c]+(AT[c]-AT[b])*.9
    for j,p,q in((a,AT[a],AT[b]),(b,AT[b],AT[c]),(c,AT[c],tip)):
        for t in(0,.5,1):o.append((j,p+(q-p)*t,8))
    for t in(.35,.6,.85,1):o.append((idx('LowerArm'),AT[idx('LowerArm')]+(AT[idx('Hand')]-AT[idx('LowerArm')])*t,30 if t<1 else 24))
    return np.array([x[0] for x in o]),np.array([x[1] for x in o]),np.array([x[2] for x in o])
SIDE={s:samples(s) for s in('left','right')}
def clip(name):
    c=[c for c in J['clips'] if c['name']==name][0];k=c['frames'];return np.array(B[c['start']//4:c['start']//4+k*(NJ+2)*12]).reshape(k,NJ+2,4,3)
def depth(a,side):
    j,p,r=SIDE[side];h=N.index('rightHand');out=[]
    for f in range(len(a)):
        P=np.einsum('ni,nij->nj',p-AT[j],a[f,j,1:])+a[f,j,0]
        G=a[f,NJ,1:]@a[f,h,1:];O=a[f,NJ,0]@a[f,h,1:]+a[f,h,0]
        m=np.abs(a[f,NJ+1,0]).max()<1e-3
        Q=(P-O)@G.T;g=gap(Q,m)-r
        if side=='right':i=np.array(['Index' in N[q] for q in j]);g[i]=gap(Q[i],m,False)-r[i]  # the trigger finger may go through the guard
        out.append(g)
    return np.array(out)
def wrist(a,side):
    """degrees between forearm and hand, per frame; keep it under about 80"""
    l,h=(N.index(side+n) for n in('LowerArm','Hand'));d=a[:,h,0]-a[:,l,0];d/=np.linalg.norm(d,axis=1)[:,None]
    return np.degrees(np.arccos(np.clip(-(d*a[:,h,2]).sum(1),-1,1)))
if __name__=='__main__':
    for c in J['clips']:
        a=clip(c['name']);l=[c['name'],len(a)]
        for s in('left','right'):
            d=depth(a,s).min(1);l+=[s,'start %.0f'%d[0],'worst %.0f at %d'%(d.min(),d.argmin()),'wrist %.0f'%wrist(a,s).max()]
        print(*l)
