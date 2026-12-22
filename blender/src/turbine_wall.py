"""汽机间东侧的四层连窗。每一跨按真实外沿和净开口分段，窗后保留检修空间。"""
from math import pi
from geo import box,mesh,mat,rod

def turbine_wall(x,y,length,h,skin):
    from streets import put
    X=x+17.30
    left=y-length/2+.15
    right=y+length/2-.15
    pitch=length/24
    frame='9b9c9b'
    wall=mat('抹灰 · 汽机间内侧墙','928f82',rough=.83,weather=.29,scale=.67)
    glass=mat('透射 · 汽机间玻璃','444f53',0,.13,0)
    lamp=mat('采光 · 汽机间检修灯','e5efeb',0,.26,.04)
    steel=mat('结构钢 · 车间检修架','77897f',.42,.54,.28,.61)
    # 系统柜和检修走廊后墙。上层外墙保留原轮廓。
    box((x+11.85,y,(h-1)/2),(7.10,length-.3,h-1),skin)
    for v in (left+.12,right-.12):
        box((X-.95,v,(h-1)/2),(1.90,.24,h-1),skin)
    box((X-.95,y,h-1.12),(1.9,length-.3,.24),skin)
    box((X-1.855,y,10.55),(.091,length-.81,21.1),wall)
    def pier(a,b,lo,hi):
        if b-a>.002 and hi-lo>.002:
            box((X-.135,(a+b)/2,(lo+hi)/2),(.27,b-a,hi-lo),skin)
    for k in range(1,5):
        z=4.5*k
        lo=z-1.275
        hi=z+1.275
        pier(left,right,0 if k==1 else lo-1.95,lo)
        cursor=left
        box((X-1,y,lo-.40),(1.69,length-.94,.13),'8c8a80')
        for j in range(2):
            rod((X-1.37,left+.3,hi-.34*j),(X-1.37,right-.3,hi-.34*j),.081,'98794e' if j else steel,20)
        for t in range(24):
            v=y-length/2+(t+.5)*pitch
            pier(cursor,v-2.16,lo,hi)
            cursor=v+2.16
            for f in (-1,1):
                u=v+f*1.08
                put('厂窗2' if (t+k)%7==0 else '厂窗0',(X,u,lo),pi/2,(2.16,1,2.55))
                mesh([(X-.115,u+i*1.08,z+j*1.275) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],
                     [(0,1,2,3)],glass)
            # 设备和线缆位置在开间之间变化，透过玻璃可见成排的检修护栏。
            for f in (-1,1):
                box((X-.98,v+f*1.89,lo+.48),(.056,.062,1.65),steel)
            for level in (.54,1.21):
                rod((X-.98,v-1.93,lo+level-.33),(X-.98,v+1.93,lo+level-.33),.027,steel,16)
            if (k+2*t)%4:
                u=v+(-1 if t%2 else 1)*.61
                box((X-1.56,u,lo+.32),(.418,1.22,1.35),steel)
                for f in (-1,1):
                    box((X-1.34,u+f*.298,lo+.35),(.038,.569,1.218),'929b93')
                    box((X-1.31,u+f*.082,lo+.32),(.021,.036,.134),frame)
                for j in range(6):
                    box((X-1.313,u,lo+.59+.048*j),(.014,.48,.021),'3d4644')
            if (k+t)%5!=0:
                box((X-.94,v,hi-.039),(.269,1.79,.105),steel)
                box((X-.94,v,hi-.113),(.192,1.698,.047),lamp)
        pier(cursor,right,lo,hi)
    pier(left,right,4.5*4+1.275,h-1)
