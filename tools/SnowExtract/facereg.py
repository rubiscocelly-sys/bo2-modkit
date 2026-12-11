# blender -b --python facereg.py -- charforge_dir pmx body.glb face.glb
import sys,json,struct,math
import numpy as np
from mathutils import kdtree
a=sys.argv[sys.argv.index('--')+1:]; sys.path.insert(0,a[0]); import pmx
def load_glb(p):
    b=open(p,'rb').read(); n=struct.unpack_from('<I',b,12)[0]; g=json.loads(b[20:20+n])
    off=20+n; bl=struct.unpack_from('<I',b,off)[0]; bin_=b[off+8:off+8+bl]; out={}
    for m in g['meshes']:
        for pr in m['primitives']:
            ac=g['accessors'][pr['attributes']['POSITION']]; bv=g['bufferViews'][ac['bufferView']]
            o=bv.get('byteOffset',0)+ac.get('byteOffset',0)
            st=bv.get('byteStride',12)//4; raw=np.frombuffer(bin_,np.float32,(ac['count']-1)*st+3,o)
            out[g['materials'][pr['material']]['name']]=np.stack([raw[k::st][:ac['count']] for k in range(3)],1).astype(float)
    return out
m=pmx.load(a[1]); P=np.array(m.pos)
def pmx_mat(i):
    s,e=m.materials[i]['faces']; return P[sorted(set(v for f in m.faces[s:e] for v in f))]
body=load_glb(a[2]); face=load_glb(a[3])
hairG=np.vstack([body['girl008b_03_hair01_inst'],body['girl008b_03_hair01_inst_2']])
hairP=np.vstack([pmx_mat(8),pmx_mat(9)])
faceP=np.vstack([pmx_mat(i) for i in range(0,5)])  # skin of face
faceG=face['girl008b_face01_inst']
print("DBG",hairP.shape,hairG.shape,np.isnan(hairP).sum(),np.isnan(hairG).sum(),hairP.min(0),hairP.max(0),hairG.min(0),hairG.max(0),faceP.shape)
class kd:
    def __init__(self,B): self.B=B; self.b2=(B*B).sum(1)
    def q(self,X):
        idx=np.empty(len(X),int); d=np.empty(len(X))
        for k in range(0,len(X),2000):
            Y=X[k:k+2000]; D=(Y*Y).sum(1)[:,None]-2*Y@self.B.T+self.b2[None,:]
            ii=D.argmin(1); idx[k:k+2000]=ii; d[k:k+2000]=np.sqrt(np.maximum(D[np.arange(len(Y)),ii],0))
        return idx,d
def umeyama(A,B,scale=True):  # find s,R,t: B ~ s R A + t
    ma,mb=A.mean(0),B.mean(0); A0,B0=A-ma,B-mb
    U,S,Vt=np.linalg.svd(B0.T@A0/len(A)); D=np.eye(3); D[2,2]=np.sign(np.linalg.det(U@Vt))
    R=U@D@Vt; s=(S*np.diag(D)).sum()/A0.var(0).sum() if scale else 1.0
    return s,R,mb-s*R@ma
def icp(A,B,s,R,t,scale=True,iters=60):
    T=kd(B)
    for it in range(iters):
        X=(s*(R@A.T)).T+t; idx,d=T.q(X)
        keep=d<np.percentile(d,90); s,R,t=umeyama(A[keep],B[idx[keep]],scale)
    X=(s*(R@A.T)).T+t; idx,d=T.q(X); return s,R,t,d
# initial: MMD (x,y,z) -> glTF game: try candidate axis maps, pick best
best=None
for R0 in [np.array([[0,0,-1],[0,1,0],[1,0,0]]),np.array([[0,0,-1],[0,1,0],[-1,0,0]]),np.array([[0,0,1],[0,1,0],[1,0,0]]),np.array([[0,0,1],[0,1,0],[-1,0,0]])]:
    R0=R0.astype(float)
    if np.linalg.det(R0)<0: continue
    s0=np.ptp(hairG[:,1])/np.ptp(hairP[:,1]); t0=hairG.mean(0)-s0*R0@hairP.mean(0)
    s,R,t,d=icp(hairP,hairG,s0,R0,t0)
    print('shapes',hairP.shape,hairG.shape,np.isnan(hairP).sum());print('cand',R0.tolist(),'scale',round(s,5),'hair resid mean',round(d.mean()*1000,2),'mm max',round(d.max()*1000,2))
    if best is None or d.mean()<best[3].mean(): best=(s,R,t,d)
s,R,t,d=best
fP=(s*(R@faceP.T)).T+t
print('PMX face in game space: min',fP.min(0).round(4),'max',fP.max(0).round(4))
# face local -> game: rigid (no scale), init = translate to head pos
s2,R2,t2,d2=icp(faceG,fP,1.0,np.eye(3),fP.mean(0)-faceG.mean(0),scale=False)
print('FACE rigid R',R2.round(4).tolist(),'t',t2.round(4).tolist(),'resid mean mm',round(d2.mean()*1000,2),'max',round(d2.max()*1000,2))
s3,R3,t3,d3=icp(faceG,fP,1.0,R2,t2,scale=True)
print('FACE w/ scale',round(s3,4),'t',t3.round(4).tolist(),'resid mm',round(d3.mean()*1000,2))
ang=math.degrees(math.acos(max(-1,min(1,(np.trace(R2)-1)/2))))
print('rotation angle deg',round(ang,2),'delta from head pos',(t2-np.array([0.017758,1.483131,0])).round(4).tolist())
M=np.eye(4); M[:3,:3]=R2; M[:3,3]=t2
np.set_printoptions(suppress=True)
print('MATRIX_ROWMAJOR', json.dumps([[round(float(x),5) for x in r] for r in M]))
X=(M[:3,:3]@faceG.T).T+M[:3,3]; _,dd=kd(fP).q(X)
print('CHECK face->PMX mean mm',round(dd.mean()*1000,3),'max',round(dd.max()*1000,2))
up=M[:3,:3]@np.array([0,1,0]); print('local up ->',up.round(4),'(+x = forward tilt)')
