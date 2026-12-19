"""西侧料棚、输煤通道及行政院。尺寸来自廊道和屋脊的多视角定位。"""
import math
import random
from geo import box, cyl, rod, mesh, group, mat, tree

X, Y, W, L, H = -131., -65., 28., 154., 18.7
R = random.Random(288)
iron, seam, glass = '596271', '313640', '34383f'

def b(x,y,z,w,d,h,m):
    box((x,y,z),(w,d,h),m)

# 沿屋脊与板材的两个方向分别构造污迹。颜色、掉漆、沉积层与维护带均按米定义。
def pigment(side):
    import numpy as np
    rng=np.random.default_rng(921+side)
    ny,nx=4096,384
    y=np.linspace(0,L,ny,dtype='f')[None,:]
    t=np.linspace(0,W/2,nx,dtype='f')[:,None]
    def noise(wx,wy):
        n,m=max(2,int(14/wx)),max(2,int(L/wy))
        vals=rng.standard_normal((n+1,m+1),dtype='f')
        def interp(x):
            i=x.astype('i')
            u=(x-i).astype('f')
            return i,u*u*(3-2*u)
        i,a=interp((t/14)*(n-.001))
        j,b=interp((y/L)*(m-.001))
        v=vals[:,j[0]]*(1-b)+vals[:,j[0]+1]*b
        return v[i[:,0]]*(1-a)+v[i[:,0]+1]*a
    def limit(a):
        return np.clip(a,0,1)
    def bell(r):
        return np.exp(-r*r)
    wave=(y/.264)%1
    seam=bell((wave-.32)*6)
    line=(np.abs((y/.792)%1-.5)>.46)
    grain=noise(.061,.043)
    salt=noise(.2,.121)
    strip=noise(2,.126)
    streak=noise(.82,.071)
    broad=noise(5,6)
    rusty=noise(.48,.22)
    bands=rng.standard_normal(240,dtype='f')[(y/.792).astype('i')]
    # 新板边界与老屋面分开，北端仅保留一截旧板
    clean=(side<3)&(y>79)&((side!=2)|(y<144))
    # 维修旧瓦按两块板一组搭接，板尾近似齐平，冲刷顺瓦楞延伸
    peel=noise(.48,.082)
    blow=noise(2.31,.58)
    tiles=rng.standard_normal((7,200),dtype='f')[(t/2.19).astype('i'),(y/.792).astype('i')]
    patch=rng.standard_normal((4,70),dtype='f')[(t/4.62).astype('i'),(y/2.39).astype('i')]
    dots=noise(.31,.091)
    scar=limit((peel+.65*tiles+.33*salt+.13*blow-.89)*1.43)
    seamline=(np.abs((t-.45)%4.6-.05)<.065)
    lap=limit((.072-np.abs((y+.042)%.792-.06))*110)
    k=(.38,.23,.34,.68,.81,.5)[side]
    dust=k+.041*broad+.036*strip+.049*salt+.035*bands+.044*streak+.041*patch+.02*tiles+.043*blow
    dust+=.22*bell((t-1)/1.7)+.11*bell((t-13.55)/.42)
    if side in (3,4):
        dust-=.33*limit((t-7.1+.24*broad)/3)
        dust-=.31*scar*limit((t-3.5)/2)
        dust+=.18*limit((2*patch+blow-1.2)*4)
    else:
        dust+=.24*scar+.045*lap+.11*seamline
        dust+=.15*limit((dots+.29*peel-1.67)*5)
    if side in (3,4):
        dust+=.16*bell((t-3)/3)
    if side==5:
        dust+=.21*bell((t-1)/5)
    if side in (1,2,4):
        # 通风口底座向屋脊的煤尘积带
        along=np.abs((y-9+8)%16-8)
        dust+=limit((.97-along)*15)*limit((7.2-t)*4)*.67
    # 钉列、折边附近的冲刷和局部铁锈
    nails=bell(((t+.16)%2.29-1.15)*14)
    dust+=.13*nails+.09*line-.14*seam+.19*seamline*limit(.45+broad)+.098*lap
    dust=limit((dust-.19)*1.49)
    dust=np.where(clean,.019+.052*salt+.015*bands+.5*bell(t/1.9),dust)
    blue=np.array([46,110,140],dtype='f')
    new=np.array([2,91,175],dtype='f')
    soot=np.array([43,44,46],dtype='f')
    fade=np.where(clean[:,:,None],new,blue)
    def mix(c,a,b):
        return a+(b-a)*c[:,:,None]
    rgb=mix(limit(dust),fade,soot)
    # 板端腐蚀、补漆后的小块青灰鳞片，局部冲洗露出蓝底
    stain=limit((blow+tiles*.45+peel*.31-1.06)*8)
    if side in (3,4,5):
        chip=limit((scar+.27*tiles+.09*stain+.37*seam-.87)*5)
        rgb=mix(chip*(t>3.2)*.26,rgb,np.array([72,130,152],dtype='f'))
    rgb=mix(.26*stain*(~clean),rgb,np.array([27,54,68],dtype='f'))
    rust=limit((.74*rusty+.53*grain+.51*salt+.92*line+.59*nails-2.43)*.9)
    rgb=mix(rust*(1-clean),rgb,np.array([104,62,37],dtype='f'))
    # 采光带和三段新换蓝板单独处理
    replace=np.minimum.reduce([abs(y-z) for z in [61.3,109.3,132.8]])
    skylight=np.abs((y-78+8)%16-8)
    rgb=mix(limit((1.02-replace)*34)*(~clean),rgb,new)
    rgb=mix(limit((.52-skylight)*40)*clean,rgb,np.array([116,127,136],dtype='f'))
    rgb*= (1+.04*grain+.023*salt+.023*bands+.036*broad-.085*line-.11*seam-.04*(~clean)*lap-.04*(~clean)*seamline)[:,:,None]
    rough=limit(.40+.35*dust+.036*grain+.025*strip+.065*tiles)
    rough=np.where(clean,.285+.008*bands+.015*patch,rough)
    if side==2:
        rough=np.where(clean,.235+.015*patch+.022*strip,rough)
    rough=np.where((~clean)&(stain>.5),.42,rough)
    rough=np.where((replace<1.02)&~clean,.35,rough)
    return np.dstack((limit(rgb/255),rough)).astype('f')

def painted_steel():
    import bpy, numpy as np
    from geo import node
    image=bpy.data.images.new('蓝棚 · 压型板与排灰纹理',4096,2304,alpha=True)
    image.colorspace_settings.name='Non-Color'
    image.alpha_mode='CHANNEL_PACKED'
    pix=np.empty((2304,4096,4),dtype='f')
    for side in range(6):
        pix[side*384:(side+1)*384]=__import__("wear").plate(pigment(side),side)
    image.pixels.foreach_set(pix.ravel())
    image.update()
    image.pack()
    m=mat('煤棚 · 风化烤漆钢板','416583',.16,.52,0)
    t=m.node_tree
    n=node(t,'TexImage',-495,380,image=image)
    n.label='RGB 彩钢板底色   A 粗糙度'
    p=next(v for v in t.nodes if v.type=='BSDF_PRINCIPLED')
    g=node(t,'Gamma',-80,380)
    g.inputs[1].default_value=2.19
    l=t.links.new
    l(n.outputs[0],g.inputs[0])
    l(g.outputs[0],p.inputs[0])
    l(n.outputs[1],p.inputs['Roughness'])
    # 新漆表层的清漆高光由压型板折射方向控制，煤灰层提高粗糙度
    layer=node(t,'Math',-80,119,operation='SUBTRACT',use_clamp=True)
    layer.inputs[0].default_value=.72
    l(n.outputs[1],layer.inputs[1])
    l(layer.outputs[0],p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value=.205
    p.inputs['Coat IOR'].default_value=1.59
    tc=node(t,'TexCoord',-760,-150)
    noise=node(t,'TexNoise',-500,-150)
    noise.inputs['Scale'].default_value=9
    noise.inputs['Detail'].default_value=4
    b=node(t,'Bump',-25,-156)
    b.inputs['Distance'].default_value=.019
    b.inputs['Strength'].default_value=.28
    l(tc.outputs['Object'],noise.inputs[0])
    l(noise.outputs[0],b.inputs['Height'])
    l(b.outputs[0],p.inputs['Normal'])
    return m

def profile(x,top,k,sgn,m):
    # 压型钢板截面，坡向搭接与板间扣边。每坡单独展开，以便后期替换。
    import geo
    geo.flush()
    half=W*.5
    side=k*2+int(sgn>0)
    pts=[]
    for i in range(math.ceil((top-Y)/.264)):
        for r,h in [(0,0),(.035,0),(.065,.031),(.101,.031),(.134,0),(.19,0),(.2,.007),(.225,0)]:
            y=Y+i*.264+r
            if y<top:pts.append((y,h))
    pts.append((top,0))
    vs=[(x+sgn*d,y,H+1.32-2.64*d/W+h) for y,h in pts for d in (0,half)]
    fs=[(i,i+1,i+3,i+2) if sgn>0 else (i,i+2,i+3,i+1) for i in range(0,len(vs)-2,2)]
    mesh(vs,fs,m)
    ob=geo.flush()
    ob.name='彩钢板 · %d跨%s坡'%(k+1,'东' if sgn>0 else '西')
    me=ob.data
    uv=me.uv_layers.new(name='板面展开')
    xy=[((.5+4095*(p[1]-Y)/L)/4096,(384*side+1+381*abs(p[0]-x)/half)/2304) for p in vs]
    uv.data.foreach_set('uv',[v for f in fs for i in f for v in xy[i]])
    me.update()

def roof(k,x,top,m):
    group('西厂房 · 第%d跨彩钢板与屋脊'%(k+1))
    cap=mat('气楼 · 覆灰铝锌板','334859' if k else '29688e',.23,.43,.71,1.2)
    for s in [-1,1]:
        profile(x,top,k,s,m)
        def z(t):
            return H+1.32-2.64*t/W
        def tile(t,u,a,d,m,h=0.0):
            p=[(x+s*i,j,z(i)+h) for i,j in [(t,a),(u,a),(u,d),(t,d)]]
            mesh(p,[(0,1,2,3) if s>0 else (0,3,2,1)],m)
        half=W*.5
        for row in range(6):
            b(x+s*1.31,(Y+top)*.5,H+1.31+row*.112,.24,top-Y,.032,'48515a')
        for j in range(int((top-Y)/1.584)):
            y=Y+j*1.584
            tile(.02,1.55,y,y+.041,'263848',.884)
            for d in range(6):
                a=y+d*.264
                tile(.03,1.48,a,a+.052,'477788' if k else '16749d',.878)
                if R.random()<.62:
                    tile(.31,1.2,a+.06,a+.189,R.choice(['346580','414950','446776']),.879)
            for i in range(6):
                u=1.1+i*2.3
                tile(u,u+.062,y+.043,y+.104,'63737b',.037)
        b(x+s*(half-.11),(Y+top)*.5,H+.09,.077,top-Y,.22,'24323c')
        for y in (Y,top):
            rod((x,y,H+1.32),(x+s*half,y,H),.088,'758392',6)
        # 中央通长气楼
        b(x+s*1.18,(Y+top)/2,z(1)+.44,.18,top-Y,.89,seam)
        tile(0,1.53,Y,top,cap,.87)
        b(x+s*1.52,(Y+top)/2,z(1.53)+.79,.08,top-Y,.21,iron)
        b(x+s*half,(Y+top)/2,H,.14,top-Y,.21,'212a35')
        if (k,s) in [(0,1),(1,-1),(2,-1)]:
            for i in range([5,5,9][k]):
                y=Y+9+16*i
                if y>top-.25:break
                t=6.6+.35*k
                u,v=x+t*s,z(t)

                cyl((u,y,v+.44),.72,.99,'343f4a',24)
                cyl((u,y,v+.27),.82,.085,'747b83',24)
                for j in range(3):
                    cyl((u,y,v+.59+j*.1),.79,.037,'818896',24)
                cyl((u,y,v+.92),.96,.18,'8c979e',32)
                cyl((u,y,v+1.06),.94,.14,mat('镀锌罩','acaeb4',.62,.34,.25,1.8),32,.5)
                cyl((u,y,v+1.14),.36,.04,'818d98')
                cyl((u,y,v+1.18),.26,.08,'a3a5a4',20)
                for d in range(10):
                    a=d*math.pi/5
                    rod((u,y,v+1.15),(u+.95*math.sin(a),y+.95*math.cos(a),v+.99),.016,iron,4)
    b(x,(Y+top)/2,H+2.05,2.36,top-Y,.22,seam)
    for y in [Y,top]:
        mesh([(x-W/2,y,H),(x+W/2,y,H),(x,y,H+1.32)],[(0,1,2)],'446382')

def wall(x,y,l,dx,dy,s):
    # 轴向墙面，外侧为法线
    def face(t,h,w,d,a,c,off=0):
        b(x+t*dx+off*dy*s,y+t*dy+off*dx*s,h,w*dx+d*dy,w*dy+d*dx,a,c)
    face(l/2,H*.5,l,.27,H,'757475')
    face(l/2,.85,l,.38,1.7,seam)
    face(l/2,H*.7,l,.55,H*.6,mat('褪色钢板 · 侧墙','4b6d95',.14,.39,.46,.44))
    for k in range(int(l/.31)):
        face(k*.31,H*.7,.051,.08,H*.6,'426388',.281)
    # 上部通风百叶、下端泛水边
    for row in range(8):
        face(l/2,H*.82-.73+.2*row,l-4,.12,.058,'5d6270',.373)
    for k in range(2,int(l)-2):
        face(k,H*.82,.044,.058,1.56,'585e64',.413)
    face(l/2,H*.414,l,.23,.092,'7791ad',.368)
    face(l/2,H*.406,l,.26,.083,'21262b',.385)
    face(l/2,H*.82,l-4,.36,1.56,'343f4e',.16)
    face(l/2,H-.12,l+.12,.57,.26,'324660')
    face(l/2,H*.404,l,.66,.19,iron)
    for j in range(int(l*1.5)):
        t=j/1.5
        h=R.uniform(2,H*.4)
        face(t,H*.4-h/2,.28,.05,h,R.choice(['343538','5c5c5c','4f5355','666568']),.149)
    n=max(1,round(l/5.5))
    for j in range(n):
        t=(j+.5)*l/n
        face(t,H*.535,2.9,.17,1.5,'272f3b',.26)
        face(t,H*.535,2.65,.07,1.31,'858c92',.324)
        for q in [-1,0,1]:
            face(t+q*.667,H*.535,.05,.095,1.36,'42454a',.384)
        face(t,H*.535+.21,2.76,.12,.067,'42454a',.394)
        # 外露柱脚、槽钢边、斜撑及下部挡煤墙
        a=j*l/n
        face(a,H*.18,.42,.5,H*.36,'8f8b88',.29)
        for q in (-1,1):
            face(a+q*.21,H*.205,.066,.44,H*.41,'504d49',.336)
        face(a,.59,.74,.95,1.18,'787570',.34)
        for q in range(3):
            face(t,2.1+q*2,l/n,.12,.065,iron,.214)
        if j%4==0:
            def point(delta,z):
                return x+(t+delta)*dx+.62*dy*s,y+(t+delta)*dy+.62*dx*s,z
            for q in (-1,1):
                rod(point(q*l/n*.47,1),point(-q*l/n*.47,7.39),.091,'737474',4)
        face(t,H*.535+.7,3,.75,.09,'748294',.44)
        face(t,H*.535-.72,3,.56,.14,'364154',.38)
        face(j*l/n,H*.2,.35,.26,H*.4,'777879',.21)
        if j%3==0:
            face(a+.48,H*.49,.165,.177,H*.98,'bfc2bf',.49)
            for e in range(1,17,3):
                face(a+.48,e,.23,.24,.084,iron,.49)
    if dx and (s<0 or y>Y+L-3) and x<X+2*W-.1:
        face(l*.5,3.39,7.2,.49,6.78,'524e4a',.65)
        face(l*.5,3.34,6.83,.31,6.68,'777471',.8)
        for q in range(36):
            face(l*.5,.2+q*.17,6.82,.117,.028,'47484a',.951)
        face(l*.5,6.98,7.69,2.38,.2,'466584',1.18)
        for d in (-1,1):
            for j in range(8):
                face(l*.5+d*3.5,.22+j*.37,.25,.3,.37,'d3a031' if j%2 else '302f2a',.91)

def hall():
    top=Y+L
    m=painted_steel()
    for k in range(3):
        y=top-(20 if k==2 else 0)
        x=X+W*(k+.5)
        roof(k,x,y,m)
        group('西厂房 · 第%d跨外墙'%(k+1))
        wall(x-W/2,Y,W,1,0,-1)
        wall(x-W/2,y,W,1,0,1)
        b(x,(y+Y)/2,H/2,W-.1,y-Y-.1,H-.04,seam)
    wall(X,Y,L,0,1,-1)
    wall(X+2*W,top-20,20,0,1,1)
    wall(X+3*W,Y,L-20,0,1,1)
    group('西厂房 · 南侧卸煤区')
    concrete=mat('煤车接驳坪','79736c',0,.89,.79,.69)
    b(-90,-73,.012,90,14,.058,concrete)
    for i in range(18):
        b(-133+i*5,-73,.045,.04,14,.02,'4f4c48')
    for j in (-79,-70):
        b(-90,j,.045,90,.052,.02,'4f4c48')
    for i in range(3):
        x=X+W*(.5+i)
        b(x+9,-73,.12,7.1,9.4,.23,'6b6745')
        for j in range(9):
            tree(x+R.uniform(6,12),R.uniform(-77,-69),R.uniform(1.4,4.8),i*9+j)
        for d in (-1,1):
            b(x+d*3.7,-70,.066,.14,8,.016,'b3a169')
            b(x+d*1.33,-72,.06,.39,11,.015,'4e4945')
        b(x+13,-70,.074,.38,14,.12,'404041')
        for j in range(35):
            b(x+13,-77+j*.39,.145,.38,.05,.06,'908d89')
    group('西厂房 · 上煤转运站')
    x,y=X+2*W,top+5
    b(x,y,11,25,10,7,'0774b6')
    for q in (-1,1):
        mesh([(x+i,y+q*j,14.58+.67*(1-j/5.3)) for i,j in [(-12.7,0),(12.7,0),(12.7,5.3),(-12.7,5.3)]],[(0,1,2,3)],'087fba')
        for i in range(78):
            u=x-12.5+i*.32
            rod((u,y,15.25),(u,y+5.26*q,14.62),.046,'1180bb',4)
        b(x,y+q*5.25,14.55,25.48,.22,.21,'4299be')
    for i in range(-4,5):
        b(x,y+i,14.7,25.3,.06,.06,'449bd1')
    b(x,y-4.98,13,25.33,1,1,'0877ac')
    for j in (-11,11):
        for i in range(3):
            rod((x+j,y-4,1+i*2.3),(x+j,y+4,3.3+i*2.3),.108,'757579')
    b(x+6,y,1.8,4.2,3,3.6,'0877a9')
    b(x+6,y,3.56,4.7,3.48,.2,'bdb8af')
    b(x+6,y-1.58,1.88,2.65,.16,1.31,glass)
    for j in [-11,0,11]:
        for p in [-4,4]:
            b(x+j,y+p,3.8,.42,.42,7.6,iron)
            rod((x+j,y+p,1),(x+j,y-p,7.8),.13,iron)
    group('西厂房 · 一层转运机房')
    x,y=-42,78
    b(x,y,5.54,6,7,11.08,'b9b4af')
    b(x,y,11.14,6.1,7.1,.13,'5f5d5d')
    for s in [-1,1]:
        b(x+2.96*s,y,11.26,.17,7.12,.53,'c7c5bf')
        b(x,y+3.46*s,11.26,6.12,.17,.53,'c7c5bf')
        for k in range(2):
            b(x+1.5*s,y-3.51,2.7+4.6*k,1.5,.1,1.66,glass)
            b(x+1.5*s,y-3.58,2.7+4.6*k,.068,.1,1.66,'b8b9b6')
    b(x-4.23,y,3.26,2.6,4.92,6.52,'72706f')
    b(x-4.23,y,6.56,2.82,5.04,.22,'514d4b')


def palm(x,y,h):
    # 棕榈环状叶痕、自然弯曲的叶轴、独立披针形羽片
    rng=random.Random(int(x*92+y*531))
    r=rng.uniform
    bark=mat('棕榈 · 老干','776047',weather=.57,scale=8)
    cyl((x,y,h/2),.21,h,bark,14,.12)
    for j in range(1,int(h/.17)):
        cyl((x,y,j*.17),.221-.089*j*.17/h,.041,'5d503f',10)
    for i in range(36):
        a=i*2.399+r(-.14,.14)
        dx,dy=math.cos(a),math.sin(a)
        L=r(2.45,3.91)*min(1,h/7)
        rise=-2.72+i*.15+r(-.4,.4)
        drop=r(.84,1.64)
        if rise>1.1:L*=.72
        col=rng.choice(['36472d','2f4428','596232','565e31','697340']) if i>4 else '756240'
        def stem(t,lateral=0,fall=0):
            return (x+t*dx*L-dy*lateral,y+t*dy*L+dx*lateral,h+rise*t+drop*t*(1-t)*4-fall)
        v=[];faces=[]
        for j in range(10):
            rod(stem(j*.1),stem((j+1)*.1),.037-j*.002,'686735',4)
        for j in range(33):
            t=.11+j*.025
            for s in [-1,1]:
                w=r(.27,.58)*math.sin(math.pi*t)**.61
                d=r(.18,.64)
                k=len(v)
                v.extend([stem(t),stem(t+.015),stem(t+.05,s*w*.6,.084),stem(t+.075,s*w*.6,.103),stem(t+.114,s*w,d)])
                faces.extend(((k,k+1,k+3,k+2),(k+2,k+3,k+4)))
        mesh(v,faces,col)

def car(x,y):
    body=R.choice(['d9d8ce','30353b','dedbd7','78808a','8d4a42'])
    b(x,y,.85,4.23,1.78,.75,body)
    b(x-.14,y,1.24,2.54,1.64,.58,'232b35')
    b(x-.22,y,1.55,2.21,1.55,.17,body)
    for s in (-1,1):
        b(x-.1,y+s*.83,1.31,.13,.06,.41,body)
        for k in (-1,1):
            rod((x+k*1.36,y+s*.91,.46),(x+k*1.36,y+s*.69,.46),.34,'242323',12)
            rod((x+k*1.36,y+s*.92,.46),(x+k*1.36,y+s*.93,.46),.19,'95928b',12)
            b(x+k*2.12,y+s*.57,.97,.07,.43,.23,'992d24' if k==-1 else 'dbd7c3')
        b(x+s*2.13,y,.68,.08,1.08,.19,'222937')

def forecourt():
    group('行政院 · 门廊、台阶及楼顶机房')
    # 四层主楼中段，为三层东西翼屋面预留高差
    for side in (-1,1):
        for f in range(4):
            x=-82+side*4
            z=2+f*4
            b(x,142.49,z,1.23,.075,1.89,'32343a')
            b(x,142.39,z,.08,.1,1.91,'d6c39f')
            b(x,142.37,z+.22,1.39,.1,.08,'c9b694')
            b(x,142.42,z-1.02,1.76,.36,.16,'dfcbae')
        b(-82+side*2.3,142.53,10,.38,.58,13.6,'eed6a9')
        b(-82+side*1.81,142.4,10,.088,.09,12.4,'bfa478')
        # 机房通风口和楼顶横梁
        b(-82+side*3.13,155,17.78,.37,17.3,.85,'d6c09f')
        for k in [-1,1]:
            b(-82+side*1.62,155+k*7.36,18.27,.069,1.8,.08,'959089')
    for v in [149.5,155,161.3]:
        b(-82,v,18.1,6.51,.49,.51,'c2ae94')
    b(-83.18,159,18.14,2.65,3,1.84,'d3bea3')
    b(-83.18,159,19.1,2.93,3.36,.17,'b4a18e')
    for i in range(7):
        b(-83.18,157.49,17.74+i*.14,1.9,.17,.073,'645e57')
    # 门禁、中缝、门柱收口和缓坡
    b(-82,142.59,2.48,5.17,.26,3.53,'333c44')
    for j in range(5):
        b(-84.44+j*1.22,142.42,2.48,.07,.13,3.53,'8e8981')
    b(-82,142.33,3.51,5.21,.09,.096,'a8a49e')
    for j in range(4):
        b(-82,139.15+j*.37,.3+j*.14,10.26,.375,.184,'b3a094')
        b(-82,138.97+j*.37,.39+j*.14,10.25,.09,.028,'847871')
    for j in range(64):
        for q in [-1,1]:
            x=-89.51+j*.238
            rod((x,142,6.03),(x,142+q*2.61,4.97),.05,'c04c39',4)
    # 园区轴线旗台
    b(-81.38,115,.37,6,2,.41,'817a72')
    b(-81.38,115,.62,5.6,1.6,.14,'b9aba0')
    for k in range(3):
        u=-83+k*1.62
        cyl((u,115,10.08),.136,.23,'b59d61',12)
        rod((u+.06,115,.51),(u+.06,115,9.88),.014,'ccc8b9',4)
    vs=[]
    for i in range(18):
        t=i/17
        for k in [0,1]:
            vs.append((-81.38-1.86*t,115+.26*math.sin(t*9)+.84*t,9.83-1.21*k-.28*t+.084*math.sin(t*6+k)))
    mesh(vs,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(17)],'bc2726')

def office(x,y,w,d,n):
    h=n*4.1+.65
    b(x,y,h*.5,w,d,h,'e2c79f')
    b(x,y,h,w+.05,d+.05,.34,mat('女儿墙 · 外露平顶','7d7976',.03,.84,.74,2))
    for i in range(1,int(w/3)):
        b(x-w*.5+i*3,y,h+.183,.049,d-.3,.027,'aba193')
    for j in range(1,int(d/3)):
        b(x,y-d*.5+j*3,h+.18,w-.36,.052,.03,'b4b0a7')
    if n==1:
        for q in [-1,1]:
            mesh([(x+t*q,y+v,h+1.93-t*.348) for t,v in [(0,-10.2),(4,-10.2),(4,10.2),(0,10.2)]],[(0,1,2,3)],'b84432')
        b(x,y,h+.63,w-2.1,d-4.8,1.43,'be4d39')
        for q in (-1,1):
            for i in range(82):
                rod((x,y-10.14+i*.25,h+1.94),(x+q*3.82,y-10.14+i*.25,h+.62),.122,'c94f3c',6)
    for side in [-1,1]:
        for a in [0,1]:
            l,m=(w,d) if a else (d,w)
            def place(t,r,z,u,v,k,col):
                p=side*(m*.5+r)
                b(x+(t if a else p),y+(p if a else t),z,u if a else v,v if a else u,k,col)
            place(0,-2.4,h+.74,l-4.67,.21,1.48,'dccfbc')
            # 斜檐带
            def pos(u,v,z):
                return (x+u,y+side*(m/2+v),z) if a else (x+side*(m/2+v),y+u,z)
            vs=[pos(q*(l/2+v),v,h+.53-.43*v) for q,v in [(-1,-2.56),(1,-2.56),(1,.72),(-1,.72)]]
            mesh(vs,[(0,1,2,3)],mat('赭红陶瓦','b63f32',.04,.58,.36,3.5))
            for j in range(int((l-5.1)/.23)):
                u=2.56+.23*j-l*.5
                rod(pos(u,-2.56,h+1.63),pos(u,.72,h+.22),.057,'ae4032',5)
            for q in [-1,1]:
                rod(pos(q*(l*.5-2.56),-2.56,h+1.63),pos(q*(l*.5+.72),.72,h+.22),.12,'d36d59',7)
            place(0,-2.52,h+1.56,l-4.91,.18,.26,'e6b399')
            place(0,.65,h+.14,l+1.45,.26,.22,'e9c6b0')
            place(0,.18,h-.32,l+.28,.26,.26,'d3ac89')
            count=max(1,int(l/4))
            for j in range(count):
                t=l*((j+.5)/count-.5)
                if n==3 and a:
                    z=h-2.11
                    vs=[pos(t+.92*math.cos(k*.19635),.27,z+.71*math.sin(k*.19635)) for k in range(17)]
                    mesh(vs,[tuple(range(17))],glass)
                    for i in range(16):
                        rod(vs[i],vs[i+1],.137,'efdecc',5)
                    for q in (-1,0,1):
                        rod(pos(t+.48*q,.3,z),pos(t+.48*q,.3,z+.62),.034,'c9b698',4)
                for r in range(n):
                    z=r*4.1+2.42
                    place(t,.08,z,2.15,.16,2.33,'efdecc')
                    place(t,.16,z,1.97,.07,2.12,glass)
                    for u in [-1,0,1]:
                        place(t+u*.49,.21,z,.062,.078,2.12,'a89b88')
                    place(t,.21,z-1.15,2.24,.36,.16,'eee2cd')
                    place(t,.23,z-1.31,1.94,.18,.12,'c39878')
                    place(t,.2,z+.41,2,.05,.07,'b1aca8')
                place(t+l/count/2,.1,h*.5,.33,.36,h,'efcea9')
    if n>3:
        for i in (-1,1):
            for f in range(4):
                b(x+i*(w*.5-2),y,2+f*4,4.5,d+1.8,4.3,'dec6ad')
                for v in (-2.72,2.72):
                    u=x+i*(w*.5+.27)
                    b(u,y+v,2+f*4,.12,1.77,2.08,'eddcc9')
                    b(u+i*.09,y+v,2+f*4,.08,1.55,1.91,glass)
                    b(u+i*.15,y+v,2+f*4,.06,.08,1.93,'af9f91')
                    b(u+i*.14,y+v,2.27+f*4,.05,1.59,.082,'c3af9d')
                    b(u+i*.19,y+v,.91+f*4,.34,1.91,.18,'e8ccae')
                for q in [-1,1]:
                    b(x+i*(w*.5-2),y+q*(d*.5+.92),2+f*4,1.38,.18,1.99,glass)
            if w>20:
                k=x+i*(w*.5-2)
                b(k,y,h+1.2,4.8,d+1,2.5,'ecd4b6')
                b(k,y,h+2.44,6.3,d+2,.38,'b44d3f')
                b(k,y,h+2.7,3.8,d-3,.28,'8f8882')
                for a in [-1,1]:
                    cyl((k,y+4*a,h+5),.13,6.65,'d0cecb',10)
                    b(k,y+4*a,h+6.71,1.24,.09,.11,'9a9a92')
                    for p in [-1,1]:
                        b(k+.5*p,y+4*a,h+7,.17,.34,2.25,'bbb8b8')
        if w>20:
            for a in [-1,1]:
                b(x,y+a*d*.5,14.42,w-4,.77,2.45,glass)
                for i in range(-18,19):
                    b(x+i,y+a*(d*.5+.41),14.42,.1,.17,2.55,'dfd6cb')
            for j in range(3):
                cyl((x+1.89*j,y+3,h+1.35),.86,2.7,'a2a19f',16)
                rod((x-14,y+3+j*.35,h+.5),(x+15,y+3+j*.35,h+.5),.124,'b1aeae')
            for j in [-3,-2,-1,1,2,3]:
                u=x+j*4.47
                b(u,y,h+.85,3.12,2,1.4,'aca7a3')
                for p in [-.79,.79]:
                    cyl((u+p,y,h+1.58),.68,.14,'5c5b57')
                    cyl((u+p,y,h+1.69),.17,.09,'959594')
                    for i in range(4):
                        a=i*math.pi/4
                        rod((u+p-.65*math.cos(a),y-.65*math.sin(a),h+1.674),(u+p+.65*math.cos(a),y+.65*math.sin(a),h+1.674),.022,'a19b96',4)
                for i in range(8):
                    b(u,y-1,h+.34+i*.13,2.87,.17,.049,'656664')
                rod((u,y+.9,h+.51),(u,y+3.19,h+.51),.09,'9f9b95')


def pavement_map():
    """庭院石砖，车行入口有轮痕，门前和绿篱附近有冲刷、沉积和不规则翻修。"""
    import numpy as np
    rng=np.random.default_rng(12488)
    w,h=2048,1024
    x=np.linspace(-110.5,-55.5,w,dtype='f')[None,:]
    y=np.linspace(115,141,h,dtype='f')[:,None]
    def field(a,b):
        n,m=max(1,int(w/a)),max(1,int(h/b))
        values=rng.standard_normal((m+1,n+1),dtype='f')
        u=np.linspace(0,n-.001,w,dtype='f')
        v=np.linspace(0,m-.001,h,dtype='f')[:,None]
        i,j=u.astype('i'),v.astype('i')
        s=(u-i).astype('f')
        t=(v-j).astype('f')
        s=s*s*(3-2*s)
        t=t*t*(3-2*t)
        rows=values[:,i]*(1-s)+values[:,i+1]*s
        return rows[j[:,0]]*(1-t)+rows[j[:,0]+1]*t
    big=field(143,87)
    stain=field(36,64)
    mid=field(19,12)
    grit=field(3,2)
    sand=field(1,1)
    def bell(d):
        return np.exp(-d*d)
    # 奇偶错缝，逐块色差和局部换砖
    v=(y-115)/.53
    u=(x+111)/1.04+np.floor(v)%2*.5
    slab=rng.standard_normal((51,58),dtype='f')[v.astype('i'),u.astype('i')]
    lines=np.maximum(bell(((u+.5)%1-.5)*68),bell(((v+.5)%1-.5)*39))
    wet=np.clip(.35*stain+.24*mid+.43*big+.12*grit-.41,0,1)
    rim=np.minimum(np.minimum(x+110.5,-55.5-x),np.minimum(y-115,141-y))
    dirt=.69*bell(rim/(.75+.33*stain+.04*grit).clip(.18,1.7))
    for u0,v0 in [(-87,122),(-77,122),(-87,134),(-77,134)]:
        dist=((x-u0)**2+(y-v0)**2)**.5
        dirt+=.83*bell((dist-.34)/.24)+.51*bell((x-u0)/.48)*bell((y-v0+1)/1.36)
    entrance=bell((y-138.3+.05*stain)/.75)*bell((x+82)/5.8)
    for side in [-1,1]:
        tyre=bell((y-129-.91*side+(x+60)*.11+.02*mid)/.28)*bell((x+56)/9.6)
        dirt+=.47*tyre
    value=1-.19*dirt-.17*lines-.229*wet-.143*entrance+.048*grit+.045*big+.019*stain+.065*sand+.047*slab
    rgb=value[:,:,None]*np.array([.596,.541,.509],dtype='f')
    rgb[:,:,2]-=.018*dirt
    rough=np.clip(.77+.09*mid-.17*wet+.049*sand-.21*entrance,.35,.96)
    return np.dstack([rgb.clip(0,1),rough]).astype('f')

def plaza():
    import geo,bpy
    image=bpy.data.images.new('院落 · 砖缝和人行磨痕',2048,1024,alpha=True)
    image.colorspace_settings.name='Non-Color'
    image.alpha_mode='CHANNEL_PACKED'
    image.pixels.foreach_set(pavement_map().ravel())
    image.update()
    image.pack()
    m=mat('行政院 · 旧石砖','9a8b82',weather=0)
    t=m.node_tree
    n=geo.node(t,'TexImage',-512,20,image=image,extension='EXTEND')
    p=next(v for v in t.nodes if v.type=='BSDF_PRINCIPLED')
    gamma=geo.node(t,'Gamma',-72,255)
    gamma.inputs[1].default_value=2.19
    bump=geo.node(t,'Bump',-34,-134)
    bump.inputs['Strength'].default_value=.59
    bump.inputs['Distance'].default_value=.065
    link=t.links.new
    link(n.outputs[0],gamma.inputs[0])
    link(gamma.outputs[0],p.inputs['Base Color'])
    link(n.outputs[1],p.inputs['Roughness'])
    link(n.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],p.inputs['Normal'])
    geo.flush()
    mesh([(-110.5,115,.24),(-55.5,115,.24),(-55.5,141,.24),(-110.5,141,.24)],[(0,1,2,3)],m)
    ob=geo.flush()
    ob.name='行政院 · 前坪'
    uv=ob.data.uv_layers.new(name='庭院实尺')
    uv.data.foreach_set('uv',[0.,0.,1.,0.,1.,1.,0.,1.])
    ob.data.update()

def courtyard_edges():
    rng=random.Random(3892)
    r=rng.uniform
    group('行政院 · 排水和人行道')
    for x in [-99,-65]:
        for i in range(31):
            y=116+i*.72
            b(x,y,.251,.24,.709,.019,'484241')
            for j in range(7):
                b(x,y-.313+j*.104,.256,.256,.047,.017,'706b63')
    for x in [-87,-77]:
        for y in [122,134]:
            cyl((x,y,.271),.265,.023,'43423e',32)
            for i in range(-4,5):
                b(x+.049*i,y,.286,.015,.48*math.sqrt(1-i*i/26),.008,'726960')
    for x in [-97,-67]:
        for y,z in [(138.52,.411),(120,.304)]:
            for i in range(13):
                b(x+(i-6)*.86,y,z,.852,.178,.16,rng.choice(['afa79c','bbb3a6','afa49c']))
    for q in [-1,1]:
        x=-82+q*22.24
        for i in range(27):
            b(x,144+i*1.36,.19,1.54,1.351,.17,rng.choice(['999389','9f9085','90897e']))
    # 路沿碎叶与花坛草丛
    for j in range(1030):
        q=rng.choice([-1,1])
        x=-82+15*q+r(-6.7,6.7)
        y=rng.choice([120.29,138.3])+r(-1.07,1.16)
        z=.248+r(.001,.017)
        if rng.random()<.33:
            x=rng.choice([-51.8,-46.84,-37.21])+r(-.77,.74)
            y=r(122,185)
            z=.135+r(.004,.015)
        a=r(0,6.28)
        dx,dy=math.cos(a)*.09,math.sin(a)*.09
        mesh([(x-dx,y-dy,z),(x-dy*.5,y+dx*.5,z+.013),(x+dx,y+dy,z),(x+dy*.5,y-dx*.5,z+.018)],[(0,1,2),(0,2,3)],rng.choice(['7b603d','927649','846c45','635a34']))
    b(-82,141.92,.854,3.22,.83,.03,'564039')
    for q in [-1,1]:
        rod((-82+.21*q,142.38,1.18),(-82+.21*q,142.38,2.58),.045,'b2a89d')
        for i in range(3):
            x=-82+q*(5.76+i*.95)
            cyl((x,137.24,.64),.117,.84,'666053',12)
            cyl((x,137.24,.914),.121,.106,'dfbb64',12)
            cyl((x,137.24,.33),.21,.146,'8a857f',12)
        x=-82+q*8.37
        for i in range(2):
            b(x+i*.63,137.91,.72,.59,.61,.95,'395660' if i else '546656')
            b(x+i*.63,137.91,1.23,.61,.65,.11,'645f56')
            b(x+i*.63,137.58,.96,.27,.03,.145,'cdcbc0')

def campus():
    group('行政院 · 红瓦楼及运动场')
    b(-91.25,156.25,.025,108.5,90.5,.21,mat('行政院 · 路面','555354',.02,.81,.59,1.24))
    lawn=mat('行政院 · 草坪','808143',0,.76,.91,.84)
    b(-84.7,113.25,.168,95,4.85,.21,lawn)
    b(-124,185,.16,30,13,.15,lawn)
    b(-49.5,114,.22,25,6.2,.17,lawn)
    b(-48,116,.19,22,2.9,.18,lawn)
    for k in range(95):
        tree(R.uniform(-135,-38),R.uniform(111.7,114.7),R.uniform(.66,3.62),k)
        tree(R.uniform(-136,-110),R.uniform(183,191),R.uniform(1.4,6.6),k+9)
    for j in range(38):
        tree(-54+R.uniform(-1.1,1.1),136+j*1.6,R.uniform(2.3,5.3),j)
    for j in range(37):
        tree(-104+j*1.17,144+R.uniform(-.9,.9),R.uniform(.95,2.7),j) if abs(j-19)>7 else None
    for j in range(23):
        tree(-30.35,119+j*2.96,R.uniform(.8,1.34),j)
    b(-83,154.45,.11,61,86.1,.12,lawn)
    b(-83,128,.137,55,26,.177,'716962')
    plaza()
    courtyard_edges()
    for x in [-87,-77]:
        for y in [122,134]:
            cyl((x,y,.26),.31,.02,'675c58',20)
    office(-82,188,47,16,4)
    office(-82,156,43,17,3)
    office(-82,155,12,23,4)
    office(-137,124,8,21,1)
    b(-82,142,4.7,15,5,.4,'ae4438')
    for q in (-1,1):
        mesh([(-82+i*7.71,142+q*y,z) for i,y,z in [(-1,0,6),(1,0,6),(1,2.61,4.91),(-1,2.61,4.91)]],[(0,1,2,3)],'b74732')

    b(-82,155,8.51,5.21,24,16.98,'d6b696')
    forecourt()
    b(-82,142.88,2.18,7,.38,4.36,glass)
    for q in (-4,-2,0,2,4):
        b(-82+q,142.86,10,.36,.26,13,'e5c2a6')
        b(-82+q,142.61,2,.087,.12,4,'e3d2b3')
    for q in (-1,1):
        b(-82+q*5.2,140.1,2.08,.77,.77,4.16,'ebd8c6')
        b(-82+q*5.2,140.1,.69,1.09,1.09,1.38,'b19174')
    for j in [-6,6]:
        cyl((-82+j,140,2.45),.28,4.9,'d3b79c')
    b(-82,143,.35,14,6,.44,'cfc3ba')
    b(-82,141.76,.69,10.3,2.61,.31,'b9aaa4')
    b(-82,155,16.5,9,13,1,'9d8b80')
    for x in [-43.7,-34,-144]:
        h=3.15
        y=151 if x!=-144 else 169
        b(x,y,h,5.8,52,.21,mat('车棚 · 膜布','d9d0c6',.03,.53,.21,.38))
        if x==-144:
            b(-144,y,.032,6.24,54,.18,'6f685e')
        for q in (-1,1):
            b(x+q*2.93,y,h-.06,.079,52.17,.21,'bbb2a7')
            for j in range(13):
                b(x+q*2.52,y+j*4-24,.31,.45,.47,.43,'a09a95')
        for j in range(13):
            for s in [-1,1]:
                i=y+j*4-24
                b(x+2.52*s,i,h*.5,.14,.14,h,'d9d6cf')
                b(x,i,h+.13,5.8,.09,.11,'c8c2bc')
                rod((x+2.52*s,i,h-.15),(x+2.52*s,i+.63,h+1.14),.053,'dad3cd')
                rod((x+2.52*s,i+.63,h+1.14),(x+2.52*s,i+2,h),.045,'dad3cd')
                b(x,i+1.85,.144,5.8,.08,.022,'cfcac3')
            if j%3 and x!=-144:
                car(x,i+R.uniform(-.27,.27))
    group('行政院 · 棕榈与园路')
    b(-43.5,200,.074,27,8,.06,'79736e')
    # 停车带接主路。西南角收在路口扩弧外，沿停车位设路缘与排水沟
    park=mat('停车场 · 细粒沥青','595454',.02,.78,.38,1.72)
    b(-33.5,159.75,.022,7.02,81,.21,park)
    mesh([(-37.1,110.83,.132),(-34.0,112,.132),(-31.5,114.4,.132),(-30,119.3,.132),(-37.1,119.3,.132)],[(0,1,2,3,4)],lawn)
    for j in range(34):
        v=120+j*1.89
        b(-30.32,v,.195,.26,1.86,.19,'b1ac9f')
        b(-30.74,v,.14,.4,1.87,.02,'645d5a')
    b(-30.05,148,.189,1.19,61,.124,lawn)
    for x in [-50,-39,-30.75]:
        for y in [126,151,177]:
            cyl((x,y,.138),.43,.014,'403d3b',24)
            cyl((x,y,.147),.34,.017,'726a5d',20)
    # 西墙外排水渠、墙边植被与混凝土检修路
    b(-138.5,13,.023,12.8,168,.08,mat('厂房外围 · 水泥','9f9686',weather=.47,scale=.6))
    b(-143.4,13,.092,2.78,167,.19,lawn)
    for i in range(58):
        tree(-143.2+R.uniform(-.68,.68),-68+i*2.8,R.uniform(2,5.6),i)
        b(-132.4,-68+i*2.8,.081,.41,2.79,.034,'484545')
    for j in range(11):
        b(-138,-61+j*15.3,.083,9,.084,.017,'5e5955')
    b(-140,125,.054,10,33,.14,park)
    for j in range(12):
        tree(-145,112+j*2.58,R.uniform(2.7,5.45),j)
    b(-53.45,129,.177,6,7.94,.108,mat('庭前 · 砂砾铺装','837773',weather=.32,scale=.83))
    b(-36,186,.28,12,6,.4,'c9bdb0')
    b(-36,186,1.8,4,4,3.6,'c9bdb0')
    b(-36,186,2.21,4.2,4.25,1.3,glass)
    b(-36,186,3.65,11,5,.47,'b5afa5')
    for j in range(29):
        tree(-30.43,118+2.45*j,R.uniform(.72,1.36),j)
        tree(-142,113+j*3,4+R.random()*2,j)
    for x in (-43.7,-34):
        b(x,122,.22,4,6.5,.21,lawn)
        for q in (-1,1):
            b(x+q*2,122,.27,.18,6.5,.24,'c2b9aa')
        tree(x+.6,121,2.61,87)
        tree(x-.69,122,1.6,109)
        cyl((x,119.5,.19),2,.24,'7f793c')
    for j in range(3):
        cyl((-83+j*1.62,115,5),.067,10,'b7b2ad')
    for a in [-1,1]:
        x=-82+a*15
        b(x,116,.24,15,8,.12,lawn)
        b(x,140,.29,11,3,.22,lawn)
        for j in range(7):
            tree(x-5+j*1.43,140,1.72+R.random(),j)
            tree(x-5+j*1.62,116,1.41+R.random(),j)
        for i in range(2):
            u,v,h=x+5*i,118-6*i,8.4-i*2
            palm(u,v,h)
    b(-124,161,.15,26,43,.12,'875651')
    b(-124,161,.23,16,28,.1,mat('球场 · 磨损面层','436152',rough=.92,weather=.8,scale=.59))
    cyl((-124,161,.298),1.8,.021,'6f534a',40)
    for i in range(19):
        for s in (-1,1):
            b(-124+12.1*s,142+i*2.09,1.72,.069,.068,3.2,'354542')
    for h1 in (.47,2.96):
        for s in (-1,1):
            b(-124+12.1*s,161,h1,.061,38,.061,'414e49')
    for s in (-1,1):
        for i in range(33):
            a=i*math.pi/32
            def arc(t):
                return (-124+6.4*math.cos(t),161+s*(12-6.4*math.sin(t)),.321)
            rod(arc(a),arc(a+math.pi/32),.044,'d5cab9',4)
        for j in [-1,1]:
            b(-124+j*2.52,161+11*s,.317,.11,5.8,.026,'cabab0')
        b(-124,161+s*8.1,.324,5,.1,.022,'cebdb0')
    for j in [-1,1]:
        b(-124+j*8,161,.3,.12,28,.05,'decfc0')
        b(-124,161+j*14,.3,16,.12,.05,'decfc0')
        b(-124,161+j*11,.29,5,5.8,.04,'895354')
        b(-124,161+j*15,2,.12,.12,4,'415854')
        b(-124,161+j*14,3.86,1.8,.11,1.3,'dad5cf')
        rod((-124,161+j*15,3.82),(-124,161+j*14,3.82),.068,'59706e')
        for i in range(16):
            def point(a,z,r):
                return (-124+math.sin(a)*r,161+j*13.73+math.cos(a)*r,z)
            a=i*math.pi/8
            rod(point(a,3.44,.23),point(a+.393,3.44,.23),.023,'be5533',4)
            rod(point(a,3.44,.23),point(a+.234,3.01,.16),.012,'dad4c6',4)
        for k in [-1,1]:
            b(-124+12.1*j,161+k*9.5,5,.145,.145,9.55,'8c928a')
            for t in [-1,1]:
                b(-124+12.1*j,161+k*9.5+t*.39,9.66,.47,.68,.31,'d0cbbc')
    b(-124,161,.325,16,.13,.05,'d7cebf')
    for i in range(24):
        a=i*math.pi/12
        box((-124+1.8*math.cos(a),161+1.8*math.sin(a),.31),(.14,.5,.04),'d7cebf',rot=a)
    b(-117,123,.19,31,21,.16,lawn)

    for i in range(47):
        tree(R.uniform(-130,-109),R.uniform(115,138),R.uniform(.72,2.4),i)
    for i in range(47):
        a=i*.139
        box((-115+9*math.cos(a),124+8*math.sin(a),.283),(1.63,1.36,.065),'b9b09b' if i%3 else 'b3ab96',rot=a)
    for i in range(23):
        tree(-115+1.2*math.cos(i*.273),132+1.2*math.sin(i*.273),1.64,i)
    for i in range(34):
        x=-65+i*.76
        box((x,114+1.63*math.sin(i*.19),.306),(.95,1.36,.072),'b1a085',rot=.37*math.cos(i*.19))
    cyl((-115,132,.31),3.5,.12,'bbae9e')
    cyl((-115,132,.54),1.95,.44,'626436')
    b(-115,136,.31,1.87,6,.08,'baae9a')
    for j in range(24):
        x=R.uniform(-128,-105)
        y=R.uniform(114,132)
        tree(x,y,R.uniform(1.4,4.2),j)
    for j in range(15):
        tree(-105+3.5*j,111,R.uniform(2.8,5.8),j)
        tree(-55,121+5.2*j,R.uniform(3.5,6.8),j)
        tree(-109,137+4.2*j,R.uniform(3.8,6.6),j)
    for y in (114,146,177,198):
        for x in (-49,-112,-30.45):
            cyl((x,y,3.6),.094,7.2,'c6c4bd',8)
            b(x,y,7.25,1.62,.46,.16,'ddd5ca')
            cyl((x,y,.61),.19,.79,'8b8378',10,.12)
            for q in [-1,1]:
                b(x+q*.51,y,7.15,.47,.34,.076,'bec7c5')
                rod((x,y,6.45),(x+q*.46,y,7.19),.038,'bfbcb6')

def build():
    R.seed(288)
    hall()
    campus()
