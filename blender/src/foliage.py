"""滨海混交林。树木按主枝、侧枝、枝梢、羽状叶簇生成，每株在树根处实例化。"""
import bpy, geo, random
import numpy as np
from math import sin,cos,pi
from mathutils import Vector, Matrix
from functools import lru_cache

# 色板沿林斑分组，叶片背光时以透射为主，避免每片叶都有白亮的塑料反光。
palette=['5c6b37','485832','737637','6e7538','445c36','666938',
         '466040','607144','4c5732','747043','5d593e','646041',
         '56552e','737044','6f643e','666348','687137','424d27',
         '64612e','54602f','798040','486032','524732','526131']

@lru_cache(None)
def leaf(j,level):
    c=palette[j]
    m=bpy.data.materials.new('林带 · 叶序%02d · %s'%(j,('背阴','老叶','向阳','梢头')[level]))
    m.use_nodes=True
    t=m.node_tree
    t.nodes.clear()
    l=t.links.new
    def shade(gain):
        return tuple(min(.78,v*gain) for v in geo.color(c)[:3])+(1,)
    gain=(.78,1.19,1.69,2.27)[level]
    m.diffuse_color=shade(gain)
    info=geo.node(t,'ObjectInfo',-520,70)
    pigment=geo.node(t,'MixRGB',-280,70)
    pigment.inputs[1].default_value=shade(gain*.75)
    pigment.inputs[2].default_value=shade(gain*1.27)
    l(info.outputs['Random'],pigment.inputs[0])
    diffuse=geo.node(t,'BsdfDiffuse',15,120)
    diffuse.inputs['Roughness'].default_value=.76
    l(pigment.outputs[0],diffuse.inputs[0])
    back=geo.node(t,'BsdfTranslucent',10,-70)
    back.inputs[0].default_value=shade(gain*1.52)
    scatter=geo.node(t,'MixShader',300,60)
    scatter.inputs[0].default_value=.26
    l(diffuse.outputs[0],scatter.inputs[1])
    l(back.outputs[0],scatter.inputs[2])
    geo.surface(t,scatter.outputs[0])
    return m

def direction(a,z=0):
    return Vector((cos(a),sin(a),z))

def tree_sample(j,rng):
    r=rng.uniform
    brush=j>=16
    sparse=j in (12,13,14,15)
    kind=j%4
    span=(.39,.28,.36,.41)[kind]
    base=(.39,.24,.32,.35)[kind]
    if brush:
        span,base=.42,.055
    bark=geo.mat('树皮 · 银灰' if sparse else '树皮 · 栎褐','706257' if sparse else '514739',rough=.88,weather=.45,scale=43)
    tones=[leaf(j,i) for i in range(4)]
    up=Vector((0,0,1))
    lean=direction(r(0,6.28))*r(.015,.10)
    def trunk(t):
        return up*t+lean*t*t+Vector((.015*sin(9*t),.017*sin(6*t),0))
    # 连续变径树干，下部带根张和不规则截面
    def branch(path,radius,count):
        vs=[];fs=[]
        u=None
        for k,pt in enumerate(path):
            axis=(path[min(k+1,len(path)-1)]-path[max(0,k-1)]).normalized()
            u=axis.orthogonal().normalized() if u is None else (u-u.dot(axis)*axis).normalized()
            v=axis.cross(u)
            for m in range(count):
                a=m*2*pi/count
                scale=1+.083*sin(a*3+k*.13)+.045*sin(a*5-k*.19)
                vs.append(tuple(pt+(u*cos(a)+v*sin(a))*radius[k]*scale))
                if k:
                    t=k*count+m;w=k*count+(m+1)%count
                    fs.append((t-count,w-count,w,t))
        geo.mesh(vs,fs,bark,True)
    branch([trunk(k*.032) for k in range(25)],[(.011 if brush else .018)*(1-.037*k+(.52/(k+1)**2)) for k in range(25)],16)
    # 外倾枝杈，树体下部出枝较长。叶片围绕各自的小枝扭转并沿法线下垂。
    arms=15 if brush else (13,15,14,13)[kind]
    for k in range(arms):
        s=k/arms
        a=k*2.40+r(-.48,.48)
        d=span*r(.65,1.08)*(1-.96*s**((3.6,1.55,2.2,3.0)[kind]))
        z=base+(.838-base)*s+r(-.046,.046)
        start=trunk((.025 if brush else .147)+s*(.37 if brush else .471))
        end=trunk(z)+direction(a)*d*.57-up*(.052 if brush else .092)
        elbow=start.lerp(end,.5)+direction(a+pi/2)*r(-.038,.038)
        path=[]
        for n in range(10):
            t=n/9
            path.append(start*(1-t)**2+elbow*(2*t*(1-t))+end*t*t)
        branch(path,[(.010-.00072*n)*(1-s*.58) for n in range(10)],10)
        for f in range(5):
            phi=a+(f-2)*r(.41,.71)
            delta=direction(phi)*r(.052,.161)+up*r(.031,.174)
            joint=end+delta*.55+direction(phi+pi/2)*r(-.043,.042)
            head=end+delta
            geo.rod(end,joint,.0035,bark,10)
            geo.rod(joint,head,.0024,bark,10)
            size=r(.076,.129)
            reach=r(.84,1.28)
            # 落叶种只留少数枝梢。避免把叶冠简化成封闭体。
            for u in range(15):
                angle=phi+u*2.4
                rise=r(-.67,.97)+(kind==1)*.37
                stem=direction(angle,rise)*size*r(.43,1.16)
                p=head if u<11 else joint
                q=p+stem
                geo.rod(p,q,.00141 if sparse else .00114,bark,7)
                if sparse and rng.random() < (.89 if j==15 else .59):
                    geo.rod(q,q+stem*.38+up*.032,.00084,bark,3)
                    continue
                tone=s*.64+rise*.38+f*.032+r(-.55,.44)
                vs=[];fs=[]
                for pair in range(4):
                    t=.28+pair*.21
                    for sign in (-1,1):
                        origin=p+stem*(t+.03*sign)
                        yaw=angle+sign*r(.46,1.35)
                        length=reach*r(.023,.039)
                        axis=direction(yaw,r(-.56,.73)+.19*rise)*length
                        tangent=direction(yaw+pi/2,r(-.62,.62))*length*r(.22,.39)
                        # 叶脉弯曲，叶缘微卷，两侧错开，叶尖下垂
                        start_i=len(vs)
                        vs.append(tuple(origin))
                        for n in range(1,5):
                            t=n/5
                            mid=origin+axis*t+up*length*(.12*sin(pi*t)-.085*t*t)
                            half=tangent*(sin(pi*t)**.69*(1.17-.44*t))
                            vs.extend((tuple(mid-half+up*.044*length),tuple(mid),tuple(mid+half+up*length*(.045+.061*sin(t*4+angle)))))
                            a0=len(vs)-3
                            if n==1:
                                fs.extend([(start_i,a0,a0+1),(start_i,a0+1,a0+2)])
                            else:
                                for e in [a0,a0+1]:fs.append((e-3,e,e+1,e-2))
                        vs.append(tuple(origin+axis-up*length*.085))
                        fs.extend([(a0,a0+3,a0+1),(a0+1,a0+3,a0+2)])
                geo.mesh(vs,fs,tones[min(3,max(0,int(1.24+tone*1.19)))],True)

def distribute():
    # 同一路段的颜色彼此接近。乔木、灌木分开处理，避免所有高度共用一个树形。
    groups=[[] for _ in palette]
    rng=random.Random(875)
    r=rng.uniform
    for batch in geo.plants:
        for x,y,h in batch:
            patch=sin(x*.063+y*.022)+.64*cos(y*.082-x*.031)
            gate=patch+r(-.73,.73)
            shrub=h<2.9
            west=x<-170 and -235<y<262
            wild=west or x>384
            if shrub:
                j=16+int((2*(gate+2.42)+rng.random()*2)%8)
            elif west and r(-.76,1)<.09+gate*.29:
                j=rng.randrange(12,16)
            elif rng.random()<(.061 if wild else .019):
                j=rng.randrange(12,15)
            else:
                j=rng.randrange(4)+(0 if gate>.68 else 4 if gate>-.78 else 8)
            w=r(.79,1.17)
            if west:
                h*=r(.72,1.05)
            if shrub:
                w*=r(.94,1.35)
            elif not wild:
                w*=r(.76,1.12)
            # 69、78 帧可见两处空地。留出不规则林缘，保留灌草和零散枯枝。
            if -332<x<-184 and -111<y<186:
                boundary=1+.19*sin(.38*x+.27*y)+.11*cos(.71*x-.31*y)
                gap=min(((x+244)/12)**2+((y-102)/13)**2,
                        ((x+289)/17)**2+((y-125)/12)**2)
                if gap<boundary:
                    if gap<.69 or h>2.3:continue
                elif not shrub:
                    # 西林中部偏黄绿，近路一侧是较暗的常绿乔木。
                    remap=(j*7+int(abs(x+2*y)))%10
                    if x<-208 and y<144 and remap<7:
                        j=(0,2,3,7,2,3,0)[remap]
                        w*=1.073
                    elif x>=-208 and remap<6:
                        j=(1,4,6,7,4,6)[remap]
            groups[j].append((x,y,h,w))
            # 林缘自然更新的低矮灌木，范围限定在西侧杂林内
            if west and x<-195 and h>5 and rng.random()<.75:
                groups[rng.randrange(16,24)].append((x+r(-3.5,3.5),y+r(-3.6,3.6),r(1.1,4.3),r(1.15,1.72)))
    return groups

def canopy():
    geo.flush()
    base=geo.collection('苗木样本 · 可编辑树冠')
    forest=geo.collection('林带 · 乔灌木实例')
    groups=distribute()
    for j,pts in enumerate(groups):
        if not pts:continue
        rng=random.Random(916+j)
        r=rng.uniform
        geo.active=base
        geo.label=label=('乔木' if j<16 else '灌木')+' · %02d'%j
        tree_sample(j,rng)
        prototype=geo.flush()
        prototype.data.transform(Matrix.Translation(prototype.location.copy()))
        prototype.location=(0,0,-50-j)
        me=bpy.data.meshes.new(label+' · 落点')
        me.from_pydata([(x,y,-.071) for x,y,h,w in pts],[],[])
        scales=[];rotations=[]
        for x,y,h,w in pts:
            scales.extend((h*w,h*w*r(.77,1.23),h*r(.86,1.07)))
            rotations.extend((r(-.103,.103),r(-.12,.12),r(0,2*pi)))
        for key,data in [('冠幅和高度',scales),('朝向',rotations)]:
            attr=me.attributes.new(key,'FLOAT_VECTOR','POINT')
            attr.data.foreach_set('vector',np.asarray(data,dtype='f'))
        ob=bpy.data.objects.new(label+' · 林地',me)
        forest.objects.link(ob)
        t=bpy.data.node_groups.new(label+' · 按高度实例化','GeometryNodeTree')
        t.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
        t.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        def gn(k,x,y):
            n=t.nodes.new(k);n.location=(x,y);return n
        a=gn('NodeGroupInput',-510,250);z=gn('NodeGroupOutput',390,160)
        ins=gn('GeometryNodeInstanceOnPoints',100,180)
        info=gn('GeometryNodeObjectInfo',-460,0)
        info.inputs['Object'].default_value=prototype
        link=t.links.new
        link(a.outputs[0],ins.inputs[0])
        link(info.outputs['Geometry'],ins.inputs['Instance'])
        link(ins.outputs[0],z.inputs[0])
        for idx,(key,socket) in enumerate((('冠幅和高度','Scale'),('朝向','Rotation'))):
            h=gn('GeometryNodeInputNamedAttribute',-240,-210-idx*158)
            h.data_type='FLOAT_VECTOR'
            h.inputs['Name'].default_value=key
            link(h.outputs['Attribute'],ins.inputs[socket])
        ob.modifiers.new('苗木实例','NODES').node_group=t
    print('林木株数',sum(map(len,groups)),flush=True)
