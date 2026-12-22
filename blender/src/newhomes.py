"""现代自建楼的饰面、小窗护栏、不锈钢入户门和外置管线。"""
from geo import box,mat,node,rod,mesh,color
from math import pi,sin,cos
from functools import lru_cache

@lru_cache(None)
def tilewall(c,angle,kind):
 # 每个村落共用一套米制面砖节点。墙裙收口和散水标高取自民居几何。
 from tilefinish import tiles
 plinth=c=='6d6a68'
 rough=.47 if plinth else (.385,.345,.426)[kind]
 m=mat('面砖 · '+c+' '+str(angle)+' '+str(kind),c,0,rough,0)
 t=m.node_tree;l=t.links.new
 p=next(a for a in t.nodes if a.type=='BSDF_PRINCIPLED')
 finish=node(t,'Group',116,0,node_tree=tiles())
 finish.width=225
 for i,value in enumerate((color(c),-angle,(.193,.302,.095)[kind],(.063,.151,.095)[kind],
                           rough,.017 if plinth else .698,1 if plinth else .41)):
  finish.inputs[i].default_value=value
 for i,key in enumerate(('Base Color','Roughness','Normal')):
  l(finish.outputs[i],p.inputs[key])
 return m

def security(B,R,steel):
 # 外挑不锈钢护窗，四周折回墙面
 for f in (-1,1):
  for y in (.157,.387):
   B(f*.506,y,.49,.017,.025,1.055,steel)
  for z in (-.022,.245,.845,1.008):
   R(f*.506,.015,z,f*.506,.398,z,.009,steel)
   B(f*.513,.027,z,.028,.019,.03,steel)
   for dz in (-.009,.009):
    R(f*.52,.036,z+dz,f*.52,.043,z+dz,.0035,steel,6)
  for j in range(3):
   B(f*.506,.187+j*.07,.492,.007,.012,1.018,steel)
 for z in (-.022,.16,.245,.761,.845,1.008):B(0,.39,z,1.029,.024,.014,steel)
 for j in range(15):
  u=(j-7)/15
  B(u,.388,.492,.006,.012,1.018,steel)
  R(u,.129,-.018,u,.38,-.018,.005,steel,8)
  if j%2:
   for f in (-1,1):
    R(u,.389,.76,u+f*.034,.389,.802,.004,steel,8)
    R(u,.389,.845,u+f*.034,.389,.802,.004,steel,8)
 B(0,.263,1.026,1.061,.356,.019,'a7a6a9')

def lobby(B,R,style,steel,iron):
 from doorwork import door
 door(B,R,style,steel,iron)
