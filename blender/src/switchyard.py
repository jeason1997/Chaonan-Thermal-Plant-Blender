"""东厂界。参照海岸方向航拍的变电站轮廓、母线桥和银灰管架。"""
from geo import group,box,rod,cyl,mat
from math import sin,cos,pi
S=(-1,1)
grey='a6a6a2'
ceramic='584840'
metal='7a8085'
dark='38383d'
wall='cdcac5'


def b(x,y,z,w,d,h,c):
    box((x,y,z),(w,d,h),c)


def insulator(x,y,z,h):
    cyl((x,y,z+h/2),.093,h,metal,8)
    for i in range(9):
        cyl((x,y,z+(i+.5)*h/10),.18,h*.054,ceramic,8,.118)
    cyl((x,y,z+h),.131,.14,grey,8)


def cable(a,u,z,b,v,h,drop):
    p=(a,u,z)
    for j in range(1,11):
        t=j/10
        q=(a+t*(b-a),u+t*(v-u),z+t*(h-z)-4*t*(1-t)*drop)
        rod(p,q,.054,dark,5)
        p=q


def transformer(x,y):
    b(x,y,.22,6.4,6.9,.53,wall)
    b(x,y,2.17,3.76,4.85,3.5,'6c7372')
    b(x,y,3.95,4.2,5,.19,grey)
    for i in S:
        for j in range(17):
            b(x+i*2.17,y-2.13+j*.264,2.35,.83,.124,2.86,grey)
        b(x+i*1.46,y+2.33,4.7,.12,.23,1.7,metal)
    rod((x-2,y+2.33,5.21),(x+2,y+2.33,5.21),.56,grey,12)
    for i in (-1,0,1):
        v=y+i*1.51
        insulator(x,v,4,1.92)
        cable(x,v,5.94,x+5,v,10.25,1.23)


def relay(x,y,w,d,h,c):
    b(x,y,h/2-.15,w,d,h+.3,c)
    b(x,y,h+.1,w+.56,d+.4,.24,'73777b')
    for s in S:
        X=x+s*w/2
        Y=y+s*d/2
        b(X,y,h+.28,.24,d,.77,c)
        b(x,Y,h+.28,w,.24,.77,c)
        for k in range(int(d/4)):
            u=y-d/2+2+4*k
            b(X,u,h-2.46,.21,1.77,1.56,dark)
            for t in range(4):
                b(X+s*.16,u,h-3+t*.34,.15,1.83,.089,metal)
            if k%2==1:
                b(X+s*.16,u-1.93,h/2,.45,.28,h,grey)
            if k%3==0:
                b(X,u,1.76,.23,3.13,3.51,metal)
                b(X+s*.24,u,3.67,1.7,3.66,.185,grey)
        for j in range(int(w/4)):
            b(x-w/2+2+4*j,Y,h*.55,2.22,.23,2,dark)
    for i in S:
        u=x+i*w*.26
        b(u,y,h+.75,2.3,3,1.17,grey)
        cyl((u,y,h+1.44),.85,.29,dark,12)


def build():
    group('东厂界 · 开关站及主变间')
    zinc=mat('镀锌板 · 输电横担','bdbdc1',metal=.41,rough=.41,weather=.28)
    floor=mat('变电区石屑','94877b',weather=.54,scale=.91)
    # 38 号镜头控制楼下缘在东北角灰顶厂房附近。向上增加高跨和侧楼
    b(307,129,-.16,34,38,.21,floor)
    relay(315,131,13.2,32,17.8,wall)
    b(304,160,14.7,34.8,20.1,9.58,'b5b3af')
    b(304,160,19.6,35.4,20.7,.41,metal)
    for i in range(7):
        v=151.4+i*2.84
        b(286.52,v,15.45,.24,2.05,2.3,metal)
        b(286.43,v,15.45,.23,.1,2.29,wall)
    for i in (0,1,2):
        v=120.31+10.19*i
        transformer(303.3,v)
        b(306.6,v-4.46,4.52,4.86,.31,9.26,wall)
    for u in (296,308.3):
        for v in (115.7,125.76,136,146.23):
            for s in S:
                rod((u+s*.96,v,0),(u,v,11.4),.17,grey,8)
                b(u+s*.96,v,.36,.82,.82,.76,wall)
            b(u,v,5,.99,.27,.33,zinc)
        for z in (10.2,11.36):
            rod((u,115.7,z),(u,146.23,z),.122,zinc)
        for i in range(28):
            rod((u,115.7+1.09*i,10.2+(i%2)*1.16),(u,116.79+i*1.09,11.36-i%2*1.16),.09,grey,4)
    for v in (120.31,130.5,140.69):
        for j in S:
            V=v+j*1.51
            cable(296,V,10.2,308.3,V,10.2,1.16)
            b(297,V,1.21,.46,.46,2.53,grey)
            insulator(297,V,2.45,2.15)
            cable(297,V,4.6,296,V,10.2,.67)
    for u,v in [(318,114),(294,113),(294,147),(317,172)]:
        cyl((u,v,16),.55,32,zinc,12,.21)
        for t in range(5):
            h=17+t*3.55
            b(u,v,h,.4,6,.28,grey)
            for j in S:
                insulator(u,v+j*2.62,h,.89)
                rod((u,v+j*2.62,h),(u,v,h-1.64),.072,zinc)
    for j in S:
        for t in range(4):
            h=17.89+t*3.55
            cable(294,113+j*2.62,h,294,147+j*2.62,h,2.1)
            if t>0:cable(294,147+j*2.62,h,317,172+j*2.62,h,1.54)
    group('东厂界 · 变配电小楼与水池上方的管架')
    relay(249.5,189.7,33,19,14.3,'667381')
    relay(179.51,145,9,36,9.65,'9ea7b5')
    relay(306,99.8,17,9.7,6.6,'95a0a5')
    # 夹在两排水池之间的检修立柱，管桥净高大于 6 米
    for y in (104,125,144,162):
        end=281.5 if y==162 else 290.4
        for x in (219.7,257,end):
            for s in S:
                foot=4.24 if y==162 and x==end else 0
                b(x,y+s*1.98,4.15+foot*.5,.37,.42,8.44-foot,zinc)
                rod((x,y+s*1.94,4.41),(x,y-s*1.94,7.74),.12,metal,4)
            b(x,y,7.67,.51,5.24,.35,grey)
        for j in range(5):
            v=y-1.79+j*.82
            rod((219.7,v,8.19),(end,v,8.19),.251 if j<2 else .34,zinc,10)
            for u in range(222,int(end),7):
                rod((u,v,8.19),(u+.12,v,8.19),.393,metal,8)
        for s in S:
            v=y+s*2.11
            for z in (6.29,7.68):
                rod((219.7,v,z),(end,v,z),.123,metal,5)
            for i in range(int((end-219.7)/2.02)):
                rod((219.7+2.02*i,v,6.29+1.39*(i%2)),(221.72+2.02*i,v,7.68-1.39*(i%2)),.086,zinc,4)
    for x in (219.7,257):
        for j in range(3):
            rod((x+j*.52,103.3,9.17),(x+j*.52,164.1,9.17),.2,zinc,8)
            for v in (104,125,144,162):
                b(x+j*.52,v,8.74,.26,1.61,.48,metal)
