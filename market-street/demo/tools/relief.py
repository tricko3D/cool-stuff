# Heights for the traced relief: R wood grain, G plaster with chips and cracks, B bark ridges. White is the surface, black the deepest point.
import numpy as np
from PIL import Image
from scipy import ndimage as nd
N=1024; r=np.random.default_rng(5)
def noise(fx,fy,s):
    g=np.random.default_rng(s).random((fy,fx)); return nd.zoom(np.pad(g,3,mode='wrap'),(N/fy,N/fx),order=3,mode='grid-wrap',grid_mode=True)[int(3*N/fy):int(3*N/fy)+N,int(3*N/fx):int(3*N/fx)+N]
A=lambda f:np.asarray(Image.open('public/tex/'+f).convert('L').resize((N,N)),float)/255
S=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
blur=lambda x,s:nd.gaussian_filter(x,s,mode='wrap')
w=blur(A('wood_a.webp'),(1.2,3)); m=blur(w,(40,60)); wood=np.clip(1-S((m-w)/m,.03,.22)*.9-.25*(1-S(blur(w,(5,20)),.72,.9)),0,1)
n=noise(7,7,1)*.6+noise(17,17,2)*.28+noise(41,41,3)*.12; t=np.quantile(n,.06); chip=1-S(n,t-.012,t+.012)
pa=A('mineral_a.webp'); crack=S(blur(pa,8)-blur(pa,.8),.10,.22); pl=1-np.maximum(chip*(.72+.25*noise(60,60,4)),crack*.8)-.06*noise(12,12,6)
# bark: long plates, parted by fissures
K=90; P=r.random((K,2)); y,x=np.mgrid[0:N,0:N]/N; x=x+.035*(noise(6,9,7)-.5)+.012*(noise(20,30,8)-.5)
d1=np.full((N,N),9.);d2=d1.copy()
for p in P:
    dx=np.abs(x-p[0]);dx=np.minimum(dx,1-dx);dy=np.abs(y-p[1]);dy=np.minimum(dy,1-dy);d=np.hypot(dx*3.2,dy);d2=np.where(d<d1,d1,np.minimum(d2,d));d1=np.minimum(d1,d)
bark=S(d2-d1,.004,.06)*(.8+.2*noise(50,12,9))
Image.fromarray((np.dstack([wood,np.clip(pl,0,1),bark])*255).astype('uint8')).save('public/tex/relief.webp',quality=90)
Image.fromarray((np.hstack([wood,pl,bark])*255).clip(0,255).astype('uint8')).resize((1500,500)).save('/tmp/c.png')
