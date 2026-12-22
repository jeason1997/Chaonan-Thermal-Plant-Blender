"""从雨后清晨到夜色的单镜头。最终摄影机和视口预演共用这个时间轴。"""
from pathlib import Path
import json
import numpy as np
from tour_path import solve, trajectory

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'tmp/tour/long'
FPS,SECONDS=30,150
COUNT=FPS*SECONDS
NAME='潮南漫游_从清晨到入夜_150秒运镜预览.mp4'

def route():
    old=trajectory('lane')
    keys=[[i*2,*old[i,0]] for i in range(29)]
    # 从原版轨迹的东南段继续向东、向北，越过厂区天际线后下降。
    keys.extend([
        [60,173,-36,129,168,-22],
        [65,168,32,108,186,-16.7],
        [73,113,125,94,216,-12.1],
        [81,42,124,97,245,-13.6],
        [88,8,72,106,265,-20.5],
        [90,-2,55,109,274,-23.8],
        [94,-19,28,110,303,-29],
        [96,-29,19,106,323,-28],
        [100,-37.5,15,88,332,-23],
        [106,-37.8,13.5,49,320,-17],
        [112,-38,10,15,295,-8],
        [117,-37.85,8,3,282,1],
        [119,-37.7,6.94,1.75,281.3,3.7],
    ])
    # 蓝调时从同一街道再次起飞，在夜景中减速收住。
    for i in range(12):
        p=old[i,0].copy()
        p[3]+=360
        keys.append([120+2*i,*p])
    keys.extend([[144,-140,-38,61,374.7,-1.4],
                 [147,-158,-59,77,381,-8.2],
                 [150,-163,-76,88,385.7,-12.3]])
    return solve(np.asarray(keys,float),old[0,1]/2,np.array([-.32,-.21,.17,.08,-.07]))

CURVE=route()
# 秒、当地时刻（十进制）、云量、雾、地面湿度、灯光系数、附加曝光、雨势。
SKY=np.array([
    (0,7.10,.19,.17,.78,1,.57,0),(17,7.10,.19,.17,.78,1,.57,0),
    (41,11.45,.08,.12,.06,1,.04,0),(51,12.9,.15,.16,0,1,0,0),
    (66,14.05,.98,.32,.08,1,.18,0),(73,14.7,1,.40,.50,1,.24,.48),
    (78,15.15,.94,.35,.84,1,.23,.25),(84,16.1,.55,.23,.91,1,.25,0),
    (96,17.18,.14,.16,.90,1,.47,0),(106,17.95,.17,.17,.90,.97,.64,0),
    (119,18.80,.22,.17,.90,.92,1.05,0),(134,18.80,.22,.17,.90,.92,1.05,0),
    (150,20.08,.14,.18,.88,1,1.25,0)
])
LENSES=np.array([(0,23.5),(52,23.5),(70,26),(77,26),(91,22),
                 (103,21),(118,23.5),(136,23.5),(150,22.5)])
TITLES=[(0,'雨后清晨'),(25,'晴天'),(56,'多云'),(63,'阴天'),(69,'阵雨'),
        (83,'雨后初晴'),(93,'斜阳'),(103,'日落'),(113,'蓝调时刻'),(140,'入夜')]

def interp(t,table):
    k=max(0,min(len(table)-2,np.searchsorted(table[:,0],t,side='right')-1))
    a,b=table[k:k+2]
    v=(t-a[0])/(b[0]-a[0])
    return a[1:]+(b[1:]-a[1:])*v*v*(3-2*v)

def sample(t):
    i=min(SECONDS-1,int(t))
    u=t-i
    a,b,c,d=CURVE[i]
    p=a+u*(b+u*(c+u*d))
    return p,interp(t,LENSES)[0],interp(t,SKY)

def basis(p):
    az,el=np.radians(p[3:5])
    x,y=np.cos(az),np.sin(az)
    s,c=np.sin(el),np.cos(el)
    return np.array([[y,-x,0],[-x*s,-y*s,c],[-x*c,-y*c,-s]])

def export():
    CACHE.mkdir(exist_ok=True,parents=True)
    rows=[]
    for i in range(COUNT):
        p,l,w=sample(i/FPS)
        rows.append([i+1,*np.round(np.r_[p,l,w],8)])
    fields='frame x y z yaw pitch focal_mm hour cloud haze wet lamps exposure_delta rain'.split()
    (CACHE/'flight.json').write_text(json.dumps(dict(fps=FPS,fields=fields,values=rows)),encoding='utf8')

if __name__=='__main__':
    export()
    x=np.array([sample(i/FPS)[0] for i in range(COUNT)])
    print('最低点',x[:,2].min(),'每秒最大变化',np.abs(np.diff(x,axis=0)).max(axis=0)*FPS)
    for t in range(84,124,2):
        print(t,np.round(x[t*FPS],2))
