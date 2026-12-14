import sys, numpy as np, pickle
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
lo,shape,P=pickle.load(open(sys.argv[2],'rb'))
F=np.unpackbits(np.load(sys.argv[1]))[:np.prod(shape)].reshape(shape).astype(bool)
# axes: x width, y up, z length
def depthimg(G, axis, flip=False):
    g=G if not flip else np.flip(G,axis)
    has=g.any(axis); d=np.argmax(g,axis).astype(float); d[~has]=np.nan
    return d
fig,ax=plt.subplots(2,2,figsize=(16,10))
side=depthimg(F,0)            # look from -x  -> image (y,z)
ax[0,0].imshow(side,origin='lower',cmap='gray',extent=[lo[2],lo[2]+shape[2]*P,lo[1],lo[1]+shape[1]*P]); ax[0,0].set_title('Seite'); ax[0,0].grid(alpha=.3)
front=depthimg(F,2,True)      # look from +z front -> (x,y)
ax[0,1].imshow(front.T,origin='lower',cmap='gray',extent=[lo[0],lo[0]+shape[0]*P,lo[1],lo[1]+shape[1]*P]); ax[0,1].set_title('Front'); ax[0,1].grid(alpha=.3)
top=depthimg(F,1,True)        # from top -> (x,z)
ax[1,0].imshow(top.T,origin='lower',cmap='gray',extent=[lo[0],lo[0]+shape[0]*P,lo[2],lo[2]+shape[2]*P],aspect='auto'); ax[1,0].set_title('Oben'); ax[1,0].grid(alpha=.3)
mid=F[shape[0]//2]            # section at center x -> (y,z)
ax[1,1].imshow(mid,origin='lower',cmap='gray',extent=[lo[2],lo[2]+shape[2]*P,lo[1],lo[1]+shape[1]*P]); ax[1,1].set_title('Schnitt Mitte'); ax[1,1].grid(alpha=.3)
plt.tight_layout(); plt.savefig(sys.argv[3],dpi=80)
print('lo',lo,'shape',shape)
