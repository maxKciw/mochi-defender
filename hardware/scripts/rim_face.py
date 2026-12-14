# extract one rim face from the source model, scale 1:24, voxelize -> solid face mesh
import sys, trimesh, numpy as np
from scipy import ndimage as ndi
from skimage import measure
s=trimesh.load(sys.argv[1],force='scene')
f=9741/24.0
xc,yc,zc=0.028,-0.055,0.494   # front right wheel (model units), outer side = +x
parts=[]
for node in s.graph.nodes_geometry:
    T,g=s.graph[node]; m=s.geometry[g].copy(); m.apply_transform(T)
    lo,hi=m.bounds; c=(lo+hi)/2
    if abs(c[0]-xc)>0.03 or abs(c[2]-zc)>0.048 or hi[1]>-0.005: continue
    rad=max(hi[1]-yc,yc-lo[1],hi[2]-zc,zc-lo[2])
    if rad>0.0345: continue          # tyre
    if hi[0]<xc-0.002: continue      # inboard parts (brakes etc.)
    if np.hypot(c[1]-yc,c[2]-zc)>0.008: continue   # off-axis parts (brake caliper)
    parts.append(m)
M=trimesh.util.concatenate(parts); M.apply_translation([-xc,-yc,-zc]); M.apply_scale(f)
print('rim parts',len(parts),'extents mm',M.extents.round(2),flush=True); sys.exit(0) if len(sys.argv)>3 else None
P=0.08; lo=M.bounds[0]-0.5; shape=np.ceil((M.bounds[1]+0.5-lo)/P).astype(int)
g=np.zeros(shape,bool)
for i in range(0,len(M.faces),5000):
    ff=M.faces[i:i+5000]; u,inv=np.unique(ff,return_inverse=True)
    v,_=trimesh.remesh.subdivide_to_size(M.vertices[u],inv.reshape(-1,3),max_edge=P*0.9,max_iter=12)
    k=np.floor((v-lo)/P).astype(int); g[k[:,0],k[:,1],k[:,2]]=True
g=ndi.binary_dilation(g,iterations=3)
lab,n=ndi.label(~g); solid=~(lab==lab[0,0,0])
# keep the outer 2.4 mm (x = axial, outer side = high x)
xs=lo[0]+(np.arange(shape[0])+.5)*P; xmax=xs[np.where(solid.any((1,2)))[0].max()]
solid[xs<xmax-3.4]=False
v,fc,_,_=measure.marching_cubes(np.pad(ndi.gaussian_filter(solid.astype(np.float32),0.7),2),0.5,spacing=(P,P,P))
v=v-2*P+lo
R=trimesh.Trimesh(v,fc[:,::-1]); comps=R.split(only_watertight=False); print('comps',[ (len(c.faces),c.extents.round(1).tolist()) for c in sorted(comps,key=lambda c:-len(c.faces))[:6]],flush=True); R=trimesh.util.concatenate([c for c in comps if len(c.faces)>200])
# axial -> z (face up), outer face at z=top
R.vertices=np.c_[R.vertices[:,1],R.vertices[:,2],R.vertices[:,0]-R.vertices[:,0].min()]
import fast_simplification
vs,fs=fast_simplification.simplify(R.vertices.astype(np.float32),R.faces.astype(np.int32),target_reduction=max(0,1-120000/len(R.faces)))
R=trimesh.Trimesh(vs,fs); trimesh.repair.fix_normals(R)
print('rim face extents',R.extents.round(2),'faces',len(R.faces))
R.export(sys.argv[2])
