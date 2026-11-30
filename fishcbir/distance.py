import numpy as np
from .features import FeatureParameters

def distances(query: np.ndarray, gallery: np.ndarray, name: str, std: np.ndarray):
    """One distance per gallery image. Gallery-fitted std is used for scalar descriptors."""
    eps = 1e-12
    q = np.asarray(query, dtype=np.float64)
    x = np.asarray(gallery, dtype=np.float64)
    if name == 'lbp':
        return 0.5*np.sum((x-q)**2/(x+q+eps),axis=1)
    if name == 'hsv':
        return np.sqrt(np.sum((np.sqrt(np.maximum(x,0))-np.sqrt(np.maximum(q,0)))**2,axis=1)/2)
    if name == 'spatial':
        n_regions = FeatureParameters().spatial_grid[0]*FeatureParameters().spatial_grid[1]
        xx = x.reshape(len(x), n_regions,-1)
        qq = q.reshape(1,n_regions,-1)
        per_region = np.sqrt(np.sum((np.sqrt(np.maximum(xx,0))-np.sqrt(np.maximum(qq,0)))**2,axis=2)/2)
        return per_region.mean(axis=1)
    z = (x-q) / std
    return np.sqrt(np.mean(z*z,axis=1))


def calibration(matrices:dict[str,np.ndarray], seed:int=2026, n_pairs:int=1200):
    """Median pairwise raw distance per descriptor, gallery-only and reproducible."""
    rng = np.random.default_rng(seed)
    n=len(next(iter(matrices.values())))
    i=rng.integers(0,n,size=n_pairs)
    j=rng.integers(0,n,size=n_pairs)
    use=i!=j
    i,j=i[use],j[use]
    scales={}
    stds={}
    for name,X in matrices.items():
        sd=np.maximum(np.std(X,axis=0),1e-6)
        stds[name]=sd
        # Reuse the same distance implementation to avoid train/query differences.
        # Limit pairs to maintain low memory even with the spatial descriptor.
        d=np.array([distances(X[k], X[t:t+1], name, sd)[0]
                    for k,t in zip(i,j)],dtype=np.float64)
        good=d[np.isfinite(d)&(d>1e-9)]
        if good.size==0:
            raise RuntimeError(f'Cannot calibrate descriptor {name}: all zero/invalid distances')
        scales[name]=float(np.median(good))
    return stds,scales


