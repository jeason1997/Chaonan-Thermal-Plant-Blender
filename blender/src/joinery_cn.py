"""嵌入式铝窗。X、Z 以洞口宽高归一化，Y 为相对墙面的实际内收米数。"""
from geo import mat,mesh,rod
from corners import chamfer
from math import cos,sin,pi

def joinery(style,steel,industrial=False):
    from doorwork import granite
    tone=('575550','9d9991','795e4d')[style]
    frame=mat('铝材 · 氧化 '+tone,tone,.69,.305,.12,5)
    bright=mat('铝材 · 压条','b7b4ab',.74,.258,.08,3)
    rubber=mat('玻璃嵌条 · 深灰','242322',rough=.72,weather=.09,scale=9)
    seal=mat('外墙嵌缝胶','736e63',rough=.64,weather=.13,scale=5)
    stone=steel if industrial else granite('a69c8a',.61)
    liner=mat('抹灰 · 窗内侧粉刷','d0c9bb',rough=.73,weather=.19,scale=4)
    def bar(x,y,z,w,d,h,m,r=.0013):
        chamfer((x,y,z),(w,d,h),m,min(r,min(w,d,h)*.23),0,mesh)
    def pin(x,y,z,r,m,depth=.003):
        rod((x,y,z),(x,y-depth,z),r,m,16)
    def section(x0,x1,path,m):
        # 沿窗台长度挤出，放坡和底部滴水槽转折直接进入外轮廓。
        n=len(path)
        faces=[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
        faces.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
        mesh([(x,y,z) for x in (x0,x1) for y,z in path],faces,m)
    section(-.532,.532,[(-.124,-.034),(-.111,-.034),(-.109,-.03),(-.102,-.03),
                         (-.10,-.034),(.153,-.034),(.153,.007),(.058,.007),
                         (-.122,-.003),(-.126,-.006),(-.126,-.031)],stone)
    bar(0,.222,.008,.993,.187,.016,stone,.002)
    bar(0,-.041,1.018,1.073,.114,.039,stone,.0023)
    bar(0,-.086,.998,1.048,.011,.005,seal)
    # 压边落到真实侧壁，竖向勾缝与压胶条均留出反光面。
    for f in (-1,1):
        bar(f*.513,-.009,.498,.026,.022,1.007,stone,.0015)
        bar(f*.498,.036,.5,.004,.076,.992,liner)
        bar(f*.493,.067,.5,.008,.012,.996,seal)
        bar(f*.474,.108,.5,.032,.083,.986,frame)
        bar(f*.455,.09,.5,.005,.034,.956,rubber)
        bar(f*.484,.063,.5,.003,.009,.986,bright)
        for z in (.024,.978):
            bar(f*.482,.059,z,.016,.009,.026,frame)
            pin(f*.482,.054,z,.003,bright)
    for z in (.027,.978):
        bar(0,.102,z,.927,.092,.034,frame)
        bar(0,.058,z,.913,.008,.005,bright)
    # 上亮窗独立框扇，两片推拉扇一前一后咬合。
    bar(0,.1,.746,.928,.091,.037,frame)
    bar(0,.05,.743,.931,.015,.006,bright)
    for f in (-1,1):
        offset=.086+f*.015
        x=f*.228
        for u in (f*.014,f*.442):
            bar(u,offset,.385,.022,.034,.688,frame)
            bar(u+(-f if abs(u)>.4 else f)*.012,offset+.006,.385,.005,.024,.653,rubber)
        for z in (.055,.717):
            bar(x,offset,z,.408,.038,.027,frame)
            bar(x,offset-.014,z,.403,.018,.004,bright)
            bar(x,.106,z+(.014 if z<.4 else -.014),.403,.015,.005,rubber)
        if style==1:bar(f*.223,.105,.864,.438,.025,.009,frame)
        for z in (.773,.953):
            bar(x,.096,z,.453,.044,.012,rubber)
        bar(f*.008,.089,.861,.014,.05,.19,frame)
        # 排水孔带挡盖，避免下轨看起来像完整实心条。
        bar(f*.377,.052,.025,.034,.009,.007,rubber)
        bar(f*.377,.048,.029,.039,.013,.004,frame)
    bar(0,.069,.398,.005,.011,.645,rubber)
    # 执手的固定座、连接柱和圆角回弯。
    bar(.017,.044,.361,.027,.021,.101,frame,.003)
    for z in (.326,.396):
        pin(.017,.033,z,.004,bright)
        bar(.017,.03,z,.004,.0015,.0009,rubber)
    pin(.017,.034,.38,.009,bright,.031)
    rod((.017,.003,.38),(.022,.003,.313),.008,bright,16)
    if style==1:
        for j in range(9):
            x=(j-4)*.12
            rod((x,-.101,.002),(x,-.101,.994),.006,steel,12)
        for z in (.22,.81):
            rod((-.51,-.101,z),(.51,-.101,z),.01,steel,12)
            for f in (-1,1):
                bar(f*.509,-.063,z,.018,.082,.02,steel)
    elif style==2:
        # 挡雨披水板，端头折边由两只斜撑承托。
        section(-.519,.519,[(-.28,.944),(-.27,.944),(-.27,.957),(.002,1.001),
                             (.002,1.008),(-.28,.961)],frame)
        for f in (-1,1):
            rod((f*.47,-.006,.846),(f*.47,-.242,.958),.007,bright,12)
            bar(f*.471,-.009,.842,.022,.018,.046,frame)

def condenser_ring(x,y,z,radius,wire,material,vertical=True):
    # 风机护圈共用相邻截面的顶点，无拼接端盖。
    segments=56 if vertical else 80
    ring=6
    v=[];f=[]
    for i in range(segments):
        a=2*pi*i/segments
        for k in range(ring):
            b=2*pi*k/ring
            r=radius+wire*cos(b)
            v.append((x+r*cos(a),-y+wire*sin(b),z+r*sin(a)) if vertical else (x+r*cos(a),-y+r*sin(a),z-wire*sin(b)))
            j=(i+1)%segments
            u=(k+1)%ring
            f.append((i*ring+k,i*ring+u,j*ring+u,j*ring+k))
    mesh(v,f,material,True)
