import json,glob,sys
import numpy as np
R=json.load(open(glob.glob('x/**/rig.json',recursive=True)[0]))
names=R['names'];par=[p for p in R['parent']]
ids=R['ids']
def qm(q):
    x,y,z,w=np.moveaxis(q,-1,0);return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def load(f):
    d=json.load(open(f));P=np.array(d['poses']);return P[:,:3],qm(P[:,3:].reshape(len(P),51,4)),d
if __name__=='__main__':
    print(len(names),list(names)[:60] if isinstance(names,list) else list(names.items())[:60])
    rest=np.array(R['rest']);print(rest.shape);print(ids)
    for f in('walk.json','run.json'):
        p,q,d=load(f);print(f,p[::60].round(3).tolist(),d['stride'])
