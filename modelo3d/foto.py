# -*- coding: utf-8 -*-
"""Materiales fotografiados (Poly Haven y ambientCG, CC0) y cielo real. Reemplaza los procedurales de casa.py."""
import bpy, os, math, json
import numpy as np
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'texturas')
_im={}
def img(n):
    if n not in _im or n not in bpy.data.images:
        i=bpy.data.images.load(os.path.join(T,n+'.jpg'),check_existing=True); i.name=n; _im[n]=i
    return bpy.data.images[n]
def media(n):
    i=img(n); a=np.empty(len(i.pixels),dtype=np.float32); i.pixels.foreach_get(a); a=a.reshape(-1,4)[::97,:3]
    l=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4); return float((l@np.array([.2126,.7152,.0722])).mean())
_med={}
class N:
    """Atajos para armar nodos"""
    def __init__(s,m):
        s.m=m; s.t=m.node_tree; s.n=s.t.nodes; s.l=s.t.links; s.b=s.n['Principled BSDF']
    def nodo(s,tipo,**k):
        x=s.n.new(tipo)
        for a,v in k.items(): setattr(x,a,v)
        return x
    def op(s,o,a,b=None,c=None):
        x=s.nodo('ShaderNodeMath',operation=o)
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: s.l.new(v,x.inputs[i])
        return x.outputs[0]
    def pos(s):
        g=s.nodo('ShaderNodeTexCoord'); q=s.nodo('ShaderNodeSeparateXYZ'); s.l.new(g.outputs['Object'],q.inputs[0]); return g.outputs['Object'],q.outputs[0],q.outputs[1],q.outputs[2]
    def vec(s,a,b,c=0):
        x=s.nodo('ShaderNodeCombineXYZ')
        for i,v in enumerate((a,b,c)):
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: s.l.new(v,x.inputs[i])
        return x.outputs[0]
    def tex(s,nombre,v,caja=False):
        x=s.nodo('ShaderNodeTexImage'); x.image=img(nombre); x.interpolation='Cubic'
        if caja: x.projection='BOX'; x.projection_blend=.25
        s.l.new(v,x.inputs[0]); return x.outputs[0]
    def gris(s,c): x=s.nodo('ShaderNodeRGBToBW'); s.l.new(c,x.inputs[0]); return x.outputs[0]
    def mezcla(s,modo,a,b,f=1):
        x=s.nodo('ShaderNodeMix',data_type='RGBA',blend_type=modo)
        for i,v in ((0,f),(6,a),(7,b)):
            if isinstance(v,tuple): x.inputs[i].default_value=(*v,1)
            elif isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: s.l.new(v,x.inputs[i])
        return x.outputs[2]
    def ruido(s,v,e,d=5):
        x=s.nodo('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=e; x.inputs['Detail'].default_value=d; s.l.new(v,x.inputs['Vector']); return x.outputs[0]
    def relieve(s,h,f,d,prev=None):
        x=s.nodo('ShaderNodeBump'); x.inputs['Strength'].default_value=f; x.inputs['Distance'].default_value=d; s.l.new(h,x.inputs['Height'])
        if prev: s.l.new(prev,x.inputs['Normal'])
        return x.outputs[0]
    def gris2(s,nombre,v,k,caja=False):
        """Variación de la foto alrededor de 1, con contraste k"""
        if nombre not in _med: _med[nombre]=media(nombre)
        g=s.gris(s.tex(nombre,v,caja)); r=s.op('DIVIDE',g,_med[nombre]); return s.op('MAXIMUM',s.op('MULTIPLY_ADD',s.op('SUBTRACT',r,1),k,1),.05), g
    def por(s,color,f): return s.mezcla('MULTIPLY',color,s.vec(f,f,f))
    def limpia(s):
        for i in ('Base Color','Normal','Roughness'):
            for l in list(s.b.inputs[i].links): s.l.remove(l)
def proy(s,modo,tam,azar):
    """Coordenadas en metros. modo: caja, piso, muro, x|y|z (dirección de la veta)"""
    p,x,y,z=s.pos(); esc=1/tam
    if modo=='caja':
        mp=s.nodo('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(esc,)*3; s.l.new(p,mp.inputs[0]); return mp.outputs[0],True
    u,v={'piso':lambda:(x,y),'muro':lambda:(s.op('ADD',x,y),z),'x':lambda:(x,s.op('ADD',y,z)),'y':lambda:(y,s.op('ADD',x,z)),'z':lambda:(z,s.op('ADD',x,y))}[modo]()
    u=s.op('MULTIPLY',u,esc); v=s.op('MULTIPLY',v,esc)
    if azar:
        r=s.nodo('ShaderNodeObjectInfo').outputs['Random']; u=s.op('ADD',u,s.op('MULTIPLY',r,7.3)); v=s.op('ADD',v,s.op('MULTIPLY',r,13.7))
    return s.vec(u,v),False
def foto(m,nombre,tam,modo,color,k=.8,rel=.2,dist=.002,rough=None,azar=False,manchas=0):
    s=N(m); s.limpia(); v,c=proy(s,modo,tam,azar); f,g=s.gris2(nombre,v,k,c); col=s.por(color,f)
    if manchas:   # suciedad y desgaste a escala de muro
        p=s.pos()[0]; h=s.ruido(p,.9,8); col=s.por(col,s.op('MULTIPLY_ADD',h,manchas,1-manchas*.5))
    s.l.new(col,s.b.inputs['Base Color'])
    if rel: s.l.new(s.relieve(g,rel,dist),s.b.inputs['Normal'])
    if rough is not None: s.b.inputs['Roughness'].default_value=rough
    return s,g,col
def baldosas(m,nombre,tam,w,h,junta,cA,cB,cj,k,rough,muro=False,trab=0,rel=.4):
    """Piezas con tono propio cada una y desgaste fotografiado"""
    s=N(m); s.limpia(); p,x,y,z=s.pos(); v=s.vec(s.op('ADD',x,y),z) if muro else s.vec(x,y)
    def lad(a,b,mo,gap=junta):
        br=s.nodo('ShaderNodeTexBrick'); br.offset=trab; s.l.new(v,br.inputs['Vector'])
        for i,q in (('Scale',1),('Brick Width',w),('Row Height',h),('Mortar Size',gap),('Mortar Smooth',.25)): br.inputs[i].default_value=q
        for i,q in (('Color1',a),('Color2',b),('Mortar',mo)): br.inputs[i].default_value=(*q,1)
        return br
    az=s.gris(lad((0,)*3,(1,)*3,(.5,)*3,0).outputs[0]); br=lad(cA,cB,cA)
    esc=1/tam; u=s.op('MULTIPLY',s.op('ADD',x,y) if muro else x,esc); q=s.op('MULTIPLY',z if muro else y,esc)
    f,g=s.gris2(nombre,s.vec(s.op('ADD',u,s.op('MULTIPLY',az,5.1)),s.op('ADD',q,s.op('MULTIPLY',az,9.7))),k)
    c=s.mezcla('MIX',s.por(br.outputs[0],f),cj,br.outputs['Fac']); s.l.new(c,s.b.inputs['Base Color'])
    n1=s.relieve(g,rel*.25,.001); s.l.new(s.relieve(s.op('SUBTRACT',1,br.outputs['Fac']),rel,.003,n1),s.b.inputs['Normal'])
    s.l.new(s.op('ADD',s.op('MULTIPLY',g,.12),rough),s.b.inputs['Roughness']); return s
def aplicar(M):
    foto(M['muro'],'plaster_grey_04',2.2,'caja',(.79,.775,.74),.10,.10,.002,.88); foto(M['cielo'],'plaster_grey_04',2.6,'caja',(.86,.855,.83),.05,.04,.001)
    foto(M['fachada'],'plaster_grey_04',1.7,'caja',(.735,.705,.645),.30,.35,.004,.92,manchas=.16)
    foto(M['revoque_verde'],'plaster_grey_04',2.3,'caja',(.36,.42,.345),.75,.45,.006,.93,manchas=.45)
    s,g,c=foto(M['revoque_viejo'],'plaster_grey_04',1.9,'caja',(.40,.335,.275),.8,.4,.005,.96,manchas=.4)
    p=s.pos()[0]; mp=s.nodo('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(9,9,17); s.l.new(p,mp.inputs[0]); h=s.ruido(mp.outputs[0],1.2,7)
    s.l.new(s.relieve(h,.9,.045),s.b.inputs['Normal'])                 # revoque grueso peinado, como el muro del pasaje
    foto(M['vereda'],'Concrete034',2.4,'caja',(.33,.315,.285),.9,.3,.003,.86,manchas=.45); foto(M['cemento'],'plaster_grey_04',3.4,'caja',(.36,.35,.325),.9,.3,.004,.92,manchas=.55)
    foto(M['asfalto'],'clean_asphalt',3,'caja',(.075,.075,.075),.8,.3,.003,.93)
    s=N(M['tierra']); s.limpia(); v,_=proy(s,'piso',1.6,False); t=s.tex('brown_mud_leaves_01',v); s.l.new(s.mezcla('MULTIPLY',t,(.82,.78,.72)),s.b.inputs['Base Color']); s.l.new(s.relieve(s.gris(t),.7,.012),s.b.inputs['Normal'])
    s=N(M['pasto']); s.limpia(); v,_=proy(s,'piso',4,False); s.l.new(s.tex('forrest_ground_01',v),s.b.inputs['Base Color'])
    # laja: piedra gris azulada, cada una con su tono y su veta girada
    m=M['laja']; s=N(m); s.limpia(); p,x,y,z=s.pos(); r=s.nodo('ShaderNodeObjectInfo').outputs['Random']; a=s.op('MULTIPLY',r,6.28)
    co=s.op('COSINE',a); si=s.op('SINE',a); u=s.op('ADD',s.op('MULTIPLY',x,co),s.op('MULTIPLY',y,si)); w=s.op('SUBTRACT',s.op('MULTIPLY',y,co),s.op('MULTIPLY',x,si))
    v=s.vec(s.op('ADD',s.op('MULTIPLY',u,1.1),s.op('MULTIPLY',r,9)),s.op('MULTIPLY',w,1.1)); f,g=s.gris2('Concrete028',v,1.15); f2,g2=s.gris2('rock_face_03',v,.55)
    rr=s.nodo('ShaderNodeValToRGB'); e=rr.color_ramp.elements; e[0].color=(.155,.17,.19,1); e[1].color=(.33,.315,.285,1); e.new(.5).color=(.235,.245,.255,1); r2=s.op('FRACT',s.op('MULTIPLY',r,37.7)); s.l.new(r2,rr.inputs[0])
    s.l.new(s.por(s.por(rr.outputs[0],f),f2),s.b.inputs['Base Color']); s.l.new(s.relieve(g2,.55,.010,s.relieve(g,.35,.004)),s.b.inputs['Normal']); s.b.inputs['Roughness'].default_value=.72
    # pisos
    baldosas(M['terracota'],'plaster_grey_04',.9,.33,.33,.005,(.29,.145,.085),(.375,.20,.125),(.27,.225,.185),1.1,.36)
    baldosas(M['porcelanato'],'Concrete034',1.6,.60,.60,.003,(.36,.35,.33),(.40,.39,.37),(.25,.245,.235),.55,.34)
    baldosas(M['subway'],'plaster_grey_04',.8,.20,.10,.003,(.80,.79,.76),(.87,.86,.83),(.58,.57,.54),.05,.10,True,.5)
    baldosas(M['piso'],'Wood048',.85,1.25,.16,.0018,(.36,.215,.12),(.50,.325,.195),(.10,.06,.035),.75,.40,trab=.37,rel=.25)
    # maderas
    for n,e in (('roble_x','x'),('roble_y','y'),('roble','z')): foto(M[n],'Wood048',.62,e,(.40,.255,.145),.38,.12,.0012,.46,True)
    foto(M['nogal'],'Wood027',1.0,'x',(.155,.083,.045),.8,.1,.001,.42,True); foto(M['deck'],'PaintedWood009C',1.15,'x',(.27,.155,.085),1.0,.45,.003,.66,True)
    # telas: trama real y arrugas suaves
    for n,c in (('naranja',(.60,.13,.022)),) : foto(M[n],'plaster_grey_04',.4,'caja',c,.2,.05,.001,.4)
    for n,c in (('tela_gris',(.37,.35,.32)),('tela_clara',(.66,.62,.55)),('sabana',(.80,.785,.745)),('tela_azul',(.075,.115,.16)),('tela_ocre',(.42,.20,.065)),('tela_verde',(.13,.175,.105))):
        s,g,_=foto(M[n],'Fabric019',.22 if n!='sabana' else .12,'caja',c,.9 if n!='sabana' else .3,.35,.0012,.95)
        p=s.pos()[0]; n0=s.relieve(s.ruido(p,7,3),.35,.02); s.l.new(s.relieve(g,.3,.0012,n0),s.b.inputs['Normal'])
    foto(M['yute'],'Carpet011',.35,'piso',(.40,.29,.17),1.0,.8,.006,1)
    foto(M['mesada'],'Marble012',1.6,'caja',(.74,.73,.70),.35,0,rough=.2)
    foto(M['ceramica'],'plaster_grey_04',.6,'caja',(.60,.54,.45),.5,.15,.001,.6); foto(M['barro'],'plaster_grey_04',.5,'caja',(.40,.155,.075),.7,.2,.001,.85)
    baldosas(M['azulejo_cocina'],'plaster_grey_04',.7,.33,.25,.003,(.50,.44,.385),(.56,.50,.44),(.40,.36,.32),.5,.22,True)
    foto(M['ceramico'],'plaster_grey_04',.8,'piso',(.58,.545,.47),.65,.1,.001,.3,True); foto(M['taco'],'plaster_grey_04',.5,'piso',(.27,.235,.19),.6,.1,.001,.35,True)
    foto(M['verde'],'plaster_grey_04',1.5,'caja',(.055,.21,.07),.35,.2,.002,.85); foto(M['wengue'],'Wood027',.8,'z',(.034,.025,.022),.8,.08,.001,.42,True)
    s,g,c=foto(M['granito'],'Marble012',.35,'caja',(.15,.14,.132),1.3,0,rough=.13); p=s.pos()[0]; h=s.ruido(p,95,3); rr=s.nodo('ShaderNodeValToRGB'); e=rr.color_ramp.elements; e[0].position=.42; e[0].color=(.25,.25,.25,1); e[1].position=.62; e[1].color=(2.1,1.9,1.75,1); s.l.new(h,rr.inputs[0]); s.l.new(s.mezcla('MULTIPLY',c,rr.outputs[0]),s.b.inputs['Base Color'])
def cielo(giro=0, fuerza=1.0):
    """Cielo fotografiado, con su sol. La orientación real del terreno no está relevada: el sol es ilustrativo."""
    w=bpy.data.worlds.new('cielo'); bpy.context.scene.world=w; w.use_nodes=True; t=w.node_tree; n=t.nodes
    c=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); e=n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(os.path.join(T,'cielo.hdr'))
    mp.inputs['Rotation'].default_value=(0,0,math.radians(giro)); t.links.new(c.outputs['Generated'],mp.inputs[0]); t.links.new(mp.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],n['Background'].inputs[0]); n['Background'].inputs[1].default_value=fuerza
    w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=2048
