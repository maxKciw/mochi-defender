import numpy as np, trimesh, fast_simplification
from scipy import ndimage as ndi
from skimage import measure
W='/private/tmp/claude-501/s/200009344063/scratchpad/d90work/'
g=np.load(W+'d90_shell_grid.npy'); lo=g[:3]; shape=tuple(int(v) for v in g[3:6]); P=float(g[6]); YC=43.94
s=np.unpackbits(np.load(W+'d90_shell_v4.npy'))[:np.prod(shape)].reshape(shape).astype(bool)
X=lo[0]+(np.arange(shape[0])+.5)*P; Y=lo[1]+(np.arange(shape[1])+.5)*P; Z=lo[2]+(np.arange(shape[2])+.5)*P
ZT=10.5; k0=int(round((ZT-lo[2])/P)); k1=int(round((22.0-lo[2])/P)); before=s.sum()
for ys in (Y<YC-25, Y>YC+25):
    yi=np.where(ys)[0]; sub=s[:,yi,:]; anyz=sub.any(1); zmin=np.where(anyz.any(1),Z[anyz.argmax(1)],99)
    for i in np.where((zmin<19.5)&(X>54)&(X<141))[0]:
        prof=s[i,yi,k1]                      # Wandprofil knapp ueber dem Schweller (1,8 mm dick)
        s[i,yi[prof],k0:k1]=True
print('dazu cm3',(s.sum()-before)*P**3/1000)
lab,n=ndi.label(s); print('Teile',n)
np.save(W+'d90_shell_v5.npy',np.packbits(s))
pad=ndi.gaussian_filter(np.pad(s,2).astype(np.float32),0.6)
v,fc,_,_=measure.marching_cubes(pad,0.5,spacing=(P,P,P)); v=v-2*P+lo
for tgt in (900000,860000,940000,800000,1000000):
    vs,fs=fast_simplification.simplify(v.astype(np.float32),fc[:,::-1].astype(np.int32),target_reduction=max(0,1-tgt/len(fc)))
    m=trimesh.Trimesh(vs,fs,process=True)
    if m.is_watertight: break
print('faces',len(m.faces),'dicht',m.is_watertight,'z',m.bounds[:,2].round(2)); m.export(W+'d90_shell_v5.stl')
