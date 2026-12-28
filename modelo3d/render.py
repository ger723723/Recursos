"""python render.py salida/ escala muestras vista1 vista2 ..."""
import bpy, sys, math, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa, foto
from casa import V, PA
from mathutils import Vector
E=165
# nombre: (ojo, mira, lente mm (sensor 36), ancho, alto, exposición, colecciones ocultas, orto)
VISTAS = {
 'exterior':  ((78,838,160),(222,440,262),15.5,1300,1600,.15,(),0),
 'patio':     ((52,560,162),(285,800,85),18,1600,1100,.4,(),0),
 'exterior2': ((-330,1330,900),(400,560,190),30,1600,1100,-.1,(),0),
 'terreno':   ((-1750,3000,2500),(330,1480,0),36,1800,1200,-.1,(),0),
 'deck':      ((440,560,PA+158),(700,740,PA+80),20,1600,1100,0,(),0),
 'maqueta_pb':((60,1130,2500),(430,395,60),0,1500,1400,0,('PA','PA_M','LUZ_PA','LUZ_PB','TECHO','DECK','DECK_M','P_bano','P_dormi2','P_principal'),1210),
 'maqueta_pa':((60,1130,2750),(430,395,330),0,1500,1400,0,('TECHO','LUZ_PA'),1210),
 'maqueta_patio':((190,980,1900),(190,650,0),0,1500,1300,.35,('PA','PA_M','LUZ_PA','LUZ_PB','TECHO','DECK','DECK_M','P_bano','P_dormi2','P_principal'),760),
 'living':    ((105,395,150),(400,130,108),18,1600,1100,1.05,('P_entrada',),0),
 'comedor':   ((410,215,150),(190,390,105),18,1600,1100,1.05,('P_entrada',),0),
 'escalera':  ((470,395,155),(745,95,120),19,1300,1400,1.05,('P_toilette',),0),
 'cocina':    ((640,212,152),(640,640,118),19,1600,1100,.95,(),0),
 'cocina2':   ((412,600,155),(700,612,108),17,1600,1100,.95,('P_cocina',),0),
 'pasillo':   ((385,30,PA+155),(379,500,PA+112),19,1100,1400,1.05,(),0),
 'principal': ((215,318,PA+150),(760,322,PA+112),26.8,1600,1100,1.3,('P_principal',),0),
 'dormi2':    ((-235,372,PA+152),(300,368,PA+108),33,1600,1100,1.3,('P_dormi2',),0),
 'bano':      ((316,196,PA+150),(110,75,PA+90),15,1600,1100,.95,('P_bano',),0),
 'toilette':  ((455,215,150),(556,60,82),16,1100,1300,1.05,('P_toilette',),0),
}
CORTE = {'principal':2.79,'dormi2':2.56}   # la cámara está fuera del cuarto y se corta la pared que lo tapa
RECTAS = set(VISTAS)-{'exterior2','maqueta_pb','maqueta_pa','terreno','maqueta_patio'}   # verticales a plomo (lente descentrada)
ROT = {'terreno':{'Calle':(-350,3050,0),'Dep 3':(425,2360,300),'Cochera':(220,1800,0),'Dep 2':(560,1000,340),'Patio Dep 1':(150,700,0),'Dúplex nuevo|Dep 1':(425,260,590),'Pasaje comunero':(-140,1330,0)},
 'maqueta_patio':{'Entrada|al living':(105,400,0),'Puerta|de la cocina':(410,590,0),'Mesa|para cuatro':(222,703,75),'Cantero':(24,660,60),'Paso libre|desde el portón':(80,860,0)},
 'maqueta_pb':{'Living comedor|25,4 m²':(270,235,0),'Toilette|2,9 m²':(525,100,230),'Escalera|sube':(700,60,150),'Cocina existente':(640,500,0),'Entrada':(105,440,0),'Patio':(190,690,0)},
 'maqueta_pa':{'Baño|3,00 × 2,00':(120,170,PA),'Dormitorio 2|3,00 × 2,80':(215,400,PA),'Pasillo|1,00':(380,260,PA),'Principal|13,9 m²':(570,290,PA),'Escalera|llega acá':(520,70,PA),'Deck|12,9 m²':(560,650,PA)}}
def setup(spp):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=8; c.diffuse_bounces=5; c.glossy_bounces=4; c.transparent_max_bounces=12; c.transmission_bounces=4; c.use_light_tree=False
    c.sample_clamp_indirect=6; c.caustics_reflective=False; c.caustics_refractive=False
    s.render.use_persistent_data=True; s.render.image_settings.color_depth='8'
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    cam=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',cam); s.collection.objects.link(o); s.camera=o; cam.clip_start=.03; return o
def aim(o, eye, tgt, recta=False, lens=20):
    o.data.shift_y=0
    if recta:
        d=math.hypot(tgt[0]-eye[0],tgt[1]-eye[1]); o.data.shift_y=(tgt[2]-eye[2])/d*lens/36; tgt=(tgt[0],tgt[1],eye[2])
    o.location=V(*eye); o.rotation_euler=(Vector(V(*tgt))-Vector(V(*eye))).to_track_quat('-Z','Y').to_euler()
def oculta(names):
    for n,c in casa.COL.items(): c.hide_render = n in names
if __name__=='__main__':
    out,scale,spp=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); os.makedirs(out,exist_ok=True)
    casa.construir(); foto.cielo(91,1); cam=setup(spp); s=bpy.context.scene
    for n in (sys.argv[4:] or VISTAS):
        eye,tgt,lens,w,h,ex,hid,ort=VISTAS[n]; t=time.time(); oculta(hid); cam.data.clip_start=CORTE.get(n,.03); aim(cam,eye,tgt,n in RECTAS,lens); s.view_settings.use_white_balance=True; s.view_settings.white_balance_temperature=5300 if n in RECTAS-{'exterior','patio','deck'} else 7200
        if ort: cam.data.type='ORTHO'; cam.data.ortho_scale=ort*casa.S
        else: cam.data.type='PERSP'; cam.data.lens=lens
        s.view_settings.exposure=ex; s.render.resolution_x=int(w*scale); s.render.resolution_y=int(h*scale); s.render.filepath=os.path.abspath(f'{out}/{n}.png')
        if n in ROT:   # posición en pantalla de cada ambiente, para rotular
            import json; from bpy_extras.object_utils import world_to_camera_view as w2c
            bpy.context.view_layer.update(); json.dump({k:[w2c(s,cam,Vector(V(*p))).x,1-w2c(s,cam,Vector(V(*p))).y] for k,p in ROT[n].items()}, open(f'{out}/{n}.json','w'))
        bpy.ops.render.render(write_still=True); print('>>',n,round(time.time()-t,1),flush=True)
