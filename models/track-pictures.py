# Pictures for the circuit: sky, crowd, boards, garages, fence. python track-pictures.py font.ttf outdir
import sys,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
FONT,OUT=sys.argv[1],sys.argv[2];rng=np.random.default_rng(7)
def font(size,w=900,wd=120):
    f=ImageFont.truetype(FONT,size)
    try:f.set_variation_by_axes([wd,w]) 
    except Exception:pass
    return f
# ---- sky: a cylinder of 360 degrees, from 3 degrees below the horizon to 72 above
W,H=4096,1024;lo,hi=math.radians(-3),math.radians(72)
az=(np.arange(W)/W*2-1)*math.pi;el=hi-(np.arange(H)+.5)/H*(hi-lo);A,E=np.meshgrid(az,el);sun=.035
cosd=np.cos(E)*np.cos(A)*math.cos(sun)+np.sin(E)*math.sin(sun);d=np.arccos(np.clip(cosd,-1,1))
def mix(a,b,t):return a+(b-a)*t[...,None]
def col(*c):return np.array(c,float)
h=np.clip(E/(math.pi/2),0,1);base=np.zeros((H,W,3))
stops=[(0,col(.62,.30,.17)),(.035,col(.58,.27,.19)),(.09,col(.36,.19,.21)),(.18,col(.17,.13,.22)),(.34,col(.065,.075,.17)),(.6,col(.024,.034,.095)),(1,col(.012,.018,.055))]
for (a,c),(b,e) in zip(stops,stops[1:]):
    m=(h>=a)&(h<=b);t=np.clip((h-a)/(b-a),0,1);base[m]=mix(c,e,t)[m]
west=(1+np.cos(A))/2;base*=(.42+.85*west**1.5)[...,None];base+=np.exp(-d*3.0)[...,None]*col(.75,.30,.10)+np.exp(-d*9)[...,None]*col(1.5,.72,.28)
def noise(x,y,seed):
    r=np.random.default_rng(seed);G=r.random((256,256));xi=np.floor(x).astype(int);yi=np.floor(y).astype(int);fx=x-xi;fy=y-yi;fx=fx*fx*fx*(fx*(fx*6-15)+10);fy=fy*fy*fy*(fy*(fy*6-15)+10)
    g=lambda i,j:G[(yi+j)&255,(xi+i)&255];return (g(0,0)*(1-fx)+g(1,0)*fx)*(1-fy)+(g(0,1)*(1-fx)+g(1,1)*fx)*fy
def fbm(x,y,o,seed):
    s=0;a=.5
    for i in range(o):s=s+a*noise(x,y,seed+i);x,y=x*2.03+3.1,y*2.03+1.7;a*=.5
    return s
def clouds(scale,stretch,seed,th,soft,ex,ey):
    r=1/np.maximum(np.sin(np.maximum(E,0))+.045,.03);x=np.cos(E)*np.cos(A)*r*scale+ex;y=np.cos(E)*np.sin(A)*r*scale*stretch+ey
    wx=fbm(x*.7+9,y*.7,3,seed+50);x=x+wx*1.4;y=y+fbm(x*.7,y*.7+5,3,seed+60)*1.4;n=fbm(x,y,7,seed);n2=fbm(x+.10,y,7,seed);return np.clip((n-th)/soft,0,1),np.clip((n-n2)*9+.5,0,1)
for sc,st,sd,th,so,op in ((1.15,2.6,11,.50,.22,.85),(2.6,3.4,31,.53,.2,.6)):
    c,l=clouds(sc,st,sd,th,so,4,7);c=c**1.2*op*np.clip((E+.0)/.05,0,1);dark=base*.42+col(.030,.024,.040);warm=np.exp(-d*1.25)[...,None]*col(1.25,.42,.20)+np.exp(-np.maximum(E,0)*3.2)[...,None]*col(.24,.085,.085)
    lit=dark+warm*(.25+1.0*l)[...,None]*(1-.45*c)[...,None];base=mix(base,lit,c)
# far hills and trees
def ridge(amp,off,seed,f):
    x=A[0]/(2*math.pi)*f;n=0
    for i,(k,a) in enumerate(((1,.5),(2,.25),(5,.13),(13,.07),(37,.04))):
        K=int(f*k);g=np.random.default_rng(seed+i).random(K);q=(A[0]/(2*math.pi)+.5)*K;j=np.floor(q).astype(int);t=q-j;t=t*t*(3-2*t);n=n+a*(g[j%K]*(1-t)+g[(j+1)%K]*t)
    return off+amp*n
for amp,off,sd,f,c in ((.055,.004,3,9,col(.150,.078,.090)),(.026,.002,20,40,col(.115,.066,.070)),(.016,.0005,40,150,col(.070,.043,.048))):
    R=ridge(amp,off,sd,f);m=np.clip((R[None,:]-E)/(.0015),0,1);k=c*(.5+1.1*west[...,None]**2);base=base*(1-m[...,None])+k*m[...,None]
base+=np.exp(-np.abs(E-.004)/.018)[...,None]*col(.10,.045,.035)*west[...,None]
s=np.clip(base,0,1);s=np.where(s<=.0031308,s*12.92,1.055*s**(1/2.4)-.055);s=s+(rng.random(s.shape)-.5)/255*1.6
Image.fromarray((np.clip(s,0,1)*255).astype('uint8')).save(f'{OUT}/sky.webp',quality=86,method=6)
# ---- one sheet: boards, two rows of people, garages and windows
T=Image.new('RGBA',(2048,1024),(0,0,0,0));D=ImageDraw.Draw(T)
heat=[(0,(236,232,224)),(.25,(232,190,110)),(.5,(214,92,70)),(.72,(122,50,150)),(1,(30,90,200))]
def ramp(t):
    for (a,c),(b,e) in zip(heat,heat[1:]):
        if t<=b:k=(t-a)/(b-a);return tuple(int(c[i]+(e[i]-c[i])*k) for i in range(3))
    return heat[-1][1]
x=0;kinds=['ink','heat','white','orange']
for i,k in enumerate(kinds):
    w=512
    if k=='heat':
        for q in range(w):D.line([(x+q,0),(x+q,191)],fill=ramp(q/w))
    else:D.rectangle([x,0,x+w,191],fill={'ink':(16,22,40),'white':(232,230,224),'orange':(214,88,34)}[k])
    t='AETHER' if i%2==0 else 'AETHER 07';f=font(82 if i%2==0 else 66);b=D.textbbox((0,0),t,font=f);D.text((x+w/2-(b[2]+b[0])/2,96-(b[3]+b[1])/2),t,font=f,fill=(240,238,232) if k in('ink','orange') else (16,20,34));D.rectangle([x+w-3,0,x+w,191],fill=(8,8,12));x+=w
skins=[(236,200,172),(206,158,122),(158,108,76),(110,72,50),(246,214,190)];cl=[(222,222,226),(24,28,44),(196,46,40),(30,80,176),(232,122,34),(60,62,70),(240,196,60),(120,130,146),(24,24,28),(236,236,238),(150,40,46)]
for row in (192,448):
    S=Image.new('RGBA',(2048*2,512),(0,0,0,0));d2=ImageDraw.Draw(S)
    for layer in range(2):
        n=62;off=layer*.5
        for i in range(n):
            if rng.random()<.07:continue
            cx=(i+off+rng.uniform(-.16,.16))*4096/n;k=.62 if layer==0 else 1;sc=rng.uniform(.92,1.08);top=(150 if layer==0 else 210)+rng.uniform(-24,24);c=cl[rng.integers(len(cl))];c=tuple(int(v*(.6 if layer==0 else 1)) for v in c);sk=skins[rng.integers(len(skins))];sk=tuple(int(v*(.65 if layer==0 else .95)) for v in sk);r=17*sc
            up=rng.random()
            if up<.16:
                for s in (-1,1):d2.line([(cx+s*30*sc,top+66),(cx+s*42*sc,top+4),(cx+s*rng.uniform(18,46),top-54)],fill=c,width=15);d2.ellipse([cx+s*36-9,top-66,cx+s*36+9,top-46],fill=sk)
            elif up<.24:d2.line([(cx+30*sc,top+66),(cx+44*sc,top-30)],fill=c,width=15);d2.rectangle([cx+8,top-96,cx+82,top-52],fill=cl[rng.integers(len(cl))])
            d2.rounded_rectangle([cx-36*sc,top+34*sc,cx+36*sc,540],24,fill=c);d2.rounded_rectangle([cx-9,top+20,cx+9,top+44],4,fill=sk);d2.ellipse([cx-r,top-r*1.2,cx+r,top+r*1.3],fill=sk)
            q=rng.random();hc=cl[rng.integers(len(cl))] if q<.45 else (30,22,18);d2.pieslice([cx-r-2,top-r*1.4,cx+r+2,top+r*.9],180,360,fill=hc)
            if q<.45:d2.rectangle([cx-r-2,top-5,cx+r+9,top+1],fill=hc)
            d2.polygon([(cx+8,top+40),(cx+36*sc,top+60),(cx+36*sc,540),(cx+16,540)],fill=tuple(int(v*.78) for v in c))
    S=S.resize((2048,256),Image.LANCZOS);r_,g_,b_,a_=S.split();rgb=Image.merge('RGB',(r_,g_,b_));gr=rgb.convert('L').convert('RGB');S=Image.merge('RGBA',(*Image.blend(gr,rgb,.62).split(),a_));T.paste(S,(0,row))
def glow(img,box,c,r):
    m=Image.new('L',img.size,0);ImageDraw.Draw(m).rectangle(box,fill=255);m=m.filter(ImageFilter.GaussianBlur(r));img.paste(Image.new('RGB',img.size,c),(0,0),m)
for g in range(3):
    G=Image.new('RGB',(512,320));p=np.zeros((320,512,3));yy,xx=np.mgrid[0:320,0:512];lit=np.exp(-((yy-20)/260)**2)*(.75+.25*np.cos((xx-256)/220))
    p[:]=np.array([(214,220,230),(206,212,226),(228,224,216)][g])*lit[...,None];G=Image.fromarray(p.astype('uint8'));d3=ImageDraw.Draw(G)
    d3.polygon([(0,320),(512,320),(430,236),(82,236)],fill=(112,116,126));d3.polygon([(0,0),(82,30),(82,236),(0,320)],fill=(150,156,170));d3.polygon([(512,0),(430,30),(430,236),(512,320)],fill=(140,146,160));d3.rectangle([82,30,430,236],fill=[(26,34,62),(34,38,50),(60,28,60)][g])
    f=font(44);d3.text((256,64),'AETHER',font=f,fill=(236,232,224),anchor='mm')
    for q in range(4):d3.rectangle([104+q*80,96,170+q*80,140],fill=[(80,170,230),(60,200,150),(230,150,70),(120,140,240)][(q+g)%4]);d3.line([(110+q*80,128),(130+q*80,112),(146+q*80,122),(164+q*80,104)],fill=(240,240,240),width=2)
    for q in range(9):
        cx=30+q*56+rng.uniform(-14,14);t=170+rng.uniform(-8,30);k=1+(t-170)/90;c=[(20,26,44),(210,208,202),(204,88,40)][rng.integers(3)];d3.rounded_rectangle([cx-13*k,t+15*k,cx+13*k,t+58*k],8,fill=c);d3.rectangle([cx-10*k,t+55*k,cx+10*k,t+100*k],fill=(18,20,30));d3.ellipse([cx-7*k,t-3*k,cx+7*k,t+14*k],fill=skins[rng.integers(5)])
    for q in range(3):d3.rounded_rectangle([110+q*110,190,170+q*110,240],6,fill=[(180,40,36),(40,44,56),(180,40,36)][q])
    glow(G,[60,0,452,10],(255,255,255),12);T.paste(G,(g*512,704))
Wn=Image.new('RGB',(512,320),(20,24,34));d4=ImageDraw.Draw(Wn)
for i in range(8):
    a=i*64;b=rng.uniform(.35,1);d4.rectangle([a+3,8,a+61,312],fill=(int(255*b),int(196*b),int(128*b)))
    d4.rectangle([a+3,8,a+61,60],fill=(int(255*min(1,b*1.1)),int(226*b),int(170*b)))
    for q in range(rng.integers(1,4)):cx=a+rng.uniform(12,52);t=rng.uniform(150,176);d4.ellipse([cx-9,t,cx+9,t+22],fill=(40,28,26));d4.rounded_rectangle([cx-16,t+20,cx+16,320],9,fill=(32,26,34))
    d4.rectangle([a,0,a+3,320],fill=(14,16,22));d4.rectangle([a,228,a+64,233],fill=(150,150,156))
T.paste(Wn,(1536,704));T.save(f'{OUT}/sheet.webp',quality=84,method=6)
F=Image.new('RGBA',(512,512),(150,155,165,0));d5=ImageDraw.Draw(F)
for i in range(-8,17):
    for s in (1,-1):d5.line([(i*64,0 if s>0 else 512),(i*64+512,512 if s>0 else 0)],fill=(170,176,186,255),width=9)
F.resize((128,128),Image.LANCZOS).save(f'{OUT}/fence.png')
