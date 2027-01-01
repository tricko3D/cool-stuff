# ink.py render.png aov_body_dir aov_coat_dir out.png : draws contour and panel lines from Bloodshot geometry passes
import sys,glob,numpy as np,OpenEXR
from PIL import Image
def load(d,n): 
    c=OpenEXR.File(glob.glob(f'{d}/*_{n}.exr')[0]).channels(); return next(iter(c.values())).pixels.astype(np.float32)
def sh(a,dx,dy): return np.roll(np.roll(a,dx,1),dy,0)
def grow(m,r):
    o=m.copy()
    for dx in range(-r,r+1):
        for dy in range(-r,r+1):
            if 0<dx*dx+dy*dy<=r*r+.5: o=np.maximum(o,sh(m,dx,dy))
    return o
def lines(d,crease=True):
    z=load(d,'depth')[...,0]; n=load(d,'normal')[...,:3]; i=load(d,'id')[...,:3]
    zj=np.zeros_like(z); nj=np.zeros_like(z); ij=np.zeros_like(z)
    for dx,dy in((1,0),(0,1),(1,1),(1,-1)):
        zj=np.maximum(zj,np.abs(z-sh(z,dx,dy))); nj=np.maximum(nj,1-(n*sh(n,dx,dy)).sum(-1)); ij=np.maximum(ij,np.abs(i-sh(i,dx,dy)).max(-1))
    b=np.abs(i-i[3,3]).max(-1)<1e-3; w=1-b.astype(np.float32); near=grow(w,2)
    return zj*near,nj*w,ij*near,w
im=Image.open(sys.argv[1]).convert('RGB'); a=np.asarray(im).astype(np.float32)/255
zj,nj,ij,wb=lines(sys.argv[2])
k=max(1,round(zj.shape[1]/1920))
outer=grow((zj>.055).astype(np.float32),k); part=(ij>.02).astype(np.float32); crease=np.clip((nj-.22)/.35,0,1)
ink=np.maximum(outer*.95,np.maximum(part*.8,crease*.7))
ink[:2]=ink[-2:]=0; ink[:,:2]=ink[:,-2:]=0
cov=np.zeros_like(ink)
if sys.argv[3]!='-':
    zc,nc,ic,wc=lines(sys.argv[3]); coat=grow((zc>.03).astype(np.float32),k-1 if k>1 else 1)*(outer<.5); cov=coat*.75
def fit(m): return np.asarray(Image.fromarray((np.clip(m,0,1)*255).astype(np.uint8)).resize(im.size,1)).astype(np.float32)[...,None]/255
c=fit(cov); a=a*(1-c)+np.array([.42,.48,.58])*c
m=fit(ink); a=a*(1-m)+np.array([.16,.09,.10])*m
Image.fromarray((a*255).round().astype(np.uint8)).save(sys.argv[4])
