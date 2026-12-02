"""Paired conforming tetrahedral FE comparison, N and mm. Input is a link5-frame STL, not the bed STL."""
import sys
from pathlib import Path
import numpy as np
import trimesh as tm
from scipy.spatial.transform import Rotation
import meshpy.tet as tet
from skfem import MeshTet, ElementTetP1, ElementVector, Basis, asm, condense, solve
from skfem.models.elasticity import linear_elasticity, lame_parameters

def compare(file,h):
    part=tm.load_mesh(file)
    info=tet.MeshInfo()
    info.set_points(part.vertices.tolist())
    info.set_facets(part.faces.tolist())
    subdivision=tet.build(info,options=tet.Options(f'pa{h:g}Q'))
    mesh=MeshTet(np.array(subdivision.points).T.copy(),np.array(subdivision.elements).T.copy())
    basis=Basis(mesh,ElementVector(ElementTetP1()))
    K=asm(linear_elasticity(*lame_parameters(2000,.35)),basis)
    x,y,z=mesh.p
    fix=(np.hypot(x-39,abs(y)-8)<4)&(abs(z-37.8)<.02)
    local=Rotation.from_euler('y',-30,degrees=True).apply(mesh.p.T-[30,0,74])
    u,v,w=local.T
    faces=mesh.facets[:,mesh.boundary_facets()].T
    tri=mesh.p.T[faces]
    area=.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    u,v,w=Rotation.from_euler('y',-30,degrees=True).apply(tri.mean(axis=1)-[30,0,74]).T
    # The base can extend farther back in this frame. Identify the tie ear alone.
    rear=np.min(u[v>31])
    left=(abs(u)<.005)&(np.hypot(v+22.5,w)<4.01)
    right=(abs(u)<.005)&(np.hypot(v-22.5,w)<4.01)
    tie=(abs(u-rear)<.005)&(v>31)&(v<39)&(abs(w)<4.5)
    load=np.zeros(basis.N)
    distributions=[]
    for mask,force in [(left,2.943/2),(right,2.943/2),(tie,5.)]:
        assert area[mask].sum()>1
        weights=np.zeros(mesh.nvertices)
        for ids in faces[mask].T:
            np.add.at(weights,ids,area[mask]/(3*area[mask].sum()))
        load[basis.nodal_dofs[0]]+=force*weights
        distributions.append(weights)
    disp=solve(*condense(K,load,D=basis.nodal_dofs[:,fix].flatten()))
    ux=disp[basis.nodal_dofs[0]]
    print(file,'max tetra volume mm3',h,'cells',mesh.nelements,'mean-x camera / eye mm',
          round((distributions[0]+distributions[1])@ux/2,5),round(distributions[2]@ux,5),flush=True)
if __name__=='__main__':
    for step in [6.,2.]:
        for fname in sys.argv[1:]:compare(fname,step)
