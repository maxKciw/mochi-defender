# Defender 90 (GLB) -> hohle Karosse. Koordinaten wie generate.py: X hinten->vorne, Y rechts->links, Z hoch, Boden 0.
import sys, re, time, numpy as np, trimesh
from scipy import ndimage as ndi
from skimage import measure
t0=time.time(); SRC, OUT = sys.argv[1], sys.argv[2]
P=0.3
TRACK, WHEELBASE = 69.4, 125.0          # wie das jetzige Chassis
X_REAR, YC, AXLE_Z = 37.1, 43.94, 15.0
WALL = 2.0
LOWER = 4.0                             # Karosse so viel tiefer als im Modell (weniger Chassis sichtbar)
KEEP = re.compile(r'Bumper|Doors|Fenders|Grille|Headlights|Hood|Roof|Sideskirts|Trunk_Z|Chassis')
DROP = re.compile(r'TrunkInterior|TyreCover|FendersFront.*Shared_Ch|Chassis.*Exhaust')   # Innenraum, Reserverad, Antenne, Auspuff
s=trimesh.load(SRC,force="scene")
ms=[]; wz=[]; wx=[]; wy=[]; wr=[]
for n in s.graph.nodes_geometry:
    T,g=s.graph[n]; m=s.geometry[g].copy(); m.apply_transform(T); m.vertices*=1000
    if n.startswith('polySurface'):
        c=m.bounds.mean(0); wz.append(c[2]); wx.append(abs(c[0])); wy.append(c[1]); wr.append(m.extents[1]/2); continue
    if KEEP.search(n) and not DROP.search(n): ms.append(m)
M=trimesh.util.concatenate(ms)
zr,zf=min(wz),max(wz); k=TRACK/(2*np.mean(wx)); ay=np.mean(wy)
a,b=zr+4.5,zf-4.5; f=(b-a+(WHEELBASE-(zf-zr)*k)/k)/(b-a)
def stretch(z): return np.where(z<a,z,np.where(z>b,z+(b-a)*(f-1),a+(z-a)*f))
V=M.vertices
V=np.c_[(stretch(V[:,2])-zr)*k+X_REAR, V[:,0]*k+YC, (V[:,1]-ay)*k+AXLE_Z-LOWER]
print("Massstab 1:%.1f"%(99.2/k),"Streckung Mitte x%.2f"%f,"Radradius Modell %.1f mm"%(np.mean(wr)*k),"Bounds",V.min(0).round(1),V.max(0).round(1),flush=True)
lo=V.min(0)-3; shape=tuple(np.ceil((V.max(0)+3-lo)/P).astype(int)); print("grid",shape,flush=True)
surf=np.zeros(shape,bool)
for i in range(0,len(M.faces),3000):
    ff=M.faces[i:i+3000]; u,inv=np.unique(ff,return_inverse=True)
    v,_=trimesh.remesh.subdivide_to_size(V[u],inv.reshape(-1,3),max_edge=P*0.6,max_iter=16)
    ix=np.floor((v-lo)/P).astype(np.int32); surf[ix[:,0],ix[:,1],ix[:,2]]=True
print("surf",surf.sum(),round(time.time()-t0),flush=True)
X=lo[0]+(np.arange(shape[0])+.5)*P; Y=lo[1]+(np.arange(shape[1])+.5)*P; Z=lo[2]+(np.arange(shape[2])+.5)*P
iz=lambda z:int(np.clip(round((z-lo[2])/P),0,shape[2]-1))
# Radkaesten als Stopfen (Modell-Radgroesse), spaeter fuer unsere Reifen wieder frei
XX,ZZ=np.meshgrid(X,Z,indexing='ij')
def wheel_disk(xc,r,zc=AXLE_Z): return (XX-xc)**2+(ZZ-zc)**2<=r*r
plug=np.zeros(shape,bool); R_MODEL=np.mean(wr)*k
for xc in (X_REAR,X_REAR+WHEELBASE):
    d=wheel_disk(xc,R_MODEL+1.0,AXLE_Z-LOWER)
    for yc in (YC-TRACK/2,YC+TRACK/2):
        j0,j1=[int(round((y-lo[1])/P)) for y in (yc-9,yc+9)]
        plug[:,max(j0,0):j1,:]|=d[:,None,:]
zb=iz((4.0-ay)*k+AXLE_Z-LOWER)                              # Unterkante Karosserie (Schweller)
# Vorhang rund um den Grundriss von der Unterkante bis ZC: dichtet Motorraum und Heck-Ueberhang fuer die Flutung ab
ZC=iz(31.0-LOWER)
fp=ndi.binary_fill_holes(ndi.binary_closing(surf[:,:,ZC:].any(2),iterations=6))
ringm=ndi.binary_dilation(fp,iterations=2)&~ndi.binary_erosion(fp,iterations=2)
curtain=np.zeros(shape,bool); curtain[:,:,zb:ZC+1]=ringm[:,:,None]
wallv=ndi.binary_dilation(surf|plug,iterations=4)|curtain     # schliesst Spalten bis ~2.4 mm
wallv[:,:,zb]=True                                    # Boden-Deckel fuer die Flutung
lab,_=ndi.label(~wallv); ext=lab==lab[0,0,-1]; del lab
filled=ndi.binary_erosion(~ext,iterations=4,border_value=1)|surf
filled[:,:,:zb]=False; del ext,wallv
# Hohlraum: innen 2 mm Wand lassen, nach unten offen
cav=ndi.binary_erosion(filled,iterations=int(round(WALL/P)))
has=cav.any(2); low=np.argmax(cav,axis=2)
kk=np.arange(shape[2])[None,None,:]
cav|=has[:,:,None]&(kk<=low[:,:,None])
# innen alles unter der Decke des Hohlraums weg (Rahmen, Boden, Motorraum); 2 mm am Rand bleiben
inner=ndi.binary_erosion(filled.any(2),iterations=int(round(WALL/P))+1)
top=shape[2]-1-np.argmax(cav[:,:,::-1],axis=2)
cav|=(inner&has)[:,:,None]&(kk<=top[:,:,None])
shell=filled&~cav
shell&=~(curtain&~ndi.binary_dilation(surf,iterations=7))   # Vorhang wieder weg, wo keine echte Aussenhaut ist
# Innenraum fuer Chassis und iPhone frei: unter der Schulterlinie alles weg, was nicht Aussenhaut oder Decke ist
ZBELT=200.0
ztop=shape[2]-1-np.argmax(filled[:,:,::-1],axis=2)
lim=np.minimum(iz(ZBELT),ztop-int(round(WALL/P)))
nw=int(round(WALL/P))
for z in range(zb,iz(ZBELT)):                         # je Hoehenschicht: Umriss fuellen, 2 mm Rand lassen
    inz=ndi.binary_erosion(ndi.binary_fill_holes(ndi.binary_closing(filled[:,:,z],iterations=3)),iterations=nw)
    shell[:,:,z]&=~(inz&(z<lim))
# Radkaesten fuer unsere Reifen frei (Ø bis 34, Breite 19, vorne etwas Luft)
for xc,r in ((X_REAR,18.0),(X_REAR+WHEELBASE,18.5)):
    d=wheel_disk(xc,r)
    for yc,sgn in ((YC-TRACK/2,-1),(YC+TRACK/2,1)):
        ya,yb=sorted((yc-sgn*11.0,yc+sgn*40.0)) if False else sorted((yc-sgn*11.0, yc+sgn*30.0))
        j0,j1=[int(np.clip(round((y-lo[1])/P),0,shape[1])) for y in (ya,yb)]
        shell[:,j0:j1,:]&=~d[:,None,:]
# Platz fuer Chassis, Raeder innen und iPhone: Kasten in der Mitte frei (Radkasten-Innenwaende fallen weg)
ixx=lambda x:int(np.clip(round((x-lo[0])/P),0,shape[0])); iyy=lambda y:int(np.clip(round((y-lo[1])/P),0,shape[1]))
shell[ixx(10.0):ixx(185.5),iyy(YC-34.5):iyy(YC+34.5),:iz(46.5)]=False
# ---- Aufnahmen (Masse wie in parts/generate.py, Profil "defender90")
YYg,ZZg=np.meshgrid(Y,Z,indexing='ij'); XXy,YYx=np.meshgrid(X,Y,indexing='ij')
def sl(v,ax): return int(np.clip(round((v-lo[ax])/P),0,shape[ax]))
def zcyl(xc,yc,r,z0,z1,val):                         # Zylinder um die Hochachse
    d=(XXy-xc)**2+(YYx-yc)**2<=r*r
    shell[:,:,sl(z0,2):sl(z1,2)]=np.where(d[:,:,None],val,shell[:,:,sl(z0,2):sl(z1,2)])
def xcyl(yc,zc,r,x0,x1,val):                         # Zylinder um die Laengsachse
    d=(YYg-yc)**2+(ZZg-zc)**2<=r*r
    shell[sl(x0,0):sl(x1,0)]=np.where(d[None],val,shell[sl(x0,0):sl(x1,0)])
# Drei Sockel (nur Kit-Magnete) ausserhalb des Grundrisses von iPhone und Tablett: die Karosse hebt senkrecht ab.
# Vorher sassen vier Sockel innen am Schweller, dazwischen waren nur 49 mm frei, das iPhone ist 67 mm breit.
def mag_block(x0,x1,y0,y1,z0,z1,mags,r=2.2,h=2.3):       # Kit-Magnete 4 x 2 mm, wie MAG3_* in generate.py
    shell[sl(x0,0):sl(x1,0),sl(y0,1):sl(y1,1),sl(z0,2):sl(z1,2)]=True
    for xm,ym in mags: zcyl(xm,ym,r,z0-1.5,z0+h,False)
for y0,y1,ym in ((7.5,21.5,14.9),(2*YC-21.5,2*YC-7.5,2*YC-14.9)): mag_block(8.0,21.5,y0,y1,41.8,48.3,[(12.0,ym),(18.0,ym)])   # Heckecken, je 2
mag_block(176.0,187.5,YC-7.5,YC+7.5,38.4,47.6,[(181.2,YC-4.5),(181.2,YC+4.5)])                                # vorne mittig unter der Haube, 2
MAG_R,MAG_H=2.2,2.3                                   # Kit-Magnet 4 x 2 mm fuer Dach, Leiter, Reserverad
for xr,yr,zr_ in ((23.6,19.7,90.5-LOWER),(23.6,67.7,90.5-LOWER),(101.6,19.7,86.3-LOWER),(101.6,67.7,86.3-LOWER)):
    zcyl(xr,yr,4.0,zr_-6.0,zr_-0.6,True); zcyl(xr,yr,MAG_R,zr_-MAG_H,zr_+2.0,False)
REAR_X=7.2
def rear_mount(yc,zc,rb,rp,depth):
    xcyl(yc,zc,rb,REAR_X+0.6,REAR_X+6.0,True); xcyl(yc,zc,rp,REAR_X-3.5,REAR_X+depth,False)
for zl in (46.0,62.0): rear_mount(69.7,zl,4.0,MAG_R,MAG_H)                  # Leiter
for dy in (-11.0,11.0): rear_mount(YC+dy,47.0,4.0,MAG_R,MAG_H)              # Reserverad-Spender
rear_mount(YC,47.0,5.5,3.2,12.0)                                            # Servo-Welle, durchgehend
xcyl(YC+18.0,38.0,3.6,178.0,200.0,False)                                    # Kameraloch im Grill
# Loch an der rechten vorderen Seitenscheibe: Wand von der linken Seite gespiegelt uebernehmen, der Schnorchel aussen davor bleibt
X0,X1,Z0,Z1=sl(112,0),sl(132,0),sl(44,2),sl(82,2); NY=sl(YC-20,1)
jm=np.clip(np.round((2*YC-Y[:NY]-lo[1])/P-.5).astype(int),0,shape[1]-1)
left=shell[X0:X1,:,Z0:Z1][:,jm,:]; old=shell[X0:X1,:NY,Z0:Z1]
first=np.where(left.any(1),np.argmax(left,axis=1),NY)
shell[X0:X1,:NY,Z0:Z1]=left|(old&(np.arange(NY)[None,:,None]<first[:,None,:]-1))
# Seitenwaende zwischen den Radhaeusern bis auf die Platte herunterziehen (z 10,5), damit das Chassis von der Seite nicht zu sehen ist
_Xc=lo[0]+(np.arange(shape[0])+.5)*P; _Yc=lo[1]+(np.arange(shape[1])+.5)*P; _Zc=lo[2]+(np.arange(shape[2])+.5)*P
_k0,_k1=int(round((10.5-lo[2])/P)),int(round((22.0-lo[2])/P))
for _ys in (_Yc<YC-25,_Yc>YC+25):
    _yi=np.where(_ys)[0]; _any=shell[:,_yi,:].any(1); _zmin=np.where(_any.any(1),_Zc[_any.argmax(1)],99)
    for _i in np.where((_zmin<19.5)&(_Xc>54)&(_Xc<141))[0]:
        shell[_i,_yi[shell[_i,_yi,_k1]],_k0:_k1]=True
lab,n=ndi.label(shell); sizes=ndi.sum(shell,lab,range(1,n+1)); shell=lab==(1+int(np.argmax(sizes))); del lab
print("shell cm3",round(shell.sum()*P**3/1000,1),"Teile",n,round(time.time()-t0),flush=True)
np.save(OUT+".npy",np.packbits(shell)); np.save(OUT+"_grid.npy",np.r_[lo,shape,P])
pad=ndi.gaussian_filter(np.pad(shell,2).astype(np.float32),0.6)
v,fc,_,_=measure.marching_cubes(pad,0.5,spacing=(P,P,P)); v=v-2*P+lo
import fast_simplification
for tgt in (900000,860000,940000,800000,1000000):       # Vereinfachen, bis das Netz dicht bleibt
    vs,fs=fast_simplification.simplify(v.astype(np.float32),fc[:,::-1].astype(np.int32),target_reduction=max(0,1-tgt/len(fc)))
    m=trimesh.Trimesh(vs,fs,process=True)
    if m.is_watertight: break
print("faces",len(m.faces),"dicht",m.is_watertight,"extents",m.extents.round(1),"bounds",m.bounds.round(1).tolist(),round(time.time()-t0))
m.export(OUT+".stl")
