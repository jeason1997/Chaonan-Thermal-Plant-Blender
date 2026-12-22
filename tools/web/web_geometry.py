"""从同一份主工程提取可见几何、手动天气、原航线和蓝调时刻的实际灯光。"""
from pathlib import Path
import sys, subprocess, json, os

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
# 通过 Blender -P 运行时，工具目录不会自动加入模块搜索路径。
sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT/'blender/src')]
from flight_render import PROJECT
PROJECT=(ROOT/os.environ.get("CN_WEB_BLEND",str(PROJECT.relative_to(ROOT)))).resolve()
from master_queue import child_env,executable

CACHE=ROOT/'tmp/web/export'

def launch():
    CACHE.mkdir(exist_ok=True,parents=True)
    args=[str(executable()),'-b','--factory-startup','--disable-autoexec','-t','2',
          str(PROJECT.relative_to(ROOT)),'--python-exit-code','5','-P',
          str(Path(__file__).resolve().relative_to(ROOT)),'--',*sys.argv[1:]]
    env=child_env()
    for k in ('TMP','TEMP','TMPDIR','HOME','USERPROFILE','BLENDER_USER_RESOURCES','OPTIX_CACHE_PATH',
              'CUDA_CACHE_PATH','LOCALAPPDATA','XDG_CACHE_HOME'):env[k]=str(CACHE)
    env.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    with (CACHE/'extract.log').open('w',encoding='utf8') as fp:
        subprocess.run(args,cwd=ROOT,env=env,check=True,stdout=fp,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)

def run():
    import bpy,numpy as np,draft_geometry as draft
    draft.np=np
    draft.bpy=bpy
    if not bpy.app.background or Path(bpy.data.filepath).resolve()!=PROJECT:
        raise RuntimeError('只能在指定工程的后台进程中导出')
    sc=bpy.context.scene
    if '--inspect' in sys.argv:
        from collections import Counter
        mats=Counter()
        for ob in sc.objects:
            if ob.type!='MESH' or ob.hide_render:continue
            mi=draft.field(ob.data.polygons,'material_index',1,'i') if ob.data.polygons else []
            for i,count in enumerate(np.bincount(mi,minlength=len(ob.data.materials))):
                if i<len(ob.data.materials) and ob.data.materials[i]:mats[ob.data.materials[i]]+=int(count)
        for m,n in mats.most_common():
            print(n,bytes(draft.rgba(m)[:3]).hex(),draft.kind(m.name),m.name,flush=True)
        print('灯',Counter(o.data.type for o in sc.objects if o.type=='LIGHT'),flush=True)
        return
    export(sc,draft)

def kind(name,original):
    # 保留预演既有的灯光、窗玻璃、水体、树叶、筒身等编号。
    tag=original(name)
    if tag==1 and '沥青' not in name:return 21
    if tag:return tag
    # 车辆清漆、隔热玻璃与橡胶独立于墙面及带窗帘的建筑玻璃。
    if name.startswith('厂车 · '):
        label=name.removeprefix('厂车 · ')
        if label.startswith('夹层车窗'):return 25
        if label.startswith(('胎侧','轮胎','密封条','车门胶边','织物','座椅')):return 26
        if label.startswith(('驾驶室','清漆面','赭红烤漆','象牙白','蓝绿漆','烟灰漆','厢梁','积灰顶盖')):return 24
        if label.startswith(('制动灯罩','近光灯罩','转向灯罩','红反光膜','安全黄','小型车牌')):return 27
    if name.startswith('厂务 · 风机基础混凝土'):return 13
    if name.startswith(('钢板漆 · 户外低压箱','钢板漆 · 缓冲罐','铸铁 ·','耐候漆 · 防撞黄')):return 15
    if name.startswith(('密封橡胶 · ','灯壳 · 防水胶圈')):return 26
    if name.startswith('土面 · '):return 18
    if name.startswith(('厂务 · 叶片旧铝漆','厂务 · 护栏钝化层','厂务 · 旗杆转环','厂务 · 锌花风筒',
                        '厂务 · 旧紧固件','厂务 · 风道内衬','厂车 · 阳极氧化铝','厂车 · 拉丝不锈钢',
                        '厂车 · 压花铝板','厂车 · 底盘大梁','厂车 · 后视镜')):return 15
    if name.startswith(('环厂道路','汽机间磨损地坪','混凝土 · 散水坡')):return 21
    if name.startswith(('煤棚 · 风化烤漆钢板','锅炉四 · 烤漆钢板','锅炉五 · 旧漆面','锅炉罩 · 海蓝彩钢',
                        '输送机海蓝彩钢','转运站 · 鲜蓝板','除尘顶盖','雨棚 · 青蓝')):return 11
    if name.startswith(('耐候漆 · 折板','控制室 · 白色压型钢板','锅炉浅灰铝皮屋面','气楼 · 覆灰铝锌板',
                        '锅炉 · 炉墙银灰护板','吸收塔 · 铝皮护套','锅炉 · 灰色隔热板','印染车间 · 低光泽彩钢板',
                        '输煤廊浅色聚酯漆','汽机间护板','压型板','烟道 · 浅色外护板','金属大跨盖板',
                        '除尘器 · 铝板护套','浅灰聚酯 · 局部换板')):return 12
    if name.startswith(('混凝土','水泥','抹灰 · 水泥砂浆','门楼 · 花岗岩','行政院 · 旧石砖','风化外墙与铺面')):return 13
    if name.startswith(('面砖','北区 · 窗洞侧边')):return 14
    if name.startswith(('结构钢','积锈','不锈钢','镀锌','烟囱 · 旧钢桁架','铝材','锌铁','锅炉 · 灰色支架',
                        '锅炉 · 浅灰型材','高温管铝箔','耐候漆 · 老铁件','烟道压边','平台 · 漫反射银漆',
                        '印染车间 · 锁边','检修平台积灰','耐候漆 · 帘片','耐候漆 · 卷帘','旧门环')):return 15
    if name.startswith(('田垄','翻耕旧土')):return 16
    if name.startswith('山林 · 远岫'):return 17
    if name.startswith(('郊野','潮滩','变电区石屑','堆场 · 砂砾铺装','坡土','裸地','枯草与地衣',
                        '铺装 · 村落夯土','渣土与砂砾','林下落叶与泥土','球场 · 磨损面层')):return 18
    if name.startswith(('抹灰','门厅 · 浅灰涂料','色样 · c9b39a','色样 · b9ac9d','色样 · 927567',
                        '色样 · d6c0a1','色样 · aa9e92')):return 19
    if name.startswith(('屋面水泥','防水卷材 · 旧屋面','耐候漆 · 农舍屋面','瓦陶','赭红陶瓦','女儿墙 · 外露平顶')):return 20
    return 0

def export(sc,draft):
    import bpy,numpy as np
    from web_scene import export_scene
    export_scene(sc,CACHE,draft,kind)
    # 按空间批次完整回读，核验坐标、着色标记和磁盘跨度。
    table=json.loads((CACHE/'mesh.json').read_text('utf8'))
    raw=np.memmap(CACHE/'mesh.bin',mode='r',dtype='<f4').reshape(-1,4)
    prev=0
    counts=np.zeros(64,'i8')
    for offset,count,*bb in table:
        assert offset==prev and count%3==0
        part=raw[offset:offset+count]
        p=part[:,:3]
        assert np.array_equal(np.r_[p.min(axis=0),p.max(axis=0)],bb)
        tag=part.view('u1')[:,12:16].reshape(-1,3,4)
        assert np.all(tag[:,:,3]==tag[:,:1,3])
        counts+=np.bincount(tag[:,0,3],minlength=64)
        prev+=count
    assert prev==len(raw) and counts.sum()>0
    print('网页缓存回读完成',len(table),counts.tolist(),flush=True)

if __name__=='__main__':
    if 'bpy' in sys.modules:run()
    else:launch()
