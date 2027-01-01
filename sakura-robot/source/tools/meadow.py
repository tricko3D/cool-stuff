# Draws one still over a small sky and meadow: meadow.py <paint dir> <coat dir> <out.png> <height>, passes made with --at f0
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, anime
from PIL import Image
from scipy.ndimage import gaussian_filter
paint,coat,out,tall=sys.argv[1:4]+[int(sys.argv[4])]
t='f0';h,w=anime.load(paint,t,'depth').shape[:2]
y,x=np.mgrid[0:h,0:w].astype(np.float32);x=(x-w/2)/h;y=y/h
c=lambda s:np.array([int(s[k:k+2],16)/255 for k in(0,2,4)])
ease=lambda a,b,v:(lambda q:q*q*(3-2*q))(np.clip((v-a)/(b-a),0,1))[...,None]
mix=lambda a,b,m:a*(1-m)+b*m
aa=1.2/tall
over=lambda d:np.clip(.5-d/aa,0,1)[...,None]
bg=mix(c('8fc9ee'),c('e9f4f3'),ease(0,.84,y))
def cloud(cx,base,s,puffs):
    d=np.full_like(x,9.)
    for px,py,r in puffs: d=np.minimum(d,np.hypot(x-cx-px*s,y-base+py*s)-r*s)
    d=np.maximum(d,y-base)
    sh=np.full_like(x,9.)
    for px,py,r in puffs: sh=np.minimum(sh,np.hypot(x-cx-px*s+.10*s,y-base+py*s+.24*s)-r*s*.98)
    return over(d),over(sh)
for cx,b,s,p in((-.33,.60,.105,[(-1.3,.1,.45),(-.6,.45,.7),(.2,.75,.85),(1.,.35,.65),(1.6,.08,.4)]),(.30,.42,.12,[(-1.2,.1,.4),(-.5,.45,.65),(.35,.6,.8),(1.15,.2,.55)]),(-.30,.17,.055,[(-1.1,.1,.4),(-.3,.4,.65),(.5,.25,.55),(1.2,.05,.35)]),(.36,.73,.07,[(-1.2,.1,.4),(-.4,.5,.7),(.5,.4,.7),(1.3,.05,.4)])):
    a,l=cloud(cx,b,s,p);bg=mix(bg,mix(c('d3e4f3'),c('fdfbf8'),l),a)
far=.815-.035*np.sin(x*5.2+1.1)-.012*np.sin(x*13);bg=mix(bg,c('a9d6b4'),over(far-y))
near=.862+.018*np.sin(x*4.1-.6);bg=mix(bg,mix(c('a6d98b'),c('83c47b'),ease(.85,1.0,y)),over(near-y))
rng=np.random.default_rng(5)
for _ in range(46):
    fy=rng.uniform(.885,.995);fx=rng.uniform(-.42,.42);r=.0022+.0045*(fy-.86)/.14
    col=c(['fffaf4','ffd0de','fff0b0'][rng.integers(3)])
    for k in range(5):
        q=2*np.pi*k/5;bg=mix(bg,col,over(np.hypot(x-fx-r*np.cos(q),(y-fy-.6*r*np.sin(q))/.7)-r*.62))
    bg=mix(bg,c('f2b64f'),over(np.hypot(x-fx,(y-fy)/.7)-r*.45))
anime.BACK=bg;anime.FLOOR=bg*c('a3bcc0')
p=anime.draw(paint,coat,t);im=Image.fromarray((np.clip(p,0,1)*255+.5).astype(np.uint8))
im.resize((round(w*tall/h),tall),Image.LANCZOS).save(out)
