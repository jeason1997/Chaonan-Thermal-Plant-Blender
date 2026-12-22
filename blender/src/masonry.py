"""逐开间生成实墙。投影到门窗的区域完全留空，转角和洞口保留真实厚度。"""
import geo
from geo import mesh,mat
from math import cos,sin

def envelope(x,y,w,d,h,angle,levels,holes,finish,skirt=None):
    a,b=w/2,d/2
    step=h/levels
    c,s=cos(angle),sin(angle)
    def pos(u,v,z):
        return (x+u*c-v*s,y+u*s+v*c,z)
    def cap(z,edge,colour):
        mesh([pos(i*(a-edge),j*(b-edge),z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],[(0,1,2,3)],colour)
    lining=mat('水泥 · 洞口内侧','bfb8a8',rough=.79,weather=.16,scale=2.4)
    # 屋面承接压顶，各层楼板不穿过门洞。内墙以洞口的后沿为界。
    cap(h,0,finish)
    for level in range(levels):
        cap(level*step+.009,.27,lining)
    for side in range(4):
        sign=1 if side<2 else -1
        length=b if side%2 else a
        def p(u,z,t=0):
            if side%2:return pos(sign*(a-t),sign*u,z)
            return pos(-sign*u,sign*(b-t),z)
        def quad(v,material):
            mesh(v,[(0,1,2,3)],material)
        def strip(u,v,z,t,material=finish,sill=False):
            if v-u<.0005 or t-z<.0005:return
            # 内侧在墙角缩进，避免相邻两面互相穿出。
            l=max(u,-length+.27)
            r=min(v,length-.27)
            quad([p(u,z),p(v,z),p(v,t),p(u,t)],material)
            if sill and len(geo.V)>=4:
                geo.sill_coords[len(geo.V)-4]=t-z
            if r>l:
                quad([p(l,z,.27),p(l,t,.27),p(r,t,.27),p(r,z,.27)],lining)
        def dados(u,v):
            if skirt is None or v-u<.001:return
            # 墙裙在门口断开，有石材上口、露明侧边和斜水。
            l=u-.048 if u==-length else u
            r=v+.048 if v==length else v
            quad([p(l,-.12,-.048),p(r,-.12,-.048),p(r,.679,-.048),p(l,.679,-.048)],skirt)
            quad([p(l,.679,-.048),p(r,.679,-.048),p(v,.695),p(u,.695)],skirt)
            for q in (u,v):
                if abs(q)<length:
                    quad([p(q,-.1),p(q,-.1,-.048),p(q,.679,-.048),p(q,.695)],skirt)
        for j in range(levels):
            row=holes.get((side,j),())
            z0=j*step if j else -.32
            z1=step*(j+1)
            cursor=-length
            base=-length
            for left,right,bottom,top,door in row:
                if left<cursor-.0001 or right>length or top>z1+.0001:
                    raise ValueError(('洞口越界',x,y,side,j,left,right,cursor,length,top,z1))
                strip(cursor,left,z0,z1)
                strip(left,right,z0,bottom,sill=not door and skirt is not None)
                strip(left,right,top,z1)
                if door:
                    dados(base,left)
                    base=right
                # 从外立面翻入 270 mm。上口朝下、下口朝上，侧壁法线朝净开口。
                q=[(left,bottom),(right,bottom),(right,top),(left,top)]
                for e,f in zip(q,q[1:]+q[:1]):
                    quad([p(*e),p(*f),p(*f,.27),p(*e,.27)],lining)
                cursor=right
            strip(cursor,length,z0,z1)
            if j==0:dados(base,length)
