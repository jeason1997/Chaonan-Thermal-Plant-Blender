"""西侧料棚、输煤通道及行政院。尺寸来自廊道和屋脊的多视角定位。"""
import math
import random
from geo import lamps, box, cyl, rod, mesh, group, mat, tree

X, Y, W, L, H = -130.6, -65., 29.25, 154., 17.9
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
        n,m=max(2,int((W/2)/wx)),max(2,int(L/wy))
        vals=rng.standard_normal((n+1,m+1),dtype='f')
        def interp(x):
            i=x.astype('i')
            u=(x-i).astype('f')
            return i,u*u*(3-2*u)
        i,a=interp((2*t/W)*(n-.001))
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
    clean=(side<3)&(y>82)&((side!=2)|(y<143.4))
    # 维修旧瓦按两块板一组搭接，板尾近似齐平，冲刷顺瓦楞延伸
    peel=noise(.48,.082)
    blow=noise(2.31,.58)
    tiles=rng.standard_normal((7,200),dtype='f')[(t/2.19).astype('i'),(y/.792).astype('i')]
    patch=rng.standard_normal((4,70),dtype='f')[(t/4.62).astype('i'),(y/2.39).astype('i')]
    dots=noise(.31,.091)
    scar=limit((peel+.65*tiles+.33*salt+.13*blow-.89)*1.43)
    seamline=(np.abs((t-.45)%4.6-.05)<.065)
    lap=limit((.072-np.abs((y+.042)%.792-.06))*110)
    k=(.38,.23,.34,.74,.79,.5)[side]
    dust=k+.041*broad+.036*strip+.049*salt+.035*bands+.044*streak+.041*patch+.02*tiles+.043*blow
    dust+=.22*bell((t-1)/1.7)+.11*bell((t-(W/2-.45))/.42)
    if side in (3,4):
        dust-=.26*limit((t-7.1+.24*broad)/3)
        dust-=.23*scar*limit((t-3.5)/2)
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
        along=np.abs((y-12.8+8)%16-8)
        dust+=limit((.97-along)*15)*limit((7.2-t)*4)*.67
    # 钉列、折边附近的冲刷和局部铁锈
    nails=bell(((t+.16)%2.29-1.15)*14)
    dust+=.13*nails+.09*line-.14*seam+.19*seamline*limit(.45+broad)+.098*lap
    dust=limit((dust-.19)*1.49)
    dust=np.where(clean,.019+.052*salt+.015*bands+.5*bell(t/1.9),dust)
    blue=np.array([46,110,140],dtype='f')
    new=np.array([1,87,155],dtype='f')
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
    replace=np.minimum.reduce([abs(y-z) for z in [71.5,114.8,137.6]])
    skylight=np.abs((y-80+8)%16-8)
    rgb=mix(limit((1.02-replace)*34)*(~clean),rgb,new)
    rgb=mix(limit((.45-skylight)*40)*clean*(y<138),rgb,np.array([116,127,136],dtype='f'))
    rgb*= (1+.04*grain+.023*salt+.023*bands+.036*broad-.085*line-.11*seam-.04*(~clean)*lap-.04*(~clean)*seamline)[:,:,None]
    rough=limit(.40+.35*dust+.036*grain+.025*strip+.065*tiles)
    rough=np.where(clean,.38+.018*bands+.02*patch,rough)
    if side==2:
        rough=np.where(clean,.257+.029*patch+.039*strip+.021*peel+.11*scar,rough)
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
        layer=__import__('wear').plate(pigment(side),side)
        # 中跨西面为连续翻修的亮漆，不让局部反求值覆盖这片反光；积灰坡的漫反射占主导。
        y=np.linspace(Y,Y+L,4096,dtype='f')[None,:]
        if side==2:
            fresh=(y>17)&(y<78.4)
            layer[:,:,3]=np.where(fresh,.289+(layer[:,:,3]-.269)*.72,layer[:,:,3])
            layer[:,:,:3]*=np.where(fresh,.948,1.)[:,:,None]
        elif side>=3:
            soot=np.clip((.33-(layer[:,:,2]-layer[:,:,0]))*4,0,1)
            layer[:,:,3]=np.clip(layer[:,:,3]+.139*soot,.23,.86)
            if side==3:layer[:,:,:3]*=.858
            if side==4:layer[:,:,:3]*=1.064
            # 后补的整条亮板保留漆面，板缝与不同批次钢板有轻微色差
            stripe=(abs(y-50.7)<.87)|((side==3)&(abs(y-73.1)<.96))
            layer[:,:,3]=np.where(stripe,.202+.07*soot,layer[:,:,3])
            layer[:,:,:3]=np.where(stripe[:,:,None],layer[:,:,:3]*[.59,.96,1.09],layer[:,:,:3])
        pix[side*384:(side+1)*384]=layer
    image.pixels.foreach_set(pix.ravel())
    image.update()
    image.pack()
    m=mat('煤棚 · 风化烤漆钢板','416583',.39,.52,0)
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
    layer.inputs[0].default_value=.462
    l(n.outputs[1],layer.inputs[1])
    l(layer.outputs[0],p.inputs['Coat Weight'])
    # 颗粒状煤灰盖住露底锌层；反射率只在翻修过的折边上较高
    metallic=node(t,'Math',-65,14,operation='ADD',use_clamp=True)
    metallic.inputs[1].default_value=.136
    l(layer.outputs[0],metallic.inputs[0])
    l(metallic.outputs[0],p.inputs['Metallic'])
    p.inputs['Coat Roughness'].default_value=.262
    p.inputs['Coat IOR'].default_value=1.48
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
    # 迎光侧压筋折边 31 毫米高，按各跨的板型和铺设方向校准。
    # 弧面前后坡的反光随太阳和机位变化，端头切口仍然在山墙上。
    slope=(1.12,1.18,1.218,1.204,1.08,1.18)[side]
    skew=(.008,.073,.063,.052,.006,.008)[side]
    pts=[]
    for i in range(math.ceil((top-Y)/.264)):
        # 每道板在咬边处的折角公差让反光在压筋之间断开
        tilt=slope+.052*math.sin(i*2.7)+.031*math.cos(i*.58)
        for r,h in [(0,0),(.035,0),(.035+.031/tilt,.031),(.101,.031),(.134,0),(.19,0),(.2,.007),(.225,0)]:
            y=Y+i*.264+r
            if y<top:pts.append((y,h))
    pts.append((top,0))
    vs=[]
    for y,h in pts:
        edge=min(1,(top-y)/8,(y-Y)/8)
        for d in (0,half):
            dy=skew*sgn*(d-half*.5)*edge
            vs.append((x+sgn*d,y+dy,H+1.32-2.64*d/W+h))
    fs=[(i,i+1,i+3,i+2) if sgn>0 else (i,i+2,i+3,i+1) for i in range(0,len(vs)-2,2)]
    mesh(vs,fs,m)
    ob=geo.flush()
    ob.name='彩钢板 · %d跨%s坡'%(k+1,'东' if sgn>0 else '西')
    me=ob.data
    uv=me.uv_layers.new(name='板面展开')
    xy=[((.5+4095*(pts[i//2][0]-Y)/L)/4096,(384*side+1+381*abs(p[0]-x)/half)/2304) for i,p in enumerate(vs)]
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
            for i in range([5,6,8][k]):
                y=Y+12.8+15.6*i if i!=5 or k!=1 else 79.65
                if y>top-.25:break
                t=(7.11,7.31,6.98)[k]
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
    x,y=-69.5,top+5
    b(x,y,12.1,25,10,9.2,'0066a7')
    for q in (-1,1):
        mesh([(x+i,y+q*j,16.78+.67*(1-j/5.3)) for i,j in [(-12.7,0),(12.7,0),(12.7,5.3),(-12.7,5.3)]],[(0,1,2,3)],mat('转运站 · 鲜蓝板','007bb6',.51,.37,.11,.95))
        for i in range(78):
            u=x-12.5+i*.32
            rod((u,y,17.45),(u,y+5.26*q,16.82),.037,'007aa9',4)
        b(x,y+q*5.25,16.75,25.48,.22,.21,'4299be')
    for i in range(-4,5):
        b(x,y+i,16.9,25.3,.06,.06,'449bd1')
    b(x,y-4.98,15.2,25.33,1,1,'0877ac')
    for j in (-11,11):
        for i in range(3):
            rod((x+j,y-4,1+i*2.3),(x+j,y+4,3.3+i*2.3),.108,'757579')
    # 架空站下方的值班间、检修架和落地斜撑
    for u in (6.65,8.1,9.5):
        for i in range(4):
            rod((x+u,y-2.1,.35),(x+u+.17*math.sin(i),y-2.1+i*.88,6.94),.085,'58554e')
    for u in (4,7,10):
        b(x+u,y-1.5,4.18,.135,4.94,.16,'504941')
        rod((x+u,y-4,4.18),(x+u,y-4,5.3),.036,'c19a44')
    b(x+7,y-4,5.29,6.07,.077,.077,'c19a44')
    b(x+6,y,1.8,4.2,3,3.6,'0877a9')
    b(x+6,y,3.56,4.7,3.48,.2,'bdb8af')
    b(x+6,y-1.58,1.88,2.65,.16,1.31,glass)
    for j in [-11,0,11]:
        for p in [-4,4]:
            b(x+j,y+p,3.8,.42,.42,7.6,iron)
            rod((x+j,y+p,1),(x+j,y-p,7.8),.13,iron)
    group('西厂房 · 一层转运机房')
    x,y=-42,81.4
    b(x,y,5.96,6,7,11.92,'b9b4af')
    b(x,y,11.98,6.1,7.1,.13,'5f5d5d')
    for s in [-1,1]:
        b(x+2.96*s,y,12.1,.17,7.12,.53,'c7c5bf')
        b(x,y+3.46*s,12.1,6.12,.17,.53,'c7c5bf')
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
            x=-89.3+side*4
            z=2+f*4
            b(x,142.49,z,.66,.075,1.89,'32343a')
            b(x,142.39,z,.042,.1,1.91,'d6c39f')
            b(x,142.37,z+.22,.75,.1,.08,'c9b694')
            b(x,142.42,z-1.02,.91,.36,.16,'dfcbae')
        b(-89.3+side*2.3,142.53,10,.38,.58,13.6,'eed6a9')
        b(-89.3+side*1.81,142.4,10,.088,.09,12.4,'bfa478')
        # 机房通风口和楼顶横梁
        b(-89.3+side*3.13,155,17.78,.37,17.3,.85,'d6c09f')
        for k in [-1,1]:
            b(-89.3+side*1.62,155+k*7.36,18.27,.069,1.8,.08,'959089')
    for v in [149.5,155,161.3]:
        b(-89.3,v,18.1,6.51,.49,.51,'c2ae94')
    b(-90.48,159,18.14,2.65,3,1.84,'d3bea3')
    b(-90.48,159,19.1,2.93,3.36,.17,'b4a18e')
    for i in range(7):
        b(-90.48,157.49,17.74+i*.14,1.9,.17,.073,'645e57')
    # 门禁、中缝、门柱收口和缓坡
    b(-89.3,142.59,2.48,5.17,.26,3.53,'333c44')
    for j in range(5):
        b(-91.74+j*1.22,142.42,2.48,.07,.13,3.53,'8e8981')
    b(-89.3,142.33,3.51,5.21,.09,.096,'a8a49e')
    for j in range(4):
        b(-89.3,139.15+j*.37,.3+j*.14,10.26,.375,.184,'b3a094')
        b(-89.3,138.97+j*.37,.39+j*.14,10.25,.09,.028,'847871')
    for j in range(49):
        for q in [-1,1]:
            x=-95.01+j*.238
            rod((x,142,6.03),(x,142+q*2.61,4.97),.05,'c04c39',4)
    # 园区轴线旗台
    b(-88.68,115,.37,6,2,.41,'817a72')
    b(-88.68,115,.62,5.6,1.6,.14,'b9aba0')
    for k in range(3):
        u=-90.3+k*1.62
        cyl((u,115,10.08),.136,.23,'b59d61',12)
        rod((u+.06,115,.51),(u+.06,115,9.88),.014,'ccc8b9',4)
    vs=[]
    for i in range(18):
        t=i/17
        for k in [0,1]:
            vs.append((-88.68-1.86*t,115+.26*math.sin(t*9)+.84*t,9.83-1.21*k-.28*t+.084*math.sin(t*6+k)))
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
                b(x+i*(w*.5-2),y,2+f*4,4.5,d+1.8,4.3,'dfbc89' if w<20 else 'dec6ad')
                for v in (-2.72,2.72):
                    u=x+i*(w*.5+.27)
                    b(u,y+v,2+f*4,.12,1.77,2.08,'eddcc9')
                    b(u+i*.09,y+v,2+f*4,.08,1.55,1.91,glass)
                    b(u+i*.15,y+v,2+f*4,.06,.08,1.93,'af9f91')
                    b(u+i*.14,y+v,2.27+f*4,.05,1.59,.082,'c3af9d')
                    b(u+i*.19,y+v,.91+f*4,.34,1.91,.18,'e8ccae')
                for q in [-1,1]:
                    u=x+i*(w*.5-2)
                    v=y+q*(d*.5+.92)
                    b(u,v,2+f*4,1.38,.18,1.99,glass)
                    b(u,v+.113*q,2+f*4,.068,.07,2.04,'bba68f')
                    b(u,v+.113*q,2.43+f*4,1.4,.07,.071,'a8947e')
                    b(u,v+.11*q,.91+f*4,1.54,.24,.165,'ebd6b7')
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
    x=np.linspace(-117.8,-62.8,w,dtype='f')[None,:]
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
    u=(x+118.3)/1.04+np.floor(v)%2*.5
    slab=rng.standard_normal((51,58),dtype='f')[v.astype('i'),u.astype('i')]
    lines=np.maximum(bell(((u+.5)%1-.5)*68),bell(((v+.5)%1-.5)*39))
    wet=np.clip(.35*stain+.24*mid+.43*big+.12*grit-.41,0,1)
    rim=np.minimum(np.minimum(x+117.8,-62.8-x),np.minimum(y-115,141-y))
    dirt=.69*bell(rim/(.75+.33*stain+.04*grit).clip(.18,1.7))
    for u0,v0 in [(-94.3,122),(-84.3,122),(-94.3,134),(-84.3,134)]:
        dist=((x-u0)**2+(y-v0)**2)**.5
        dirt+=.83*bell((dist-.34)/.24)+.51*bell((x-u0)/.48)*bell((y-v0+1)/1.36)
    entrance=bell((y-138.3+.05*stain)/.75)*bell((x+89.3)/5.8)
    for side in [-1,1]:
        tyre=bell((y-129-.91*side+(x+67.3)*.11+.02*mid)/.28)*bell((x+63.3)/9.6)
        dirt+=.47*tyre
    value=1-.19*dirt-.17*lines-.229*wet-.143*entrance+.048*grit+.045*big+.019*stain+.065*sand+.047*slab
    rgb=value[:,:,None]*np.array([.551,.474,.453],dtype='f')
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
    gamma=geo.node(t,'Gamma',-79.3,255)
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
    # 实拍门前方砖在车道口拼成横向通路，两边退成草坪
    pts=[];faces=[];uvs=[]
    for x0,x1,y0,y1 in [(-99.8,-79.2,115,127.5),(-112,-63.2,127.5,141)]:
        i=len(pts)
        pts.extend((x,y,.24) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
        faces.append((i,i+1,i+2,i+3))
    mesh(pts,faces,m)
    ob=geo.flush()
    ob.name='行政院 · 前坪'
    uv=ob.data.uv_layers.new(name='庭院实尺')
    uv.data.foreach_set('uv',[q for x,y,z in pts for q in ((x+117.8)/55,(y-115)/26)])
    ob.data.update()

def courtyard_edges():
    rng=random.Random(3892)
    r=rng.uniform
    group('行政院 · 排水和人行道')
    for x in [-99.3,-79.3]:
        for i in range(31):
            y=116+i*.72
            b(x,y,.251,.24,.709,.019,'484241')
            for j in range(7):
                b(x,y-.313+j*.104,.256,.256,.047,.017,'706b63')
    for x in [-94.3,-84.3]:
        for y in [122,134]:
            cyl((x,y,.271),.265,.023,'43423e',32)
            for i in range(-4,5):
                b(x+.049*i,y,.286,.015,.48*math.sqrt(1-i*i/26),.008,'726960')
    for x in [-97.55,-81.05]:
        for y,z in [(138.52,.411)]:
            for i in range(7):
                b(x+(i-3)*.86,y,z,.852,.178,.16,rng.choice(['afa79c','bbb3a6','afa49c']))
    for q in [-1,1]:
        x=-89.3+q*22.24
        for i in range(27):
            b(x,144+i*1.36,.19,1.54,1.351,.17,rng.choice(['999389','9f9085','90897e']))
    # 路沿碎叶与花坛草丛
    for j in range(1030):
        q=rng.choice([-1,1])
        x=-89.3+8*q+r(-3.1,3.1)
        y=rng.choice([120.29,138.3])+r(-1.07,1.16)
        z=.248+r(.001,.017)
        if rng.random()<.33:
            x=rng.choice([-55.1,-49.5,-37.21])+r(-.77,.74)
            y=r(122,185)
            z=.135+r(.004,.015)
        a=r(0,6.28)
        dx,dy=math.cos(a)*.09,math.sin(a)*.09
        mesh([(x-dx,y-dy,z),(x-dy*.5,y+dx*.5,z+.013),(x+dx,y+dy,z),(x+dy*.5,y-dx*.5,z+.018)],[(0,1,2),(0,2,3)],rng.choice(['7b603d','927649','846c45','635a34']))
    b(-89.3,141.92,.854,3.22,.83,.03,'564039')
    for q in [-1,1]:
        rod((-89.3+.21*q,142.38,1.18),(-89.3+.21*q,142.38,2.58),.045,'b2a89d')
        for i in range(3):
            x=-89.3+q*(5.76+i*.95)
            cyl((x,137.24,.64),.117,.84,'666053',12)
            cyl((x,137.24,.914),.121,.106,'dfbb64',12)
            cyl((x,137.24,.33),.21,.146,'8a857f',12)
        x=-89.3+q*8.37
        for i in range(2):
            b(x+i*.63,137.91,.72,.59,.61,.95,'395660' if i else '546656')
            b(x+i*.63,137.91,1.23,.61,.65,.11,'645f56')
            b(x+i*.63,137.58,.96,.27,.03,.145,'cdcbc0')

def campus():
    group('行政院 · 红瓦楼及运动场')
    mesh([(-156,111,.13),(-42.7,111,.13),(-36.5,119.6,.13),(-36.5,201.5,.13),(-156,201.5,.13)],[(0,1,2,3,4)],mat('行政院 · 路面','555354',.02,.81,.59,1.24))
    lawn=mat('行政院 · 草坪','636138',0,.76,.91,.84)
    b(-94.6,112.96,.168,106.7,4.3,.21,lawn)
    b(-133,186,.16,30,16,.15,lawn)
    b(-39.3,122.8,.172,7.51,6.85,.16,lawn)
    for i in range(16):
        a=i*math.pi/29
        box((-59.5+7.2*math.sin(a),127.1-7*math.cos(a),.283),(.87,1.24,.083),'96856c',rot=a)
    # 原片停车带南端是两团错开的常绿灌木，中间露出弧形园路
    hedge=random.Random(8204)
    for cx,cy,rx,ry,count in [(-48,116.5,9,4.4,39),(-66.7,123,9,3,23),(-40.4,123,3.6,3.8,16)]:
        for j in range(count):
            a=hedge.random()*math.tau
            t=math.sqrt(hedge.random())
            tree(cx+rx*t*math.cos(a),cy+ry*t*math.sin(a),hedge.uniform(1.3,4.8)*(1.17-.36*t),j)
    b(-65.2,134.2,.18,3.91,13.6,.10,'8e7c73')
    b(-61.35,118.55,.17,36.7,15.3,.18,lawn)
    b(-89.3,154.45,.11,58,86.1,.12,lawn)
    b(-61.64,134.2,.183,4.1,13.6,.099,'5b5653')
    for k in range(66):
        tree(R.uniform(-141,-41.3),R.uniform(111.7,114.7),R.uniform(.55,2.48),k)
        tree(R.uniform(-148,-117),R.uniform(182,193),R.uniform(2.6,7.6),k+9)
    for j in range(37):
        tree(-60.6+R.uniform(-1.6,1.6),138+j*1.52,R.uniform(2.5,6.8),j)
    for j in range(36):
        if abs(j-18)>7:tree(-110+j*1.16,144+R.uniform(-.9,.9),R.uniform(.85,2.17),j)
    plaza()
    courtyard_edges()
    for x in [-94.3,-84.3]:
        for y in [122,134]:
            cyl((x,y,.26),.31,.02,'675c58',20)
    office(-89.3,185.6,47,19.2,4)
    office(-89.3,155.65,43,19.1,3)
    office(-89.3,155.85,17.9,23,4)
    office(-146.7,122,8,20,1)
    b(-89.3,142,4.7,11.6,5,.4,'ae4438')
    for q in (-1,1):
        mesh([(-89.3+i*5.9,142+q*y,z) for i,y,z in [(-1,0,6),(1,0,6),(1,2.61,4.91),(-1,2.61,4.91)]],[(0,1,2,3)],'b74732')

    # 门厅凸出两翼红瓦檐口，下接入口台阶；屋面西北角为蓝盖设备箱。
    b(-89.3,143.95,8.51,10.45,2.77,16.98,'d6b696')
    b(-89.3,142.57,16.97,10.67,.53,.33,'d7b18f')
    b(-106.93,162.49,13.87,3.83,1.83,1.52,'5d6a73')
    b(-106.93,162.49,14.71,4.12,2.25,.24,'2777a2')
    for i in range(7):
        b(-106.93,161.55,13.43+.155*i,3.55,.11,.073,'8d9497')
    rod((-106.9,161.51,13.7),(-106.9,156.84,13.7),.28,'666465')
    cyl((-106.9,156.84,13.63),.34,.93,'666465',16)
    forecourt()
    b(-89.3,142.88,2.18,7,.38,4.36,glass)
    for q in (-4,-2,0,2,4):
        b(-89.3+q,142.86,10,.36,.26,13,'e5c2a6')
        b(-89.3+q,142.61,2,.087,.12,4,'e3d2b3')
    for q in (-1,1):
        b(-89.3+q*3.8,140.1,2.08,.77,.77,4.16,'ebd8c6')
        b(-89.3+q*3.8,140.1,.69,1.09,1.09,1.38,'b19174')
    for j in [-4.5,4.5]:
        cyl((-89.3+j,140,2.45),.28,4.9,'d3b79c')
    b(-89.3,143,.35,11.65,6,.44,'cfc3ba')
    b(-89.3,141.76,.69,10.3,2.61,.31,'b9aaa4')
    b(-89.3,155,16.5,9,13,1,'9d8b80')
    # 车棚南端错开约十米，西墙边是更窄的有顶通廊
    for x,y,count,width in [(-52.1,161,12,5.35),(-40.8,156,14,5.65),(-151.2,162,11,2.76)]:
        h=3.15
        length=4*count
        b(x,y,h,width,length,.21,mat('车棚 · 膜布','dbd5cd',.03,.53,.21,.38))
        for q in (-1,1):
            edge=x+q*(width*.5-.19)
            b(edge,y,h-.06,.079,length+.17,.21,'bbb2a7')
            for j in range(count+1):
                i=y+j*4-length/2
                b(edge,i,.31,.45,.47,.43,'a09a95')
                b(edge,i,h*.5,.14,.14,h,'d9d6cf')
                if j<count:
                    rod((edge,i,h-.15),(edge,i+.63,h+.64),.053,'dad3cd')
                    rod((edge,i+.63,h+.64),(edge,i+2,h),.045,'dad3cd')
                if q<0:continue
                b(x,i,h+.13,width,.09,.11,'c8c2bc')
                b(x,i,.144,width,.08,.022,'cfcac3')
                if j<count and j%3 and width>4:car(x,i+2+R.uniform(-.27,.27))
    group('行政院 · 棕榈与园路')
    park=mat('停车场 · 细粒沥青','595454',.02,.78,.38,1.72)
    b(-42,198,.074,29,9,.06,'79736e')
    b(-43.4,160.1,.022,17.48,81.4,.21,park)
    mesh([(-43.2,110.85,.19),(-39,111.8,.19),(-36.1,114.4,.19),(-34.62,119.5,.19),(-43.2,119.5,.19)],[(0,1,2,3,4)],lawn)
    for j in range(34):
        v=120+j*1.89
        b(-35.15,v,.195,.26,1.86,.19,'b1ac9f')
        b(-37.61,v,.14,.4,1.87,.02,'645d5a')
    for x in [-56.8,-47.6,-37.65]:
        for y in [130,151,177]:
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
    b(-149,125,.054,12,33,.14,park)
    b(-42.65,192,.28,12,6,.4,'c9bdb0')
    b(-42.65,192,1.8,4,4,3.6,'c9bdb0')
    b(-42.65,192,2.21,4.2,4.25,1.3,glass)
    b(-42.65,192,3.65,11,5,.47,'b5afa5')
    for j in range(28):
        tree(-153.6,113+j*3,4+R.random()*2,j)
    b(-52.1,135,.22,4,6,.21,lawn)
    for j in range(20):
        a=j*math.pi/20
        rod((-52.1-2*math.cos(a),132-2*math.sin(a),.25),
            (-52.1-2*math.cos(a+math.pi/20),132-2*math.sin(a+math.pi/20),.25),.085,'beb4ac',5)
    for q in (-1,1):
        b(-52.1+q*2,135,.27,.18,6,.24,'c2b9aa')
    cyl((-52.1,132,.19),2,.24,'7f793c')
    tree(-52,132,1.39,87)
    for j in range(3):
        cyl((-90.3+j*1.62,115,5),.067,10,'b7b2ad')
    for a in [-1,1]:
        x=-89.3+a*15
        b(x,119,.18,9,15,.087,lawn)
        b(-89.3+a*8.25,138.98,.29,6,1.36,.22,lawn)
        for j in range(7):
            tree(-89.3+a*8.25-2.58+j*.86,138.93,1.23+.55*R.random(),j)
            tree(x-5+j*1.62,116,1.41+R.random(),j)
        for i in range(2):
            u,v,h=x-3.6*a+2*i,123-5*i,8.4-i*2
            palm(u,v,h)
    b(-136.2,154.5,.15,22,38,.12,'6b4145')
    b(-136.2,154.5,.23,16,28,.1,mat('球场 · 磨损面层','344f44',rough=.92,weather=.8,scale=.59))
    cyl((-136.2,154.5,.298),1.8,.021,'6f534a',40)
    for i in range(19):
        for s in (-1,1):
            b(-136.2+10.65*s,135.5+i*2.09,1.72,.069,.068,3.2,'354542')
    for h1 in (.47,2.96):
        for s in (-1,1):
            b(-136.2+10.65*s,154.5,h1,.061,38,.061,'414e49')
    for s in (-1,1):
        for i in range(32):
            a=i*math.pi/32
            def arc(t):
                return (-136.2+6.4*math.cos(t),154.5+s*(12-6.4*math.sin(t)),.321)
            rod(arc(a),arc(a+math.pi/32),.044,'aa9c92',4)
        for j in [-1,1]:
            b(-136.2+j*2.52,154.5+11*s,.317,.11,5.8,.026,'aa9c92')
        b(-136.2,154.5+s*8.1,.324,5,.1,.022,'aa9c92')
    for j in [-1,1]:
        b(-136.2+j*8,154.5,.3,.12,28,.05,'aa9c92')
        b(-136.2,154.5+j*14,.3,16,.12,.05,'aa9c92')
        b(-136.2,154.5+j*11,.29,5,5.8,.04,'895354')
        b(-136.2,154.5+j*15,2,.12,.12,4,'415854')
        b(-136.2,154.5+j*14,3.86,1.8,.11,1.3,'dad5cf')
        rod((-136.2,154.5+j*15,3.82),(-136.2,154.5+j*14,3.82),.068,'59706e')
        for i in range(16):
            def point(a,z,r):
                return (-136.2+math.sin(a)*r,154.5+j*13.73+math.cos(a)*r,z)
            a=i*math.pi/8
            rod(point(a,3.44,.23),point(a+.393,3.44,.23),.023,'be5533',4)
            rod(point(a,3.44,.23),point(a+.234,3.01,.16),.012,'dad4c6',4)
        for k in [-1,1]:
            b(-136.2+10.65*j,154.5+k*9.5,5,.145,.145,9.55,'8c928a')
            for t in [-1,1]:
                b(-136.2+10.65*j,154.5+k*9.5+t*.39,9.66,.47,.68,.31,'d0cbbc')
    b(-136.2,154.5,.325,16,.13,.05,'aa9c92')
    for i in range(24):
        a=i*math.pi/12
        box((-136.2+1.8*math.cos(a),154.5+1.8*math.sin(a),.31),(.14,.5,.04),'aa9c92',rot=a)
    b(-125.5,124,.169,29.65,26.5,.154,lawn)
    # 绿地局部开敞，环形花坛和半环步道分开
    for i in range(39):
        tree(R.uniform(-140,-111),R.uniform(112,135),R.uniform(.71,2.3),i)
    for i in range(31):
        a=math.pi+i*.105
        box((-114.6+8.5*math.cos(a),126.3+7.9*math.sin(a),.283),(1.53,1.36,.065),'b9b09b' if i%3 else 'b3ab96',rot=a)
    for i in range(32):
        x=-77+i*.8
        box((x,121+2.36*math.sin(i*.21),.276),(.95,1.36,.072),'b1a085',rot=.53*math.cos(i*.21))
    cyl((-123.1,133.7,.31),4.56,.12,'bbae9e')
    cyl((-123.1,133.7,.54),2.28,.44,'626436')
    tree(-123.1,133.7,3.72,19)
    b(-123.1,128,.31,1.42,5,.08,'baae9a')
    b(-110.7,133.7,.29,18,2.76,.08,'baae9a')
    for j in range(15):
        tree(-109+3.6*j,112,R.uniform(1.5,3.78),j)
        tree(-57,118+R.uniform(-5,5),R.uniform(1.2,3.5),j)
        tree(-117,140+3.8*j,R.uniform(2.6,5.2),j)
    for y in (114,146,177,198):
        for x in (-57,-120,-36.25):
            cyl((x,y,3.6),.094,7.2,'c6c4bd',8)
            b(x,y,7.25,1.62,.46,.16,'ddd5ca')
            cyl((x,y,.61),.19,.79,'8b8378',10,.12)
            for q in [-1,1]:
                b(x+q*.51,y,7.15,.47,.34,.076,'bec7c5')
                lamps.append(('院灯',x+q*.51,y,7.112))
                rod((x,y,6.45),(x+q*.46,y,7.19),.038,'bfbcb6')

def build():
    R.seed(288)
    hall()
    campus()
