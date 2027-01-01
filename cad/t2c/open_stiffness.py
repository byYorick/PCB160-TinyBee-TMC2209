"""Linear static screening of the two mirrored PETG uprights. mm, N, MPa.
No credit for the printed cap above the beam seat or for fastener reinforcement.
The beam is a rigid link for this subproblem. Only the printed frame is compared.
"""
import itertools, sys, json
from pathlib import Path
import numpy as np
from scipy import sparse as sp, ndimage as nd
from vtkmodules.vtkIOGeometry import vtkSTLReader
from vtkmodules.vtkImagingStencil import vtkPolyDataToImageStencil
from vtkmodules.vtkImagingStencil import vtkImageStencilToImage
from vtkmodules.util.numpy_support import vtk_to_numpy

signs=np.array(list(itertools.product([-1,1],repeat=3)))
def brick(h,nu=.32):
    # Hex8, 2x2x2 Gauss integration. Engineering shear strains.
    C=np.diag([1-nu]*3+[.5-nu]*3)
    C[:3,:3]+=nu*(1-np.eye(3))
    C/=(1+nu)*(1-2*nu)
    K=np.zeros((24,24))
    for q in signs/np.sqrt(3):
        t=1+signs*q
        g=signs*np.prod(t,axis=1)[:,None]/(4*t*h)
        B=np.zeros((6,24))
        for i in range(3):
            j=(i+1)%3
            B[i,i::3]=g[:,i]
            B[i+3,i::3]=g[:,j]
            B[i+3,j::3]=g[:,i]
        K+=B.T@C@B*np.prod(h)/8
    assert (np.linalg.eigvalsh(K)<1e-8).sum()==6
    return K

def raster(file,step,base=False,joined=False):
    # Sample actual STL in print coordinates. Crop at assembly x=140 and z=182.
    span=np.array([140.,280.,46.] if base else [62.,280.,212.])
    n=np.rint(span/step).astype(int)
    if joined:
        # Side and base have coincident Y grid. Z nodes over 46 mm
        # are paired 1:1 with maximum height mismatch below 0.3 mm.
        assert step in (4,6)
        n[2]=({6:8,4:11} if base else {6:37,4:51})[step]
    h=span/n
    sub=np.rint(h/.5).astype(int)
    d=h/sub
    # Include the 6 mm keys and extra vertical material in skin detection.
    margin=np.rint([6,0,0]/d).astype(int)
    wh=n*sub+margin+[0,0,12]
    reader=vtkSTLReader()
    reader.SetFileName(str(file))
    st=vtkPolyDataToImageStencil()
    st.SetInputConnection(reader.GetOutputPort())
    st.SetOutputOrigin(*(np.array([140 if base else 6,0,0])+(.5-margin)*d))
    st.SetOutputSpacing(*d)
    st.SetOutputWholeExtent(0,int(wh[0]-1),0,int(wh[1]-1),0,int(wh[2]-1))
    img=vtkImageStencilToImage()
    img.SetInputConnection(st.GetOutputPort())
    img.SetInsideValue(1);img.SetOutsideValue(0);img.SetOutputScalarTypeToUnsignedChar()
    img.Update()
    a=vtk_to_numpy(img.GetOutput().GetPointData().GetScalars()).reshape(wh[::-1]).T
    # Approximate four 0.4 mm walls and 5 x 0.2 mm bottom/top.
    shell=np.rint([1.6,1.6,1.0]/d).astype(int)
    core=nd.minimum_filter1d(a,2*shell[2]+1,axis=2,mode='constant')
    core=np.minimum(core,nd.minimum_filter(a,(2*shell[0]+1,2*shell[1]+1,1),mode='constant'))
    def average(data):
        chunk=data[margin[0]:,:,:-12]
        return chunk.reshape(tuple(np.c_[n,sub].ravel())).mean(axis=(1,3,5))
    fill,inside=average(a),average(core)
    return n,h,fill,inside

def solve(A,b):
    try:
        from cvxopt import spmatrix, matrix, cholmod
    except ImportError:
        return sp.linalg.splu(A.tocsc(),permc_spec='MMD_AT_PLUS_A').solve(b)
    t=sp.tril(A,format='coo')
    M=spmatrix(t.data,t.row,t.col,A.shape)
    B=matrix(np.asfortranarray(b))
    cholmod.linsolve(M,B)
    return np.array(B)

def domain(file,step,mode,base=False):
    n,h,v,core=raster(file,step,base,mode.startswith('joined'))
    ix=np.argwhere(v>=.35)
    mod=(1600*(v-core)+(100 if base else 220)*core)[tuple(ix.T)]
    if mode=='uniform': mod=650*v[tuple(ix.T)]
    grid=ix[:,None,:]+(signs[None,:,:]+1)//2
    pts,idx=np.unique(grid.reshape(-1,3),axis=0,return_inverse=True)
    nodes=pts*h+[0 if base else 140,-140,-30]
    x,y,z=nodes.T
    dofs=(idx.reshape(-1,8,1)*3+np.arange(3)).reshape(-1,24)
    k=brick(h)
    # Block assembly bounds temporary allocations.
    K=sp.csr_matrix((nodes.size,nodes.size))
    for i in range(0,len(ix),6000):
        sl=slice(i,i+6000)
        rows,cols=np.broadcast_arrays(dofs[sl,:,None],dofs[sl,None,:])
        chunks=sp.coo_matrix(((mod[sl,None,None]*k).ravel(),(rows.ravel(),cols.ravel())),shape=K.shape)
        K=K+chunks.tocsr()
    return K,nodes,len(ix),v.sum()*np.prod(h)/1000

def joints(nodes):
    x,y,z=nodes.T
    clamp=np.zeros(len(x),bool)
    for yy,zz in [(-62,-10),(92,-10),(-38,3),(65,3),(120,3)]:
        clamp|=(abs(x-140)<.01)&((y-yy)**2+(z-zz)**2<14**2)
    return clamp

def attach(K,nodes,step,mode,file):
    B,bpts,count,vol=domain(file.with_name('01_Base.stl'),step,mode,True)
    from scipy.spatial import cKDTree
    keep=np.where(joints(nodes))[0]
    dist,j=cKDTree(nodes[keep]).query(bpts,distance_upper_bound=.31)
    tie=np.isfinite(dist)
    assert tie.sum()>25 and len(np.unique(j[tie]))==tie.sum()
    print('base ties',tie.sum(),'max mismatch',dist[tie].max(),flush=True)
    ids=np.empty(len(bpts),int)
    ids[tie]=keep[j[tie]]
    ids[~tie]=len(nodes)+np.arange((~tie).sum())
    coords=np.vstack((nodes,bpts[~tie]))
    K.resize((coords.size,coords.size))
    ix=(ids[:,None]*3+np.arange(3)).ravel()
    B=B.tocoo()
    K=K+sp.coo_matrix((B.data,(ix[B.row],ix[B.col])),shape=K.shape).tocsr()
    return K,coords,count,vol

def study(file,step,mode):
    K,nodes,nelem,vol=domain(file,step,mode)
    joined=mode.startswith('joined')
    if joined:
        K,nodes,n2,v2=attach(K,nodes,step,mode,file)
        nelem+=n2
        vol+=v2
    x,y,z=nodes.T
    top=(z>181.99)&(x>=148)&(x<=194)&(y>=98)&(y<=138)
    clamp=joints(nodes)
    if mode=='root': clamp=z<=16
    if joined:
        # Reference frame at the 8 bolt pads under the Y rail profiles.
        clamp=np.zeros(len(x),bool)
        for yy in (-122,-39,39,122):
            clamp|=(abs(z-16)<.01)&((x-72)**2+(y-yy)**2<=11**2)
    fixed=np.repeat(clamp[:,None],3,1)
    if mode not in ('nofoot','joined-free'):
        for yy in [-108,115]:
            fixed[:,2]|=(z<-29.99)&((x-174)**2+(y-yy)**2<14**2)
        if joined:
            rad=(x-72)**2+(y+122)**2
            fixed[:,2]|=(z<-29.99)&(rad>=9**2)&(rad<15**2)
    # Generalised displacement at nominal tool centre. Last 3 coordinates
    # are rotations scaled by 100 mm to keep the 6x6 matrix well conditioned.
    T=np.zeros((len(x),3,6))
    T[top,:,:3]=np.eye(3)
    T[top,:,3:]=np.cross(np.eye(3),((nodes[top]-[0,0,92.6])/100)[:,None,:]).transpose(0,2,1)
    U=T.reshape(-1,6)
    refl=np.diag([-1,1,1,1,-1,-1])
    residual=0.
    # Split into symmetric and antisymmetric load cases when a base is present.
    for parity in ([1,-1] if joined else [0]):
        bc=fixed.copy()
        col=np.arange(6)
        if joined:
            col=np.where(np.diag(refl)==parity)[0]
            bc[x<.01,:]=[parity==1,parity==-1,parity==-1]
        free=~(bc.ravel()|np.repeat(top,3))
        F=K@U[:,col]
        A=K[free,:][:,free]
        U[np.ix_(free,col)]=solve(A,-F[free])
        R=K@U[:,col]
        residual=max(residual,np.linalg.norm(R[free])/np.linalg.norm(F[free]))
        assert residual<1e-7
    side=U.T@(K@U)
    assert np.min(np.linalg.eigvalsh(side))>0
    system=side+refl@side@refl
    seat=U[np.repeat(top,3)].T@(K@U)[np.repeat(top,3)]
    assert np.allclose(system,seat+refl@seat@refl,atol=1.e-6)
    compliance=np.linalg.inv(system)
    def disp(x0,y0,z0):
        return np.c_[np.eye(3),np.cross(np.eye(3),[x0,y0,z0-92.6]).T/100]
    def case(x0):
        d=disp(x0,0,92.6)
        c=d@compliance@d.T
        # Beam+rails, moving Z+spindle, cutting and X acceleration
        weight=disp(0,118,222).T@[0,0,-1.2*9.81]+disp(x0,50,220).T@[0,0,-4*9.81]
        static=d@compliance@weight
        combined=weight+disp(x0,50,220).T@[4,0,0]+d.T@[10,10,-10]
        q=compliance@combined
        assert np.allclose(system@q,combined)
        return dict(tool10_um=(c*1e4).tolist(),gravity_um=(static*1000).tolist(),
                    combined_um=(d@q*1000).tolist(),right_N=(seat@q)[:3].tolist())
    output=dict(step=step,mode=mode,elements=nelem,nodes=len(nodes),err=residual,
                solid_cm3=round(vol,1), compliance=compliance.tolist(),
                center=case(0),edge=case(90),left=case(-90))
    # Seat forces/moments for an envelope of force polarities and tool positions.
    samples=[]
    for xpos in [-90,0,90]:
        d=disp(xpos,0,92.6)
        for sx,sy,sz,sa in itertools.product([-1,1],repeat=4):
            load=disp(0,118,222).T@[0,0,-1.2*9.81]+disp(xpos,50,220).T@[4*sa,0,-4*9.81]+d.T@[10*sx,10*sy,10*sz]
            q=compliance@load
            right=seat@q
            left=refl@seat@refl@q
            assert np.allclose(load,right+left,atol=1e-6)
            force=right[:3]
            moment=right[3:]*100-np.cross([171,118,182-92.6],force)
            samples.append([*np.abs(force),*np.abs(moment),np.linalg.norm(d@q)*1000])
    output['envelope_abs_N_Nmm_um']=np.max(samples,axis=0).tolist()
    print(file,step,mode,nelem, 'X Y Z microns/10N (centre, X90)',
          *(np.diag(output[pos]['tool10_um']).round(2) for pos in ('center','edge')),flush=True)
    return output
if __name__=='__main__':
    folder=Path(sys.argv[1])
    step=float(sys.argv[2])
    mode=sys.argv[3] if len(sys.argv)>3 else 'nominal'
    result=study(folder/'STL/03_Right.stl',step,mode)
    (folder/('fea-%g-%s.json'%(step,mode))).write_text(json.dumps(result,indent=2))
