import numpy as np, sys
from PIL import Image
W='/private/tmp/claude-501/s/200009344063/scratchpad/d90work/'; src=sys.argv[1]; out=sys.argv[2]
g=np.load(W+'d90_shell_grid.npy'); lo=g[:3]; shape=tuple(int(v) for v in g[3:6]); P=float(g[6])
s=np.unpackbits(np.load(W+src))[:np.prod(shape)].reshape(shape).astype(bool)
ix=lambda v,a:int(round((v-lo[a])/P))
x0,x1,z0,z1=ix(70,0),ix(150,0),ix(30,2),ix(88,2)
r=s[x0:x1,:,z0:z1]
def dep(a):  # Tiefe der ersten Flaeche von y=0 her
    d=np.argmax(a,axis=1).astype(float); d[~a.any(1)]=np.nan; return d
imgs=[]
for name,a in (('rechts',r),('links',r[:,::-1,:])):
    d=dep(a)*P; im=np.zeros(d.shape+(3,),np.uint8)
    v=np.clip(255-(d-0)*9,30,255); v[np.isnan(d)]=0
    im[...,0]=im[...,1]=im[...,2]=v; im[np.isnan(d)]=(255,0,0)
    im[(d>12)&~np.isnan(d)]=(255,160,0)      # Blick geht tief hinein = Loch in der Aussenhaut
    imgs.append(np.transpose(im,(1,0,2))[::-1])
Image.fromarray(np.vstack(imgs)).resize((imgs[0].shape[1]*3,imgs[0].shape[0]*6),Image.NEAREST).save(out)
