"""沿街入口陶盆。盆底居中，尺寸为米，复用当前构件的实例坐标。"""
from math import sin,cos,pi
from random import Random
from geo import mat,mesh,node


def planter():
    rng=Random(135)
    r=rng.uniform
    def finish(name,c,rough,grain,transmission=0):
        m=mat('庭院盆栽 · '+name,c,rough=rough,weather=.24,scale=grain)
        if m.get('盆栽材质'):return m
        t=m.node_tree
        p=next(a for a in t.nodes if a.type=='BSDF_PRINCIPLED')
        link=t.links.new
        if transmission:
            # 保留场景雾组，叶背只散射穿过叶片的日光。
            dest=p.outputs[0].links[0].to_socket
            leaf=node(t,'BsdfTranslucent',504,-224)
            link(p.inputs[0].links[0].from_socket,leaf.inputs['Color'])
            blend=node(t,'MixShader',677,53)
            blend.inputs[0].default_value=transmission
            link(p.outputs[0],blend.inputs[1])
            link(leaf.outputs[0],blend.inputs[2])
            link(blend.outputs[0],dest)
        else:
            pores=node(t,'TexNoise',-350,-373)
            pores.inputs['Scale'].default_value=178
            pores.inputs['Detail'].default_value=3.5
            tex=node(t,'TexCoord',-570,-370)
            link(tex.outputs['Object'],pores.inputs[0])
            bump=node(t,'Bump',95,-312)
            bump.inputs['Distance'].default_value=.0018
            bump.inputs['Strength'].default_value=.38
            link(pores.outputs[0],bump.inputs['Height'])
            link(bump.outputs[0],p.inputs['Normal'])
        m['盆栽材质']=True
        return m

    clay=finish('烧制红陶','ac6043',.79,9)
    soil=finish('腐殖土','48372b',.96,45)
    colours=[finish('长叶 '+c,c,.47,8,.26) for c in
             ('3d5825','536c31','667c34','41602e','728c42')]
    vein=finish('叶中脉','8f9e55',.53,14,.15)
    tip=finish('干叶缘','966536',.84,27,.09)

    # 旋转剖面，从圈足到翻边内壁，口径约 52 厘米。
    rings=[(.158,.006),(.166,.009),(.169,.017),(.17,.032),(.178,.04),
           (.207,.167),(.239,.319),(.241,.336),(.254,.341),(.259,.348),
           (.259,.378),(.256,.388),(.25,.392),(.236,.392),(.229,.386),
           (.227,.378),(.226,.351),(.223,.34)]
    n=52
    v=[(p*cos(2*pi*k/n),p*sin(2*pi*k/n),z) for p,z in rings for k in range(n)]
    f=[tuple(reversed(range(n)))]
    for i in range(len(rings)-1):
        for k in range(n):
            a=i*n+k;b=i*n+(k+1)%n
            f.append((a,b,b+n,a+n))
    mesh(v,f,clay,True)
    ground=[(.226*cos(2*pi*k/n),.226*sin(2*pi*k/n),r(.355,.359)) for k in range(n)]
    ground.append((0,0,.373))
    mesh(ground,[(k,(k+1)%n,n) for k in range(n)],soil,True)
    for j in range(22):
        a=r(0,2*pi);d=r(.09,.21);u=r(.004,.012)
        x,y=d*cos(a),d*sin(a)
        z=.373-.072*d
        mesh([(x+u*cos(k*pi/2),y+u*.8*sin(k*pi/2),z-.002) for k in range(4)]+[(x,y,z+u*.73)],
             [(k,(k+1)%4,4) for k in range(4)],('5e4832','342d23','846746')[j%3])

    # 弧长参数化中心线。老叶向外弯垂，新叶较直。横向曲率和扭角沿叶长变化。
    for j in range(44):
        age=(j+.5)/44
        a=j*2.39996+r(-.12,.12)
        ca,sa=cos(a),sin(a)
        length=r(.63,.84)-.098*age
        start=.052+.47*age+r(-.04,.04)
        bend=.21+2.18*age+r(-.12,.095)
        radius=length/bend
        root=.018+age*.09
        twist=r(-.74,.74)
        phase=r(0,2*pi)
        width=r(.034,.053)
        dry=age>.53 and rng.random()<.52
        v=[];f=[];rib=[];rf=[];dead=[]
        for k in range(17):
            t=k/16
            angle=start+bend*t
            arc=root+.836*radius*(cos(start)-cos(angle))
            z=.353+radius*(sin(angle)-sin(start))
            sway=.038*t*sin(phase+3*t)
            w=.0008+width*(.2*(1-t)+sin(t*pi)**.73)*(1-.16*t)
            roll=twist*t+.127*sin(phase+5*t)
            def point(u,lift):
                # 叶片边缘向内卷，叶尖有轻微波浪。
                side=u*cos(roll)-lift*sin(roll)+sway
                normal=u*sin(roll)+lift*cos(roll)
                radial=arc-normal*cos(angle)
                return (radial*ca-side*sa,radial*sa+side*ca,z+.836*normal*sin(angle))
            for i in (-1,-.61,-.21,0,.21,.61,1):
                lift=w*(.29*i*i+.074*abs(i)**3*sin(16*t+phase+i))
                v.append(point(w*i,lift))
            for sign in (-1,1):
                rib.append(point(sign*min(w*.23,.0017*(1-t)+.00021),min(w*.22,.00083)))
            if k:
                for i in range(6):
                    q=(k-1)*7+i
                    row=(q,q+7,q+8,q+1)
                    (dead if dry and k==16 and (i<2 or j%3==0) else f).append(row)
                q=(k-1)*2
                rf.append((q,q+2,q+3,q+1))
        colour=colours[min(4,int(r(.15,3.25)+1.48*(1-age)))]
        if dead:
            for faces,material in ((f,colour),(dead,tip)):
                ids=sorted({i for face in faces for i in face})
                remap={i:k for k,i in enumerate(ids)}
                mesh([v[i] for i in ids],[tuple(remap[i] for i in face) for face in faces],material,True)
        else:
            mesh(v,f,colour,True)
        mesh(rib,rf,vein,True)
