# The circuit in pieces of 48 m. +x is the way the car goes, the stands are at -y, the pits at +y.
import bpy,bmesh,math,random,sys,json
from mathutils import Vector,Matrix,Euler
from mathutils.bvhtree import BVHTree
from mathutils import noise as mn
random.seed(5);OUT=sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;C=bpy.context;M={}
def mat(n,c,met=0,rough=.7):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=met;b.inputs['Roughness'].default_value=rough
    a=m.node_tree.nodes.new('ShaderNodeVertexColor');a.layer_name='Col';x=m.node_tree.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;x.inputs[6].default_value=(*c,1);m.node_tree.links.new(a.outputs[0],x.inputs[7]);m.node_tree.links.new(x.outputs[2],b.inputs['Base Color']);M[n]=m
mat('CONCRETE',(.30,.30,.31),0,.85);mat('STEEL',(.30,.31,.33),.6,.45);mat('DARKSTEEL',(.045,.05,.06),.4,.5);mat('ROOF',(.62,.63,.65),0,.5);mat('WALL',(.42,.43,.46),0,.6);mat('SEAT',(.10,.14,.26),0,.7);mat('LEAF',(.040,.060,.026),0,.95);mat('TRUNK',(.045,.032,.024),0,.95);mat('SHEET',(1,1,1),0,.8);mat('GLOW',(1,.9,.8));mat('BOARD',(1,1,1),0,.55);mat('FENCE',(.7,.8,.9));mat('FLOOD',(.9,1,.7));mat('TYRES',(.03,.03,.032),0,.85);mat('RED',(.45,.03,.025),0,.5);mat('OFFLAMP',(.05,.012,.012),0,.35)
class B:
    def __init__(s,name):s.n=name;s.bm=bmesh.new();s.uv=s.bm.loops.layers.uv.new('UV');s.m=[]
    def mi(s,m):
        if m not in s.m:s.m.append(m)
        return s.m.index(m)
    def quad(s,p,m,uv=None):
        f=s.bm.faces.new([s.bm.verts.new(q) for q in p]);f.material_index=s.mi(m)
        for l,u in zip(f.loops,uv or [(0,0)]*4):l[s.uv].uv=u
        return f
    def box(s,a,b,m):
        x0,y0,z0=[min(p,q) for p,q in zip(a,b)];x1,y1,z1=[max(p,q) for p,q in zip(a,b)];v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        for f in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):s.quad([v[i] for i in f],m)
    def bar(s,a,b,r,m,n=6):
        a,b=Vector(a),Vector(b);t=(b-a).normalized();e=t.cross(Vector((0,0,1)));e=e.normalized() if e.length>.05 else Vector((1,0,0));f=e.cross(t);R=[[q+e*r*math.cos(2*math.pi*k/n)+f*r*math.sin(2*math.pi*k/n) for k in range(n)] for q in (a,b)]
        for k in range(n):s.quad([R[0][k],R[1][k],R[1][(k+1)%n],R[0][(k+1)%n]],m)
    def truss(s,a,b,w,m,step=1.2,r=.045):
        a,b=Vector(a),Vector(b);t=(b-a);L=t.length;t.normalize();e=t.cross(Vector((0,0,1)));e=e.normalized() if e.length>.05 else Vector((1,0,0));f=e.cross(t);c=[(e*i+f*j)*w/2 for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))];n=max(1,round(L/step))
        for q in c:s.bar(a+q,b+q,r,m,5)
        for i in range(n):
            p,q=a+t*L*i/n,a+t*L*(i+1)/n
            for k in range(4):s.bar(p+c[k],q+c[(k+1)%4],r*.55,m,4);s.bar(p+c[k],p+c[(k+1)%4],r*.55,m,4)
    def sheet(s,p,u0,v0,u1,v1,m):s.quad(p,m,[(u0/2048,1-v1/1024),(u1/2048,1-v1/1024),(u1/2048,1-v0/1024),(u0/2048,1-v0/1024)])
    def done(s):
        me=D.meshes.new(s.n);s.bm.to_mesh(me);s.bm.free();o=D.objects.new(s.n,me);C.collection.objects.link(o)
        for m in s.m:me.materials.append(M[m])
        return o
L=48
def wall(b,y,face,h=1.05,fence=3.4,boards=True):
    """concrete wall with boards; face is the side of the track, +1 or -1 in y"""
    b.box((0,y,0),(L,y-face*.35,h),'CONCRETE');b.box((0,y+face*.12,0),(L,y,.28),'CONCRETE')
    if boards:
        for i in range(8):
            k=(i*3+(0 if face>0 else 1))%4;x0,x1=i*6+.05,i*6+5.95;p=[(x0,y+face*.02,.30),(x1,y+face*.02,.30),(x1,y+face*.02,h-.05),(x0,y+face*.02,h-.05)]
            if face>0:p=[p[1],p[0],p[3],p[2]]
            b.sheet(p,k*512,14,k*512+508,178,'BOARD')
    if fence:
        y1=y-face*.17
        for i in range(13):
            x=i*4
            if i<12:b.bar((x,y1,h),(x,y1,h+fence-.7),.05,'STEEL',6);b.bar((x,y1,h+fence-.7),(x,y1+face*.55,h+fence),.045,'STEEL',6)
        for k in range(6):z=h+.25+k*(fence-1.0)/5;b.bar((0,y1,z),(L,y1,z),.012,'STEEL',4)
        b.bar((0,y1+face*.55,h+fence),(L,y1+face*.55,h+fence),.02,'STEEL',4);s=3.2
        for lo,hi,a,c in ((h,h+fence-.7,0,0),(h+fence-.7,h+fence,0,face*.55)):b.quad([(0,y1+a,lo),(L,y1+a,lo),(L,y1+c,hi),(0,y1+c,hi)],'FENCE',[(0,lo*s),(L*s,lo*s),(L*s,hi*s),(0,hi*s)])
def tree(b,x,y,h):
    b.bar((x,y,0),(x+random.uniform(-.3,.3),y,h*.5),.16,'TRUNK',6);c=[(Vector((x+random.uniform(-1,1)*h*.16,y+random.uniform(-1,1)*h*.16,h*random.uniform(.42,.82))),h*random.uniform(.15,.24)) for _ in range(7)]
    for q,r in c:
        for _ in range(210):
            d=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized();p=q+d*r*random.uniform(.75,1.08);e=d.cross(Vector((random.random(),random.random(),1))).normalized();f=d.cross(e);d2=(d+Vector((random.uniform(-.6,.6),random.uniform(-.6,.6),random.uniform(-.4,.6)))).normalized();e=d2.cross(e).normalized();f=d2.cross(e);k=random.uniform(.10,.20)
            b.quad([p-e*k,p-f*k*.7,p+e*k,p+f*k*.7],'LEAF')
def mast(b,x,y,h=24,face=1):
    b.truss((x,y,0),(x,y,h),.9,'STEEL',1.6,.05)
    b.box((x-3,y-.1,h),(x+3,y+.1,h+.15),'DARKSTEEL')
    for r in range(3):
        for i in range(8):
            cx=x-2.7+i*.77;z=h+.35+r*.62;b.box((cx-.27,y-face*.05,z-.22),(cx+.27,y-face*.4,z+.22),'DARKSTEEL');p=[(cx-.24,y,z-.2),(cx+.24,y,z-.2),(cx+.24,y-face*.02,z+.2),(cx-.24,y-face*.02,z+.2)];b.quad(p if face<0 else p[::-1],'FLOOD')
W=11.0
def stand():
    b=B('Stand');wall(b,-W,1);y0=-W-5;rows=13;dz=.62;dy=.95;z0=1.9
    b.box((0,y0,0),(L,y0-.3,z0+.9),'WALL')
    for i in range(4):b.sheet([(i*12+11.9,y0+.02,1.0),(i*12+.1,y0+.02,1.0),(i*12+.1,y0+.02,z0+.85),(i*12+11.9,y0+.02,z0+.85)],((i+1)%4)*512,-0,((i+1)%4)*512+508,190,'BOARD')
    b.bar((0,y0,z0+1.35),(L,y0,z0+1.35),.03,'STEEL')
    for r in range(rows):
        y=y0-.3-r*dy;z=z0+r*dz;b.quad([(0,y,z),(L,y,z),(L,y-dy,z),(0,y-dy,z)][::-1],'CONCRETE');b.quad([(0,y-dy,z),(L,y-dy,z),(L,y-dy,z+dz),(0,y-dy,z+dz)][::-1],'SEAT')
        for s in range(3):
            x0,x1=s*16+.7,s*16+15.3;u=random.uniform(0,2048*.5);w=(x1-x0)*66;v=192 if (r+s)%2 else 448;p=[(x1,y-.45,z),(x0,y-.45,z),(x0,y-.45,z+1.95),(x1,y-.45,z+1.95)];u=min(u,2040-w);b.sheet(p,u,v+18,u+w,v+150,'SHEET')
    yb=y0-.3-rows*dy;zt=z0+rows*dz;b.box((0,yb,0),(L,yb-.4,zt+4.6),'WALL')
    for i in range(3):
        x=i*16;b.box((x-.35 if i else 0,yb,0),(x+.35,yb+.6,zt+5.2),'WALL');b.truss((x+.6,yb+.3,zt+4.4),(x+.6,y0+1.0,zt+6.3),.8,'STEEL',1.5,.06);b.bar((x+.6,y0-3.2,zt+5.7),(x+.6,yb,zt+1.6),.07,'STEEL')
        b.quad([(x+.45,y0-.3,z0),(x-.45 if i else 0,y0-.3,z0),(x-.45 if i else 0,yb,zt),(x+.45,yb,zt)][::-1],'STEEL')
    for a,c in ((0,0),(.22,.22)):b.quad([(0,yb-.4,zt+4.9+a),(L,yb-.4,zt+4.9+a),(L,y0+2.4,zt+7.0+a),(0,y0+2.4,zt+7.0+a)] if a else [(0,yb-.4,zt+4.9),(0,y0+2.4,zt+7.0),(L,y0+2.4,zt+7.0),(L,yb-.4,zt+4.9)],'ROOF')
    b.box((0,y0+2.4,zt+6.75),(L,y0+2.5,zt+7.55),'DARKSTEEL')
    for i in range(16):
        x=i*3+1.5;b.box((x-.55,y0+1.9,zt+6.35),(x+.55,y0+2.3,zt+6.75),'DARKSTEEL');b.quad([(x+.5,y0+2.32,zt+6.38),(x-.5,y0+2.32,zt+6.38),(x-.5,y0+2.32,zt+6.72),(x+.5,y0+2.32,zt+6.72)],'FLOOD')
    for i in range(8):x=i*6+3;b.quad([(x-.9,y0-6,zt+5.75),(x-.9,y0-6.25,zt+5.72),(x+.9,y0-6.25,zt+5.72),(x+.9,y0-6,zt+5.75)][::-1],'FLOOD')
    return b.done()
def green(name,s):
    """trees behind the wall; s=1 on the side of the stands"""
    b=B(name);wall(b,-W*s,s);random.seed(9 if s>0 else 21)
    for i in range(9):tree(b,random.uniform(1,L-1),-s*random.uniform(19,38),random.uniform(6.5,11))
    mast(b,14 if s>0 else 34,-s*15.5,22,-s);b.box((0,-s*12.6,0),(L,-s*13.4,.9),'TYRES');b.box((0,-s*12.58,.35),(L,-s*13.42,.6),'RED')
    if s>0:
        b.truss((30,-17,0),(30,-17,5),.6,'STEEL');b.truss((38,-17,0),(38,-17,5),.6,'STEEL');b.box((28.8,-17.4,5),(39.2,-16.6,11),'DARKSTEEL');b.sheet([(39,-16.55,5.2),(29,-16.55,5.2),(29,-16.55,10.8),(39,-16.55,10.8)],512,704,1020,1020,'GLOW')
    return b.done()
def pit():
    b=B('Pit');wall(b,W,-1,1.05,2.2);y=W+.9
    for i in range(4): # the teams' places on the pit wall
        x=i*12+4;b.box((x,y,0),(x+5,y+1.6,.5),'DARKSTEEL');b.box((x,y+.1,2.9),(x+5,y+1.7,3.05),['WALL','DARKSTEEL','RED','WALL'][i]);b.box((x+.05,y+1.45,.5),(x+.15,y+1.6,2.9),'DARKSTEEL');b.box((x+4.85,y+1.45,.5),(x+4.95,y+1.6,2.9),'DARKSTEEL')
        for k in range(5):
            sx=x+.35+k*.92;p=[(sx,y+.2,1.75),(sx+.8,y+.2,1.75),(sx+.8,y+.2,2.25),(sx,y+.2,2.25)];b.box((sx,y+.14,1.75),(sx+.8,y+.19,2.25),'DARKSTEEL');g=k%4;b.sheet([p[1],p[0],p[3],p[2]],104+g*80,96+704,170+g*80,140+704,'GLOW')
            if k%2==0:
                b.box((sx+.2,y+.75,.5),(sx+.62,y+1.05,1.45),'RED' if i==2 else 'SEAT');b.box((sx+.29,y+.78,1.47),(sx+.53,y+1.02,1.76),'DARKSTEEL')
    f=W+15;b.box((0,f,3.7),(L,f+13,4.5),'WALL');b.box((0,f-2.6,8.3),(L,f+13,8.75),'ROOF');b.box((0,f+.6,4.5),(L,f+13,8.3),'DARKSTEEL');b.box((0,f-.02,0),(L,f+13,.02),'CONCRETE')
    for i in range(8):
        x=i*6;b.box((x-.35 if i else 0,f-.1,0),(x+.35,f+1.2,3.7),'WALL');g=i%3;b.sheet([(x+.35,f+1,.02),(x+5.65,f+1,.02),(x+5.65,f+1,3.7),(x+.35,f+1,3.7)],g*512+2,706,g*512+510,1022,'GLOW');b.sheet([(x,f+.58,4.6),(x+6,f+.58,4.6),(x+6,f+.58,8.2),(x,f+.58,8.2)],1540,708,2044,1020,'GLOW')
        k=(i*3)%4;b.sheet([(x+.1,f-.03,3.75),(x+5.9,f-.03,3.75),(x+5.9,f-.03,4.45),(x+.1,f-.03,4.45)],k*512,30,k*512+508,162,'BOARD')
        b.bar((x+3,f-2.3,8.3),(x+3,f-.1,4.5),.06,'STEEL');b.quad([(x+2,f-1.6,8.28),(x+4,f-1.6,8.28),(x+4,f-1.3,8.28),(x+2,f-1.3,8.28)][::-1],'FLOOD')
    for k in range(3):b.bar((0,f-.05,4.85+k*.3),(L,f-.05,4.85+k*.3),.02,'STEEL',4)
    b.box((0,f+3,8.75),(L,f+9,11.2),'WALL')
    for i in range(4):b.sheet([(i*12+.3,f+2.96,9.0),(i*12+11.7,f+2.96,9.0),(i*12+11.7,f+2.96,11.0),(i*12+.3,f+2.96,11.0)],1540,708,2044,960,'GLOW')
    return b.done()
def portal(name,lamps):
    b=B(name);w=W+.9;z=6.6
    for s in (1,-1):b.truss((0,s*w,0),(0,s*w,z+.5),.7,'STEEL',1.1,.05);b.box((-.7,s*w-.7,0),(.7,s*w+.7,.35),'CONCRETE')
    b.truss((0,-w,z),(0,w,z),.9,'STEEL',1.1,.055)
    b.box((-.62,-5.6,z-.55),(-.5,5.6,z+.75),'DARKSTEEL')
    for i in range(3):
        k=[0,1,3][i];y1=5.5-i*3.67;b.sheet([(-.64,y1,z-.45),(-.64,y1-3.62,z-.45),(-.64,y1-3.62,z+.65),(-.64,y1,z+.65)],k*512,20,k*512+508,172,'BOARD')
    if lamps:
        for n in range(5):
            y=-2.1-n*.95;b.box((-.45,y-.36,z-3.05),(-.15,y+.36,z-1.15),'DARKSTEEL');b.bar((-.3,y,z-1.15),(-.3,y,z-.45),.035,'STEEL')
            for r in range(3):
                c=Vector((-.46,y,z-1.45-r*.6))
                b.quad([c+Vector((-.13,-.25,.2)),c+Vector((-.13,.25,.2)),c+Vector((.02,.25,.26)),c+Vector((.02,-.25,.26))],'DARKSTEEL')
        for n in range(5):
            o=B(f'Lamp{n}');y=-2.1-n*.95
            for r in range(3):
                c=Vector((-.465,y,z-1.45-r*.6));N=24
                for k in range(N):
                    a,e=2*math.pi*k/N,2*math.pi*(k+1)/N;o.quad([c,c,c+Vector((0,-math.cos(a)*.235,math.sin(a)*.235)),c+Vector((0,-math.cos(e)*.235,math.sin(e)*.235))][1:]+[c+Vector((.001,0,0))],'OFFLAMP')
            o.done()
    return b.done()
stand();green('Trees',1);pit();green('TreesPit',-1);portal('Start',True);portal('Bridge',False)
R=[]
for i in range(22):
    z=1-(i+.5)/22*.97;a=i*2.399963;r=math.sqrt(1-z*z);R.append(Vector((r*math.cos(a),r*math.sin(a),z)))
tot=0
for o in D.objects:
    me=o.data;bm=bmesh.new();bm.from_mesh(me)
    if o.name in('Stand','Pit'):
        long=[e for e in bm.edges if e.calc_length()>7 and abs((e.verts[0].co-e.verts[1].co).normalized().x)>.95 and all(me.materials[f.material_index].name in('CONCRETE','WALL','ROOF','SEAT') for f in e.link_faces)]
        bmesh.ops.subdivide_edges(bm,edges=long,cuts=5,use_grid_fill=True)
    bm.to_mesh(me);bm.free();solid=[list(p.vertices) for p in me.polygons if me.materials[p.material_index].name not in('FENCE','FLOOD','GLOW','STEEL')]
    V=[v.co.copy() for v in me.vertices];n=len(V);V+=[Vector((-20,-60,0)),Vector((70,-60,0)),Vector((70,60,0)),Vector((-20,60,0))];T=BVHTree.FromPolygons(V,solid+[[n,n+1,n+2,n+3]]);col=me.color_attributes.new('Col','FLOAT_COLOR','CORNER');me.color_attributes.active_color=col
    for p in me.polygons:
        m=me.materials[p.material_index].name;N=p.normal;Q=Vector((0,0,1)).rotation_difference(N)
        for li,vi in zip(p.loop_indices,p.vertices):
            if m in('FENCE','FLOOD','GLOW','STEEL','OFFLAMP','BOARD'):a=1
            elif m=='LEAF':a=(.35+.9*max(0,min(1,(V[vi].z-2)/7)))*random.uniform(.75,1.15)
            else:
                q=V[vi].lerp(p.center,.12)+N*.03;hit=0
                for r in R:
                    h=T.ray_cast(q,Q@r,5)
                    if h[0]:hit+=1-h[3]/5*.7
                a=max(.12,1-hit/len(R)*.95)
            col.data[li].color=(a,a,a,1)
    t=sum(len(p.vertices)-2 for p in me.polygons);tot+=t;print('part',o.name,t)
    o.select_set(True)
print('triangles',tot);bpy.ops.wm.save_as_mainfile(filepath=OUT+'.blend')
bpy.ops.export_scene.gltf(filepath=OUT+'.glb',export_format='GLB',export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_yup=True,use_selection=True,export_animations=False)
