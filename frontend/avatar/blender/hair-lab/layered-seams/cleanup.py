"""Remove detached clipping debris without removing either main side hair band."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def clean_retained(q,t,primitive_index):
    """Filter source rear/side triangles after the layered builder's keep mask.

    Connectivity welds positions only for classification, preserving the actual
    vertices, surfaces and normal seams of all retained triangles.
    """
    used=np.unique(t);v=q[used]
    _,wi=np.unique(np.round(v,5),axis=0,return_inverse=True)
    remap=np.full(len(q),-1);remap[used]=wi
    f=remap[t];edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    _,labels=connected_components(coo_matrix((np.ones(len(edges)),(edges[:,0],edges[:,1])),shape=(wi.max()+1,)*2),directed=False)
    counts=np.bincount(labels)
    # Main cap component is connected rear/nape. Separate source correction
    # intentionally has two disconnected major bands, one for each side.
    accepted=np.array([counts.argmax()]) if primitive_index==0 else np.flatnonzero(counts>=100)
    keep=np.isin(labels[f[:,0]],accepted)
    return t[keep],{'primitive':primitive_index,'welded_component_sizes':sorted(counts.tolist(),reverse=True),'removed_triangles':int((~keep).sum()),'kept_triangles':int(keep.sum())}
