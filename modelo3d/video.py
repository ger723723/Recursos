"""python video.py carpeta [paso]  -> cuadros PNG + labels.json. 20 cuadros por segundo."""
import bpy, sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa, render, foto
from casa import V, PA, R
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
FPS=20; out=sys.argv[1]; paso=int(sys.argv[2]) if len(sys.argv)>2 else 1; os.makedirs(out,exist_ok=True)
casa.construir(); foto.cielo(91,1); cam=render.setup(6); s=bpy.context.scene; c=s.cycles
c.max_bounces=4; c.diffuse_bounces=3; c.glossy_bounces=2; c.use_adaptive_sampling=False; c.denoising_quality='BALANCED'
s.render.resolution_x,s.render.resolution_y=960,540; s.view_settings.use_white_balance=True
ease=lambda t:(lambda u:u*u*(3-2*u))(max(0,min(1,t)))
def smooth(keys, t):
    """Catmull-Rom sobre (tiempo, x,y,z)"""
    if t<=keys[0][0]: return keys[0][1:]
    if t>=keys[-1][0]: return keys[-1][1:]
    i=max(k for k in range(len(keys)-1) if keys[k][0]<=t); a,b=keys[i],keys[i+1]; p=keys[max(0,i-1)]; q=keys[min(len(keys)-1,i+2)]
    h=b[0]-a[0]; u=(t-a[0])/h; r=[]
    for j in (1,2,3):
        m0=(b[j]-p[j])/max(1e-6,b[0]-p[0]); m1=(q[j]-a[j])/max(1e-6,q[0]-a[0])
        if i==0: m0=0
        if i+1==len(keys)-1: m1=0
        r.append((2*u**3-3*u**2+1)*a[j]+(u**3-2*u**2+u)*h*m0+(-2*u**3+3*u**2)*b[j]+(u**3-u**2)*h*m1)
    return tuple(r)
# ---- escena 1: la obra se arma por niveles
G1=('PB','PB_M','P_entrada','P_toilette'); G2=('PA','PA_M','P_bano','P_dormi2','P_principal','DECK','DECK_M'); G3=('TECHO',)
emp={}
for n,g in ((1,G1),(2,G2),(3,G3)):
    e=bpy.data.objects.new(f'g{n}',None); s.collection.objects.link(e); emp[n]=e
    for k in g:
        for o in casa.COL[k].objects: o.parent=e
LUZ=('LUZ_PB','LUZ_PA')
def armado(t):
    entra={1:1.6,2:5.6,3:9.8}; hid=set(LUZ)|({'PATIO'} if t<1.6 else set())
    for n,g in ((1,G1),(2,G2),(3,G3)):
        u=(t-entra[n])/1.3; emp[n].location.z=9*(1-ease(u))**1.6 if u<1 else 0
        if u<=0: hid|=set(g)
    render.oculta(hid); a=math.radians(62+13*ease(t/13)); el=ease((t-9.6)/2.6); r=1300+150*el; h=2150-1560*el
    eye=(430+r*math.cos(a)*-.9, 430+r*math.sin(a)*.95, h); m=lambda p,q: tuple(i+(j-i)*el for i,j in zip(p,q))
    a0=math.radians(62+13*ease(t/13)); eye=m((430-1300*math.cos(a0)*.9,430+1300*math.sin(a0)*.95,2150),(-330,1330,960)); render.aim(cam,eye,m((425,430,120),(400,540,230))); cam.data.lens=35.5-7.5*el; cam.data.clip_start=.03
    s.view_settings.exposure=-.1; s.view_settings.white_balance_temperature=7000
    L=[]
    if .3<t<1.7: L+=[('Cocina existente',(630,600,0)),('Patio',(190,700,0))]
    if 3.0<t<5.6: L+=[('Living comedor · 25,4 m²',(255,215,0)),('Toilette',(520,100,250)),('Escalera',(765,120,70)),('Entrada',(105,440,0)),('Cocina',(630,560,0))]
    if 7.0<t<9.7: L+=[('Baño · 3,00 × 2,00',(150,110,PA)),('Dormitorio 2 · 3,00 × 2,80',(200,400,PA)),('Principal · 13,9 m²',(640,310,PA)),('Pasillo',(380,250,PA)),('Escalera',(620,70,PA)),('Deck · 12,9 m²',(620,660,PA))]
    return L
# ---- escena 2: recorrido, a la altura de los ojos
h=152; Z=PA+h
OJO=[(0,66,1230,158),(1.4,72,900,155),(2.6,100,570,h),(4.2,104,400,h),(5.6,150,262,h),(7.6,330,246,h),(9.6,560,285,h),(11.2,735,300,h),(12.4,778,225,h+10),(13.8,776,92,4*R+h),(15.0,715,68,5*R+h),(18.0,470,66,15*R+h),(19.3,388,72,Z),(20.4,380,130,Z),(21.8,386,320,Z),(22.7,418,424,Z),(23.8,434,525,Z),(25.0,470,690,Z),(26.5,455,775,Z)]
MIRA=[(0,150,430,185),(1.4,170,430,175),(2.6,120,200,150),(4.2,130,60,130),(5.0,300,60,120),(6.0,470,120,115),(7.6,640,200,115),(9.6,790,130,110),(11.2,778,90,130),(12.4,775,0,150),(13.8,600,55,215),(15.0,440,66,PA+60),(18.0,300,68,PA+140),(19.3,365,190,PA+135),(20.4,382,420,PA+130),(22.6,470,680,PA+125),(23.8,640,800,PA+110),(25.2,760,620,PA+115),(26.5,620,500,PA+135)]
def paseo(t):
    render.oculta(('P_toilette',) if False else ()); 
    for e in emp.values(): e.location.z=0
    render.aim(cam,smooth(OJO,t),smooth(MIRA,t)); cam.data.lens=19; cam.data.clip_start=.03
    dentro=ease((t-2.4)/1.8)*(1-ease((t-22.6)/1.6)); s.view_settings.exposure=.1+.9*dentro; s.view_settings.white_balance_temperature=7200-1900*dentro
    return []
def toma(hid, e0, e1, m0, m1, lens, ex=1.0, corte=.03):
    def f(t):
        u=min(1,t/3.5); render.oculta(hid); render.aim(cam,tuple(a+(b-a)*u for a,b in zip(e0,e1)),tuple(a+(b-a)*u for a,b in zip(m0,m1)),True,lens); cam.data.lens=lens; cam.data.clip_start=corte
        s.view_settings.exposure=ex; s.view_settings.white_balance_temperature=5300 if ex>.5 else 7200; return []
    return f
P=PA
ESC=[('armado',13,armado),('paseo',26.5,paseo),
 ('principal',4,toma(('P_principal',),(215,300,P+150),(215,336,P+150),(760,316,P+112),(760,326,P+112),27.5,1.3,2.79)),
 ('dormi2',4,toma(('P_dormi2',),(-235,358,P+152),(-235,384,P+152),(300,366,P+108),(300,370,P+108),34,1.3,2.56)),
 ('bano',3,toma(('P_bano',),(318,196,P+150),(294,192,P+148),(110,80,P+92),(100,85,P+92),16,.95)),
 ('cocina',3,toma((),(640,215,152),(650,330,152),(640,640,118),(665,640,116),19,.95)),
 ('cocina2',3,toma(('P_cocina',),(408,592,155),(432,600,154),(700,612,108),(705,610,108),17,.95)),
 ('patio',3,toma((),(70,530,160),(88,580,160),(285,800,88),(285,790,88),18,.35))]
if __name__=='__main__':
    k=0; lab={}; t0=time.time()
    for n,d,f in ESC:
        for i in range(int(d*FPS)):
            p=f'{out}/{k:05d}.png'
            if k%paso==0:
                L=f(i/FPS); bpy.context.view_layer.update()
                lab[k]=dict(esc=n,t=i/FPS,L=[(x,w2c(s,cam,Vector(V(*q))).x,1-w2c(s,cam,Vector(V(*q))).y) for x,q in L])
                if not os.path.exists(p): s.render.filepath=p; bpy.ops.render.render(write_still=True)
            k+=1
        json.dump(lab,open(f'{out}/labels.json','w')); print('>>',n,k,round(time.time()-t0),flush=True)
