import numpy as np, trimesh, fast_simplification
from scipy import ndimage as ndi
from skimage import measure
W='/private/tmp/claude-501/s/200009344063/scratchpad/d90work/'
g=np.load(W+'d90_shell_grid.npy'); lo=g[:3]; shape=tuple(int(v) for v in g[3:6]); P=float(g[6]); YC=43.94
s=np.unpackbits(np.load(W+'d90_shell_v5.npy'))[:np.prod(shape)].reshape(shape).astype(bool)
X=lo[0]+(np.arange(shape[0])+.5)*P; Z=lo[2]+(np.arange(shape[2])+.5)*P
kz=lambda z:int(round((z-lo[2])/P)); k0=kz(10.5); before=s.sum()
foot=ndi.binary_fill_holes(s[:,:,kz(19):kz(40)].any(2))            # Umriss der unteren Karosse von oben
ring=foot&~ndi.binary_erosion(foot,iterations=6)                    # 1,8 mm Aussenhaut
low=s[:,:,:kz(40)]; has=low.any(2); zi=low.argmax(2)                # unterster gefuellter Voxel je Saeule
for name,xs,zlim in (('Heck',X<19.5,24.5),('Front',X>187.0,27.0)):
    sel=ring&has&xs[:,None]&(Z[zi]<zlim); n0=s.sum()
    for i,j in zip(*np.where(sel)): s[i,j,k0:zi[i,j]+1]=True
    print(name,'Saeulen',sel.sum(),'dazu cm3',round((s.sum()-n0)*P**3/1000,2))
lab,n=ndi.label(s); sizes=ndi.sum(s,lab,range(1,n+1)); print('Teile',n,'lose mm3',round((sizes.sum()-sizes.max())*P**3,1)); s=lab==(1+int(np.argmax(sizes)))
np.save(W+'d90_shell_v6.npy',np.packbits(s))
pad=ndi.gaussian_filter(np.pad(s,2).astype(np.float32),0.6)
v,fc,_,_=measure.marching_cubes(pad,0.5,spacing=(P,P,P)); v=v-2*P+lo
for tgt in (900000,860000,940000,800000,1000000):
    vs,fs=fast_simplification.simplify(v.astype(np.float32),fc[:,::-1].astype(np.int32),target_reduction=max(0,1-tgt/len(fc)))
    m=trimesh.Trimesh(vs,fs,process=True)
    if m.is_watertight: break
print('faces',len(m.faces),'dicht',m.is_watertight); m.export(W+'d90_shell_v6.stl')
