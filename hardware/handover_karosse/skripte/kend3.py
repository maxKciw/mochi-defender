import numpy as np, trimesh, fast_simplification
from scipy import ndimage as ndi
from skimage import measure
W='/private/tmp/claude-501/s/200009344063/scratchpad/d90work/'
g=np.load(W+'d90_shell_grid.npy'); lo=g[:3]; shape=tuple(int(v) for v in g[3:6]); P=float(g[6])
ld=lambda f:np.unpackbits(np.load(W+f))[:np.prod(shape)].reshape(shape).astype(bool)
s5,s=ld('d90_shell_v5.npy'),ld('d90_shell_v6.npy')
X=lo[0]+(np.arange(shape[0])+.5)*P; Z=lo[2]+(np.arange(shape[2])+.5)*P
kz=lambda z:int(round((z-lo[2])/P)); k0=kz(10.5)
foot=ndi.binary_fill_holes(s5[:,:,kz(19):kz(40)].any(2)); ring=foot&~ndi.binary_erosion(foot,iterations=6)
low=s5[:,:,:kz(40)]; has=low.any(2); zi=np.where(has,low.argmax(2),kz(24.0))
sel=ring&(X<12.5)[:,None]; n0=s.sum()                      # Heckflaeche: Luecken unter Leuchten und Leiter schliessen
for i,j in zip(*np.where(sel)): s[i,j,k0:zi[i,j]+1]=True
print('Heck Luecken dazu mm3',round((s.sum()-n0)*P**3,1))
lab,n=ndi.label(s); print('Teile',n)
np.save(W+'d90_shell_v6.npy',np.packbits(s))
pad=ndi.gaussian_filter(np.pad(s,2).astype(np.float32),0.6)
v,fc,_,_=measure.marching_cubes(pad,0.5,spacing=(P,P,P)); v=v-2*P+lo
for tgt in (900000,860000,940000,800000,1000000):
    vs,fs=fast_simplification.simplify(v.astype(np.float32),fc[:,::-1].astype(np.int32),target_reduction=max(0,1-tgt/len(fc)))
    m=trimesh.Trimesh(vs,fs,process=True)
    if m.is_watertight: break
print('faces',len(m.faces),'dicht',m.is_watertight); m.export(W+'d90_shell_v6.stl')
