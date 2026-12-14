import sys, trimesh, numpy as np, pickle
s = trimesh.load(sys.argv[1], force='scene')
f = 9741/24.0  # mm per model unit at 1:24
wheels = [(xc,0.0,zc) for xc in (0.028,-0.143) for zc in (0.186,0.494)]
keep=[]; spare=[]; dropped=0
for node in s.graph.nodes_geometry:
    T,g=s.graph[node]; m=s.geometry[g].copy(); m.apply_transform(T)
    lo,hi=m.bounds; c=(lo+hi)/2
    isw=False
    for xc,_,zc in wheels:
        if abs(c[0]-xc)<0.03 and abs(c[2]-zc)<0.048 and hi[1]<-0.005 and lo[2]>zc-0.05 and hi[2]<zc+0.05 and lo[0]>xc-0.035 and hi[0]<xc+0.035:
            isw=True
    if isw: dropped+=1; continue
    if hi[2]<0.108 and abs(c[0]+0.057)<0.05 and lo[1]>-0.03 and hi[1]<0.075: spare.append(m); continue
    keep.append(m)
print('kept',len(keep),'wheel parts dropped',dropped,'spare parts',len(spare))
K=trimesh.util.concatenate(keep); S=trimesh.util.concatenate(spare)
for M in (K,S): M.apply_scale(f)
print('body extents mm',K.extents.round(1),'bounds',K.bounds.round(1))
print('spare extents mm',S.extents.round(1),'bounds',S.bounds.round(1))
print('area mm2',round(K.area))
pickle.dump((K.vertices,K.faces,S.vertices,S.faces),open(sys.argv[2],'wb'))
