import numpy as np, trimesh
from scipy import ndimage as ndi
from skimage import measure
W='/private/tmp/claude-501/s/200009344063/scratchpad/d90work/'
g=np.load(W+'d90_shell_grid.npy'); lo=g[:3]; shape=tuple(int(v) for v in g[3:6]); P=float(g[6]); YC=43.94
shell=np.unpackbits(np.load(W+'d90_shell_v3.npy'))[:np.prod(shape)].reshape(shape).astype(bool)
X=lo[0]+(np.arange(shape[0])+.5)*P; Y=lo[1]+(np.arange(shape[1])+.5)*P; XXy,YYx=np.meshgrid(X,Y,indexing='ij')
def sl(v,ax): return int(np.clip(round((v-lo[ax])/P),0,shape[ax]))
def zcyl(xc,yc,r,z0,z1,val):
    d=(XXy-xc)**2+(YYx-yc)**2<=r*r
    shell[:,:,sl(z0,2):sl(z1,2)]=np.where(d[:,:,None],val,shell[:,:,sl(z0,2):sl(z1,2)])
def mag_block(x0,x1,y0,y1,z0,z1,mags,r=2.2,h=2.3):
    shell[sl(x0,0):sl(x1,0),sl(y0,1):sl(y1,1),sl(z0,2):sl(z1,2)]=True
    for xm,ym in mags: zcyl(xm,ym,r,z0-1.5,z0+h,False)
for y0,y1,ym in ((7.5,21.5,14.9),(2*YC-21.5,2*YC-7.5,2*YC-14.9)): mag_block(8.0,21.5,y0,y1,41.8,48.3,[(12.0,ym),(18.0,ym)])
lab,n=ndi.label(shell); sizes=ndi.sum(shell,lab,range(1,n+1)); shell=lab==(1+int(np.argmax(sizes))); print('Teile',n)
np.save(W+'d90_shell_v4.npy',np.packbits(shell))
pad=ndi.gaussian_filter(np.pad(shell,2).astype(np.float32),0.6)
v,fc,_,_=measure.marching_cubes(pad,0.5,spacing=(P,P,P)); v=v-2*P+lo
import fast_simplification
for tgt in (900000,860000,940000,800000,1000000):
    vs,fs=fast_simplification.simplify(v.astype(np.float32),fc[:,::-1].astype(np.int32),target_reduction=max(0,1-tgt/len(fc)))
    m=trimesh.Trimesh(vs,fs,process=True)
    if m.is_watertight: break
print('faces',len(m.faces),'dicht',m.is_watertight); m.export(W+'d90_shell_v4.stl')
