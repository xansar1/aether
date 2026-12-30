import bpy,bmesh,math,random,sys
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
D=bpy.data;C=bpy.context
def mat(n,col,met=0,rough=.5,coat=0,em=None):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=met;b.inputs['Roughness'].default_value=rough;b.inputs['Coat Weight'].default_value=coat
    if em:b.inputs['Emission Color'].default_value=(*em,1);b.inputs['Emission Strength'].default_value=3
    a=m.node_tree.nodes.new('ShaderNodeVertexColor');a.layer_name='Col'
    x=m.node_tree.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;x.inputs[6].default_value=(*col,1)
    m.node_tree.links.new(a.outputs[0],x.inputs[7]);m.node_tree.links.new(x.outputs[2],b.inputs['Base Color']);return m
M=dict(BODY=mat('BODY',(1,1,1),.75,.3,1),CARBON=mat('CARBON',(.028,.03,.034),.2,.42,.6),TYRE=mat('TYRE',(.018,.018,.019),0,.82),RIM=mat('RIM',(.05,.052,.058),.9,.32),METAL=mat('METAL',(.62,.62,.64),1,.3),
 DARK=mat('DARK',(.008,.008,.009),0,.9),VISOR=mat('VISOR',(.02,.02,.03),1,.08,1),HELMET=mat('HELMET',(.9,.89,.86),.1,.25,1),SUIT=mat('SUIT',(.75,.74,.72),0,.8),SUIT2=mat('SUIT2',(.035,.04,.065),0,.75),BELT=mat('BELT',(.02,.022,.03),0,.62),GLOVE=mat('GLOVE',(.04,.16,.52),0,.7),WHITE=mat('WHITE',(.9,.89,.86),0,.5),STRIPE=mat('STRIPE',(.95,.5,.12),0,.6),INK=mat('INK',(.02,.02,.026),.1,.4,.5),
 SCREEN=mat('SCREEN',(.1,.5,.9),0,.3,0,(.2,.7,1)),LAMP=mat('LAMP',(.9,.05,.03),0,.4,0,(1,.05,.02)),ENGINE=mat('ENGINE',(.22,.225,.24),.9,.42),GOLD=mat('GOLD',(.85,.55,.2),1,.3),COPPER=mat('COPPER',(.55,.28,.14),1,.35))
def obj(name,verts,faces,m,smooth=True):
    me=D.meshes.new(name);me.from_pydata([tuple(v) for v in verts],[],faces);me.validate();o=D.objects.new(name,me);C.collection.objects.link(o)
    for k in (m if isinstance(m,list) else [m]):me.materials.append(M[k])
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return o
def active(o):
    C.view_layer.update()
    for x in list(C.view_layer.objects):
        if x:x.select_set(False)
    o.select_set(True);C.view_layer.objects.active=o
def mod(o,t,**k):
    active(o);a=o.modifiers.new('m',t)
    for i,v in k.items():setattr(a,i,v)
    bpy.ops.object.modifier_apply(modifier=a.name);return o
def sharp(o,deg=35):
    active(o);bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg));return o
def join(name,L):
    active(L[0])
    for o in L:o.select_set(True)
    bpy.ops.object.join();L[0].name=name;L[0].data.name=name;return L[0]
def mirror(o):
    me=o.data.copy();n=D.objects.new(o.name+'_m',me);C.collection.objects.link(n);me.transform(Matrix.Scale(-1,4,(0,1,0)));me.flip_normals();return n
# monotone cubic, so shapes do not overshoot
def pchip(xs,ys,x):
    n=len(xs);d=[(ys[i+1]-ys[i])/(xs[i+1]-xs[i]) for i in range(n-1)];m=[0]*n;m[0]=d[0];m[-1]=d[-1]
    for i in range(1,n-1):m[i]=0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i])
    i=0
    while i<n-2 and x>xs[i+1]:i+=1
    h=xs[i+1]-xs[i];t=(x-xs[i])/h
    return (2*t**3-3*t*t+1)*ys[i]+(t**3-2*t*t+t)*h*m[i]+(-2*t**3+3*t*t)*ys[i+1]+(t**3-t*t)*h*m[i+1]
# st: (x, yc, halfwidth, top, bottom, exponent, tumble at the top, undercut)
def loft(name,st,m,rings=44,n=44,cap=(1,1),mouth=None):
    st=sorted(st,key=lambda s:s[0]);xs=[s[0] for s in st];V=[];F=[]
    for r in range(rings):
        u=r/(rings-1);x=xs[0]+(xs[-1]-xs[0])*u
        yc,w,top,bot,e,tum,und=[pchip(xs,[s[k] for s in st],x) for k in range(1,8)]
        zc=(top+bot)/2;h=(top-bot)/2
        for k in range(n):
            a=2*math.pi*k/n;c,s=math.cos(a),math.sin(a);y=w*math.copysign(abs(c)**(2/e),c);q=math.copysign(abs(s)**(2/e),s);v=(q+1)/2
            y*=1-tum*v*v
            if und:
                k2=1-und*(1-v)**2
                y=y*k2 if y>0 else y
            V.append((x,yc+y,zc+h*q))
    for r in range(rings-1):
        for k in range(n):F.append((r*n+k,r*n+(k+1)%n,(r+1)*n+(k+1)%n,(r+1)*n+k))
    for end,on in ((0,cap[0]),(rings-1,cap[1])):
        if not on:continue
        base=end*n;ring=[V[base+k] for k in range(n)];cx=sum((Vector(v) for v in ring),Vector())/n
        prev=[base+k for k in range(n)]
        steps=[(.985,.0),(.90,-.004)] if on==1 else [(.93,.012),(.90,-.02),(.86,-.16)]   # 2 = air intake with a lip
        sg=1 if end else -1
        for (sc,dx) in steps:
            cur=[]
            for k in range(n):
                p=cx+(Vector(ring[k])-cx)*sc;cur.append(len(V));V.append((p.x+sg*dx,p.y,p.z))
            for k in range(n):F.append((prev[k],prev[(k+1)%n],cur[(k+1)%n],cur[k]))
            prev=cur
        F.append(tuple(prev))
        if on==2:mouth=(len(F)-1-2*n,len(F))
    o=obj(name,V,F,[m,'DARK'] if mouth else m)
    if mouth:
        for i in range(*mouth):o.data.polygons[i].material_index=1
    return sharp(o,40)
def foil(name,span,m,n=14,seg=28,th=.11):
    """span(y01)-> (y, x_lead, z_lead, chord, angle deg, camber)"""
    V=[];F=[];pr=[]
    for i in range(n+1):
        u=(1-math.cos(math.pi*i/n))/2;t=5*th*(.2969*math.sqrt(u)-.126*u-.3516*u*u+.2843*u**3-.1036*u**4);pr.append((u,t))
    loop=[(u,t) for u,t in pr]+[(u,-t) for u,t in reversed(pr[1:-1])];k=len(loop)
    for s in range(seg+1):
        y,xl,zl,c,a,cam=span(s/seg);a=math.radians(a)
        for u,t in loop:
            z=t-cam*4*u*(1-u);X=u*math.cos(a)-z*math.sin(a);Z=u*math.sin(a)+z*math.cos(a);V.append((xl-c*X,y,zl+c*Z))
    for s in range(seg):
        for j in range(k):F.append((s*k+j,s*k+(j+1)%k,(s+1)*k+(j+1)%k,(s+1)*k+j))
    F+= [tuple(range(k)),tuple(range(seg*k,seg*k+k))]
    return sharp(obj(name,V,F,m),50)
def plate(name,pts,y,t,m,bend=None,bev=.004):
    """flat outline in x,z, thick in y, with an outline rounded by a spline"""
    P=[];N=len(pts)
    for i in range(N):
        a,b=Vector(pts[i][:2]),Vector(pts[(i+1)%N][:2]);r=pts[i][2] if len(pts[i])>2 else .02;pv=Vector(pts[i-1][:2]);d0=(pv-a).normalized();d1=(b-a).normalized();r=min(r,(pv-a).length*.48,(b-a).length*.48)
        for q in range(7):
            u=q/6;P.append((a+d0*r)*(1-u)**2+a*2*u*(1-u)+(a+d1*r)*u*u)
    bm=bmesh.new();vs=[bm.verts.new((p.x,y-t/2,p.y)) for p in P];f=bm.faces.new(vs);g=bmesh.ops.extrude_face_region(bm,geom=[f]);bmesh.ops.translate(bm,vec=(0,t,0),verts=[e for e in g['geom'] if isinstance(e,bmesh.types.BMVert)])
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    if bend:
        bmesh.ops.subdivide_edges(bm,edges=bm.edges,cuts=2,use_grid_fill=True)
        for v in bm.verts:v.co.y+=bend(v.co.x,v.co.z)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=D.meshes.new(name);bm.to_mesh(me);bm.free();o=D.objects.new(name,me);C.collection.objects.link(o);me.materials.append(M[m]);return sharp(o,30)
def spline(pts,n):
    P=[Vector(p) for p in pts];P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]];out=[]
    for i in range(1,len(P)-2):
        for k in range(n):
            t=k/n;a,b,c,d=P[i-1],P[i],P[i+1],P[i+2];out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return out+[P[-2]]
def tube(name,pts,r,m,n=14,seg=8,ry=None,up=(0,0,1)):
    """r may be a function of 0..1; ry makes the section flat"""
    P=spline(pts,seg) if seg else [Vector(p) for p in pts];V=[];F=[];L=len(P)
    for i,p in enumerate(P):
        t=(P[min(i+1,L-1)]-P[max(i-1,0)]).normalized();a=t.cross(Vector(up)).normalized() if abs(t.dot(Vector(up)))<.98 else Vector((0,1,0));b=a.cross(t).normalized();R=r(i/(L-1)) if callable(r) else r;Q=(ry/r)*R if ry else R
        for k in range(n):
            w=2*math.pi*k/n;V.append(p+a*R*math.cos(w)+b*Q*math.sin(w))
    for i in range(L-1):
        for k in range(n):F.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    F+=[tuple(range(n)),tuple(range((L-1)*n,L*n))];return sharp(obj(name,V,F,m),50)
def lathe(name,prof,m,n=64,closed=False):
    """profile of (y, radius) around the Y axis"""
    V=[(r*math.cos(2*math.pi*k/n),y,r*math.sin(2*math.pi*k/n)) for y,r in prof for k in range(n)];F=[];P=len(prof)
    for i in range(P if closed else P-1):
        for k in range(n):j=(i+1)%P;F.append((i*n+k,i*n+(k+1)%n,j*n+(k+1)%n,j*n+k))
    return sharp(obj(name,V,F,m),38)
def box(name,c,s,m,bev=.012,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1);o=C.object;o.name=name;o.data.transform(Matrix.Diagonal((*s,1)));mod(o,'BEVEL',width=bev,segments=3)
    from mathutils import Euler
    o.data.transform(Matrix.Translation(c)@Euler(rot).to_matrix().to_4x4());o.data.materials.append(M[m]);return sharp(o,40)
def move(o,v):o.data.transform(Matrix.Translation(v));return o
FA,RA=1.72,-1.72
# ---------- survival cell and nose ----------
ch=loft('Chassis',[(1.98,0,.150,.455,.235,3.6,.10,0),(1.6,0,.182,.525,.215,3.6,.14,0),(1.2,0,.225,.59,.185,3.4,.18,0),(.85,0,.27,.635,.15,3.2,.2,0),(.5,0,.315,.66,.12,3,.2,0),(.1,0,.345,.68,.10,3,.2,0),(-.3,0,.35,.70,.10,3,.24,0),(-.62,0,.33,.70,.10,3,.3,0)],'BODY',rings=56,n=56)
cut=loft('cut',[(.70,0,.05,1.1,.52,2.2,0,0),(.62,0,.15,1.1,.42,2.3,0,0),(.4,0,.225,1.1,.33,2.6,0,0),(0,0,.245,1.1,.28,2.8,0,0),(-.2,0,.23,1.1,.30,2.6,0,0),(-.34,0,.12,1.1,.42,2.2,0,0)],'DARK',rings=30,n=36)
active(ch);b=ch.modifiers.new('b','BOOLEAN');b.object=cut;b.operation='DIFFERENCE';b.solver='EXACT';b.material_mode='TRANSFER';bpy.ops.object.modifier_apply(modifier='b');D.objects.remove(cut)
if len(ch.data.materials)<2:ch.data.materials.append(M['DARK'])
nose=loft('Nose',[(1.985,0,.150,.455,.235,3.6,.10,0),(2.25,0,.128,.395,.20,3.4,.1,0),(2.55,0,.098,.315,.165,3.1,.1,0),(2.76,0,.07,.25,.150,2.8,.08,0),(2.83,0,.045,.228,.158,2.5,.04,0),(2.865,0,.02,.205,.170,2.2,0,0)],'BODY',rings=34,n=44)
# rim of the cockpit, padded head rest
rim=[(.66,.05,.665),(.58,.155,.665),(.35,.222,.675),(0,.245,.695),(-.2,.225,.715),(-.33,.12,.74)]
pts=rim+[(x,-y,z) for x,y,z in reversed(rim)]
head=tube('headrest',[(.16,.215,.715),(-.05,.205,.74),(-.2,.155,.765),(-.255,0,.775),(-.2,-.155,.765),(-.05,-.205,.74),(.16,-.215,.715)],.036,'CARBON',n=14,seg=8,ry=.05)
edge=tube('edge',pts,.012,'CARBON',n=8,seg=8)
cockpit=join('Cockpit',[head,edge,box('seat',(-.12,0,.42),(.12,.36,.42),'DARK',.05,(0,.35,0)),box('dash',(.52,0,.545),(.16,.24,.05),'CARBON',.015,(0,-.3,0))])
# ---------- halo ----------
h=[(-.30,.262,.70),(-.16,.285,.80),(.06,.288,.872),(.30,.245,.905),(.47,.14,.914),(.535,0,.914)]
halo=join('Halo',[tube('h1',h+[(x,-y,z) for x,y,z in reversed(h[:-1])],.031,'CARBON',n=18,seg=10,ry=.026),tube('h2',[(.53,0,.905),(.62,0,.84),(.71,0,.74),(.80,0,.625)],lambda u:.02+.012*u,'CARBON',n=16,seg=8,ry=None),box('hf',(-.31,.262,.69),(.10,.05,.05),'CARBON',.015),box('hf2',(-.31,-.262,.69),(.10,.05,.05),'CARBON',.015)])
# ---------- engine cover, fin, camera ----------
cov=loft('EngineCover',[(-.265,0,.108,.965,.735,2.7,.18,0),(-.42,0,.15,.968,.60,2.5,.42,0),(-.62,0,.215,.95,.44,2.4,.62,0),(-.95,0,.275,.885,.31,2.3,.72,0),(-1.35,0,.25,.765,.25,2.3,.74,0),(-1.75,0,.175,.625,.23,2.3,.7,0),(-2.08,0,.112,.505,.25,2.4,.5,0),(-2.22,0,.088,.455,.275,2.5,.3,0)],'BODY',rings=58,n=52,cap=(1,2))
fin=plate('fin',[(-.62,.90,.02),(-.72,.965,.10),(-1.9,.86,.10),(-2.13,.74,.05),(-2.10,.47,.03),(-1.7,.60,.2),(-1.1,.78,.2)],0,.010,'BODY')
cam=box('cam',(-.40,0,1.0),(.15,.055,.036),'INK',.014);camp=box('camp',(-.40,0,.975),(.07,.02,.03),'CARBON',.006)
cover=join('EngineCover',[cov,fin,cam,camp])
# ---------- side pods ----------
def pod():
    p=loft('pod',[(.47,.50,.205,.625,.405,4.6,.06,.0),(.30,.515,.235,.635,.33,4,.08,.28),(-.05,.52,.262,.625,.22,3.4,.12,.62),(-.5,.49,.275,.575,.14,3,.16,.6),(-.95,.42,.25,.485,.10,2.8,.22,.4),(-1.4,.32,.18,.37,.095,2.7,.26,.2),(-1.85,.225,.10,.285,.10,2.6,.2,0),(-2.1,.19,.05,.25,.12,2.4,.1,0)],'BODY',rings=60,n=52,cap=(1,2))
    L=[p]
    C.view_layer.update();tr=BVHTree.FromObject(p,C.evaluated_depsgraph_get())
    for i in range(8):  # cooling louvres, laid on the skin
        x=-.34-.075*i;y=.485-.020*i;z=tr.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))[0].z;L.append(box('lv',(x,y,z+.001),(.040,.115-.007*i,.007),'INK',.002,(0,.20,0)))
    return join('SidepodL',L)
podL=pod()
def mir():
    a=loft('mir',[(.50,.545,.05,.80,.765,2.4,0,0),(.45,.545,.088,.822,.748,2.8,0,0),(.40,.545,.095,.828,.742,3.2,0,0)],'BODY',rings=14,n=30);g=box('mg',(.398,.545,.785),(.004,.17,.068),'VISOR',.001)
    return [a,g,tube('ms',[(.44,.50,.745),(.43,.38,.69),(.42,.26,.635)],.009,'CARBON',n=8,seg=5),tube('ms2',[(.43,.57,.745),(.40,.575,.69),(.36,.57,.63)],.007,'CARBON',n=8,seg=5)]
mL=join('mL',mir());mR=mirror(mL);mirrors=join('Mirrors',[mL,mR])
# ---------- floor and diffuser ----------
fx=[-2.02,-1.7,-1.42,-1.30,-1.1,-.6,0,.45,.72,.92];fy=[.40,.42,.46,.60,.74,.80,.80,.74,.60,.36]
V=[];F=[];nx,ny=90,28
for i in range(nx+1):
    x=fx[0]+(fx[-1]-fx[0])*i/nx;Y=pchip(fx,fy,x)
    for j in range(ny+1):
        s=2*j/ny-1;y=Y*s;e=max(0,abs(s)-.86)/.14;f=max(0,(x-.62)/.3);z=.052+.035*e*e*(1 if -1.2<x<.6 else .2)+.09*f*f+.0;V.append((x,y,z))
for i in range(nx):
    for j in range(ny):a=i*(ny+1)+j;F.append((a,a+1,a+ny+2,a+ny+1))
fl=mod(obj('fl',V,F,'CARBON'),'SOLIDIFY',thickness=.014,offset=0);sharp(fl,40)
L=[fl,box('plank',(-.35,0,.033),(2.4,.30,.016),'COPPER',.004)]
for s in (1,-1):
    for k in range(3):L.append(plate('fence',[(.92-.04*k,.07,.01),(.90-.04*k,.15,.03),(.55,.12,.03),(.42,.055,.01)],s*(.30+.13*k),.006,'CARBON',bend=lambda x,z,s=s:s*.25*max(0,.85-x)**1.6))
    L.append(plate('edgewing',[(.25,.085,.01),(.22,.13,.03),(-.95,.125,.03),(-1.02,.085,.01)],s*.79,.006,'CARBON',bend=lambda x,z,s=s:-s*.03*max(0,-x)))
V=[];F=[]
for i in range(25):
    u=i/24;x=-1.62-.72*u;z=.05+.25*u**1.55
    for j in range(17):s=2*j/16-1;V.append((x,s*(.40+.10*u),z+.03*abs(s)**6*u))
for i in range(24):
    for j in range(16):a=i*17+j;F.append((a,a+1,a+18,a+17))
L.append(sharp(mod(obj('df',V,F,'CARBON'),'SOLIDIFY',thickness=.010,offset=0),40))
for s in (-1,-.55,-.2,.2,.55,1):
    L.append(plate('strake',[(-1.66,.05,.005),(-2.0,.13,.1),(-2.345,.30,.01),(-2.345,.10,.03),(-1.72,.035,.01)],s*.45,.007,'CARBON',bend=lambda x,z,s=s:s*.05*max(0,-1.6-x)))
floor=join('Floor',L)
# ---------- front wing ----------
def el(x0,z0,c,a,sw,inner):
    def f(t):
        y=(2*t-1)*.925;q=abs(y)/.925;i=min(1,max(0,(q-.13)/.25));i=i*i*(3-2*i)
        return (y,x0-sw*q**1.4,z0+inner*(1-i)+.02*q**4,c*(1-.18*q),a*(.25+.75*i)*(1-.15*q**3),.07)
    return f
fw=[foil('e1',el(2.90,.095,.235,5,.20,.050),'CARBON',seg=44),foil('e2',el(2.705,.125,.165,17,.17,.045),'BODY',seg=44),foil('e3',el(2.575,.180,.145,27,.14,.015),'BODY',seg=44),foil('e4',el(2.462,.252,.11,36,.11,-.03),'BODY',seg=44)]
for s in (1,-1):
    fw.append(plate('ep',[(2.74,.055,.02),(2.70,.15,.06),(2.50,.29,.08),(2.24,.345,.03),(2.20,.06,.03)],s*.935,.009,'BODY',bend=lambda x,z,s=s:s*(.05*max(0,(2.55-x)/.35)**2-.02)))
    fw.append(box('foot',(2.46,s*.955,.052),(.46,.06,.008),'CARBON',.003));fw.append(plate('dive',[(2.52,.14,.01),(2.30,.205,.02),(2.28,.19,.01),(2.52,.125,.01)],s*.955,.05,'CARBON'))
    fw.append(plate('py',[(2.80,.17,.01),(2.80,.115,.01),(2.62,.12,.01),(2.60,.18,.01)],s*.055,.01,'CARBON'))
frontwing=join('FrontWing',fw)
# ---------- rear wing ----------
def rw(x0,z0,c,a,dip):
    return lambda t:((2*t-1)*.482,x0,z0-dip*(1-abs(2*t-1)**2.2),c,a,.09)
RW=[foil('m1',rw(-2.12,.835,.285,9,.035),'BODY',seg=36,th=.12),foil('m2',rw(-2.385,.895,.155,34,.03),'BODY',seg=36,th=.1),foil('b1',lambda t:((2*t-1)*.44,-2.20,.385+.05*abs(2*t-1)**2,.16,12,.08),'CARBON',seg=24),foil('b2',lambda t:((2*t-1)*.44,-2.33,.425+.05*abs(2*t-1)**2,.11,28,.08),'CARBON',seg=24)]
for s in (1,-1):
    RW.append(plate('rep',[(-2.03,.70,.10),(-2.06,.955,.07),(-2.50,1.0,.06),(-2.55,.80,.12),(-2.47,.55,.15),(-2.44,.20,.05),(-2.22,.20,.05),(-2.17,.52,.2)],s*.488,.012,'BODY',bend=lambda x,z,s=s:-s*.06*max(0,(.62-z)/.42)**1.5))
    RW.append(plate('swan',[(-2.02,.40,.02),(-2.00,.62,.14),(-2.07,.90,.10),(-2.24,.93,.03),(-2.26,.865,.02),(-2.16,.87,.05),(-2.09,.62,.12),(-2.12,.40,.02)],s*.085,.011,'CARBON'))
RW+= [box('act',(-2.28,0,.93),(.17,.04,.035),'CARBON',.012),box('rl',(-2.40,0,.335),(.02,.085,.10),'LAMP',.008),box('rlb',(-2.375,0,.335),(.04,.105,.12),'CARBON',.01)]
rearwing=join('RearWing',RW)
# ---------- suspension ----------
def arm(a,b,w=.024,t=.008,m='CARBON'):return tube('a',[a,b],w,m,n=12,seg=0,ry=t)
def susp(front):
    X=FA if front else RA;L=[]
    if front:S=[((1.93,.13,.425),(X,.665,.475)),((1.40,.17,.49),(X,.665,.475)),((1.92,.12,.262),(X,.665,.225)),((1.42,.16,.245),(X,.665,.225)),((1.60,.15,.50),(X-.01,.63,.245)),((1.88,.13,.345),(X+.09,.665,.35))]
    else:S=[((-1.42,.15,.42),(X,.565,.50)),((-2.0,.09,.42),(X,.565,.50)),((-1.40,.16,.23),(X,.565,.225)),((-2.02,.09,.23),(X,.565,.225)),((-1.55,.14,.46),(X+.02,.54,.25)),((-1.95,.09,.32),(X-.12,.565,.32))]
    for p in S:L.append(arm(*p))
    y0=.66 if front else .56
    if not front:L.append(tube('ds',[(X,.09,.335),(X,.57,.355)],.022,'METAL',n=14,seg=0))
    L+= [box('up',(X,y0+.02,.35),(.11,.05,.30),'ENGINE',.02),latheAt('drum',[(0,.02),(0,.205),(.012,.212),(.10 if front else .13,.212),(.11 if front else .14,.19)],'CARBON',(X,y0+.02,.36)),box('scoop',(X+.12,y0-.02,.40),(.16,.055,.13),'CARBON',.02)]
    return join('s',L)
def latheAt(n,p,m,c):return move(lathe(n,p,m,n=48),c)
def two(a,name):b=mirror(a);return join(name,[a,b])
sf=two(susp(True),'FrontSuspension');sr=two(susp(False),'RearSuspension')
# ---------- wheels: axis Y, +Y is outside, centre at 0 ----------
def wheel(W,name):
    R=.36;r=.234;h=W/2;L=[]
    prof=[(-h+.03,r),(-h+.004,r+.012),(-h,r+.05),(-h+.006,R-.06),(-h+.022,R-.022),(-h+.05,R-.004),(-h*.45,R),(0,R+.001),(h*.45,R),(h-.05,R-.004),(h-.022,R-.022),(h-.006,R-.06),(h,r+.05),(h-.004,r+.012),(h-.03,r)]
    L.append(lathe('ty',prof,'TYRE',n=88))
    for y0 in (h,):
        L.append(lathe('st',[(y0-.0015,.297),(y0+.0012,.298),(y0+.0008,.312),(y0-.0035,.313)],'STRIPE',n=88))
    for k in range(24):  # small marks between two stripes, like letters
        pass
    L.append(lathe('rb',[(-h+.03,r+.002),(-h+.02,r-.004),(-h+.05,r-.02),(0,r-.028),(h-.055,r-.02),(h-.022,r-.004),(h-.016,r+.003),(h-.03,r+.004)],'RIM',n=72))
    L.append(lathe('lip',[(h-.018,r+.001),(h-.012,r-.004),(h-.018,r-.012),(h-.026,r-.012)],'METAL',n=72))
    N=10
    for k in range(N):
        a=2*math.pi*k/N
        for d in (-.11,.11):
            p0=Vector((math.cos(a)*.05,h-.052,math.sin(a)*.05));p1=Vector((math.cos(a+d*.55)*.14,h-.045,math.sin(a+d*.55)*.14));p2=Vector((math.cos(a+d*1.35)*(r-.012),h-.028,math.sin(a+d*1.35)*(r-.012)))
            L.append(tube('sp',[p0,p1,p2],.0085,'RIM',n=8,seg=4,ry=.013,up=(0,1,0)))
    L.append(lathe('hub',[(h-.10,.062),(h-.055,.062),(h-.04,.055),(h-.036,.036),(h-.018,.033),(h-.012,.026),(h-.012,.0005)],'RIM',n=36));L.append(lathe('nut',[(h-.034,.040),(h-.022,.040),(h-.019,.036),(h-.019,.030)],'GOLD',n=6))
    L.append(lathe('dish',[(h-.115,.06),(h-.105,.215)],'DARK',n=48))
    L.append(lathe('disc',[(h-.098,.075),(h-.098,.165),(h-.086,.165),(h-.086,.075)],'METAL',n=60))
    return join(name,L)
wf=wheel(.305,'WheelFL');wr=wheel(.385,'WheelRL')
def put(o,x,y,name):
    n=o if o.name==name else None
    if not n:n=mirror(o);n.name=name;n.data.name=name
    n.location=(x,y,.36);return n
wfr=put(wf,FA,-.80,'WheelFR');wrr=put(wr,RA,-.755,'WheelRR');put(wf,FA,.80,'WheelFL');put(wr,RA,.755,'WheelRL')
# ---------- what is under the cover ----------
P=[box('blk',(-.98,0,.25),(.50,.30,.22),'ENGINE',.03)]
for s in (1,-1):
    P.append(box('bank',(-.98,s*.135,.40),(.48,.13,.19),'ENGINE',.025,(-s*.62,0,0)));P.append(box('cam',(-.98,s*.19,.475),(.47,.12,.05),'COPPER',.02,(-s*.62,0,0)))
    for k in range(3):
        x=-.82-.16*k;P.append(tube('ex',[(x,s*.20,.33),(x-.03,s*.265,.32),(x-.10,s*.27,.36),(-1.28,s*.19,.43),(-1.33,s*.09,.47)],.019,'GOLD',n=12,seg=7));P.append(box('bolt',(x,s*.225,.50),(.05,.05,.03),'METAL',.01,(-s*.62,0,0)))
P.append(box('plen',(-.96,0,.545),(.44,.15,.11),'CARBON',.045));P.append(tube('snork',[(-.76,0,.56),(-.60,0,.68),(-.47,0,.80),(-.36,0,.85)],lambda u:.06+.02*u,'CARBON',n=20,seg=8))
t=lathe('tur',[(-.10,.001),(-.10,.05),(-.085,.075),(-.05,.10),(-.01,.10),(.01,.055),(.04,.055),(.05,.09),(.085,.085),(.10,.05),(.10,.001)],'METAL',n=40);t.data.transform(Matrix.Translation((-1.38,0,.49))@Matrix.Rotation(math.pi/2,4,'Z'));P.append(t)
P.append(tube('tail',[(-1.46,0,.49),(-1.7,0,.46),(-2.0,0,.42),(-2.36,0,.435)],lambda u:.044+.012*u,'GOLD',n=22,seg=8))
engine=join('PowerUnit',P);engine.data.transform(Matrix.Diagonal((1,.84,1,1)))
gear=join('Gearbox',[loft('gb',[(-1.24,0,.15,.42,.14,4,0,0),(-1.5,0,.13,.43,.15,4,0,0),(-1.8,0,.10,.40,.17,4,0,0),(-2.12,0,.07,.38,.22,4,0,0)],'ENGINE',rings=20,n=28)]+[box('rib',(-1.32-.13*k,0,.29),(.014,.30-.03*k,.30-.02*k),'ENGINE',.005) for k in range(6)])
bat=join('Battery',[box('bt',(-.56,0,.235),(.26,.46,.22),'CARBON',.02)]+[box('cell',(-.56,-.17+.085*k,.352),(.22,.06,.02),'GOLD',.006) for k in range(5)])
def rad():
    L=[box('rc',(.10,.50,.45),(.05,.30,.22),'METAL',.01,(0,-.55,0))]
    for k in range(11):L.append(box('rf',(.112,.365+.027*k,.455),(.052,.006,.20),'ENGINE',.001,(0,-.55,0)))
    L.append(tube('hose',[(.02,.40,.25),(-.2,.36,.24),(-.5,.26,.26),(-.72,.15,.28)],.026,'COPPER',n=12,seg=6));return join('r',L)
radi=two(rad(),'Radiators')
# ---------- driver ----------
# A person in a race suit, half lying in the seat: soft shapes joined into one skin, then creased at the joints.
def limb(pts,rad,m,n=22,seg=7):
    """rings along a path; rad has (half width, half depth) for every point; both ends are round"""
    P=[Vector(p) for p in pts];Q=spline(P,seg);L=len(Q);V=[];F=[];rows=[]
    def r(u):
        i=min(len(rad)-2,int(u*(len(rad)-1)));t=u*(len(rad)-1)-i;t=t*t*(3-2*t);return [rad[i][k]*(1-t)+rad[i+1][k]*t for k in (0,1)]
    for i,p in enumerate(Q):rows.append((p,(Q[min(i+1,L-1)]-Q[max(i-1,0)]).normalized(),*r(i/(L-1))))
    def end(row,sg):
        p,t,a,b=row;c=min(a,b);return [(p+t*sg*c*math.sin(k*math.pi/8),t,a*math.cos(k*math.pi/8),b*math.cos(k*math.pi/8)) for k in (1,2,3)]
    rows=end(rows[0],-1)[::-1]+rows+end(rows[-1],1)
    for p,t,a,b in rows:
        e=t.cross(Vector((0,0,1)));e=e.normalized() if e.length>.15 else Vector((0,1,0));f=e.cross(t).normalized()
        for k in range(n):w=2*math.pi*k/n;V.append(p+e*a*math.cos(w)+f*b*math.sin(w))
    for i in range(len(rows)-1):
        for k in range(n):F.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    F+=[tuple(range(n)),tuple(range((len(rows)-1)*n,len(rows)*n))];return obj('limb',V,F,m)
def skin(name,L,m,voxel,soft=3):
    o=join(name,L);mod(o,'REMESH',mode='VOXEL',voxel_size=voxel);mod(o,'SMOOTH',factor=.5,iterations=soft);o.data.materials.clear();o.data.materials.append(M[m])
    for p in o.data.polygons:p.use_smooth=True;p.material_index=0
    return o
HIP,KNEE,ANK=(.24,.10,.35),(.68,.115,.475),(1.08,.095,.33);SHO,ELB,WRI=(-.10,.165,.585),(.085,.222,.465),(.292,.176,.612)
P=[limb([(-.112,-.13,.565),(-.125,0,.585),(-.112,.13,.565)],[(.070,.070),(.075,.075),(.070,.070)],'SUIT'),limb([(.27,0,.33),(.14,0,.385),(.02,0,.475),(-.08,0,.565),(-.105,0,.60)],[(.150,.095),(.150,.105),(.168,.118),(.178,.098),(.12,.07)],'SUIT',n=30)]
for s in (1,-1):
    k=lambda p,dy=0:(p[0],s*(p[1]+dy),p[2])
    P+=[limb([(-.095,s*.05,.625),k(SHO)],[(.05,.055),(.062,.062)],'SUIT'),
        limb([k(SHO),(0,s*.20,.525),k(ELB),(.18,s*.208,.53),k(WRI)],[(.066,.066),(.057,.057),(.049,.050),(.046,.045),(.036,.034)],'SUIT'),
        limb([k(HIP),(.44,s*.112,.42),k(KNEE),(.86,s*.107,.42),k(ANK)],[(.092,.092),(.082,.080),(.063,.066),(.060,.062),(.043,.045)],'SUIT')]
suit=skin('Suit',P,'SUIT',.0075)
me=suit.data;me.calc_loop_triangles() if hasattr(me,'calc_loop_triangles') else None
J=[]
for s in (1,-1):
    f=lambda p:Vector((p[0],s*p[1],p[2]))
    J+=[(f(ELB),(f(WRI)-f(SHO)).normalized(),.075,.0040,.021),(f(SHO)+Vector((.03,0,-.03)),(f(ELB)-f(SHO)).normalized(),.06,.0030,.024),(f(KNEE),(f(ANK)-f(HIP)).normalized(),.10,.0045,.026),(f(HIP),(f(KNEE)-f(HIP)).normalized(),.10,.0045,.030),(f(ANK)+Vector((-.05,0,.01)),(f(ANK)-f(KNEE)).normalized(),.06,.0035,.020),(f(WRI)+Vector((-.04,0,-.03)),(f(WRI)-f(ELB)).normalized(),.045,.0028,.017)]
J.append((Vector((.10,0,.42)),Vector((-.75,0,.66)),.10,.0045,.030))
nrm=[v.normal.copy() for v in me.vertices]
for v,nn in zip(me.vertices,nrm):
    d=0
    for c,t,r,A,wl in J:
        q=v.co-c;l=q.length
        if l<r*2:
            a=q.dot(t);side=q-t*a;d+=1.7*A*math.exp(-(l/r)**2*1.3)*math.sin(2*math.pi*(a+.30*side.z+.22*abs(side.y)+.004*math.sin(side.y*70+c.x*9))/wl)
    v.co=v.co+nn*d
bt=BVHTree.FromObject(suit,C.evaluated_depsgraph_get())
mod(suit,'DECIMATE',ratio=min(1,13500/max(1,sum(len(p.vertices)-2 for p in me.polygons))));suit.data.update()
def cut(o,co,no):
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=no,dist=1e-5);bm.to_mesh(o.data);bm.free()
# Panels: dark lower legs, dark flanks, a cuff on each sleeve.
kn=Vector((.18,0,-.05)).normalized()
for x in (.80,):cut(suit,(x,0,.45),(1,0,-.35))
for y in (.128,-.128):cut(suit,(0,y,0),(0,1,0))
suit.data.materials.append(M['SUIT2'])
tn=Vector((-.75,0,.66)).normalized()
for p in suit.data.polygons:
    c=p.center;p.use_smooth=True
    leg=(c-Vector((.80,0,.45))).dot(Vector((1,0,-.35)))>0
    flank=abs(c.y)>.128 and -.05<c.x<.36 and c.z<.47 and abs(c.y)<.182
    if leg:p.material_index=1
# --- straps lie on the suit ---
def ribbon(name,pts,w,m,lift=.0035,look=Vector((.62,0,.78)),n=26,t=bt):
    Q=spline([Vector(p) for p in pts],max(2,n//(len(pts)-1)));R=[]
    for q in Q:
        h=t.ray_cast(q+look*.35,-look,.6);R.append((h[0],h[1]) if h[0] else (q,look))
    V=[];F=[];L=len(R)
    pos=[r[0] for r in R];nm=[r[1] for r in R]
    for _ in range(3):
        pos=[pos[0]]+[(pos[i-1]+pos[i]*2+pos[i+1])/4 for i in range(1,L-1)]+[pos[-1]];nm=[nm[0]]+[((nm[i-1]+nm[i]*2+nm[i+1])/4).normalized() for i in range(1,L-1)]+[nm[-1]]
    for i in range(L):
        tg=(pos[min(i+1,L-1)]-pos[max(i-1,0)]).normalized();e=tg.cross(nm[i]).normalized()
        for a,b in ((-1,-.004),(-.86,lift+.0015),(.86,lift+.0015),(1,-.004)):
            c=pos[i]+e*a*w/2;h=t.ray_cast(c+nm[i]*.05,-nm[i],.09);base=h[0] if h[0] else c;V.append(base+nm[i]*b)
    for i in range(L-1):
        for k in range(3):F.append((i*4+k,i*4+k+1,(i+1)*4+k+1,(i+1)*4+k))
    return sharp(obj(name,V,F,m),50)
BK=Vector((.125,0,.50));G=[]
for s in (1,-1):
    G+=[ribbon('sh',[(-.13,s*.082,.66),(-.05,s*.080,.62),(.04,s*.055,.56),(.115,s*.018,.51)],.044,'BELT'),
        ribbon('lap',[(.13,s*.02,.49),(.17,s*.08,.45),(.17,s*.145,.40)],.046,'BELT'),
        ribbon('cr',[(.135,s*.008,.49),(.20,s*.022,.46),(.27,s*.03,.42)],.026,'BELT')]
    for a in (.42,):pass
h=bt.ray_cast(BK+Vector((.62,0,.78))*.3,-Vector((.62,0,.78)),.6);n0=Vector((.62,0,.78)).normalized();b=lathe('bk',[(0,.0001),(0,.030),(.012,.028),(.014,.021),(.0145,.0001)],'METAL',n=32);b.data.transform(Matrix.Translation(h[0]+n0*.002)@Vector((0,1,0)).rotation_difference(n0).to_matrix().to_4x4());G.append(b)
b=lathe('bk2',[(0,.0001),(0,.013),(.005,.012),(.0055,.0001)],'LAMP',n=20);b.data.transform(Matrix.Translation(h[0]+n0*.0165)@Vector((0,1,0)).rotation_difference(n0).to_matrix().to_4x4());G.append(b)
# collar, neck brace with its two straps
G.append(limb([(-.092,0,.62),(-.075,0,.665),(-.058,0,.71)],[(.064,.066),(.058,.060),(.058,.060)],'INK',n=26))
G.append(tube('hans',[(.045,.088,.600),(-.02,.098,.640),(-.10,.108,.668),(-.165,.080,.690),(-.185,0,.698),(-.165,-.080,.690),(-.10,-.108,.668),(-.02,-.098,.640),(.045,-.088,.600)],.021,'CARBON',n=14,seg=8,ry=.008))
for s in (1,-1):G.append(tube('teth',[(-.165,s*.07,.70),(-.135,s*.105,.725),(-.095,s*.118,.748)],.006,'STRIPE',n=8,seg=5,ry=.0025))
# --- gloves close around the grips of the wheel; same coordinates as the wheel ---
gl=[]
def inwheel(p):return Matrix.Rotation(-.32,3,'Y')@(Vector(p)-Vector((.385,0,.612)))
for s in (1,-1):
    e,w=Vector((.18,s*.208,.53)),Vector((WRI[0],s*WRI[1],WRI[2]));g0,g1=inwheel(w+(e-w)*.42),inwheel(w+(e-w)*.05)
    A=[box('palm',(-.036,s*.168,-.004),(.050,.034,.086),'SUIT',.015,(0,0,-s*.25)),limb([g0,g1,(-.045,s*.170,-.004)],[(.0455,.0445),(.040,.038),(.034,.027)],'SUIT',n=20,seg=5)]
    for j in range(4):
        z=.034-.0215*j;q=.006*abs(j-1.2);A.append(limb([(-.026,s*(.176-q),z),(.004,s*(.180-q),z),(.026,s*(.166-q),z),(.030,s*(.145-q),z-.002),(.017,s*(.128-q),z-.003)],[(.0108,.0108),(.0108,.0108),(.0102,.0102),(.0098,.0098),(.009,.009)],'SUIT',n=12,seg=4))
    A.append(limb([(-.045,s*.160,.022),(-.034,s*.146,.040),(-.024,s*.124,.044)],[(.013,.013),(.012,.012),(.0098,.0098)],'SUIT',n=12,seg=5))
    g=skin('Glove',A,'GLOVE',.0036,2);mod(g,'DECIMATE',ratio=.36)
    g.data.materials.append(M['INK']);dr=(g0-g1).normalized();pc=g1+dr*.004
    for off in (-.006,.006):cut(g,pc+dr*off,dr)
    for p in g.data.polygons:
        if abs((p.center-pc).dot(dr))<.006 and p.center.x<-.045:p.material_index=1
    for p in g.data.polygons:p.use_smooth=True
    g.data.transform(Matrix.Translation((.385,0,.612))@Matrix.Rotation(.32,4,'Y'));gl.append(g)
# --- boots ---
bo=[]
for s in (1,-1):
    y=s*.095
    B=skin('Boot',[limb([(1.055,y,.345),(1.10,y,.312)],[(.045,.047),(.046,.050)],'INK'),limb([(1.112,y,.288),(1.142,y,.345),(1.160,y,.415),(1.165,y,.475)],[(.037,.036),(.043,.036),(.047,.029),(.036,.020)],'INK')],'BELT',.006,3);mod(B,'DECIMATE',ratio=.35)
    for p in B.data.polygons:p.use_smooth=True
    so=plate('sole',[(1.125,.255),(1.142,.262),(1.202,.49),(1.188,.50)],.034,.0,'INK') if False else None;bo.append(B)
# --- helmet: one surface, and every line on it is a patch that lies a hair above it ---
HC=Vector((-.035,0,.785))
def shell(az,el,off=0):
    """a point of the helmet; az and el in degrees, 0/0 looks straight ahead"""
    a,e=math.radians(az),math.radians(el);x,y,z=math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)
    def at(x,y,z):
        low=max(0,-z);front=max(0,x)
        X=x*(.136 if x>0 else .150);Y=y*.119*(1-.17*low**1.6);Z=z*(.131 if z>0 else .138)
        X+=.030*front**1.5*math.exp(-((z+.50)/.30)**2)-.022*max(0,-x)*low
        X+=.010*front*math.exp(-((z-.05)/.5)**2)
        return Vector((X,Y,Z))
    p=at(x,y,z)
    if off:
        d=.004;t=lambda da,de:at(math.cos(e+de)*math.cos(a+da),math.cos(e+de)*math.sin(a+da),math.sin(e+de));u=t(d,0)-t(-d,0);w=t(0,d)-t(0,-d);nn=u.cross(w)
        if nn.length<1e-9:nn=Vector((0,0,1 if el>0 else -1))
        nn.normalize();p=p+nn*off
    return p+HC
def patch(name,a0,a1,lo,hi,off,m,na=60,ne=10,edge=0):
    V=[];F=[]
    for i in range(na+1):
        az=a0+(a1-a0)*i/na;l,h=lo(az),hi(az)
        for k in range(ne+1):
            u=k/ne;o=off if not edge else off*(1-max(abs(2*u-1),abs(2*i/na-1))**14)+edge*(max(abs(2*u-1),abs(2*i/na-1))**14)
            V.append(shell(az,l+(h-l)*u,o))
    for i in range(na):
        for k in range(ne):j=i*(ne+1)+k;F.append((j,j+ne+1,j+ne+2,j+1))
    o=D.objects.new(name,D.meshes.new(name));o.data.from_pydata([tuple(v) for v in V],[],F);C.collection.objects.link(o);o.data.materials.append(M[m])
    for p in o.data.polygons:p.use_smooth=True
    return o
bump=lambda az,w:max(0,1-(abs(az)/w)**2)
LOW=lambda az:-54+10*max(0,math.cos(math.radians(az)))-6*max(0,-math.cos(math.radians(az)))
H=[patch('shell',-180,180,LOW,lambda a:90,0,'HELMET',na=96,ne=48)]
H.append(patch('trim',-180,180,lambda a:LOW(a)-3,lambda a:LOW(a)+4.5,.0035,'INK',na=80,ne=4,edge=-.004))
vlo=lambda a:-13+9*(abs(a)/98)**2.2;vhi=lambda a:27-10*(abs(a)/98)**2.4
H.append(patch('seal',-101,101,lambda a:vlo(a)-3.0,lambda a:vhi(a)+3.0,.0022,'INK',na=80,ne=16,edge=-.001))
vis=patch('visor',-97,97,vlo,vhi,.0062,'VISOR',na=80,ne=16,edge=.001);H.append(vis)
H.append(patch('strip',-86,86,lambda a:vhi(a)-8.5,lambda a:vhi(a)-.8,.0070,'INK',na=70,ne=5,edge=.0055))
# paint: a dark wedge on the chin, a gold line over the visor, a dark crown stripe
H.append(patch('chin',-52,52,lambda a:LOW(a)+3,lambda a:-24-17*(abs(a)/52)**1.5,.0008,'INK',na=50,ne=8))
H.append(patch('line',-132,132,lambda a:vhi(a)+6.5,lambda a:vhi(a)+6.5+3.2*max(.05,1-(abs(a)/132)**3),.0010,'GOLD',na=90,ne=3))
def crown(name,w0,off,m,a0=40,a1=205):
    V=[];F=[];N=60;K=6
    for i in range(N+1):
        t=math.radians(a0+(a1-a0)*i/N)
        for k in range(K+1):
            y=(2*k/K-1)*w0*(.35+.65*math.sin(math.pi*min(1,.18+i/N*.9)));d=Vector((math.cos(t),y,math.sin(t))).normalized();V.append(shell(math.degrees(math.atan2(d.y,d.x)),math.degrees(math.asin(max(-1,min(1,d.z)))),off))
    for i in range(N):
        for k in range(K):j=i*(K+1)+k;F.append((j,j+1,j+K+2,j+K+1))
    o=obj(name,V,F,m);return o
H.append(crown('crown',.30,.0009,'INK'));H.append(crown('crown2',.055,.0016,'STRIPE'))
# air inlets, visor screws, chin vents, small spoiler at the back
for s in (1,-1):
    H.append(patch('in',s*16-5,s*16+5,lambda a:44,lambda a:50,.0065,'CARBON',na=8,ne=5,edge=-.001))
    p=shell(s*93,5,.003);q=(shell(s*93,5,.02)-shell(s*93,5,0)).normalized();b=lathe('scr',[(0,.0001),(0,.017),(.006,.0155),(.0075,.010),(.0075,.0001)],'CARBON',n=26);b.data.transform(Matrix.Translation(p)@Vector((0,1,0)).rotation_difference(q).to_matrix().to_4x4());H.append(b)
    for k in range(3):H.append(patch('vent',s*(7+8*k)-2.6,s*(7+8*k)+2.6,lambda a:-39,lambda a:-33,.0035,'DARK',na=5,ne=6,edge=-.001))
sp=patch('spoil',138,222,lambda a:24,lambda a:38,.0,'CARBON',na=30,ne=6)
for i,v in enumerate(sp.data.vertices):
    u=(i%7)/6;a=((i//7)/30*2-1);d=(v.co-HC).normalized();v.co=v.co+Vector((-1,0,.25)).normalized()*(.026*math.sin(math.pi*u)**.8*(1-a*a)**.7+.001)
H.append(sp)
# ---------- steering wheel ----------
sw=[box('swp',(0,0,0),(.028,.19,.115),'CARBON',.014),box('scr',(-.016,0,.018),(.004,.088,.052),'INK',.001)]
for s in (1,-1):sw+=[tube('grip',[(0,s*.10,.055),(-.004,s*.135,.045),(-.006,s*.142,0),(-.002,s*.125,-.055)],.016,'INK',n=12,seg=5),box('pad',(.02,s*.095,.01),(.006,.07,.05),'GOLD',.002)]
cols=['STRIPE','LAMP','SCREEN','GOLD','METAL','LAMP']
for i in range(6):
    s=1 if i%2 else -1;k=i//2;b=lathe('btn',[(0,.0001),(0,.0075),(.006,.0068),(.0065,.0001)],cols[i],n=14);b.data.transform(Matrix.Translation((-.0155,s*(.062+.004*k),.036-.03*k))@Matrix.Rotation(math.pi/2,4,'Z'));sw.append(b)
for i in range(3):
    b=lathe('rot',[(0,.0001),(0,.012),(.010,.011),(.011,.0001)],'GOLD' if i==1 else 'METAL',n=18);b.data.transform(Matrix.Translation((-.0155,-.034+.034*i,-.034))@Matrix.Rotation(math.pi/2,4,'Z'));sw.append(b)
for i in range(9):sw.append(box('led',(-.0165,-.04+.01*i,.052),(.003,.0065,.005),'LAMP' if i>5 else 'STRIPE' if i>2 else 'SCREEN',.0005))
steer=join('SteeringWheel',sw);steer.data.transform(Matrix.Rotation(.32,4,'Y'));steer.location=(.385,0,.612)
# ---------- lettering ----------
font=D.fonts.load(sys.argv[1])
def text(t,size,target,mt,axis,place,m='INK',off=.0016,shear=.18):
    cu=D.curves.new('t','FONT');cu.body=t;cu.font=font;cu.size=size;cu.align_x='CENTER';cu.align_y='CENTER';cu.shear=shear;cu.resolution_u=4;o=D.objects.new('t',cu);C.collection.objects.link(o);active(o);bpy.ops.object.convert(target='MESH');o=C.object
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=bm.faces)
    for _ in range(3):
        long=[e for e in bm.edges if e.calc_length()>.035]
        if long:bmesh.ops.subdivide_edges(bm,edges=long,cuts=1);bmesh.ops.triangulate(bm,faces=bm.faces)
    bm.to_mesh(o.data);bm.free();o.data.transform(place);tr=BVHTree.FromObject(target,C.evaluated_depsgraph_get());bad=0
    for v in o.data.vertices:
        h=tr.ray_cast(v.co-Vector(axis)*.6,Vector(axis),1.4)
        if h[0]:v.co=h[0]-Vector(axis)*off
        else:bad+=1
    o.data.materials.clear();o.data.materials.append(M[m]);print('text',t,'missed',bad,len(o.data.vertices));return o
def basis(right,up,pos):
    r=Vector(right).normalized();u=Vector(up).normalized();n=r.cross(u);return Matrix.Translation(pos)@Matrix((r,u,n)).transposed().to_4x4()
C.view_layer.update()
T=[]
for s in (1,-1):
    pass
podR=mirror(podL);podR.name='SidepodR';C.view_layer.update()
# left side is +Y: seen from there, the front of the car (+X) is on the left
tl=text('AETHER',.205,podL,0,(0,-1,0),basis((-1,0,0),(0,0,1),(-.33,.8,.40)));tr_=text('AETHER',.205,podR,0,(0,1,0),basis((1,0,0),(0,0,1),(-.33,-.8,.40)))
podL=join('SidepodL',[podL,tl]);podR=join('SidepodR',[podR,tr_])
cl=text('07',.165,cover,0,(0,-1,0),basis((-1,0,0),(0,0,1),(-1.62,.5,.815)));cr=text('07',.165,cover,0,(0,1,0),basis((1,0,0),(0,0,1),(-1.62,-.5,.815)));cover=join('EngineCover',[cover,cl,cr])
nt=text('07',.17,nose,0,(0,0,-1),basis((0,1,0),(-1,0,0),(2.26,0,.6)),shear=0);nose=join('Nose',[nose,nt])
rt=text('AETHER',.082,rearwing,0,(1,0,0),basis((0,-1,0),(0,0,1),(-2.9,0,.925)));rearwing=join('RearWing',[rearwing,rt])
hs=H[0]
H+=[text('07',.062,hs,0,(0,-1,0),basis((-1,0,0),(0,0,1),(-.105,.4,.775)),off=.0018),text('07',.062,hs,0,(0,1,0),basis((1,0,0),(0,0,1),(-.105,-.4,.775)),off=.0018)]
H.append(text('AETHER',.0165,vis,0,(-1,0,0),basis((0,1,0),(0,0,1),(.4,0,.8325)),'WHITE',off=.0024,shear=0))
for s in (1,-1):G.append(text('07',.05,suit,0,(0,-s,0),basis((-s,0,0),(0,0,1),(.018,s*.6,.50)),off=.003))
for s in (1,-1):G.append(text('AETHER',.052,suit,0,(0,-s,0),basis((-s,0,0),(0,0,1),(.50,s*.6,.425)),off=.003))
driver=join('Driver',[suit]+G+gl+bo+H)
# ---------- colour: silver that turns the way titanium does in heat ----------
ramp=[(2.9,(.80,.80,.79)),(.95,(.78,.77,.74)),(.25,(.86,.70,.36)),(-.35,(.84,.38,.16)),(-.85,(.60,.12,.26)),(-1.35,(.27,.09,.44)),(-1.85,(.05,.13,.55)),(-2.6,(.04,.38,.62))]
def heat(x):
    for (a,c),(b,d) in zip(ramp,ramp[1:]):
        if x>=b:
            t=min(1,max(0,(a-x)/(a-b)));t=t*t*(3-2*t);return Vector(c).lerp(Vector(d),t)
    return Vector(ramp[-1][1])
C.view_layer.update();objs=[o for o in D.objects if o.type=='MESH'];dg=C.evaluated_depsgraph_get()
V=[];F=[]
for o in objs:
    b=len(V);V+=[o.matrix_world@v.co for v in o.data.vertices];F+=[[b+i for i in p.vertices] for p in o.data.polygons]
V+=[Vector((-6,-6,0)),Vector((6,-6,0)),Vector((6,6,0)),Vector((-6,6,0))];F.append([len(V)-4,len(V)-3,len(V)-2,len(V)-1])
tree=BVHTree.FromPolygons(V,F);rays=[]
for i in range(26):
    z=1-(i+.5)/26*.98;a=i*2.399963;r=math.sqrt(1-z*z);rays.append(Vector((r*math.cos(a),r*math.sin(a),z)))
tot=0
def tree_of(o):return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons])
whole=tree
for o in objs:
    tree=tree_of(o) if o.name=='Driver' else whole # he is seen outside the car too, so the car must not darken him
    me=o.data;mw=o.matrix_world;rot=mw.to_3x3();ao=[]
    for v in me.vertices:
        n=(rot@v.normal).normalized();q=Vector((0,0,1)).rotation_difference(n);p=mw@v.co+n*.004;hit=0
        for r in rays:
            h=tree.ray_cast(p,q@r,.55)
            if h[0]:hit+=1-h[3]/.55*.8
        ao.append(max(.16,1-hit/len(rays)*1.05)**1.15)
    col=me.color_attributes.new('Col','FLOAT_COLOR','CORNER');me.color_attributes.active_color=col
    uv=me.uv_layers.new(name='UV')
    for p in me.polygons:
        body=me.materials[p.material_index].name=='BODY';N=p.normal;ax=max(range(3),key=lambda i:abs(N[i]))
        for li,vi in zip(p.loop_indices,p.vertices):
            w=mw@me.vertices[vi].co;a=ao[vi];c=Vector((1,1,1));a=.42+.58*a if body else a
            if body:c=heat(w.x+.35*(w.z-.4)+.05*math.sin(w.x*5+w.y*4))
            mn=me.materials[p.material_index].name
            if mn=='HELMET':c=heat(-(-.02-w.x)*11+.95-(w.z-.785)*3.2)*1.08
            if mn=='SUIT' and abs(w.y)>.14 and w.x>.03 and w.x<.36 and w.z>.44 and abs(w.y)<.30 and w.z>.44+max(0,w.x-.12)*.6:c=Vector((1,1,1)).lerp(heat(.55-(w.x-.05)*9.5)*1.15,min(1,max(0,(w.x-.03)/.05)))
            col.data[li].color=(*(c*a),1);u=(w.y,w.z) if ax==0 else (w.x,w.z) if ax==1 else (w.x,w.y);uv.data[li].uv=(u[0]*8,u[1]*8)
    t=sum(len(p.vertices)-2 for p in me.polygons);tot+=t;print(o.name,len(me.vertices),t)
print('triangles',tot)
tree=whole
import json
def smooth(a,k):
    for _ in range(k):a=[a[0]]+[(a[i-1]+2*a[i]+a[i+1])/4 for i in range(1,len(a)-1)]+[a[-1]]
    return a
lines=[];N=96;xs=[4.6-9.6*i/(N-1) for i in range(N)]
for y0 in (0,.12,-.12,.26,-.26,.42,-.42,.60,-.60,.80,-.80):
    base=.30+.10*(1-abs(y0));top=[]
    for x in xs:
        z=0
        for d in (-.02,0,.02):
            h=tree.ray_cast(Vector((x,y0+d,3)),Vector((0,0,-1)));z=max(z,h[0].z if h[0] else 0)
        top.append(z)
    env=[max(top[max(0,i-1):i+2])+.035 for i in range(N)];p=[max(base,e) for e in env]
    for _ in range(26):p=[max(e if e>base else 0,q) for e,q in zip(env,smooth(p,2))]
    p=smooth(p,3);lines.append([[round(x,3),round(z+.10*max(0,-x-2.5)**.8,3),round(-y0,3)] for x,z in zip(xs,p)])
for z0 in (.17,.34,.50):
    for sg in (1,-1):
        o=[]
        for x in xs:
            h=tree.ray_cast(Vector((x,sg*3,z0)),Vector((0,-sg,0)));o.append(abs(h[0].y) if h[0] and abs(h[0].y)>.05 else .3)
        env=[max(o[max(0,i-1):i+2])+.04 for i in range(N)];p=[max(.55,e) for e in env]
        for _ in range(26):p=[max(e,q) if e>.55 else q for e,q in zip(env,smooth(p,2))]
        p=smooth(p,3);lines.append([[round(x,3),round(z0+.06*max(0,-x-2.5),3),round(-sg*y,3)] for x,y in zip(xs,p)])
json.dump(lines,open('air.json','w'),separators=(',',':'))
bpy.ops.wm.save_as_mainfile(filepath='car.blend')
for o in objs:o.select_set(True)
bpy.ops.export_scene.gltf(filepath='car.glb',export_format='GLB',export_apply=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_yup=True,use_selection=True,export_animations=False)
