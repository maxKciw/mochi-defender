import sys, numpy as np, pickle
from scipy import ndimage as ndi
lo,shape,P=pickle.load(open(sys.argv[2],'rb'))
sol=np.unpackbits(np.load(sys.argv[1]))[:np.prod(shape)].reshape(shape).astype(bool)
for r in (3,6,10):
    d=ndi.binary_dilation(sol,iterations=r)
    lab,n=ndi.label(~d); ext=lab==lab[0,0,0]; del lab
    filled=ndi.binary_erosion(~ext,iterations=r)|sol
    print('r',r,'vol cm3',round(filled.sum()*P**3/1000,1),flush=True)
    np.save(sys.argv[3]+f'_r{r}.npy',np.packbits(filled))
