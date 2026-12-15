import sys, math, numpy as np, trimesh, fast_simplification
from scipy import ndimage as ndi
from skimage import measure
sys.path.insert(0,'parts'); import generate as g, assemble as a
W='/private/tmp/claude-501/s/200009344063/scratchpad/d90work/'
gr=np.load(W+'d90_shell_grid.npy'); lo=gr[:3]; shape=tuple(int(v) for v in gr[3:6]); P=float(gr[6])
ld=lambda f:np.unpackbits(np.load(W+f))[:np.prod(shape)].reshape(shape).astype(bool)
s5,s=ld('d90_shell_v5.npy'),ld('d90_shell_v6.npy'); added=s&~s5
front=a.build()['reifen'][0] ^ g.box(140,230,-50,150,-10,60)
sw=np.zeros(shape,bool)
for deg in range(-30,31,2):                       # 28 Grad Einschlag plus 2 Grad Reserve
    for left in (False,True):
        py=(2*g.YC-g.PIVOT_Y) if left else g.PIVOT_Y
        w=front ^ (g.box(0,300,g.YC,200,-10,60) if left else g.box(0,300,-100,g.YC,-10,60))
        t=g.to_trimesh(w.translate([-g.PIVOT_X,-py,0]).rotate([0,0,deg]).translate([g.PIVOT_X,py,0]))
        p,_=trimesh.sample.sample_surface(t,int(t.area*60),seed=1); ij=np.floor((p-lo)/P).astype(int)
        ok=((ij>=0)&(ij<np.array(shape))).all(1); ij=ij[ok]; sw[ij[:,0],ij[:,1],ij[:,2]]=True
x0=int((180-lo[0])/P); sub=ndi.binary_dilation(sw[x0:],iterations=5)       # 1,5 mm Luft
for k in range(sub.shape[2]): sub[:,:,k]=ndi.binary_fill_holes(sub[:,:,k])
cut=added[x0:]&sub; s[x0:][cut]=False; print('fuer die Reifen weggenommen mm3',round(cut.sum()*P**3,1))
lab,n=ndi.label(s); sizes=ndi.sum(s,lab,range(1,n+1)); print('Teile',n,'lose mm3',round((sizes.sum()-sizes.max())*P**3,1)); s=lab==(1+int(np.argmax(sizes)))
np.save(W+'d90_shell_v6.npy',np.packbits(s))
pad=ndi.gaussian_filter(np.pad(s,2).astype(np.float32),0.6)
v,fc,_,_=measure.marching_cubes(pad,0.5,spacing=(P,P,P)); v=v-2*P+lo
for tgt in (900000,860000,940000,800000,1000000):
    vs,fs=fast_simplification.simplify(v.astype(np.float32),fc[:,::-1].astype(np.int32),target_reduction=max(0,1-tgt/len(fc)))
    m=trimesh.Trimesh(vs,fs,process=True)
    if m.is_watertight: break
print('faces',len(m.faces),'dicht',m.is_watertight); m.export(W+'d90_shell_v6.stl')
