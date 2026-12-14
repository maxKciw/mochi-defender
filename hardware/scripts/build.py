import sys, numpy as np, pickle, time
from scipy import ndimage as ndi
t0=time.time()
D=sys.argv[1]
lo,shape,P=pickle.load(open(D+'/grid.pkl','rb'))
def ld(f): return np.unpackbits(np.load(f))[:np.prod(shape)].reshape(shape).astype(bool)
sol=ld(D+'/solid.npy'); F=ld(D+'/filled_r6.npy')
X=lo[0]+(np.arange(shape[0])+.5)*P; Y=lo[1]+(np.arange(shape[1])+.5)*P; Z=lo[2]+(np.arange(shape[2])+.5)*P
ix=lambda v:int(round((v-lo[0])/P)); iy=lambda v:int(round((v-lo[1])/P)); iz=lambda v:int(round((v-lo[2])/P))
YCUT=-28.0
S=F.copy(); S[:, :iy(YCUT), :]=False
E=~S
st=np.zeros((3,3,3),bool); st[:,0:2,:]=True   # offsets with dy<=0 -> exterior at/above
st=st & ndi.generate_binary_structure(3,2)
wall=S & ndi.binary_dilation(E,structure=st,iterations=8)   # ~2 mm
shell=wall & (sol | ndi.binary_erosion(F,iterations=6))
del E, wall
print('shell vox',shell.sum(),round(time.time()-t0),flush=True)
CX=-23.5
def cyl_mask(axis, c1, c2, r):
    # boolean 2D mask perpendicular to axis
    if axis=='y': A,B=np.meshgrid(X,Z,indexing='ij')
    elif axis=='z': A,B=np.meshgrid(X,Y,indexing='ij')
    return (A-c1)**2+(B-c2)**2<=r*r
feats=[]
# roof magnet pockets (4x  D4x2 mm magnets)
for px in (CX-24,CX+24):
    for pz in (62,140):
        col=S[ix(px),:,iz(pz)]; ytop=Y[np.where(col)[0].max()]
        m=cyl_mask('y',px,pz,4.0); mp=cyl_mask('y',px,pz,2.2)
        ya,yb=iy(ytop-6.0),iy(ytop)+1
        for j in range(ya,yb):  shell[:,j,:]|=m & S[:,j,:]
        for j in range(iy(ytop-2.3),yb+2): shell[:,j,:]&=~mp
        feats.append(('Dach',px,round(ytop,1),pz))
# rear face features: rear z surface in a column (x,y)
def rear_z(px,py):
    row=S[ix(px),iy(py),:]; return Z[np.where(row)[0].min()]
def rear_pocket(px,py,rb,rp,dp,label,through=False):
    z0=rear_z(px,py); mb=cyl_mask('z',px,py,rb); mp=cyl_mask('z',px,py,rp)
    for k in range(iz(z0)-1,iz(z0+6.0)): shell[:,:,k]|=mb & S[:,:,k]
    end=iz(z0+(12 if through else dp))
    for k in range(iz(z0)-2,end+1): shell[:,:,k]&=~mp
    feats.append((label,px,py,round(z0,1)))
# ladder mounts on rear right corner (seen from behind: left)
for py in (0.6,22.6): rear_pocket(CX+26,py,4.0,2.2,2.3,'Leiter')
# spare wheel: 2 magnets + servo shaft hole
SY=7.6
for px in (CX-11,CX+11): rear_pocket(px,SY,4.0,2.2,2.3,'Reserverad-Magnet')
rear_pocket(CX,SY,5.5,3.2,0,'Servo-Welle',through=True)
# camera hole in grille
CAMX, CAMY = CX+18, -1.4
zf=Z[np.where(S[ix(CAMX),iy(CAMY),:])[0].max()]
mc=cyl_mask('z',CAMX,CAMY,3.6)
for k in range(iz(zf-10),shape[2]): shell[:,:,k]&=~mc
feats.append(('Kamera',CAMX,CAMY,round(zf,1)))
print(feats,flush=True)
# remove underbody junk (frame rails, floor) inside the footprint, keep 3 mm next to outer skin
FP=ndi.binary_fill_holes(F[:,iy(-10.0),:])
inner=ndi.binary_erosion(FP,iterations=12)
for j in range(0,iy(0.0)): shell[:,j,:]&=~inner
FPh=ndi.binary_fill_holes(F[:,iy(5.0),:]); innerh=ndi.binary_erosion(FPh,iterations=12)
for j in range(0,iy(-15.0)): shell[:,j,:]&=~innerh
print('floor cleared',flush=True)
# wheel envelopes for kit tyres (D33.7 x 13.85), front with steering margin
YA=-22.3
for zc,r,hw in ((200.5,21.0,11.0),(75.5,19.5,9.0)):
    for xc in (11.4,-58.0):
        YY,ZZ=np.meshgrid(Y,Z,indexing='ij'); disk=(YY-YA)**2+(ZZ-zc)**2<=r*r
        for i in range(max(0,ix(xc-hw)),min(shape[0],ix(xc+hw)+1)): shell[i]&=~disk
print('wheel envelopes cleared',flush=True)
# chassis mount bosses on inner side walls (magnet pockets facing down), print X 65 / 130
GZ=-39.4
for xp in (65.0,130.0):
    zc=xp+38.39
    for side in (-1,1):
        # outer skin edge in this column at height y=-24
        row=F[:,iy(-24.0),iz(zc)]; idxs=np.where(row)[0]
        if len(idxs)==0: continue
        xo=X[idxs.max()] if side>0 else X[idxs.min()]
        xin=xo-side*9.0
        xa,xb=sorted((xo,xin))
        box=np.zeros(shape,bool)
        box[ix(xa):ix(xb)+1, iy(-25.6):iy(-17.0), iz(zc-6):iz(zc+6)+1]=True
        shell|=box & F
        xm=xo-side*5.5
        YY,ZZ=None,None
        A,B=np.meshgrid(X,Z,indexing='ij'); disk=(A-xm)**2+(B-zc)**2<=2.2**2
        for j in range(iy(-25.8),iy(-25.6+2.4)+1): shell[:,j,:]&=~disk
        feats.append(('Chassis-Magnet',round(xm,1),round(zc,1)))
print(feats[-4:],flush=True)
np.save(D+'/shell.npy',np.packbits(shell))
# mesh
from skimage import measure
pad=np.pad(shell,2).astype(np.float32)
pad=ndi.gaussian_filter(pad,0.6)
v,f,_,_=measure.marching_cubes(pad,0.5,spacing=(P,P,P))
del pad, shell, sol, F, S
v=(v-2*P+lo).astype(np.float32); f=f[:,::-1].astype(np.int32)
print('raw faces',len(f),round(time.time()-t0),flush=True)
import fast_simplification, trimesh
vs,fs=fast_simplification.simplify(v,f,target_reduction=1-900000/len(f))
del v,f
m=trimesh.Trimesh(vs,fs,process=True)
comps=sorted(m.split(only_watertight=False),key=lambda c:-len(c.faces))
keep=[c for c in comps if len(c.faces)>300]
print('components',len(comps),'kept',len(keep),[len(c.faces) for c in keep[:6]],flush=True)
m=trimesh.util.concatenate(keep)
# move to print coords: z length -> X, x width -> Y, y up -> Z, ground at 0
G=-39.4
m.vertices=np.c_[m.vertices[:,2]-m.vertices[:,2].min(), m.vertices[:,0]-m.vertices[:,0].min(), m.vertices[:,1]-G]
print('faces',len(m.faces),'watertight',m.is_watertight,'extents',m.extents.round(1),'bottom z',m.bounds[0][2].round(1))
m.export(D+'/Defender110_1-24_Karosse.stl')
print('done',round(time.time()-t0))
