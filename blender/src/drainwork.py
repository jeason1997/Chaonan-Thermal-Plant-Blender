"""以层为单位的屋面排水。抱箍用开口弧带，法兰紧固件与墙脚排水口全部在外侧可见。"""
from math import sin,cos,pi
from geo import mat,rod,mesh
from corners import chamfer

def downpipe():
    pipe=mat('落水 · 老化硬质管','b9b09a',rough=.5,weather=.26,scale=2.7)
    cap=mat('落水 · 承插套筒','a69e87',rough=.47,weather=.27,scale=4.5)
    iron=mat('镀锌板 · 弯折管卡','7a7262',.54,.44,.24,4.6)
    rubber=mat('落水 · 止水圈','433f36',rough=.77,weather=.18,scale=6.3)
    bolt=mat('不锈钢 · 外六角螺栓','c2c1b2',.71,.31,.16,3.4)
    depth=.161
    def plate(x,y,z,w,d,h,m):
        chamfer((x,-y,z),(w,d,h),m,.0013,0,mesh)
    # 管节断面按承插接口的半径变化连续放样，接缝处没有互相穿透的端盖。
    def sweep(profile,m):
        n=28
        vertices=[(r*cos(i*2*pi/n),-depth+r*sin(i*2*pi/n),z) for z,r in profile for i in range(n)]
        f=[];smooth=[]
        for j in range(len(profile)-1):
            for i in range(n):
                a=i+j*n;b=(i+1)%n+j*n
                f.append((a,b,b+n,a+n))
                smooth.append(abs(profile[j][0]-profile[j+1][0])>.002)
        mesh(vertices,f,m,smooth)
    sweep([(0,.057),(.863,.057)],pipe)
    sweep([(.863,.057),(.865,.064),(.878,.064),(.88,.06),(.919,.06),
           (.921,.065),(.929,.065),(.93,.057)],cap)
    sweep([(.93,.057),(.932,.057)],rubber)
    sweep([(.932,.057),(1,.057)],pipe)
    for z in (.195,.72):
        plate(0,.009,z,.136,.018,.033,iron)
        plate(0,.061,z,.026,.094,.014,iron)
        for f in (-1,1):
            # 弯成两爿的开口抱箍，在两端耳片用螺栓固定。
            verts=[];faces=[]
            for i in range(15):
                t=pi*i/14
                for r,v in ((.058,-.006),(.062,-.006),(.062,.006),(.058,.006)):
                    verts.append((r*cos(t),-depth+f*(r*sin(t)+.002),z+v))
                if i:
                    for k in range(4):
                        a=(i-1)*4+k;b=(i-1)*4+(k+1)%4
                        q=(a,b,b+4,a+4)
                        faces.append(q if f>0 else tuple(reversed(q)))
            mesh(verts,faces,iron,[i%2==1 for i in range(len(faces))])
            for sign in (-1,1):
                plate(sign*.074,depth+.005*f,z,.032,.006,.012,iron)
            rod((f*.078,-depth+.015,z),(f*.078,-depth-.017,z),.005,bolt,10)
            rod((f*.078,-depth-.008,z),(f*.078,-depth-.014,z),.009,bolt,6)
            rod((f*.048,-.017,z),(f*.048,-.028,z),.011,bolt,6)
