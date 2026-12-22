"""厂区接驳车和车棚内的轿车。局部 +X 朝车头，Z 从铺装表面起算。"""
from math import pi, sin, cos, sqrt
from functools import lru_cache

from corners import chamfer
from geo import mat, mesh, node


def span(n, a=0., b=1.):
    return [a+(b-a)*i/n for i in range(n+1)]


def mix(a,b,t):
    return a+(b-a)*t


@lru_cache(None)
def finish(tone):
    # 保持原停车区的配色。夹层玻璃和铝合金沿用网页导出器的材质分类。
    paint=mat('厂车 · 清漆面 '+tone,tone,.34,.27,.09,3.1)
    glass=mat('厂车 · 夹层车窗 · 隔热膜','40535e',.3,.092,0)
    bs=next(n for n in paint.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Coat Weight'].default_value=.75
    bs.inputs['Coat Roughness'].default_value=.105
    nt=glass.node_tree
    if not any(n.type=='MIX_SHADER' for n in nt.nodes):
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        target=bs.outputs[0].links[0].to_socket
        bs.location=(130,120)
        through=node(nt,'BsdfTransparent',130,-210)
        through.inputs[0].default_value=(.63,.75,.77,1.)
        layer=node(nt,'MixShader',530,0)
        layer.inputs[0].default_value=.59
        nt.links.new(bs.outputs[0],layer.inputs[1])
        nt.links.new(through.outputs[0],layer.inputs[2])
        nt.links.new(layer.outputs[0],target)
    return paint,glass


def parked(x,y,road,tone,mpv=False,north=False):
    paint,glass=finish(tone)
    trim=mat('厂车 · 车门胶边','131616',.15,.4,0)
    tyre=mat('厂车 · 胎侧','222222',0,.78,.13,32.)
    chrome=mat('厂车 · 阳极氧化铝 · 亮条','b7c1c4',.86,.21,.063,4.)
    mirror=mat('厂车 · 后视镜 · 镜片','a2b2b5',.95,.085,0)
    liner=mat('厂车 · 织物','343435',0,.84,.16,76.)
    steel=mat('厂车 · 阳极氧化铝 · 刹车盘','646569',.74,.46,.07,15.)
    red=mat('厂车 · 制动灯罩','ac1418',.36,.16,0)
    lens=mat('厂车 · 近光灯罩','d3d8d5',.5,.16,0)
    amber=mat('厂车 · 转向灯罩','da7621',.25,.24,0)
    plate=mat('厂车 · 小型车牌','224088',.09,.34,0)
    # 纵向加长接驳车，车轮单独按圆形放样，避免随轴距一起拉伸。
    length=1.094 if mpv else 1.
    sides=(-1,1)

    def emit(v,f,c,smooth=True):
        if north:
            verts=[(x-b,y+a*length,road+h) for a,b,h in v]
        else:
            verts=[(x+a*length,y+b,road+h) for a,b,h in v]
        mesh(verts,f,c,smooth)

    def block(pos,size,color,r=.012):
        chamfer(pos,size,color,min(r,min(size)*.41),0,lambda v,f,c:emit(v,f,c,False))

    def sweep(rows,color,reverse=False,smooth=True):
        width=len(rows[0])
        faces=[]
        for i in range(len(rows)-1):
            for j in range(width-1):
                a=i*width+j
                face=(a,a+width,a+width+1,a+1)
                faces.append(face[::-1] if reverse else face)
        emit([p for row in rows for p in row],faces,color,smooth)

    # 轮胎与轮辋截面。轮胎下沿在接地处压平，两侧翻边分开轮罩和胎肩。
    axles=(-1.327,1.327)
    for xc in axles:
        for s in sides:
            def circle(r,w,a):
                return (xc+r*cos(a)/length,s*w,max(0.,.305+r*sin(a)))
            def turn(points,color,n=28):
                angles=span(n,0,2*pi)
                sweep([[circle(r,w,a) for a in angles] for w,r in points],color,s<0)
            turn([(.64,.2),(.64,.28),(.656,.306),(.683,.314),(.793,.314),
                  (.809,.311),(.828,.298),(.841,.263),(.838,.215),(.83,.207)],tyre)
            turn([(.835,.21),(.844,.214),(.846,.203),(.837,.19),(.78,.19)],chrome)
            turn([(.79,.189),(.79,.064),(.84,.06),(.85,.047),(.85,.002)],steel,20)
            # 铸造轮辐和轮心，外沿微微反凹。
            for k in range(6 if mpv else 5):
                angle=k*2*pi/(6 if mpv else 5)
                sweep([[circle(r,w+offset,angle+da*half) for da,offset in
                        ((-1,-.036),(-1,-.005),(-.6,0),(.67,0),(1,-.005),(1,-.036))]
                       for w,r,half in ((.852,.043,.49),(.846,.087,.256),(.838,.194,.106))],
                      chrome,s>0,False)
            turn([(.847,.044),(.858,.039),(.858,.001)],chrome,14)

    # 腰线、轮拱和保险杠共用一套车身外廓。轮眉内折至轮罩，不用实体方块遮住车轮。
    def width(u):
        end=max(0.,(abs(u)-1.855)/.245)
        return .865+.018*cos(u*.79)+.022*mpv-.16*end**2.15

    def waist(u):
        return .921-.046*u-.085*max(0.,(u-1.15)/.95)**2 + .047*mpv

    def skin(u,s,h,d=0.):
        t=(h-.195)/(waist(u)-.195)
        return (u,s*(width(u)+.052*(1-t)*t-.038*(1-t)**5+d),h)

    def top(u,v):
        return (u,width(u)*v,waist(u)+.041*(1-v*v))

    # 两个拱顶的采样点和侧围下沿共享，不让轮拱出现直线切平。
    outline=[(-2.1,.269),(-2.05,.226),(-1.964,.207),(-1.844,.195)]
    radius=.362
    for xc in axles:
        outline.append((xc-(radius+.04)/length,.195))
        for a in span(18,0,pi):
            outline.append((xc-radius*cos(a)/length,.305+radius*sin(a)))
        outline.append((xc+(radius+.04)/length,.195))
    outline.extend([(1.814,.195),(1.93,.196),(2.028,.212),(2.1,.255)])
    mid=span(10,-.91,.91)
    outline=sorted(outline+[(u,.195) for u in mid])
    for s in sides:
        rows=[]
        for u,h in outline:
            z=waist(u)
            row=[skin(u,s,h,-.125),skin(u,s,h,.004),skin(u,s,h+.017,.008)]
            row.extend(skin(u,s,H,d) for H,d in
                       ((h+.043,0.),(mix(h,z,.64),0.),(z-.071,-.003),(z-.042,.004),(z,0.)))
            rows.append(row)
        sweep(rows,paint,s>0)
        for xc in axles:
            path=[(u,h) for u,h in outline if abs(u-xc)<(radius+.04)/length+.001]
            sweep([[(u,s*w,h-.002) for w in (.61,.824)] for u,h in path],trim,True if s>0 else False)
        sweep([[skin(u,s,z,d) for z,d in ((.194,.009),(.228,.014),(.241,.006))]
               for u in mid],trim,s>0)
    block((0,0,.246),(3.99,1.24,.143),trim,.046)
    # 前舱盖与尾厢盖，顶面朝上的曲面一直包到侧围。
    rear,front=(-1.91 if mpv else -1.602),1.217
    across=span(12,-1.,1.)
    for a,b in ((-2.1,rear),(front,2.1)):
        xs=sorted({a,b,*[u for u,h in outline if a<u<b]})
        sweep([[top(u,v) for v in across] for u in xs],paint)
        for s in sides:
            sweep([[(u,v*width(u),top(u,v)[2]+.002) for v in
                    (s*(.75+(u-a)*.09),s*(.759+(u-a)*.09))] for u in xs],trim,s<0)

    # 接驳车使用高顶和陡后风挡。轿车使用弧顶、短尾厢和向后收窄的三角窗。
    left=-1.57 if mpv else -.827
    right=.476
    roof=1.645 if mpv else 1.428
    def crown(t):
        return (mix(left,right,t),.691+.042*sin(pi*t)+.03*mpv,roof+.044*sin(pi*t))
    def cabin(u,v,t,d=0.):
        a,w,h=crown(u)
        b=mix(rear,front,u)
        r=sin(t*pi)
        return (mix(b,a,t)+(.5-u)*r*.091*(1-v*v),
                v*(mix(width(b),w,t)+.044*r+d),
                mix(waist(b),h,t)+.04*(1-v*v)+.057*r)
    sweep([[cabin(u,v,1.) for v in across] for u in span(12)],paint)
    heights=[0.,.035,.078,.21,.39,.57,.72,.84,.91,.969,1.]
    def bands(grid,walls,reverse):
        for first,last,color in walls:
            sweep([row[first:last+1] for row in grid],color,reverse)
    for s in sides:
        # 侧窗由同一张双曲面分割，保证窗框、玻璃和立柱交界不漏天光。
        us=[0.,.073,.096,.136,.17,.185,.285,.387,.465,.49,.518,.63,.765,.86,.923,.95,.97,1.]
        panels=[[cabin(u,s,t) for t in heights] for u in us]
        bands(panels,[(0,1,chrome),(1,2,trim),(8,9,trim),(9,10,paint)],s>0)
        for i,j,m in [(0,1,paint),(1,2,trim),(2,4,glass),(4,5,trim),(5,8,glass),
                      (8,10,trim),(10,14,glass),(14,15,trim),(15,17,paint)]:
            sweep([r[2:9] for r in panels[i:j+1]],m,s>0)
        end=1 if s>0 else 0
        vlist=[-1.,-.968,-.936,*span(10,-.92,.92),.936,.968,1.]
        rows=[[cabin(end,v,t) for v in vlist] for t in heights]
        bands(rows,[(0,1,paint),(1,3,trim),(13,15,trim),(15,16,paint)],s>0)
        for i,j,m in [(0,1,trim),(1,8,glass),(8,9,trim),(9,10,paint)]:
            sweep([r[3:14] for r in rows[i:j+1]],m,s>0)
        # 雨刷顺着弯曲的前后玻璃。
        for k in ((-.79,.052) if s>0 else (-.36,)):
            sweep([[(a+.006*s,b,h+.009) for t in (.082,.112)
                    for a,b,h in [cabin(end,k+u*.705,t+.041*u)]] for u in span(6)],trim,s<0)
        # 门缝向后轮眉收拢，前后门把手与镜壳。
        for i,u in enumerate((.18,.49,.932)):
            lo=mix(rear,front,u)
            seam=[]
            for t in span(10):
                a=lo+(1-t)**2*(.332 if i==0 else -.038)
                low=.237+max(0.,min(1.,(-a-.91)/.127))*.39
                seam.append([skin(b,s,mix(low,waist(b),t),.009) for b in (a-.004,a+.004)])
            sweep(seam,trim,s>0)
        for a in (mix(rear,front,.24),mix(rear,front,.55)):
            z=waist(a)-.091
            b=skin(a,s,z)[1]
            block((a,b+s*.008,z),(.169,.015,.042),trim)
            block((a+.01,b+s*.022,z+.003),(.159,.034,.032),chrome)
        block((.86,s*.91,.967+.047*mpv),(.127,.184,.051),trim)
        block((.802,s*1.012,1.019+.047*mpv),(.143,.19,.124),paint,.05)
        block((.732,s*1.012,1.019+.047*mpv),(.012,.145,.08),mirror)
        # 避免从另一侧车窗直接看见地面，座椅头枕保留真实间隙。
        for a in (-.816,.274):
            block((a,s*.37,.942),(.184,.467,.427),liner,.062)
            block((a-.024,s*.37,1.248),(.143,.238,.162),liner,.045)
        if mpv:
            sweep([[(u,s*w,h+off) for w,off in ((.514,.023),(.52,.052),(.559,.051),(.57,.012))]
                   for u,_,h in map(crown,span(11,.065,.922))],chrome,s<0)
    block((-.18,0,.592),(3.36,1.59,.39),liner,.042)
    block((.947,0,.803),(.466,1.56,.073),trim,.03)
    block((rear+.15,0,.915),(.491,1.53,.145),liner,.043)

    # 两端曲面保险杠按同一截面贴合灯腔、格栅与牌照。后轮后方留出排气与防擦条。
    for s in sides:
        end=2.1*s
        base=.255 if s>0 else .269
        def nose(v,t,d=0.):
            rise=sin(pi*t)
            return (end+s*(.044+.049*rise)*(1-v*v)+s*d,
                    v*abs(skin(end,1,mix(base,waist(end),t))[1]),
                    mix(base,waist(end),t)+t*(1-v*v)*.041)
        sweep([[nose(v,t) for t in span(9)] for v in across],paint,s<0)
        # 封住盖板前缘和保险杠上缘之间的弧形区域。
        sweep([[top(end,v),nose(v,1.)] for v in across],paint,s>0)
        def inset(v0,v1,lo,hi,d,color,slant=0.,slope=0.):
            sweep([[nose(v*(1+t*slant),t+slope*abs(v),d) for t in (lo,hi)]
                   for v in span(8,v0,v1)],color,s<0)
        inset(-.95,.95,.015,.122,.006,trim)
        if s>0:
            inset(-.67,.67,.061,.383,.008,trim,-.61)
            inset(-.343,.343,.464,.803,.008,trim,.275)
            for t in (.52,.602,.685,.768):
                inset(-.344,.344,t,t+.023,.013,chrome,.27)
            inset(-.066,.066,.559,.73,.018,chrome)
        else:
            inset(-.707,.707,.491,.515,.012,chrome)
            inset(-.66,.66,.89,.901,.009,trim)
        inset(-.37,.37,.278,.549 if s<0 else .508,.02,trim)
        inset(-.343,.343,.301,.483 if s>0 else .45,.024,plate)
        for k in sides:
            a,b=sorted((k*.406,k*.998))
            inset(a,b,.494,.763,.009,trim,slope=.177)
            inset(a,b,.538,.73,.014,steel if s>0 else red,slope=.177)
            if s>0:
                for v in (.53,.712):
                    sweep([[nose(v*k+r*cos(t),.63+.177*v+r*1.16*sin(t),d)
                            for t in span(14,0.,2*pi)] for r,d in ((.073,.018),(.056,.024),(.005,.03))],
                          lens,True)
            inset(a,b,.553,.583,.018,chrome if s>0 else lens,slope=.177)
            a,b=sorted((k*.764,k*.944))
            inset(a,b,.605,.68,.019,amber,slope=.177)
            inset(a,b,.16,.222,.014,trim if s>0 else red)
            sweep([[skin(s*u,k,mix(base,waist(end),t)+.021,.004) for t in
                    (.84-(u-1.846)*.64,.877+(u-1.846)*.23)] for u in span(6,1.846,2.1)],
                  lens if s>0 else red,s*k>0)
