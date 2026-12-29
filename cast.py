"""Generate reusable 3D puppet poses. blender -b -t 7 -P cast.py -- f 0 1"""
import bpy as b, sys, os, math, random
from mathutils import Vector
from math import sin,cos,pi
gender,start,end=sys.argv[sys.argv.index('--')+1:]
girl=gender=='f'
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.max_bounces=2
s.cycles.use_denoising=False
s.render.resolution_x=s.render.resolution_y=720;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.image_settings.file_format='PNG'
s.world=b.data.worlds.new("Sky");s.world.color=(.38,.32,.38)
def rgb(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
mats={}
def mat(h):
 if h not in mats:
  m=b.data.materials.new(h);m.use_nodes=True
  bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=rgb(h)
  bs.inputs['Roughness'].default_value=.48
  if h=='ffdd94':bs.inputs['Emission Color'].default_value=rgb(h);bs.inputs['Emission Strength'].default_value=3
  mats[h]=m
 return mats[h]
root=None
def put(o,p,c):
 o.location=p;o.parent=root;o.data.materials.append(mat(c))
 for poly in o.data.polygons:poly.use_smooth=True
 return o
def ball(p,d,c):
 b.ops.mesh.primitive_uv_sphere_add(segments=36,ring_count=24)
 o=put(b.context.object,p,c);o.scale=d;return o
def box(p,d,c,r=.07):
 b.ops.mesh.primitive_cube_add(size=2)
 o=put(b.context.object,p,c)
 for v in o.data.vertices:
  for i in range(3):v.co[i]*=d[i]
 mod=o.modifiers.new('round','BEVEL');mod.width=r;mod.segments=7
 o.modifiers.new('normals','WEIGHTED_NORMAL')
 return o
def line(pts,w,c):
 a=b.data.curves.new('line','CURVE');a.dimensions='3D';a.bevel_depth=w;a.bevel_resolution=4;a.use_fill_caps=True
 u=a.splines.new('BEZIER');u.bezier_points.add(len(pts)-1)
 for pt,p in zip(u.bezier_points,pts):pt.co=p;pt.handle_left_type=pt.handle_right_type='AUTO'
 o=b.data.objects.new('curve',a);s.collection.objects.link(o);o.parent=root;a.materials.append(mat(c));return o
def light(p,w,size,color,target=(0,0,2)):
 a=b.data.lights.new('Softbox','AREA');a.energy=w;a.shape='DISK';a.size=size;a.color=color
 o=b.data.objects.new('Softbox',a);s.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
wood='99472d'; ink='27172b'; clay='eb7341';gold='f9b841';white='ffefd4';mint='318c82'
sign=1 if girl else -1
box((0,3.8,2),(6,.1,5),'245559' if girl else '733648')
for j in range(12):box((sign*(.5+j*.26),3.49,2),(.111,.14,4),wood if girl else '91432b',.04)
for z in [1.32,3.5]:
 box((0,3,z),(5,.44,.066),'763723')
 box((0,2.7,z-.085),(5,.024,.021),'ffdd94')
random.seed(3)
for j in range(8):
 x=sign*(1.3+.16*j);h=random.uniform(.26,.55)
 box((x,3,1.39+h),(.074,.21,h),[gold,clay,white,mint][j%4],.02)
 box((x,2.78,1.52),(.068,.01,.025),white,.008)
for x,z in [(-sign*1.95,1.38),(sign*2,3.57)]:
 ball((x,2.98,z+.19),(.31,.31,.25),white)
 for i in range(-3,4):
  ball((x+i*.105,2.95+.09*cos(i),z+.57+.14*cos(i)),(.12,.12,.43),['309075','57af70'][i%2]).rotation_euler.y=i*.31
x=-sign*1.83
line([(x,2,5),(x,2,3.44)],.018,ink)
ball((x,2,3.15),(.47,.47,.35),clay)
ball((x,2,3.00),(.43,.43,.27),'ffdd94')
light((x,1.5,2.8),80,1,(1,.51,.22),(x,3,2))
box((0,.85,.66),(2,.31,.65),'b74928' if girl else '147783',.28)
for j in range(-4,5):box((j*.45,.52,.65),(.22,.15,.65),'be502b' if girl else '1b7982',.14)
skin='f19771' if girl else 'd9835c';hair='541f37' if girl else '301f2a'
coat='11877e' if girl else '3354a2'
ball((0,0,.39),(.84,.49,.79),coat)
for a in [-1,1]:
 ball((a*.72,0,.46),(.27,.38,.54),coat).rotation_euler.y=-a*.35
ball((0,0,1.16),(.32,.33,.41),skin)
if girl:
 for a in [-1,1]:box((a*.225,-.36,1.02),(.21,.095,.15),white,.08).rotation_euler.y=a*.45
 for z in [.48,.67,.86]:ball((0,-.48,z),(.042,.04,.042),gold)
else:
 ball((0,-.04,1.02),(.62,.49,.224),coat)
 for a in [-1,1]:
  line([(a*.25,-.48,1),(a*.22,-.51,.79),(a*.24,-.52,.47)],.024,white)
  ball((a*.24,-.52,.47),(.036,.039,.073),gold)
box((0,-.82,.12),(3,1,.083),'9a4f36')
box((sign*.95,-.91,.37),(.20,.20,.205),gold,.065)
ball((sign*.95,-.91,.574),(.174,.174,.017),'5a2a27')
line([(sign*1.11,-.92,.49),(sign*1.28,-.92,.40),(sign*1.11,-.92,.29)],.04,gold)
box((-sign*.84,-1,.29),(.54,.035,.28),'243649',.034).rotation_euler.x=-.14
ball((-sign*.84,-1.05,.34),(.069,.013,.069),mint)
root=b.data.objects.new("Head",None);s.collection.objects.link(root);root.location=(0,0,2.03)
ball((0,.17,.22),(1.034,.857,1.116),hair)
box((0,0,0),(.913,.79,.932),skin,.68)
if girl:
 ball((0,.52,-.22),(1.04,.59,1.06),hair)
 for a in [-1,1]:ball((a*.87,-.135,.24),(.22,.51,.81),hair).rotation_euler.y=-a*.13
 ball((.51,.23,1.04),(.43,.45,.43),hair)
 for i in range(2):box((.856,-.625,.49+i*.106),(.119,.034,.031),[gold,clay][i],.027).rotation_euler.y=-.23
else:
 for a in [-1,1]:ball((a*.845,0,.36),(.142,.46,.54),hair)
for a in [-1,1]:
 ball((a*.917,-.02,-.16),(.15,.16,.22),skin)
 ball((a*.99,-.14,-.16),(.072,.048,.118),'be5b48')
 if girl:ball((a*.975,-.15,-.34),(.086,.08,.113),gold)
for a in [-1,1]:
 o=ball((a*.395,-.534,.84),(.62,.339,.312 if girl else .383),hair)
 o.rotation_euler.y=a*.47 if girl else -.23
if not girl:
 for i in range(3):ball((-.5+i*.4,-.37,1.04),(.392,.44,.294),hair).rotation_euler.y=-.4
eyes=[];brows=[];pupils=[];lashes=[]
for a in [-1,1]:
 x=.392*a
 eyes.append(ball((x,-.767,.025),(.248,.104,.263),'fff6e8'))
 for dy,w,h,c in [(-.855,.128,.16,'235153' if girl else '643528'),(-.881,.084,.114,'191025'),(-.907,.036,.044,'ffffff')]:
  o=ball((x,dy,.022),(w,.026,h),c);eyes.append(o);pupils.append((o,x,w))
 lashes.append(line([(x-.179,-.837,.178),(x,-.864,.247),(x+.179,-.837,.178)],.015,hair))
 if girl:lashes.append(line([(x+a*.164,-.84,.184),(x+a*.24,-.82,.223)],.018,hair))
 brow=ball((x,-.802,.394),(.198,.04,.044 if girl else .062),hair);brows.append((brow,a))
 if not girl:
  pts=[(x+.298*cos(i*pi/16),-.903,.02+.283*sin(i*pi/16)) for i in range(33)]
  line(pts,.027,ink)
 for i in range(3):ball((x+a*(.09+i*.052),-.735+i*.018,-.302+.033*(i%2)),(.016,.017,.016),'ac5943')
if not girl:line([(-.10,-.91,.05),(0,-.925,.087),(.10,-.91,.05)],.026,ink)
ball((0,-.795,-.166),(.106,.092,.084),'e3815a')
mouth=ball((0,-.775,-.444),(.16,.047,.07),'431529')
teeth=ball((0,-.813,-.4),(.126,.018,.03),'fff3df')
tongue=ball((0,-.815,-.48),(.09,.016,.03),'e95962')
light((-3,-4,5.6),520,4,(1,.82,.67))
light((3,-3,3),235,3,(.65,.83,1))
light((2,1.7,5),550,2,(1,.58,.32))
cam=b.data.cameras.new('Portrait');o=b.data.objects.new('Camera',cam);s.collection.objects.link(o);s.camera=o
o.location=(0,-8,2.34);o.rotation_euler=(Vector((0,0,1.85))-o.location).to_track_quat('-Z','Y').to_euler();cam.lens=72
cam.dof.use_dof=True;cam.dof.focus_distance=7.35;cam.dof.aperture_fstop=.48
s.render.use_persistent_data=True
for j in range(int(start),int(end),int(os.getenv("STEP","1"))):
 pose,k=divmod(j,6);tilt=[0,.07,-.09,.025,-.03][pose]
 root.rotation_euler=([0,.058,-.065,.03,-.034][pose],sign*tilt,sign*[.16,.22,.115,.26,.09][pose])
 for ob,a in brows:
  ob.location.z=[.39,.465,.357,.414,.412][pose]+a*tilt*.57;ob.rotation_euler.y=a*([.1,.19,-.18,.08,.06][pose])
 for ob,x,w in pupils:
  ob.location.x=x+sign*.043-(.046 if w<.04 else 0);ob.location.z=.025+(.058 if w<.04 else 0)+(.045 if pose==4 else 0)
 for ob in eyes+lashes:ob.hide_render=k==5
 if k==5:
  for a in [-1,1]:ball((a*.392,-.81,.018),(.175,.021,.022),ink).name='blink'+str(a)
 for ob in s.objects:
  if ob.name.startswith('blink'):ob.hide_render=k!=5
 w,h=[(.142,.018),(.15,.055),(.16,.124),(.085,.096),(.2,.07),(.13,.018)][k]
 mouth.scale=(w,.047,h);mouth.rotation_euler.y=tilt
 teeth.hide_render=k not in (1,2,4);tongue.hide_render=k not in (2,3)
 teeth.scale=(w*.76,.015,h*.28);teeth.location.z=-.444+h*.51
 tongue.scale=(w*.62,.018,h*.29);tongue.location.z=-.444-h*.55
 s.render.use_border= k in (1,2,3,4)
 s.render.border_min_x=.27;s.render.border_max_x=.73;s.render.border_min_y=.24;s.render.border_max_y=.54
 s.render.filepath=os.path.abspath(f'frames/{gender}{j:02}.png')
 b.ops.render.render(write_still=True)
