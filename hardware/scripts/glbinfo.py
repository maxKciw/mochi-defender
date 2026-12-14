import sys, struct, json, numpy as np
d=open(sys.argv[1],'rb').read()
magic,ver,length=struct.unpack('<4sII',d[:12]); print(magic,ver,length,len(d))
off=12; chunks=[]
while off+8<=len(d):
    cl,ct=struct.unpack('<I4s',d[off:off+8]); chunks.append((ct,cl,off+8)); print('chunk',ct,cl,'avail',len(d)-off-8); off+=8+cl
ct,cl,o=chunks[0]; j=json.loads(d[o:o+cl])
print('meshes',len(j.get('meshes',[])),'nodes',len(j.get('nodes',[])),'materials',len(j.get('materials',[])))
print('asset',j.get('asset'))
json.dump(j,open(sys.argv[2],'w'))
