import sys, numpy as np, pickle, trimesh, time
from scipy import ndimage as ndi
t0=time.time()
V,F,SV,SF=pickle.load(open(sys.argv[1],'rb'))
P=0.25  # voxel mm
def surf_vox(V,F,origin,shape):
    g=np.zeros(shape,bool)
    for i in range(0,len(F),4000):
        ff=F[i:i+4000]; u,inv=np.unique(ff,return_inverse=True)
        v,f=trimesh.remesh.subdivide_to_size(V[u],inv.reshape(-1,3),max_edge=P*0.6,max_iter=14)
        idx=np.floor((v-origin)/P).astype(np.int32)
        g[idx[:,0],idx[:,1],idx[:,2]]=True
    return g
lo=V.min(0)-2; hi=V.max(0)+2
shape=tuple(np.ceil((hi-lo)/P).astype(int)); print('grid',shape)
surf=surf_vox(V,F,lo,shape); print('surf voxels',surf.sum(),round(time.time()-t0))
surf=ndi.binary_dilation(surf,iterations=1)
lab,n=ndi.label(~surf); ext=lab==lab[0,0,0]
solid=~ext; del lab
print('solid voxels',solid.sum(), 'vol cm3', solid.sum()*P**3/1000, round(time.time()-t0))
np.save(sys.argv[2],np.packbits(solid)); pickle.dump((lo,shape,P),open(sys.argv[3],'wb'))
