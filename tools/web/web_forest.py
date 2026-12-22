"""从山海工程读取树种和实例，CPU 投影真枝叶并打包成浏览器可离线加载的透明图集。"""
from pathlib import Path
import base64,io,json,os,sys,subprocess
import numpy as np

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'blender/src'))
CACHE=ROOT/'tmp/web/forest'

def relative_path(key,default):
    value=Path(os.environ.get(key) or default)
    if value.anchor or not (ROOT/value).resolve().is_relative_to(ROOT):
        raise ValueError(f'{key} 必须是工程目录内的相对路径')
    return (ROOT/value).resolve()

def project_path():
    from flight_render import PROJECT
    path=relative_path('CN_WEB_BLEND',PROJECT.relative_to(ROOT))
    if path.suffix.lower()!='.blend' or not path.is_file():
        raise FileNotFoundError(f'找不到要同步的工程 {path.relative_to(ROOT)}')
    return path

TARGET=relative_path('CN_WEB_ASSETS','web/assets')/'forest.js'
# 保留常绿、疏叶、灌木三个族群，24 个原始编号按株形和叶色归到 16 个格。
SPECIES=[0,1,2,3,4,5,6,7,9,11,12,14,16,18,20,22]
MAP=[0,1,2,3,4,5,6,7,4,8,5,9,10,10,11,11,12,13,13,12,14,14,15,15]
SIZE=512
S=SIZE*2

def world_points(centers,size,rotation,world,j):
    # 落点受父级、约束与组本身共同影响。实例绕自身旋转之后才应用组变换。
    pos=centers@world[:3,:3].T+world[:3,3]
    basis=world[:3,:3]@rotation
    height=np.linalg.norm(basis[:,:,2],axis=1)
    axis=basis[:,:,2]/np.maximum(height[:,None],1.e-12)
    # 图集保持直立。取垂直树干的横向截面，保留非等比缩放和朝向对冠幅的影响。
    lateral=np.array([1.,0.,0.])-axis*axis[:,:1]
    vertical=np.linalg.norm(lateral,axis=1)<1.e-5
    lateral[vertical]=np.array([0.,1.,0.])-axis[vertical]*axis[vertical,1:2]
    lateral/=np.maximum(np.linalg.norm(lateral,axis=1)[:,None],1.e-12)
    width=np.linalg.norm(np.einsum('ni,nij->nj',lateral,basis[:,:,:2])*size[:,:2],axis=1)
    height*=np.abs(size[:,2])
    # 沿用旧缓存列结构，世界空间冠幅已包含旋转，不再叠加局部角度。
    points=np.c_[pos,width,width,height,np.zeros_like(pos),np.full(len(pos),j)]
    return points[(width>1.e-5)&(height>1.e-5)]

def render_collections(layer):
    if layer.exclude or layer.hide_viewport or layer.collection.hide_render or layer.collection.hide_viewport:
        return
    yield layer.collection
    for child in layer.children:
        yield from render_collections(child)

def read_scene():
    import bpy
    from mathutils import Euler
    import draft_geometry as g
    if not bpy.app.background or project_path()!=Path(bpy.data.filepath).resolve():
        raise RuntimeError('仅限在指定工程的后台进程中读取林木')
    g.np=np
    g.bpy=bpy
    # 与网页几何采样同一帧，读取包含父级和约束的最终世界矩阵。
    bpy.context.scene.frame_set(min(bpy.context.scene.frame_end,3655))
    layer=bpy.context.view_layer
    layer.update()
    visible=set(render_collections(layer.layer_collection))
    depsgraph=bpy.context.evaluated_depsgraph_get()
    allpts=[]
    saved=set()
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or '冠幅和高度' not in ob.data.attributes:continue
        if ob.hide_render or not ob.visible_camera or not ob.visible_get(view_layer=layer):continue
        if visible.isdisjoint(ob.users_collection):continue
        me=ob.data
        if not len(me.vertices):continue
        proto=next((node.inputs['Object'].default_value for mod in ob.modifiers
                    if mod.type=='NODES' and mod.show_render and mod.show_viewport and mod.node_group
                    for node in mod.node_group.nodes if node.type=='OBJECT_INFO' and not node.mute
                    and node.inputs['Object'].default_value),None)
        if not proto or proto.type!='MESH' or not len(proto.data.polygons):continue
        j=int(proto.name.split(' · ')[1].split('.')[0])
        if not 0<=j<len(MAP):raise ValueError(f'未识别的苗木样本 {proto.name}')
        centers=g.field(me.vertices,'co',3)
        size=g.vector(me,'冠幅和高度')
        angle=g.vector(me,'朝向')
        rotation=np.asarray([Euler(a,'XYZ').to_matrix() for a in angle],dtype='f8')
        world=np.asarray(ob.evaluated_get(depsgraph).matrix_world,dtype='f8')
        points=world_points(centers,size,rotation,world,j)
        if not len(points):continue
        allpts.append(points)
        if j in saved:continue
        saved.add(j)
        pm=proto.data
        xyz=g.field(pm.vertices,'co',3)
        ids=g.field(pm.loop_triangles,'vertices',3,'i')
        face_ids=g.field(pm.loop_triangles,'polygon_index',dtype='i')
        material=g.field(pm.polygons,'material_index',dtype='i')[face_ids]
        colors=np.array([g.rgba(m) for m in pm.materials],'u1')[material]
        np.savez(CACHE/f'p{j}.npz',xyz=xyz,ids=ids,colors=colors)
        print(proto.name,len(xyz),len(ids),len(me.vertices),flush=True)
    allpts=np.concatenate(allpts) if allpts else np.empty((0,10))
    assert np.isfinite(allpts).all()
    print('实际落点',len(allpts),flush=True)
    np.save(CACHE/'forest.npy',allpts)

def extract():
    source=project_path()
    from master_queue import executable,child_env
    env=child_env()
    for k in ('TMP','TEMP','TMPDIR','HOME','USERPROFILE','BLENDER_USER_RESOURCES','OPTIX_CACHE_PATH',
              'CUDA_CACHE_PATH','LOCALAPPDATA','XDG_CACHE_HOME'):env[k]=str(CACHE)
    env.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    args=[str(executable()),'-b','--factory-startup','--disable-autoexec','-t','2',str(source.relative_to(ROOT)),
          '--python-exit-code','5','-P',str(Path(__file__).resolve().relative_to(ROOT))]
    with (CACHE/'read.log').open('wb') as log:
        subprocess.run(args,env=env,cwd=ROOT,check=True,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)

def project(j):
    from scipy.ndimage import gaussian_filter
    from PIL import Image,ImageDraw
    with np.load(CACHE/f'p{j}.npz') as data:
        pos=data['xyz'];ids=data['ids'];colors=data['colors']
    # 选正侧面之间枝条较舒展的方位。根部始终保留在图块下缘中心。
    def orientation(a):
        c,s=np.cos(a),np.sin(a)
        return np.array([[c,-s,0],[s,c,0],[0,0,1]],'f')
    views=[orientation(t) for t in np.arange(0,3.14,np.pi/9)]
    def spread(view):
        h=pos[::16]@view[:,0]
        return h.std()-.22*abs(h.min()+h.max())
    view=max(views,key=spread)
    if j%2:view[:,1]*=-1
    pts=pos@view
    width,height=np.max(abs(pts[:,0]))*2.04,pts[:,2].max()*1.02
    tri=pts[ids]
    centers=tri.mean(axis=1)
    cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area=np.linalg.norm(cross,axis=1)
    normals=cross/np.maximum(area[:,None],1.e-10)
    # 三维叶面积密度沿上方和侧上方累积，保留梢头光斑和下层枝叶自遮蔽。
    ind=np.floor((centers+[.75,.75,.24])*64).clip(0,95).astype(int)
    ix,iy,iz=ind.T
    density=np.zeros((96,96,96),'f')
    leaves=colors[:,3]==7
    np.add.at(density,(ix,iy,iz),area*2048*np.where(leaves,.72,.94))
    den=gaussian_filter(density,1.45)
    top=den[:,:,::-1].cumsum(axis=2)[:,:,::-1][ix,iy,iz]
    front=den[:,::-1,:].cumsum(axis=1)[:,::-1,:][ix,iy,iz]
    side=den.cumsum(axis=0)[ix,iy,iz]
    light=(.41*np.exp(-top*.98)+.31*np.exp(-side*.82)+.28*np.exp(-front*.49))
    fac=abs(normals@np.array([-.44,.33,.83],'f'))
    warm=np.maximum(0.,centers[:,2]/height)
    factor=(.54+.56*light+.11*warm)*(.88+.26*fac)
    # 叶色沿用原模型分层材质，少量提高蓝绿色分量以模拟透射天光。
    pigment=colors[:,:3].astype('f')
    pigment[leaves]=pigment[leaves]*[.94,1.07,1.03]+[0,4,5]
    pigment*=factor[:,None]
    pigment+=np.c_[1.-light,1.-light,1.-light]*[4,8,13]
    pigment=np.clip(pigment,0,255).astype('u1')
    uv=(pts[:,[0,2]]*[S/width,-(S-2)/height]+[S*.5,S-2]).round().astype('i')
    pixel=uv[ids].reshape(-1,6)
    order=centers[:,1].argsort(kind='stable')
    im=Image.new('RGBA',(S,S))
    painter=ImageDraw.Draw(im)
    for xy,col in zip(pixel[order].tolist(),pigment[order].tolist()):
        painter.polygon(xy,fill=(*col,255))
    im=im.resize((SIZE,SIZE),Image.Resampling.LANCZOS)
    alpha=im.getchannel('A').point(lambda v:min(255,max(0,(v-11)*1.1)))
    im.putalpha(alpha)
    return im,width,height

def build():
    from PIL import Image
    sheet=Image.new('RGBA',(4*SIZE,4*SIZE))
    data=np.load(CACHE/'forest.npy')
    present=sorted(set(data[:,9].astype(int)))
    sizes=[]
    for i,preferred in enumerate(SPECIES):
        # 删除主样本对应的树组后，只从本次真实可见的同族样本中选图，绝不复用上次残留的图。
        j=preferred if preferred in present else next((k for k in present if MAP[k]==i),None)
        if j is None:
            sizes.append((0.,0.))
            continue
        im,w,h=project(j)
        sizes.append((w,h))
        sheet.paste(im,((i%4)*SIZE,(i//4)*SIZE))
        print('投影完成',i,j,round(w,2),round(h,2),flush=True)
    # 保留树木位置、纵横缩放和高度。贴图代表同树族的不同叶色与冠幅。
    j=data[:,9].astype(int)
    idx=np.take(MAP,j)
    w,h=np.array(sizes)[idx].T
    a=data[:,8]
    scale=np.sqrt((data[:,3]*np.cos(a))**2+(data[:,4]*np.sin(a))**2)
    gain=np.random.default_rng(3312).uniform(.88,1.12,len(data))
    arr=np.c_[data[:,:3],w*scale,h*data[:,5],idx,gain]
    assert np.isfinite(arr).all() and np.all(arr[:,3:5]>0) and np.all(idx<16)
    trees=arr.round(3).tolist()
    for t in trees:t[5]=int(t[5])
    # 与原图层一起保留离线复查缩略图。WebP 使用独立的无损透明通道。
    preview=Image.new('RGB',sheet.size,'#aabcca')
    preview.paste(sheet,mask=sheet.getchannel('A'))
    preview.resize((1120,1120),Image.Resampling.LANCZOS).save(CACHE/'preview.jpg',quality=93)
    sheet.save(CACHE/'forest.webp',quality=94,method=4,exact=True)
    raw=(CACHE/'forest.webp').read_bytes()
    with Image.open(io.BytesIO(raw)) as check:
        assert check.mode=='RGBA' and check.size==sheet.size and check.getextrema()[3]==(0,255 if trees else 0)
    pack={'atlas':'data:image/webp;base64,'+base64.b64encode(raw).decode('ascii'),'columns':4,'rows':4,'trees':trees}
    payload=json.dumps(pack,separators=(',',':'),allow_nan=False)
    TARGET.parent.mkdir(exist_ok=True,parents=True)
    stage=CACHE/'forest.js.part'
    stage.write_text('window.CN_FOREST='+payload+';\n','utf8')
    stage.replace(TARGET)
    print('实际树木',len(trees),'网页数据',TARGET.stat().st_size,flush=True)

if __name__=='__main__':
    if 'bpy' in sys.modules:read_scene()
    else:
        CACHE.mkdir(exist_ok=True,parents=True)
        if '--cached' not in sys.argv:extract()
        if '--extract' not in sys.argv:build()
