
import sys,glob,numpy as np,OpenEXR
from PIL import Image
from scipy import ndimage as nd
i=next(iter(OpenEXR.File(glob.glob(sys.argv[1]+'/*_id.exr')[0]).channels().values())).pixels.astype(np.float32)[...,:3]
m=(np.abs(i-i[3,3]).max(-1)>1e-3)
m=np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize((1344,756),1))>127
r=np.asarray(Image.open('/mnt/project-files/sakura-robot/references/02_full_body_turnaround_4_views.jpg').convert('RGB')).astype(int)
bg=np.median(r[5:30],(0,1)); d=np.abs(r-bg).max(-1)>26; d[716:722]&=nd.binary_opening(d,np.ones((9,1)))[716:722]
s=nd.binary_fill_holes(nd.binary_closing(d,iterations=2)); s=nd.binary_opening(s,iterations=2)
o=np.zeros(r.shape,np.uint8)+255; o[s&m]=(205,205,205); o[s&~m]=(230,60,60); o[m&~s]=(50,90,230); Image.fromarray(o).save(sys.argv[2])
for n,a,b in(('front',30,320),('3/4',380,660),('side',760,930),('back',1030,1320)):
    S,M=s[:,a:b],m[:,a:b]; print(n,'overlap %.1f%%'%(100*(S&M).sum()/(S|M).sum()),'sheet-only',(S&~M).sum(),'model-only',(M&~S).sum())
