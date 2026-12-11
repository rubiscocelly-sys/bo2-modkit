# blender -b -P render_glb.py -- <glb> <texdir> <out_prefix>
import bpy,sys,os,math,glob
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; glb,texdir,out=a[:3]
extra=dict(x.split('=',1) for x in a[3:])
bpy.ops.wm.read_factory_settings(use_empty=True)
import json,struct
from mathutils import Matrix,Quaternion
def node_world(path,name):
    b=open(path,'rb').read(); n=struct.unpack_from('<I',b,12)[0]; g=json.loads(b[20:20+n])
    nodes=g['nodes']; par={}
    for i,nd in enumerate(nodes):
        for c in nd.get('children',[]): par[c]=i
    def local(nd):
        t=nd.get('translation',[0,0,0]); r=nd.get('rotation',[0,0,0,1]); sc=nd.get('scale',[1,1,1])
        return Matrix.Translation(t)@Quaternion((r[3],r[0],r[1],r[2])).to_matrix().to_4x4()@Matrix.Diagonal((*sc,1))
    i=[k for k,nd in enumerate(nodes) if nd.get('name')==name][0]; M=local(nodes[i])
    while i in par: i=par[i]; M=local(nodes[i])@M
    return M
gl=glb.split('+')
for gi,g in enumerate(gl):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=g)
    if gi>0:
        conv=Matrix.Rotation(math.radians(90),4,'X')
        Mh=node_world(gl[0],'Bip001-Head')
        new=[o for o in bpy.data.objects if o not in before and o.parent is None]
        # face placement from PMX registration (0.19 mm fit)
        fm=[float(x) for x in os.environ['FACEM'].split(',')]  # 12 numbers, row-major 3x4 (face_socket.py)
        Rf=Matrix([fm[0:4],fm[4:8],fm[8:12],[0,0,0,1]])
        rel=Mh.inverted()@Rf
        print("REL_TO_HEAD", [[round(x,4) for x in r] for r in rel])
        for o in new: o.matrix_world=conv@Rf@conv.inverted()@o.matrix_world

pal=[(0.9,0.3,0.3),(0.3,0.8,0.3),(0.3,0.4,0.95),(0.95,0.85,0.2),(0.8,0.3,0.9),(0.2,0.85,0.85),(1,0.6,0.2),(0.6,0.6,0.6),(0.5,0.25,0.1)]
tex={os.path.basename(p)[:-4].lower():p for p in glob.glob(texdir+'/**/*.png',recursive=True)}
mats=[m for m in bpy.data.materials]
info=[]
for i,m in enumerate(mats):
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); e=nt.nodes.new('ShaderNodeEmission')
    nt.links.new(e.outputs[0],o.inputs[0])
    key=m.name.lower().replace('_inst','').split('.')[0]
    if 'lv2' in os.path.basename(glb).lower(): key=key
    k2=key.replace('_inst_2','').replace('_inst','')
    k3=k2.replace('body02','body01').replace('body03','body01')
    t=extra.get(key) or tex.get(k3+'_d') or tex.get(k3) or tex.get(k2+'_d')
    if t:
        im=nt.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(t); nt.links.new(im.outputs[0],e.inputs[0]); info.append((m.name,'tex'))
    else:
        c=pal[i%len(pal)]; e.inputs[0].default_value=(*c,1); info.append((m.name,'color %s'%(c,)))
    m.use_backface_culling=False
print('MATS',info)
objs=[o for o in bpy.data.objects if o.type=='MESH' and o.users_collection and len(o.vertex_groups)>0]
for o in bpy.data.objects:
    if o.type=='MESH' and o not in objs: o.hide_render=True
import numpy as np
dg=bpy.context.evaluated_depsgraph_get(); pts=[]
for o in objs:
    me=o.evaluated_get(dg).to_mesh(); pts+= [o.matrix_world@v.co for v in me.vertices]
P=np.array([tuple(v) for v in pts]); mn=Vector(P.min(0)); mx=Vector(P.max(0))
print('BBOX',tuple(mn),tuple(mx))
c=(mn+mx)/2; h=max(mx-mn)
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH' if False else 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x=500; sc.render.resolution_y=750
w=bpy.data.worlds.new('w'); w.color=(0.15,0.15,0.15); sc.world=w
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=h*1.05
if os.environ.get('ZOOM'):
    cam.ortho_scale=0.35; c=Vector((0.03,0.0,1.52)); sc.render.resolution_x=600; sc.render.resolution_y=600
co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
for name,ang in [('profile',0),('front',90),('back',180),('profile2',-90+180+90)]:
    r=h*3; ax=math.radians(ang)
    co.location=(c.x+r*math.sin(ax), c.y-r*math.cos(ax), c.z)
    co.rotation_euler=(math.radians(90),0,ax)
    sc.render.filepath=out+'_'+name+'.png'; bpy.ops.render.render(write_still=True)
