"""Run with blender -b -t 24 -P eclipse.py from next/"""
import bpy as b, math, random, os
from math import sin,cos,pi,tau
from mathutils import Vector as V, Euler
random.seed(77)
R=random.uniform
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=int(os.getenv('SAMPLES','12'))
s.cycles.max_bounces=3
s.cycles.use_denoising=True
s.render.resolution_percentage=100
s.world=b.data.worlds.new('Blue hour')
s.world.color=(.13,.09,.32)
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
def mat(name,h,e=0,m=0,r=.36):
 a=b.data.materials.new(name)
 c=tuple((i/255)**2.2 for i in bytes.fromhex(h))+(1,)
 a.diffuse_color=c
 p=a.node_tree.nodes.get('Principled BSDF').inputs
 for k,v in [('Base Color',c),('Metallic',m),('Roughness',r),('Emission Color',c),('Emission Strength',e)]:p[k].default_value=v
 return a
gold=mat('Gilt','ffac4e',.13,.65)
night=mat('Midnight','211638')
tile=mat('Amethyst','682988',0,.32)
stone=mat('Lilac stone','ae84b2')
rose=mat('Velvet','be1657')
sea=mat('Peacock','128593')
pine=mat('Spruce','125158')
milk=mat('Pearl','fff1ee')
skin=mat('Peach','ffb397')
ink=mat('Lash','160e2a')
lamp=mat('Honey','ffad44',6)
pink=mat('Orchid','ff238d',6)
blue=mat('Ice','42ddff',5)
white=mat('Star','fff0b0',7)
water=mat('Lagoon','102746',0,.48,.15)
nt=water.node_tree
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=155
bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.28;bump.inputs['Distance'].default_value=.07
nt.links.new(noise.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],nt.nodes.get('Principled BSDF').inputs['Normal'])
def group(name):
 global col
 col=b.data.collections.new(name);s.collection.children.link(col)
def obj(name,data,p):
 o=b.data.objects.new(name,data);col.objects.link(o);o.location=p;return o
verts=[];faces=[];colors=[]
def finish(name):
 me=b.data.meshes.new(name);me.from_pydata(verts,[],faces)
 mats=list(dict.fromkeys(colors))
 for m in mats:me.materials.append(m)
 me.polygons.foreach_set('material_index',[mats.index(m) for m in colors])
 me.update();o=obj(name,me,(0,0,0))
 verts.clear();faces.clear();colors.clear()
 return o
def mesh(v,f,m):
 i=len(verts);verts.extend(v);faces.extend(tuple(i+j for j in a) for a in f);colors.extend([m]*len(f))
def lat(p,rings,m,n=24,q=None):
 v=[];f=[]
 for j,(z,r) in enumerate(rings):
  for i in range(n):
   a=tau*i/n;u=V((cos(a)*r,sin(a)*r,z))
   v.append(V(p)+(q@u if q else u))
   k=j*n+i;l=j*n+(i+1)%n
   if j:f.append((k-n,l-n,l,k))
 mesh(v,f+[tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))],m)
def disk(x,y,z,r,h,m,t=None,n=32):
 lat((x,y,z),[(0,r),(h,r if t==None else t)],m,n)
def ball(p,r,m,n=10):
 lat(p,[(r*sin(i*pi/n),r*cos(i*pi/n)) for i in range(1-n//2,n//2)],m,n)
def line(a,d,r,m,n=8):
 u=V(d)-V(a);lat(a,[(0,r),(u.length,r)],m,n,u.to_track_quat('Z','Y'))
def box(x,y,z,w,d,h,m,a=0):
 mesh([(x+i*w*cos(a)/2-j*d*sin(a)/2,y+i*w*sin(a)/2+j*d*cos(a)/2,z+k*h) for k in [0,1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
def orbit(x,y,r,n=16):
 for i in range(n):
  a=tau*i/n;yield x+r*cos(a),y+r*sin(a),a
def path(ps,r,m):
 for a,d in zip(ps,ps[1:]):line(a,d,r,m)
def hoop(x,y,z,r,m,w=.07):
 path([(x+r*cos(i*tau/64),y,z+r*sin(i*tau/64)) for i in range(65)],w,m)
font=b.data.fonts.load('/usr/share/fonts/liberation/LiberationSerif-Regular.ttf');font.pack()
def sign(x,y,z,label,size,m=lamp):
 t=b.data.curves.new(label,'FONT');t.body=label;t.font=font;t.align_x=t.align_y='CENTER';t.size=size;t.extrude=.018;t.bevel_depth=.005;t.materials.append(m)
 obj(label,t,(x,y,z)).rotation_euler.x=pi/2
def light(p,c,power,r=2):
 l=b.data.lights.new('Wash','POINT');l.color=c;l.energy=power;l.shadow_soft_size=r;obj('Wash',l,p)
def post(x,y,m=lamp):
 disk(x,y,0,.16,1.8,gold,.065,8);ball((x,y,1.9),.23,m);disk(x,y,2.08,.32,.35,night,.01,8)
def tower(x,y,r,h,c,m):
 disk(x,y,0,r,h,c,n=16)
 for z in [0,h*.48,h-.6,h]:disk(x,y,z,r+.12,.16,gold,n=16)
 for X,Y,a in orbit(x,y,r,8):
  for z in [h*.22,h*.69]:
   box(X,Y,z,.48*r,.12,.16*h,night,a+pi/2)
   box(X,Y,z,.31*r,.16,.14*h,m,a+pi/2)
   ball((X,Y,z+.14*h),.15*r,m)
 lat((x,y,h),[(0,1.29*r),(.45*r,.93*r),(1.5*r,.46*r),(3*r,.015)],tile if c==stone else c,16)
 for X,Y,a in orbit(x,y,1.29*r,8):
  path([(X,Y,h),(x+.35*(X-x),y+.35*(Y-y),h+1.5*r),(x,y,h+3*r)],.045,gold)
 ball((x,y,h+3*r),.21,lamp)
def bridge(a,d):
 x,y=a;u,v=d;w=math.atan2(v-y,u-x);L=math.dist(a,d)
 def at(t,k):return x+t*cos(w)-k*sin(w),y+t*sin(w)+k*cos(w)
 for i in range(28):box(*at((i+.5)*L/28,0),-.44, L/28-.012,4,.43,tile if i%2 else night,w)
 for k in (-1.94,1.94):
  line((*at(0,k),.72),(*at(L,k),.72),.06,gold)
  for i in range(7):post(*at(i*L/6,k))
group('01 • Starwater')
disk(0,0,-2,150,1.2,water,n=96)
finish('Blackwater')
centers=[(0,-30),(26,-15),(26,15),(0,30),(-26,15),(-26,-15)]
for i,(x,y) in enumerate(centers+[(0,0)]):
 m=[lamp,pink,blue,blue,lamp,lamp,lamp][i]
 for z,r,h,c in [(-1.4,12,1.26,night),(-.48,12.03,.09,m),(-.14,11.9,.14,gold),(0,11.68,.02,night),(.02,9,.02,tile),(.04,8.8,.02,night),(.06,5,.02,gold),(.08,4.86,.02,tile)]:disk(x,y,z,r,h,c,n=80)
 for X,Y,a in orbit(x,y,11.4,36):
  if all(math.dist((X,Y),p)>19 for p in centers+[(0,0)] if p!=(x,y)):post(X,Y,m)
 light((x,y-5,6),(1,.28,.13) if m==lamp else (.45,.23,1),1450)
 finish('Quay '+str(i))
 if i<6:
  for u,v in [centers[(i+1)%6],(0,0)]:
   bridge((x+.36*(u-x),y+.36*(v-y)),(u+.36*(x-u),v+.36*(y-v)))
  finish('Viaducts '+str(i))
group('02 • Corona palace')
for x,y,r,h in [(0,3,3,19),(-4,2,2,13),(4,2,2,13),(-6,-1,1.55,9),(6,-1,1.55,9),(-3,-4,1.35,8),(3,-4,1.35,8),(0,-1,2.45,11)]:tower(x,y,r,h,stone,lamp)
box(0,-3,0,6,3,6,stone)
for i in range(17):
 a=pi*i/16;box(2*cos(a),-4.6,0,.27,.24,3+2*sin(a),night)
 if i:line((2*cos(a-pi/16),-4.85,3+2*sin(a-pi/16)),(2*cos(a),-4.85,3+2*sin(a)),.09,lamp)
hoop(0,3,19,6,gold,.22);hoop(0,3,19,5.7,lamp)
for X,Z,a in orbit(0,19,6.4,32):ball((X,3,Z),.15,white)
light((0,-7,13),(1,.29,.55),3400)
finish('The solar crown')
group('03 • Dreamside')
x,y=26,16
for j in [-1,1]:
 for k in [-1,1]:line((x+k*5,y+j*3,0),(x,y+j,10),.33,gold)
 for r,m in [(8,blue),(7.6,sea),(6.5,gold),(2,blue)]:hoop(x,y+j,10,r,m,.116)
for X,Z,a in orbit(x,10,8,18):
 for j in [-1,1]:line((x,y+j,10),(X,y+j,Z),.068,gold)
 line((X,y-1,Z),(X,y+1,Z),.1,gold)
 for z,r,h,c in [(Z-1.6,.55,.47,sea),(Z-1.13,.52,.66,lamp),(Z-.47,.73,.46,tile)]:disk(X,y,z,r,h,c,.14 if c==tile else r,10)
ball((x,y,10),1.44,lamp,24)
finish('Mooncycle')
group('04 • Hollow Woods')
def track(a,k=0):return (9.8*cos(a)+k*cos(a),30+(7+k)*sin(a),6+3*sin(3*a)+1.4*cos(2*a))
for k in [-.44,.44]:path([track(i*tau/160,k) for i in range(161)],.118,blue)
for i in range(120):
 a=i*tau/120;line(track(a,-.65),track(a,.65),.1,gold)
 if i%5==0:
  x,y,z=track(a);line((x,y,0),(x,y,z),.19,sea)
for i in range(5):box(*track(.24+i*.13),1.12,1,.76,rose,.24+i*.13)
finish('Ghost Light')
def tree(x,y,h):
 disk(x,y,0,.23,h*.6,night)
 for i in range(3):disk(x,y,h*(.18+i*.19),h*(.25-i*.04),.44*h,pine if i!=1 else sea,.01,9)
 ball((x,y,h),.12,lamp)
for i in range(54):tree(R(-6,6),R(27,34),R(3,8))
finish('Firefly Grove')
group('05 • Steamwharf')
for x,y in [(-32,16),(-30,20),(-23,21)]:
 h=R(6,10);disk(x,y,0,1.12,h,rose,.73)
 for z in range(int(h)):disk(x,y,z,1.14-.38*z/h,.11,gold)
for x in [-30,-22]:
 line((x,15,0),(x,15,10),.11,gold)
box(-26,15,8,8,2,2,night)
for i in range(9):box(-29.6+i*.9,15,8.6,.64,2.1,1,lamp)
def hull(a):return (-26+9*cos(a),15,15,4*sin(a))
lat((-26,15,15),[(-9*cos(i*pi/32),4*sin(i*pi/32)) for i in range(33)],rose,32,Euler((0,pi/2,0)).to_quaternion())
for i in range(1,12):
 x,y,z,r=hull(pi*i/12)
 lat((x,y,z),[(-.09,r+.045),(.09,r+.045)],gold,32,Euler((0,pi/2,0)).to_quaternion())
for i in range(12):
 a=i*tau/12;path([(x,y+r*cos(a),z+r*sin(a)) for x,y,z,r in [hull(j*pi/24) for j in range(25)]],.056,lamp)
for i in [-1,1]:
 line((-30,15+i,10),(-31,15+i*2,14),.1,gold);line((-22,15+i,10),(-21,15+i*2,14),.1,gold)
finish('VelvetZeal')
group('06 • Clocktower')
tower(-26,-13,3,14,night,lamp)
for x in [-31,-21]:tower(x,-13,1.6,7,tile,lamp)
for r,m in [(2.8,gold),(2.5,lamp),(2, gold)]:hoop(-26,-16.2,11,r,m,.14)
for X,Z,a in orbit(-26,11,2.25,12):ball((X,-16.25,Z),.16,white)
for p in [(-26,-16.4,13),(-27.2,-16.4,11.6)]:line((-26,-16.4,11),p,.13,white)
finish('Eleven o’clock')
group('07 • Velvet Quarter')
for x,y,h in [(19,-14,6),(23,-11,10),(29,-11,10),(33,-14,6)]:tower(x,y,1.92,h,rose,pink)
box(26,-12,0,7,3,6,rose)
for i in range(13):box(23+i*.5,-13.58,0,.32,.24,5,tile if i%2 else pink)
def heart(x,y,z,r):
 path([(x+r*sin(a)**3,y,z+r*(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a))/16) for a in [i*pi/40 for i in range(81)]],.13,pink)
heart(26,-14,8,2.7)
sign(26,-14,5.6,'VELVET',1.2,white)
finish('Hall of mirrors')
group('08 • Lantern Row')
for x in [-5,5]:tower(x,-37,1.26,5,rose,lamp)
box(0,-37,4.2,9,.6,2,night)
sign(0,-37.35,5.22,'N O C T U R N E',1.36)
for z in [4.2,6.2]:line((-5,-37.34,z),(5,-37.34,z),.08,gold)
finish('Welcome')
x,y=-6.6,-29
for z,r,h,c in [(0,4,.44,gold),(.44,3.85,.14,rose),(.57,.85,4,tile),(4.48,4,.48,gold),(4.96,4,2.9,rose)]:disk(x,y,z,r,h,c,.04 if z>4.9 else r)
for X,Y,a in orbit(x,y,3.26,12):
 line((X,Y,.5),(X,Y,4.6),.07,gold);ball((X,Y,1.6+.37*sin(3*a)),.55,milk)
 ball((X-.45*sin(a),Y+.45*cos(a),2+.37*sin(3*a)),.32,milk)
 line((X,Y,5.55),(x,y,7.86),.06,lamp)
for X,Y,a in orbit(x,y,4,48):ball((X,Y,4.68),.124,lamp)
finish('Carousel')
for x,y,label in [(6,-31,'Moonmilk'),(6,-26,'Atelier'),(32,12,'Tide'),(-32,-19,'Dawn'),(32,-20,'Potion Bar'),(-20,10,'Boiler')]:
 box(x,y,0,4,3,3,rose);box(x,y-1.5,.9,3.6,.11,1.5,lamp)
 for j in range(11):box(x-1.85+j*.37,y-1.85,2.42,.37,1,.28,milk if j%2 else rose)
 disk(x,y,3,3,2,tile,.23,8);box(x,y-1.95,2.87,4,.15,.91,night);sign(x,y-2.04,3.34,label,.75)
 finish(label)
group('09 • Cast')
def mascot(name,x,y,hair,c,gem):
 def P(u,v,z):return x+u,y+v,z+.08
 for j in [-1,1]:
  line(P(.18*j,0,.22),P(.16*j,0,1.02),.125,skin)
  line(P(.18*j,0,.16),P(.18*j,0,.59),.148,night)
  ball(P(.18*j,-.08,.17),.18,c,16)
  line(P(.31*j,0,1.51),P(.54*j,0,1.24),.117,c)
  line(P(.54*j,0,1.24),P(.74*j,-.18,1.36+.31*j),.091,milk)
  ball(P(.74*j,-.18,1.36+.31*j),.12,milk,16)
 lat(P(0,0,0),[(.69,.61),(.82,.55),(1.19,.26),(1.51,.4),(1.64,.22)],c,28)
 for z,r in [(.7,.62),(.8,.58),(1.18,.3),(1.55,.36)]:disk(x,y,z+.08,r,.046,gold)
 ball(P(0,-.38,1.52),.105,gem)
 ball(P(0,.09,2.21),.67,hair,32);ball(P(0,-.12,2.15),.57,skin,32)
 for j in [-1,1]:
  for i in range(7):ball(P(j*(.56+.09*sin(i)),.11,2.33-i*.17),.25-i*.011,hair,16)
  for i in range(3):ball(P(j*(.09+i*.17),-.44,2.57-.067*i),.19,hair,20)
  for u,v,z,r,m in [(.22,-.641,2.14,.122,ink),(.22,-.677,2.115,.092,c),(.19,-.746,2.16,.032,milk),(.31,-.56,1.98,.048,rose)]:
   ball(P(j*u,v,z),r,m,18)
  line(P(j*.23,-.7,2.21),P(j*.368,-.65,2.26),.022,ink)
 path([P(-.09,-.64,1.96),P(0,-.65,1.92),P(.09,-.64,1.96)],.018,rose)
 if name=='Cogs':
  for j in [-1,1]:hoop(x+.245*j,y-.49,2.79,.204,gold,.054)
 elif name=='Tick-Tock':
  disk(x,y,2.8,.56,.07,night);disk(x,y,2.86,.35,.46,night,.43);disk(x,y,2.89,.375,.1,gold);hoop(x,y-.42,3.09,.165,lamp,.025)
 elif name=='Lunalia':
  path([P(.24*cos(i*.12),-.51,2.84+.24*sin(i*.12)) for i in range(9,45)],.05,lamp)
 elif name=='Briar':
  for j in [-1,1]:disk(x+j*.38,y,2.65,.22,.51,pine,.01,6)
 else:
  for i in range(-2,3):disk(x+.15*i,y-.27,2.8,.11,.42-.09*abs(i),gold,.01,8)
  ball(P(0,-.38,2.87),.09,gem)
 o=finish(name)
 for v in o.data.vertices:v.co-=V((x,y,0))
 o.location=(x,y,0)
 for f in o.data.polygons:f.use_smooth=True
for args in [('Lunalia',-1.4,-35,milk,tile,blue),('Velvet',25,-18,tile,rose,pink),('Briar',1,24,pine,sea,lamp),('Seraphina',1,-7,gold,rose,lamp),('Misty',25,10,sea,tile,blue),('Cogs',-25,11,rose,night,lamp),('Tick-Tock',-25,-19,milk,night,lamp)]:mascot(*args)
for i in range(5):mascot('Sister '+str(i+1),-3+1.5*i,-27+.24*(i-2)**2,rose,tile,pink)
group('10 • Gardens')
for x,y in [(-33,11),(-20,18),(-32,-11),(-20,-20),(20,-19),(33,-10),(19,11),(32,20),(-6,6),(6,6),(-7,-6),(7,-6),(-7,-35),(7,-35)]:
 disk(x,y,0,1.62,.39,gold);disk(x,y,.39,1.52,.18,pine)
 for X,Y,a in orbit(x,y,1.28,14):ball((X,Y,.62),.29,random.choice([rose,tile,milk]))
 for j in range(3):
  X=x+R(-.78,.78);Y=y+R(-.78,.78);h=R(2,4)
  line((x,y,.55),(X,Y,h),.14,night)
  for k in range(7):
   u=X+R(-.82,.82);v=Y+R(-.82,.82)
   ball((u,v,h+R(-.4,.6)),.81,random.choice([tile,rose,rose]))
   line((u,v,h),(u,v,h-1.12),.026,gold);ball((u,v,h-1.12),.129,lamp)
 finish('Hanging lantern garden')
for i in range(550):
 x=R(-47,47);y=R(-46,46)
 if 13<min(math.dist((x,y),p) for p in centers+[(0,0)])<21 and all(abs(math.sin(math.atan2(y,x)-a))*math.hypot(x,y)>3 for a in [pi/2,pi/6,-pi/6]) and all(abs(x*cos(a)+y*sin(a)-26)>3 or math.hypot(x,y)>32 for a in [i*pi/3 for i in range(6)]):
  disk(x,y,-.82,.43,.13,sea,n=8);ball((x,y,-.61),R(.09,.24),random.choice([pink,blue,lamp]))
finish('Wish lights')
group('Atlas lettering')
labels=col
for (x,y),title in zip(centers+[(0,0)],['Lantern Row','Velvet Quarter','Dreamside Pier','Hollow Woods','Steamwharf','Clocktower','Corona Palace']):
 box(x,y-8,32,19,3.6,.1,night)
 sign(x,y-8,32.2,title,2.46,white);col.objects[-1].rotation_euler.x=0
finish('Cartouches')
labels.hide_render=True
labels.hide_viewport=True
group('11 • Photography')
def cam(name,p,target,scale=0):
 d=b.data.cameras.new(name);o=obj(name,d,p);o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler()
 if scale:d.type='ORTHO';d.ortho_scale=scale
 return o
hero=cam('Archipelago',(39,-125,99),(0,0,4),108)
welcome=cam('Welcome',(-1.25,-41.05,1.65),(-1.4,-35,1.67))
welcome.data.lens=45
plan=cam('Atlas',(0,0,120),(0,0,0),114)
light((-2,-36.7,3),(1,.62,.49),124,1)
sun=b.data.lights.new('Moon','SUN');sun.energy=2;sun.color=(.64,.69,1);sun.angle=.22
obj('Moon',sun,(0,0,0)).rotation_euler=(.62,-.38,-.4)
s.camera=hero
s.cycles.sample_clamp_indirect=3
s.render.resolution_x=2000;s.render.resolution_y=1600
s.compositing_node_group=g=b.data.node_groups.new('Halation','CompositorNodeTree')
g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
a=g.nodes.new('CompositorNodeRLayers');d=g.nodes.new('CompositorNodeGlare');d.inputs['Type'].default_value='Fog Glow';e=g.nodes.new('NodeGroupOutput')
g.links.new(a.outputs[0],d.inputs[0]);g.links.new(d.outputs[0],e.inputs[0])
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_distance=96;area.spaces.active.shading.color_type='MATERIAL';area.spaces.active.overlay.show_overlays=False
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Eclipse.blend'),compress=True)
for o in [welcome,hero,plan]:
 labels.hide_render=o!=plan
 s.camera=o;s.render.resolution_percentage=int(os.getenv('SIZE','100'));s.render.filepath=os.path.abspath(o.data.name+'.png')
 b.ops.render.render(write_still=True)
