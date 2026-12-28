# -*- coding: utf-8 -*-
"""Modelo 3D del dúplex (opción A). Medidas en cm, tomadas del plano:
x = hacia el este, y = hacia el sur (igual que en los planos), z = altura."""
import bpy, math, random
from mathutils import Vector
S = .01
R = 285/16            # alzada 17,8
PA = 285              # nivel planta alta
COL = {}

MIR = [None]          # eje de espejo (suma de x) para dibujar un mueble dado vuelta
def V(x, y, z): return ((MIR[0]-x if MIR[0] else x)*S, -y*S, z*S)

def col(name):
    if name not in COL:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); COL[name] = c
    return COL[name]
cur = ['PB']
def use(n): cur[0] = n; col(n)

# ------------------------------------------------------------ materiales
M = {}
def mat(name, color=(.8,.8,.8), rough=.5, metal=0, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for a, v in k.items(): b.inputs[a].default_value = v
    M[name] = m; return m
def nt(m): return m.node_tree, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']
def coords(m, scale=(1,1,1), rot=(0,0,0)):
    t,n,l,b = nt(m); g = n.new('ShaderNodeNewGeometry'); mp = n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale; mp.inputs['Rotation'].default_value = rot
    l.new(g.outputs['Position'], mp.inputs['Vector']); return mp.outputs['Vector']
def bump(m, sock, strength=.2, dist=.005):
    t,n,l,b = nt(m); bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = dist; l.new(sock, bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
def ramp(m, sock, stops):
    t,n,l,b = nt(m); r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for i,(p,c) in enumerate(stops): e[i].position = p; e[i].color = (*c,1)
    l.new(sock, r.inputs['Fac']); return r.outputs['Color']
def noise(m, vec, scale, detail=6, dist=0):
    t,n,l,b = nt(m); x = n.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = scale
    x.inputs['Detail'].default_value = detail; x.inputs['Distortion'].default_value = dist
    l.new(vec, x.inputs['Vector']); return x.outputs[0]
def wood(name, dark, light, axis='x', rough=.42, planks=None):
    m = mat(name, light, rough); t,n,l,b = nt(m)
    sc = {'x':(1.1,14,14),'y':(14,1.1,14),'z':(14,14,1.1)}[axis]
    f = noise(m, coords(m, sc), 1.6, 9, .7)
    c = ramp(m, f, [(.32,dark),(.68,light)])
    if planks:
        L, W = planks
        br = n.new('ShaderNodeTexBrick'); br.offset = .37
        rot = (0,0,0) if axis=='x' else (0,0,math.pi/2)
        l.new(coords(m,(1,1,1),rot), br.inputs['Vector'])
        for a,v in (('Scale',1),('Brick Width',L),('Row Height',W),('Mortar Size',.0016),('Mortar Smooth',.1)): br.inputs[a].default_value = v
        br.inputs['Color1'].default_value=(.82,.82,.82,1); br.inputs['Color2'].default_value=(1.08,1.05,1.02,1); br.inputs['Mortar'].default_value=(.25,.2,.16,1)
        mx = n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=1
        l.new(c, mx.inputs[6]); l.new(br.outputs['Color'], mx.inputs[7]); c = mx.outputs[2]
    l.new(c, b.inputs['Base Color']); bump(m, f, .12, .002); return m
def tiles(name, c1, c2, mortar, w, h, gap=.004, rough=.3, plane='xy', offset=0, var=0):
    m = mat(name, c1, rough); t,n,l,b = nt(m)
    g = n.new('ShaderNodeNewGeometry'); sp = n.new('ShaderNodeSeparateXYZ'); cb = n.new('ShaderNodeCombineXYZ')
    l.new(g.outputs['Position'], sp.inputs[0])
    if plane == 'xy': l.new(sp.outputs['X'], cb.inputs['X']); l.new(sp.outputs['Y'], cb.inputs['Y'])
    else:   # muros: x+y corre a lo largo de cualquier pared ortogonal
        ad = n.new('ShaderNodeMath'); l.new(sp.outputs['X'], ad.inputs[0]); l.new(sp.outputs['Y'], ad.inputs[1])
        l.new(ad.outputs[0], cb.inputs['X']); l.new(sp.outputs['Z'], cb.inputs['Y'])
    br = n.new('ShaderNodeTexBrick'); br.offset = offset; l.new(cb.outputs[0], br.inputs['Vector'])
    for a,v in (('Scale',1),('Brick Width',w),('Row Height',h),('Mortar Size',gap),('Mortar Smooth',.2)): br.inputs[a].default_value = v
    br.inputs['Color1'].default_value=(*c1,1); br.inputs['Color2'].default_value=(*c2,1); br.inputs['Mortar'].default_value=(*mortar,1)
    c = br.outputs['Color']
    if var:
        f = noise(m, g.outputs['Position'], 5, 8); v = ramp(m, f, [(.3,(1-var,)*3),(.7,(1+var*.4,)*3)])
        mx = n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=1
        l.new(c, mx.inputs[6]); l.new(v, mx.inputs[7]); c = mx.outputs[2]
    l.new(c, b.inputs['Base Color'])
    iv = n.new('ShaderNodeMath'); iv.operation='SUBTRACT'; iv.inputs[0].default_value=1; l.new(br.outputs['Fac'], iv.inputs[1])
    bump(m, iv.outputs[0], .5, .003); return m

def materiales():
    m = mat('muro', (.80,.785,.75), .9); bump(m, noise(m, coords(m), 60), .08, .002)
    m = mat('fachada', (.70,.655,.58), .92); bump(m, noise(m, coords(m), 90), .25, .003)
    mat('cielo', (.86,.85,.82), .95)
    m = mat('vecino', (.42,.40,.37), .95); t,n,l,b = nt(m)
    l.new(ramp(m, noise(m, coords(m), 1.3), [(.3,(.22,.21,.19)),(.7,(.32,.305,.28))]), b.inputs['Base Color']); 
    tiles('bloque', (.40,.36,.31), (.50,.45,.39), (.30,.28,.25), .40, .20, .012, .95, 'v', .5, .25)
    m = mat('pasto', (.13,.15,.07), 1); m.node_tree.links.new(ramp(m, noise(m, coords(m), .35), [(.35,(.09,.11,.045)),(.7,(.20,.19,.11))]), m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    mat('corte', (.045,.05,.055), .9)
    tiles('terracota', (.27,.125,.08), (.32,.155,.10), (.25,.19,.15), .33, .33, .004, .28, var=.22)
    tiles('porcelanato', (.36,.355,.34), (.39,.385,.37), (.24,.24,.23), .60, .60, .003, .32, var=.12)
    tiles('subway', (.82,.81,.78), (.86,.85,.82), (.60,.59,.56), .20, .10, .003, .14, 'v', .5)
    wood('piso', (.33,.20,.11), (.56,.38,.23), 'x', .38, (1.2,.16))
    wood('roble_x', (.30,.175,.09), (.50,.32,.18), 'x'); wood('roble_y', (.30,.175,.09), (.50,.32,.18), 'y'); wood('roble', (.30,.175,.09), (.50,.32,.18), 'z')
    wood('nogal', (.10,.052,.028), (.22,.12,.065), 'x')
    wood('deck', (.20,.105,.055), (.36,.20,.11), 'x', .6)
    mat('negro', (.022,.023,.025), .38, .4); mat('hierro', (.03,.03,.032), .45, .7)
    mat('puerta_ext', (.045,.05,.056), .4); mat('acero', (.55,.55,.55), .28, 1); mat('mesada', (.80,.79,.76), .18)
    mat('loza', (.86,.86,.85), .08); mat('espejo', (.9,.9,.9), .02, 1); mat('blanco', (.82,.82,.80), .45)
    mat('pantalla', (.008,.008,.01), .12); mat('ceramica', (.70,.64,.55), .6); mat('tierra', (.05,.03,.02), 1)
    for nme, c in (('tela_gris',(.42,.40,.37)),('tela_clara',(.74,.70,.63)),('sabana',(.84,.82,.78)),('tela_azul',(.10,.145,.19)),('tela_ocre',(.48,.25,.09)),('tela_verde',(.16,.21,.14))):
        m = mat(nme, c, .95); m.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = .25
        bump(m, noise(m, coords(m), 260, 3), .25, .002)
    m = mat('yute', (.45,.33,.19), 1); bump(m, noise(m, coords(m,(1,6,1)), 70, 3), .8, .006)
    for nme,a,c in (('hoja',(.025,.085,.018),(.09,.21,.045)),('hoja2',(.05,.13,.03),(.20,.32,.08))):
        m = mat(nme, c, .45); t,n,l,b = nt(m); l.new(ramp(m, noise(m, coords(m), 14), [(.3,a),(.7,c)]), b.inputs['Base Color'])
        b.inputs['Subsurface Weight'].default_value = .1; b.inputs['Subsurface Radius'].default_value = (.01,.02,.005)
    # vidrios
    for nme, rough in (('vidrio',0),('translucido',.35)):
        m = bpy.data.materials.new(nme); m.use_nodes = True; t = m.node_tree; n = t.nodes; l = t.links
        n.clear(); o = n.new('ShaderNodeOutputMaterial'); mx = n.new('ShaderNodeMixShader')
        a = n.new('ShaderNodeBsdfTransparent'); a.inputs[0].default_value = (.93,.96,.95,1)
        if rough == 0:
            g = n.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0; ge = n.new('ShaderNodeNewGeometry'); dt = n.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'
            l.new(ge.outputs['Normal'], dt.inputs[0]); l.new(ge.outputs['Incoming'], dt.inputs[1]); prev = dt.outputs['Value']
            for op,v in (('ABSOLUTE',0),('MULTIPLY_ADD',0),('POWER',5),('MULTIPLY_ADD',1)):
                q = n.new('ShaderNodeMath'); q.operation=op; l.new(prev, q.inputs[0])
                if op=='POWER': q.inputs[1].default_value=5
                if op=='MULTIPLY_ADD': q.inputs[1].default_value,q.inputs[2].default_value = (-1,1) if v==0 else (.9,.05)
                prev = q.outputs[0]
            l.new(prev, mx.inputs[0])
        else:
            g = n.new('ShaderNodeBsdfTranslucent'); g.inputs[0].default_value = (.9,.95,.95,1); mx.inputs[0].default_value = .85
        l.new(a.outputs[0], mx.inputs[1]); l.new(g.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0]); M[nme] = m
    for nme,a,b,ra in (('revoque_viejo',(.30,.26,.215),(.46,.41,.35),.95),('revoque_verde',(.33,.37,.31),(.43,.47,.40),.95),('vereda',(.24,.235,.22),(.36,.35,.33),.9),('cemento',(.30,.295,.28),(.42,.41,.39),.9),('asfalto',(.05,.05,.052),(.09,.09,.09),.95)):
        m=mat(nme,b,ra); t,n,l,q=nt(m); f=noise(m,coords(m),1.7,10,.4); l.new(ramp(m,f,[(.3,a),(.7,b)]),q.inputs['Base Color']); bump(m,noise(m,coords(m),22 if nme=='revoque_viejo' else 70),.6 if nme=='revoque_viejo' else .2,.02 if nme=='revoque_viejo' else .004)
    mat('chapa',(.055,.062,.066),.5,.5); mat('barro',(.42,.17,.085),.8)
    for nme,c,ra in (('ceramico',(.56,.53,.46),.3),('taco',(.27,.235,.19),.35),('junta',(.33,.31,.27),.9),('verde',(.055,.21,.07),.85),('crema',(.66,.61,.48),.38),('wengue',(.035,.026,.023),.42),('granito',(.12,.115,.11),.14),('azulejo_cocina',(.55,.49,.43),.25),('naranja',(.62,.14,.025),.4)): mat(nme,c,ra)
    # luz visible
    m = mat('foco', (1,1,1)); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value=(1,.88,.74,1); b.inputs['Emission Strength'].default_value = 9
    # lajas del patio
    m = mat('laja', (.3,.3,.32), .8); t,n,l,b = nt(m)
    g = coords(m); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2; l.new(g, nz.inputs['Vector'])
    mv = n.new('ShaderNodeMix'); mv.data_type='VECTOR'; mv.inputs['Factor'].default_value=.12; l.new(g, mv.inputs[4]); l.new(nz.outputs['Color'], mv.inputs[5])
    ed = n.new('ShaderNodeTexVoronoi'); ed.feature='DISTANCE_TO_EDGE'; ed.inputs['Scale'].default_value=2.1; l.new(mv.outputs[1], ed.inputs['Vector'])
    ce = n.new('ShaderNodeTexVoronoi'); ce.inputs['Scale'].default_value=2.1; l.new(mv.outputs[1], ce.inputs['Vector'])
    bw = n.new('ShaderNodeRGBToBW'); l.new(ce.outputs['Color'], bw.inputs[0]); st = ramp(m, bw.outputs[0], [(.2,(.19,.20,.22)),(.8,(.40,.39,.37))])
    mk = ramp(m, ed.outputs['Distance'], [(.035,(0,0,0)),(.06,(1,1,1))])
    mx = n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(mk, mx.inputs['Factor']); l.new(st, mx.inputs[7]); mx.inputs[6].default_value=(.13,.115,.075,1)
    l.new(mx.outputs[2], b.inputs['Base Color']); bump(m, mk, .7, .02)

# ------------------------------------------------------------ geometría
def add(name, verts, faces, m, bevel=0, smooth=False, sub=0):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate(); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col(cur[0]).objects.link(o); me.materials.append(M[m])
    if bevel:
        b = o.modifiers.new('b','BEVEL'); b.width = bevel*S; b.segments = 3; b.limit_method='ANGLE'
    if sub:
        s = o.modifiers.new('s','SUBSURF'); s.levels = s.render_levels = sub
    if smooth or sub or bevel:
        for p in me.polygons: p.use_smooth = True
        if bevel and not sub:
            w = o.modifiers.new('w','WEIGHTED_NORMAL')
    return o
def box(x, y, z, w, d, h, m, bevel=0, name='box', rot=0):
    """x,y,z esquina; w este, d sur, h alto"""
    cx, cy = x+w/2, y+d/2; c, s = math.cos(rot), math.sin(rot)
    def T(px, py, pz):
        dx, dy = px-cx, py-cy; return V(cx+dx*c-dy*s, cy+dx*s+dy*c, pz)
    v = [T(a,b,e) for e in (z,z+h) for a,b in ((x,y),(x+w,y),(x+w,y+d),(x,y+d))]
    return add(name, v, [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], m, bevel)
def soft(x, y, z, w, d, h, m, r=6, name='almohadon'):
    o = box(x,y,z,w,d,h,m,0,name)
    b = o.modifiers.new('b','BEVEL'); b.width=min(r, w*.45, d*.45, h*.45)*S; b.segments=4
    s = o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=1
    if m.startswith(('tela','sabana')) and max(w,d,h)>25:
        s.levels=s.render_levels=4
        for nme,esc,f in (('arruga',.26,1.5),('pliegue',.09,.5)):
            t=bpy.data.textures.get(nme) or bpy.data.textures.new(nme,'CLOUDS'); t.noise_scale=esc; t.noise_depth=2
            q=o.modifiers.new(nme,'DISPLACE'); q.texture=t; q.texture_coords='GLOBAL'; q.strength=f*S*(1.5 if min(w,d,h)>12 else .8); q.mid_level=.5
    for p in o.data.polygons: p.use_smooth=True
    return o
def prism_xz(pts, y0, y1, m, name='prisma', bevel=0):
    n = len(pts); v = [V(x,y0,z) for x,z in pts]+[V(x,y1,z) for x,z in pts]
    return add(name, v, [tuple(range(n)), tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], m, bevel)
def cyl(x, y, z, r, h, m, r2=None, seg=40, name='cil', bevel=0):
    r2 = r if r2 is None else r2
    v = [V(x+q*math.cos(a), y+q*math.sin(a), zz) for q,zz in ((r,z),(r2,z+h)) for a in [2*math.pi*i/seg for i in range(seg)]]
    f = [tuple(range(seg)), tuple(range(seg,2*seg))]+[(i,(i+1)%seg,(i+1)%seg+seg,i+seg) for i in range(seg)]
    o = add(name, v, f, m, bevel)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices)==4
    return o
def tube(a, b, r, m, seg=12):
    A, B = Vector(V(*a)), Vector(V(*b)); d = B-A; q = d.to_track_quat('Z','Y'); L = d.length
    v=[]
    for z in (0,L):
        for i in range(seg):
            t=2*math.pi*i/seg; v.append(tuple(A+q@Vector((r*S*math.cos(t), r*S*math.sin(t), z))))
    o = add('tubo', v, [tuple(range(seg)),tuple(range(seg,2*seg))]+[(i,(i+1)%seg,(i+1)%seg+seg,i+seg) for i in range(seg)], m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices)==4
    return o
def lathe(x, y, prof, m, sx=1, sy=1, seg=48, name='torno'):
    v=[]; f=[]
    for r,z in prof:
        for i in range(seg):
            a=2*math.pi*i/seg; v.append(V(x+r*sx*math.cos(a), y+r*sy*math.sin(a), z))
    for k in range(len(prof)-1):
        for i in range(seg): f.append((k*seg+i, k*seg+(i+1)%seg, (k+1)*seg+(i+1)%seg, (k+1)*seg+i))
    f.append(tuple(range(seg))); f.append(tuple(range((len(prof)-1)*seg, len(prof)*seg)))
    return add(name, v, f, m, smooth=True)

def wall(x, y, w, d, z, h, m, ops=(), name='muro'):
    """Muro con vanos. ops = (inicio, ancho, z0, z1) a lo largo del lado mayor, en coordenadas del plano."""
    along_x = w > d; a0 = x if along_x else y; L = w if along_x else d
    def seg(a, l, zz, hh):
        if l<=0 or hh<=0: return
        box(a, y, zz, l, d, hh, m, name=name) if along_x else box(x, a, zz, w, l, hh, m, name=name)
    p = a0
    for s,l,z0,z1 in sorted(ops):
        seg(p, s-p, z, h); seg(s, l, z, z0); seg(s, l, z+z1, h-z1); p = s+l
    seg(p, a0+L-p, z, h)
def window(x, y, w, d, z, h, glass='vidrio', hojas=2, marco=5):
    """Carpintería negra dentro del vano (x,y,w,d)."""
    ax = w > d; L = w if ax else d; c = (y+d/2 if ax else x+w/2)
    def bar(a, l, zz, hh, t=6):
        box(a, c-t/2, zz, l, t, hh, 'negro', .3) if ax else box(c-t/2, a, zz, t, l, hh, 'negro', .3)
    a0 = x if ax else y
    bar(a0, L, z, marco); bar(a0, L, z+h-marco, marco)
    for i in range(hojas+1): bar(a0+i*(L-marco)/hojas, marco, z, h)
    if ax: box(x+1, c-.4, z+1, L-2, .8, h-2, glass, name='vidrio')
    else: box(c-.4, y+1, z+1, .8, L-2, h-2, glass, name='vidrio')
def leaf(hx, hy, w, ang, z, h=200, m='roble', paneles=False, t=4):
    """Hoja de puerta: bisagra en (hx,hy), ancho w, ang en grados en planta (0=este, 90=sur)."""
    a = math.radians(ang); parts=[]
    def bx(u0,u1,v0,v1,z0,z1,mm,bev=.3):
        cx=(u0+u1)/2; cv=(v0+v1)/2
        X=hx+cx*math.cos(a)-cv*math.sin(a); Y=hy+cx*math.sin(a)+cv*math.cos(a)
        parts.append(box(X-(u1-u0)/2, Y-(v1-v0)/2, z0, u1-u0, v1-v0, z1-z0, mm, bev, 'puerta', a))
    if not paneles: bx(0,w,-t/2,t/2,z+.5,z+h-.5,m)
    else:
        bx(0,11,-t/2,t/2,z+.5,z+h,m); bx(w-11,w,-t/2,t/2,z+.5,z+h,m); bx(11,w-11,-t/2,t/2,z+.5,z+82 if paneles!='full' else z+14,m)
        base = 82 if paneles!='full' else 14; n = 3 if paneles!='full' else 1; hh=(h-base-10)/n
        for i in range(n):
            bx(11,w-11,-t/2,t/2,z+base+(i+1)*hh-(4 if i<n-1 else 0),z+base+(i+1)*hh+(4 if i<n-1 else 10),m)
        bx(11,w-11,-.4,.4,z+base,z+h-10,'translucido' if paneles!='full' else 'vidrio',0)
    for sgn in (1,-1):
        bx(w-13,w-4 if False else w-4,sgn*(t/2+3)-1,sgn*(t/2+3)+1,z+100,z+102,'negro'); bx(w-6.5,w-4.5,min(sgn*t/2,sgn*(t/2+4)),max(sgn*t/2,sgn*(t/2+4)),z+100,z+102,'negro')
def frame_door(x, y, w, d, z, h=200, m='roble', t=4):
    ax = w > d
    if ax:
        for a in (x, x+w-t): box(a, y-1, z, t, d+2, h, m, .2)
        box(x+t, y-1, z+h-t, w-2*t, d+2, t, m, .2)
    else:
        for a in (y, y+d-t): box(x-1, a, z, w+2, t, h, m, .2)
        box(x-1, y+t, z+h-t, w+2, d-2*t, t, m, .2)
def light(x, y, z, sx, sy, power, color=(1,.88,.74), rot=(0,0,0), cam=False, spread=math.pi):
    L = bpy.data.lights.new('luz','AREA'); L.shape='RECTANGLE'; L.size=sx*S; L.size_y=sy*S; L.energy=power; L.color=color; L.spread=spread
    o = bpy.data.objects.new('luz', L); o.location=V(x,y,z); o.rotation_euler=rot; o.visible_camera=cam; col(cur[0]).objects.link(o); return o
def spot(x, y, zc, power=16):
    """Dicroica embutida en el cielorraso a z=zc"""
    prev = cur[0]; use('LUZ_PA' if zc > 300 else 'LUZ_PB')
    cyl(x, y, zc-.8, 4.6, 1, 'blanco'); cyl(x, y, zc-1.0, 3.4, .3, 'foco'); light(x, y, zc-2, 8, 8, power*.5, spread=2.4); use(prev)

# ------------------------------------------------------------ plantas
def leafmesh(vs, fs, base, ang, tilt, L, W, bend=.6, n=5):
    """Hoja curva: agrega caras a vs/fs. base en cm."""
    d = Vector((math.cos(ang), math.sin(ang))); s = Vector((-d.y, d.x)); px, pz = 0, 0; t = tilt; i0=len(vs)
    for i in range(n+1):
        u=i/n; w = W*math.sin(math.pi*min(1,(u*.92+.06)))**.8
        for sg in (-1,0,1):
            vs.append(V(base[0]+d.x*px+s.x*w*sg/2, base[1]+d.y*px+s.y*w*sg/2, base[2]+pz+(abs(sg)*w*.10)))
        px += L/n*math.cos(t); pz += L/n*math.sin(t); t -= bend/n*1.6
    for i in range(n):
        for k in (0,1): a=i0+i*3+k; fs.append((a,a+1,a+4,a+3))
def pot(x, y, z, r, h, m='ceramica'):
    lathe(x, y, [(r*.72,z),(r*.95,z+h*.5),(r,z+h),(r*.9,z+h),(r*.86,z+h*.86)], m, name='maceta'); cyl(x,y,z+h*.84,r*.87,.5,'tierra')
def plant(x, y, z, kind='ficus', size=100, r=14, potm='ceramica', seed=1):
    rnd = random.Random(seed); vs=[]; fs=[]; ph=r*1.7; pot(x,y,z,r,ph,potm); top=z+ph*.85
    if kind=='sansevieria':
        for i in range(15):
            a=rnd.uniform(0,6.28); q=rnd.uniform(0,r*.55); leafmesh(vs,fs,(x+q*math.cos(a),y+q*math.sin(a),top),a,rnd.uniform(1.25,1.52),size*rnd.uniform(.6,1),6,.12)
        add('planta',vs,fs,'hoja2',smooth=True)
    elif kind=='pothos':
        for i in range(26):
            a=rnd.uniform(0,6.28); leafmesh(vs,fs,(x,y,top),a,rnd.uniform(.3,1.3),rnd.uniform(.5,1)*size*.32,8,1.8)
        for k in range(6):
            a=rnd.uniform(0,6.28); zz=top
            for j in range(int(size/9)):
                q=r+2+rnd.uniform(-1,2); zz-=6; 
                if zz<z-size*.8: break
                leafmesh(vs,fs,(x+q*math.cos(a),y+q*math.sin(a),zz),a+rnd.uniform(-1.2,1.2),rnd.uniform(-.4,.6),9,7,1.2,3)
        add('planta',vs,fs,'hoja2',smooth=True)
    else:
        for k in range(5):
            a=k*1.256+rnd.uniform(-.3,.3); h=size*rnd.uniform(.65,1); tx,ty=x+math.cos(a)*size*.16,y+math.sin(a)*size*.16
            tube((x,y,top),(tx,ty,top+h),.8,'nogal',6)
            for j in range(15):
                u=rnd.uniform(.3,1.02); leafmesh(vs,fs,(x+(tx-x)*u,y+(ty-y)*u,top+h*u),rnd.uniform(0,6.28),rnd.uniform(-.1,1),size*rnd.uniform(.16,.27),size*.10,1.0)
        add('planta',vs,fs,'hoja',smooth=True)
def bush(x, y, z, r, h, seed=0, n=420, m='hoja', k=1):
    rnd=random.Random(seed); vs=[]; fs=[]
    for i in range(n):
        a=rnd.uniform(0,6.28); q=r*rnd.random()**.5; zz=z+h*rnd.random()**.8*(1-.45*(q/r)**2)
        leafmesh(vs,fs,(x+q*math.cos(a),y+q*math.sin(a),zz),a+rnd.uniform(-1,1),rnd.uniform(-.3,1.1),rnd.uniform(9,17)*k,6*k,1,3)
    add('mata',vs,fs,m,smooth=True)

# ------------------------------------------------------------ artefactos y muebles
def inodoro(x, y, z, bid=False):
    """x centro, y contra el muro norte"""
    if not bid:
        soft(x-19,y,z+38,38,17,40,'loza',3); box(x-3,y+6,z+78,6,5,.8,'acero',.2)
    yy=y+42
    lathe(x, yy, [(12,z),(13,z+12),(17,z+28),(19.5,z+38),(19.5,z+41)]+([(16.5,z+41),(13,z+33),(5,z+27)] if bid else [(19.8,z+44.5),(17,z+45.5)]), 'loza', 1, 1.28)
    soft(x-13,y+5,z,26,28,38,'loza',4)
    if bid:
        tube((x,y+20,z+41),(x,y+20,z+50),1.4,'negro'); tube((x,y+20,z+50),(x,y+29,z+47),1.1,'negro')
def lavabo(x, y, z, w, d, back, espejo=True, mirror_r=38):
    """Vanitory colgante; back='N' o 'E' lado del muro"""
    m='roble_y'
    box(x,y,z+48,w,d,32,m,.4); box(x-1,y-1 if back!='N' else y,z+80,w+2,d+1,3,'mesada',.4)
    cx,cy=x+w/2,y+d/2; rr=min(w,d)*.36
    lathe(cx,cy+(2 if back=='N' else 0),[(rr*.7,z+83),(rr,z+90),(rr*1.05,z+95),(rr*.97,z+95),(rr*.6,z+86)],'loza',1.25 if back=='N' else 1,1 if back=='N' else 1.2)
    if back=='N': tube((cx,y+5,z+83),(cx,y+5,z+108),1.2,'negro'); tube((cx,y+5,z+108),(cx,y+17,z+106),1.1,'negro')
    else: tube((x+w-5,cy,z+83),(x+w-5,cy,z+108),1.2,'negro'); tube((x+w-5,cy,z+108),(x+w-17,cy,z+106),1.1,'negro')
    if espejo:
        for rr,t,mm in ((mirror_r,1.5,'negro'),(mirror_r-1.4,2,'espejo')):
            n=64; pts=[(rr*math.cos(2*math.pi*i/n),rr*math.sin(2*math.pi*i/n)) for i in range(n)]
            zc=z+152
            if back=='N': prism_xz([(cx+a,zc+b) for a,b in pts],y+.1,y+t,mm)
            else:
                v=[V(x+w-.1,cy+a,zc+b) for a,b in pts]+[V(x+w-t,cy+a,zc+b) for a,b in pts]
                add('espejo',v,[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mm)
def silla(x, y, z, ang, asiento='tela_clara', m='nogal'):
    """centro x,y; ang = hacia dónde mira (grados en planta)"""
    a=math.radians(ang); c,s=math.cos(a),math.sin(a)
    def P(u,v,zz): return (x+u*c-v*s, y+u*s+v*c, z+zz)
    for u,v in ((19,19),(19,-19)): tube(P(u,v,0),P(u-1,v,44),1.4,m)
    for v in (19,-19): tube(P(-21,v,0),P(-19,v,44),1.4,m); tube(P(-19,v,44),P(-24,v,82),1.4,m)
    o=soft(x-22,y-22,z+43,44,44,6,asiento,3); 
    r=box(P(-23,0,0)[0]-1.5,P(-23,0,0)[1]-20,z+62,3,40,20,m,1,'resp',a)
def cama(x, y, z, w, d, head, quilt='tela_clara', cab='tela_gris'):
    """Cama: rectángulo del plano; head N o E"""
    ax='roble_y'
    box(x+2,y+2,z+8,w-4,d-4,18,ax,.6)
    for a in (x+6,x+w-12):
        for b in (y+6,y+d-12): box(a,b,z,6,6,9,'nogal')
    soft(x+1,y+1,z+25,w-2,d-2,24,'sabana',6)
    if head=='N':
        soft(x-2,y-1,z+10,w+4,8,95,cab,4); soft(x-2,y+58,z+27,w+4,d-58,27,quilt,7); soft(x-1,y+50,z+44,w+2,22,12,'sabana',5)
        n=2 if w>120 else 1
        for i in range(n): soft(x+6+i*(w-6)/n,y+9,z+48,(w-6)/n-8,38,14,'sabana',7)
        soft(x+w/2-22,y+34,z+53,44,16,28,'tela_ocre',7)
    else:
        soft(x+w-7,y-2,z+10,8,d+4,100,cab,4); soft(x,y-2,z+27,w-62,d+4,27,quilt,7); soft(x+w-78,y-1,z+44,24,d+2,12,'sabana',5)
        for i in range(2): soft(x+w-48,y+5+i*(d-6)/2,z+48,38,(d-6)/2-6,14,'sabana',7)
        for i in range(2): soft(x+w-58,y+22+i*(d-20)/2,z+54,15,48,30,('tela_ocre','tela_verde')[i],7)
def mesa_luz(x, y, z, w=40, d=40):
    box(x,y,z+14,w,d,32,'roble_y',.5); box(x+1.5,y+1.5,z+28,w-3,d-3,.7,'nogal')
    for a in (x+4,x+w-6):
        for b in (y+4,y+d-6): box(a,b,z,2,2,14,'negro')
    cx,cy=x+w/2,y+d/2; cyl(cx,cy,z+46,6,1.4,'negro'); tube((cx,cy,z+47),(cx,cy,z+66),.7,'negro'); lathe(cx,cy,[(11,z+62),(8,z+80)],'tela_clara')
    L=bpy.data.lights.new('velador','POINT'); L.energy=5; L.color=(1,.72,.45); L.shadow_soft_size=.05; o=bpy.data.objects.new('velador',L); o.location=V(cx,cy,z+58); col(cur[0]).objects.link(o)
def placard(x, y, z, w, d, h, n):
    box(x,y,z,w,d-7,h,'roble',0); g=w/n
    for i in range(n): box(x+i*g+.3,y+d-3-(2 if i%2 else 0),z+4,g-.6,2,h-6,'roble',.2)
    for i in range(n): box(x+(i+1)*g-6,y+d-1.2-(2 if i%2 else 0),z+85,1.6,1.4,45,'negro',.2)
def cuadro(x, y, z, w, h, side, tono='tela_ocre'):
    """side: N,S,E,W = muro donde cuelga; x,y punto central sobre el muro"""
    t=2.5
    if side in 'NS':
        yy=y if side=='N' else y-t; s=1 if side=='N' else -1
        box(x-w/2,yy,z,w,t,h,'nogal',.3); f=yy+(t-.2 if s>0 else -.3); box(x-w/2+2.5,f,z+2.5,w-5,.5,h-5,'blanco'); box(x-w*.2,f+s*.25,z+h*.25,w*.4,.4,h*.35,tono); box(x-w*.05,f+s*.4,z+h*.42,w*.3,.4,h*.3,'tela_gris')
    else:
        xx=x if side=='W' else x-t; s=1 if side=='W' else -1
        box(xx,y-w/2,z,t,w,h,'nogal',.3); f=xx+(t-.2 if s>0 else -.3); box(f,y-w/2+2.5,z+2.5,.5,w-5,h-5,'blanco'); box(f+s*.25,y-w*.2,z+h*.25,.4,w*.4,h*.35,tono); box(f+s*.4,y-w*.05,z+h*.42,.4,w*.3,h*.3,'tela_gris')
def cortina(x0, x1, y, z0, z1, m='tela_clara'):
    n=int((x1-x0)*1.2); vs=[]; fs=[]
    for i in range(n+1):
        x=x0+(x1-x0)*i/n; yy=y+2.6*math.sin(i*.62)+.8*math.sin(i*.23)
        vs+=[V(x,yy,z0),V(x,yy,z1)]
        if i: fs.append((2*i-2,2*i-1,2*i+1,2*i))
    add('cortina',vs,fs,m,smooth=True)
def baranda(pts, z, h=110, paso=11):
    for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
        L=math.hypot(x1-x0,y1-y0); n=max(1,round(L/paso))
        tube((x0,y0,z+h),(x1,y1,z+h),2,'hierro'); tube((x0,y0,z+8),(x1,y1,z+8),1.2,'hierro')
        for i in range(n+1):
            u=i/n; tube((x0+(x1-x0)*u,y0+(y1-y0)*u,z+(0 if i in(0,n) else 8)),(x0+(x1-x0)*u,y0+(y1-y0)*u,z+h),1.8 if i in(0,n) else .7,'hierro',8)

# ------------------------------------------------------------ LA CASA
def planta_baja():
    use('PB'); H=260
    box(1,1,-20,848,428,18.5,'corte'); box(20,20,-1.5,810,390,1.5,'terracota',name='piso')
    wall(0,0,850,20,0,H,'muro'); wall(830,20,20,410,0,H,'muro')
    wall(0,20,20,410,0,H,'muro',[(150,160,165,225)]); window(4,150,12,160,165,60,'translucido')
    # frente: entrada, ventana y arco a la cocina
    wall(20,410,480,20,0,H,'muro',[(60,90,0,205),(200,180,100,220)])
    wall(740,410,90,20,0,H,'muro')
    r=38; top=228; arc=[(500,260),(500,top-r)]+[(500+r-r*math.cos(a),top-r+r*math.sin(a)) for a in [math.pi/2*i/12 for i in range(1,13)]]
    arc+=[(740-r+r*math.sin(a),top-r+r*math.cos(a)) for a in [math.pi/2*i/12 for i in range(0,13)]]+[(740,260)]
    prism_xz(arc,410,430,'muro','arco')
    window(200,416,180,8,100,120); box(196,404,97,184,7,3,'mesada',.4)
    frame_door(60,410,90,20,0,205,'puerta_ext'); use('P_entrada'); leaf(146,412,81,-100,0,201,'puerta_ext',True); use('PB')
    # tabiques del toilette. Alto sólo hasta la rampa donde pasa la escalera
    sof=lambda x: 15*R-(x-440)*R/26-18
    wall(430,20,10,170,0,H,'muro'); wall(440,180,190,10,0,H,'muro',[(445,80,0,200)])
    box(620,120,0,10,60,H,'muro'); prism_z=[(620,0),(630,0),(630,sof(630)),(620,sof(620))]; prism_xz(prism_z,20,119.9,'muro')
    prism_xz([(440,sof(440)),(620,sof(620)),(620,H),(440,H)],120,128,'muro')
    frame_door(445,180,80,10,0); use('P_toilette'); leaf(449,186,72,0,0,196); use('PB')
    # guardado: cierre bajo el tramo visible
    prism_xz([(630,0),(726,0),(726,sof(726)),(630,sof(630))],114,120,'roble','guardado'); 
    for x in (662,694): box(x-.2,120,1,.4,.3,sof(x)-3,'negro')
    zocalos()
    escalera(sof)
def zocalos():
    for x,y,w,d in ((20,20,410,1.2),(20,20,1.2,390),(150,408.8,350,1.2),(740,408.8,90,1.2),(828.8,198,1.2,212),(428.8,20,1.2,170),(525,190,105,1.2)): box(x,y,0,w,d,7,'terracota')
def escalera(sof):
    st='roble'
    # 3 escalones que nacen en el living + descanso + 11 pedadas
    for k in (1,2,3):
        y0=120+(3-k)*26; box(726,y0,0,104,26,k*R-4,'muro'); box(724,y0,k*R-4,106,28,4,'roble_x',.5)
    box(726,20,0,104,100,4*R-4,'muro'); box(724,20,4*R-4,106,102,4,'roble_x',.5)
    pts=[]
    for k in range(5,16):
        x1=726-26*(k-5); pts+=[(x1,(k-1)*R-4),(x1,k*R-4)]
        box(x1-26,20,k*R-4,28,100,4,'roble_y',.5)
    pts+=[(440,15*R-4),(440,sof(440)),(726,sof(726))]
    prism_xz(pts,20,120,'muro','rampa')
    # baranda: escalones, descanso y tramo abierto hasta el tabique
    h=95; a=(727,196); 
    P=[(727,192,R),(727,124,4*R),(720,117,4*R+4),(634,117,4*R+R*(726-634)/26)]
    for p,q in zip(P,P[1:]): tube((p[0],p[1],p[2]+h),(q[0],q[1],q[2]+h),2,'hierro')
    for k,yy in ((1,192),(1,179),(2,166),(2,153),(3,140),(3,127)):
        zt=R+(192-yy)/68*3*R+h; tube((727,yy,k*R),(727,yy,zt),1.6 if yy==192 else .7,'hierro',8)
    for i in range(8):
        x=718-i*12; k=5+int((725-x)//26); tube((x,117,k*R),(x,117,4*R+4+(720-x)/86*(R*92/26-4)+h),.8,'hierro',8)
    use('PA')
def planta_alta():
    use('PB'); box(-1.5,430,-4,21.5,100,263.9,'fachada')   # el muro medianero sube hasta el voladizo: sin luz entre la casa y la medianera
    use('PA'); H=260; z=PA
    # losa con el vacío de la escalera (440-830 x 20-120)
    for x,y,w,d in ((20.1,20.1,419.9,509.8),(440,120,389.9,409.9)):
        box(x,y,260,w,d,23.5,'cielo',name='losa')
    for x,y,w,d in ((330,20,100,490),(430,20,10,100),(20,230,300,280),(440,130,390,380),(320,130,10,80),(320,360,10,80),(430,180,10,80)): box(x,y,283.5,w,d,1.5,'piso',name='piso')
    box(20,20,283.5,300,200,1.5,'porcelanato',name='piso')
    wall(0,0,850,20,260,H+25,'muro'); wall(830,20,20,510,260,H+25,'muro')
    wall(0,20,20,510,260,H+25,'muro',[(110,80,145,245),(320,160,125,245)]);
    window(4,110,12,80,z+120,100,'translucido',1); window(4,320,12,160,z+100,120,'translucido')
    wall(20,510,810,20,z,H,'muro',[(110,160,100,220),(390,80,0,205),(570,180,100,220)])
    # revoque exterior del frente y del oeste
    wall(-1.5,530,853,2,260,310,'fachada',[(110,160,125,245),(390,80,25,230),(570,180,125,245)])
    window(110,516,160,8,z+100,120); window(570,516,180,8,z+100,120)
    for x,w in ((108,164),(568,184)): box(x,506,z+97,w,5,3,'mesada',.4); box(x,529,z+97,w,7,3,'mesada',.4)
    frame_door(390,510,80,20,z,205,'negro'); leaf(394,514,72,-88,z,200,'negro','full')
    wall(320,20,10,490,z,H,'muro',[(130,80,0,200),(360,80,0,200)])
    wall(430,120,10,290,z,H,'muro',[(180,80,0,200)]); wall(440,120,390,10,z,H,'muro')
    box(440,400,z,40,10,H,'muro'); box(480,400,z,10,110,H,'muro'); wall(20,220,300,10,z,H,'muro')
    frame_door(320,130,10,80,z); use('P_bano'); leaf(325,206,72,188,z,196); use('PA')
    frame_door(320,360,10,80,z); use('P_dormi2'); leaf(325,436,72,186,z,196); use('PA')
    frame_door(430,180,10,80,z); use('P_principal'); leaf(436,256,72,4,z,196); use('PA')
    # azulejos del baño
    box(20,20,z,300,.8,H,'subway'); box(319.2,20,z,.8,92,H,'subway')
def techo():
    use('TECHO'); box(20.1,20.1,545,809.8,489.8,25,'cielo'); box(15,15,570,820,502,3,'vecino')
    for x,y,w,d in ((-2,-2,854,17),(-2,517,854,17),(-2,15,17,502),(835,15,17,502)): box(x,y,570,w,d,18,'fachada')
def cocina():
    use('COCINA')
    box(381,430,-20,468,374,18.5,'corte'); box(400,430,-1.5,430,355,.4,'junta'); box(500,410,-1.4,240,20,1.41,'terracota')
    # al sur está pegada al Dep 2: muro ciego. La puerta existente da al patio, por el costado oeste
    wall(380,430,20,375,0,265,'muro',[(545,90,0,205)]); wall(830,430,20,375,0,265,'muro'); wall(400,785,430,20,0,265,'muro')
    frame_door(380,545,20,90,0,205,'puerta_ext'); use('P_cocina'); leaf(396,549,82,-4,0,201,'puerta_ext',True); use('COCINA')
    wall(377,532,3,273,0,281,'fachada',[(545,90,0,205)])
    # La cocina que ya existe, de las fotos: frente de mesada contra la medianera este, isla con anafe y campana.
    # Medidas de muebles estimadas por foto; el pasaplatos al Dep 2 (muro sur) se dibuja cerrado.
    box(500,411,-1,240,19,1,'terracota') if False else None
    A,B_=40,14   # piso existente: cerámico grande beige con taco topo
    for i in range(-14,20):
        for j in range(-14,20):
            ox,oy=560+i*A-j*B_,600+i*B_+j*A
            for q,mm in (([(ox,oy),(ox+A,oy),(ox+A,oy+A),(ox,oy+A)],'ceramico'),([(ox+A-0,oy+A-B_+B_),(ox+A,oy+A),(ox+A,oy+A),(ox+A,oy+A)],None),([(ox,oy+A),(ox+0,oy+A),(ox,oy+A),(ox,oy+A)],None),([(ox-B_,oy+A-B_+B_-B_),(ox,oy+A-B_),(ox,oy+A),(ox-B_,oy+A)],'taco')):
                if not mm: continue
                cx=sum(p[0] for p in q)/4; cy=sum(p[1] for p in q)/4; q=[(p[0]+(.2 if p[0]<cx else -.2),p[1]+(.2 if p[1]<cy else -.2)) for p in q]
                for nx,ny,c in ((-1,0,-400),(1,0,830),(0,-1,-430),(0,1,785)): q=recorta(q,nx,ny,c) if q else q
                if len(q)>2: add('ceramico',[V(x,y,.15) for x,y in q],[tuple(range(len(q)))],mm)
    box(400,430,-1,430,355,1,'junta')
    box(400,430,0,100,.8,265,'verde'); box(740,430,0,90,.8,265,'verde')      # el muro verde: lo que queda a los lados del vano
    E=830
    def frente(y0,y1,z0,z1,m,n,x=772,man=True):
        box(x,y0,z0,E-x,y1-y0,z1-z0,m,.2); g=(y1-y0)/n
        for i in range(n):
            box(x-1.8,y0+i*g+.3,z0+.4,1.8,g-.6,z1-z0-.8,m,.25)
            if man: yy=y0+i*g+(g-5 if i%2==0 else 5); L=min(26,(z1-z0)*.45); zz=(z1-L-5) if z0<100 else (z0+5); tube((x-4.6,yy,zz),(x-4.6,yy,zz+L),.55,'acero',8)
    # lavarropas en la esquina noreste
    box(768,436,1,60,59,84,'blanco',1.5); n=40
    def disco(x,yc,zc,r0,mm,t=2):
        v=[V(x+k,yc+r0*math.cos(2*math.pi*i/n),zc+r0*math.sin(2*math.pi*i/n)) for k in (0,-t) for i in range(n)]
        add('disco',v,[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mm)
    disco(768,466,42,21,'acero',2.5); disco(765.6,466,42,16.5,'pantalla',2.5); box(767,440,73,1.2,51,9,'tela_gris')
    frente(434,500,150,212,'crema',2,796)
    # torre de horno y microondas
    box(772,500,8,58,62,206,'wengue',.3); frente(501,561,10,74,'wengue',2); box(769,503,77,3,56,58,'acero',.4); box(768,507,82,1.2,48,38,'pantalla',.3); tube((765,509,125),(765,553,125),.9,'acero',8)
    box(770.5,503,137,2,56,74,'pantalla'); box(764,506,138,40,50,29,'blanco',.8); box(763.4,508,141,.8,34,23,'pantalla')
    # bajo mesada, bacha, revestimiento y alacenas
    box(778,562,0,52,154,9,'wengue'); frente(562,716,10,87,'crema',4); box(768,562,87,62,154,3.5,'granito',.4)
    box(828.6,562,90.5,1.4,154,58,'azulejo_cocina'); box(828.2,562,118,1.2,154,5,'taco')
    box(778,606,90.6,40,62,.6,'acero',.2); box(782,610,90.9,32,25,.5,'pantalla'); box(782,639,90.9,32,25,.5,'pantalla')
    tube((822,637,91),(822,637,128),1,'acero',10); tube((822,637,128),(808,637,133),1,'acero',10); tube((808,637,133),(806,637,112),1.3,'acero',10)
    frente(562,602,150,212,'crema',2,796); box(797,602,150,33,34,62,'acero',.4); box(796,605,153,1.2,28,56,'translucido'); frente(636,716,150,212,'crema',2,796)
    light(806,640,148.5,6,120,5,(1,.95,.88))
    # torre despensa y caño de la esquina sureste
    frente(716,782,8,86,'wengue',2,770); frente(716,782,87,214,'wengue',2,770); cyl(815,768,214,6,51,'blanco')
    # isla con anafe
    box(600,548,0,78,150,87,'crema',.3); box(603,551,0,72,144,8,'wengue') if False else None
    box(578,522,87,112,200,3.5,'granito',1.2)
    box(630,592,90.5,50,76,1.2,'acero',.4)
    for a in (642,667):
        for b in (606,630): cyl(a,b,91.6,5.5,1.4,'hierro'); box(a-9,b-.5,93,18,1,.9,'hierro'); box(a-.5,b-9,93,1,18,.9,'hierro')
    box(634,644,91.6,42,20,1.6,'hierro',.3)
    lathe(655,606,[(10,94),(10.8,95),(10.8,106),(10,106)],'acero'); lathe(655,606,[(10.8,106),(9,108.5),(2,109.5),(1.6,112)],'acero')
    # campana de isla: bandeja y conducto al techo
    box(622,572,163,66,116,7,'acero',.4); cyl(655,630,170,16,95,'acero',seg=64)
    for i,(yy,mm) in enumerate(((585,'ceramica'),(676,'blanco'))): plant(640,yy,170,'pothos',26,6.5,mm,90+i)
    # banquetas de caño
    for yy in (585,655):
        for u,w in ((-17,-17),(-17,17),(17,-17),(17,17)): tube((556+u,yy+w,0),(556+u*.85,yy+w*.85,64),1.3,'acero',10)
        for w in (-16,16): tube((556-15,yy+w*.9,64),(556-20,yy+w,97),1.3,'acero',10)
        for zz in (76,83,90,97): tube((556-17-(zz-70)*.1,yy-16,zz),(556-17-(zz-70)*.1,yy+16,zz),.8,'acero',8)
        soft(556-17,yy-17,64,34,34,5,'naranja',2.5)
    tube((540,585-14,20),(540,585+14,20),.9,'acero',8); tube((540,655-14,20),(540,655+14,20),.9,'acero',8)
    lathe(600,700,[(6,90.5),(13,95),(15,99),(14,99)],'ceramica')
    prism_xz([(545+17*math.cos(2*math.pi*i/48),190+17*math.sin(2*math.pi*i/48)) for i in range(48)],781.5,784.9,'negro'); prism_xz([(545+14.5*math.cos(2*math.pi*i/48),190+14.5*math.sin(2*math.pi*i/48)) for i in range(48)],781.1,782,'tela_clara'); box(544.4,780.7,190,1.2,.4,11,'negro'); box(545,780.7,189.4,8,.4,1.2,'negro')
    for x,y in ((560,500),(735,500),(560,720),(735,700)): spot(x,y,265,16)
    # techo existente: queda a +2,80; el primer metro lo reemplaza la losa nueva
    use('DECK'); box(380,532,265,470,273,15,'cielo'); 
    for i in range(19):
        yy=533+i*14.35; box(380,yy,281,470,13.8,4,'deck',.3)
    baranda([(385,536),(385,801),(845,801)],PA)
    box(470,690,PA,70,70,.1,'yute')
def deck_muebles():
    use('DECK_M')
    for x,y,a in ((610,690,-60),(720,690,-120)):
        silla(x,y,PA,a,'tela_clara','negro')
    cyl(665,715,PA+42,24,2.5,'roble_x',bevel=.5); cyl(665,715,PA,2.5,42,'negro'); cyl(665,715,PA,15,1.5,'negro')
    plant(815,565,PA,'ficus',95,20,'ceramica',3); plant(815,770,PA,'sansevieria',70,17,'blanco',6); plant(412,775,PA,'ficus',65,16,'ceramica',9)
def muebles_pb():
    use('PB_M')
    # sillón contra el muro oeste, bajo la ventana alta; TV en el tabique del toilette
    box(24,40,10,84,212,16,'tela_gris',3)
    for a in (30,96):
        for b in (46,240): box(a,b,0,5,5,10,'nogal')
    soft(22,42,24,24,208,56,'tela_gris',9)
    for y in (38,234): soft(24,y,22,86,20,38,'tela_gris',8)
    for i in range(2): soft(42,59+i*88,25,68,87,20,'tela_gris',7); soft(38,62+i*88,43,20,81,42,'tela_gris',9)
    soft(56,64,46,16,46,42,'tela_ocre',9); soft(56,186,46,16,46,42,'tela_azul',9)
    box(100,45,0,230,205,1,'yute',.4)
    box(165,100,34,60,105,3.5,'nogal',.8)
    for a in (170,216):
        for b in (106,195): box(a,b,0,4,4,34,'nogal')
    box(180,120,37.5,20,28,2.5,'tela_azul',.3); box(181,122,40,18,24,2,'tela_clara',.3); lathe(200,175,[(5,37.5),(9,43),(9.5,44),(8,43)],'ceramica')
    box(392,35,12,36,140,30,'roble_y',.5); box(391.6,104.6,14,.6,.6,26,'negro'); box(424,45,72,4,120,68,'pantalla',.5)
    plant(408,152,42,'pothos',30,7,'ceramica',12); 
    # comedor junto a la ventana al patio
    box(230,318,72,140,80,3.5,'nogal',1)
    for a in (236,358):
        for b in (324,386): box(a,b,0,6,6,72,'nogal',.4)
    silla(268,305,0,90); silla(332,305,0,90); silla(212,358,0,0); silla(388,358,0,180)
    lathe(300,358,[(7,75.5),(9,84),(5,96),(5.5,98)],'ceramica'); vs=[];fs=[]; rnd=random.Random(5)
    for i in range(22): leafmesh(vs,fs,(300,358,96),rnd.uniform(0,6.28),rnd.uniform(.5,1.4),rnd.uniform(14,26),5,1)
    add('ramo',vs,fs,'hoja2',smooth=True)
    lathe(300,358,[(22,178),(20,186),(7,197),(2,199)],'negro'); tube((300,358,199),(300,358,260),.4,'negro'); cyl(300,358,180,5,6,'foco'); light(300,358,177,22,22,20)
    plant(452+190-120+130,0+212,0,'sansevieria',75,15,'yute',2) if False else None
    plant(790,388,0,'ficus',105,17,'yute',7); plant(462,392,0,'sansevieria',85,14,'yute',2)
    cuadro(230,20,120,60,80,'N'); cuadro(305,20,120,60,80,'N','tela_azul'); cuadro(580,190,130,45,60,'N','tela_verde')
    for x,y in ((110,80),(250,80),(370,80),(110,280),(400,290),(540,300),(690,300),(690,220),(790,300)): spot(x,y,260,15)
    # toilette
    inodoro(478,20,0); lavabo(574,128,0,46,48,'E',True,24); spot(530,150,260,12)
    # luz de la escalera
    light(828,70,190,3,20,10,rot=(0,math.pi/2,0))
def muebles_pa():
    use('PA_M'); z=PA
    # baño: ducha, inodoro, bidet, vanitory
    box(230,20,z,90,90,4,'blanco',1); box(236,26,z+4,78,78,.4,'corte'); box(229,20,z+4,1,90,196,'vidrio'); box(228.5,109,z+4,2,2,196,'negro'); box(228.5,20,z+199,2,90,2,'negro')
    tube((275,22,z+100),(275,22,z+212),1.1,'negro'); tube((275,22,z+212),(275,52,z+212),1.1,'negro'); cyl(275,54,z+208,12,1.6,'negro'); box(268,20.8,z+104,14,5,4,'negro',.5)
    inodoro(182,20.8,z); inodoro(126,20.8,z,True); lavabo(24,20.8,z,72,47,'N',True,32); box(20.5,90,z+100,1,1,1,'negro')
    tube((22,206,z+130),(22,206,z+130.1),.1,'negro'); box(40,216,z+118,60,3.5,2,'negro',.4); soft(46,213.5,z+62,34,5,60,'tela_clara',2)
    box(60,85,z,90,55,1.3,'tela_clara',.5); plant(218,205,z,'sansevieria',50,11,'ceramica',14) if False else None
    for x,y in ((70,70),(170,110),(275,65),(170,180)): spot(x,y,z+260,13)
    # pasillo
    for y in (70,190,310,430): spot(380,y,z+260,11)
    cuadro(380,20,z+125,50,70,'N')
    light(630,70,z+257,120,10,24)
    # dormitorio 2
    placard(160,230,z,160,58,H2,2); cama(58,231,z,90,190,'N','tela_azul','roble'); 
    box(21,232,z+40,35,32,3,'roble_x',.5); lathe(38,248,[(8,z+57),(6,z+69)],'tela_clara'); tube((38,248,z+43),(38,248,z+58),.7,'negro')
    box(180,462,z+72,120,47,3,'roble_x',.6)
    for a in (183,293):
        for b in (466,502): box(a,b,z,4,4,72,'negro',.3)
    silla(235,447,z,90,'tela_gris','negro'); box(222,490,z+75,30,2,20,'pantalla',.4); box(218,470,z+75,34,13,1.2,'negro',.3); 
    for i,mm in enumerate(('tela_ocre','tela_azul','tela_clara','tela_verde','tela_ocre')): box(280+i*3.6,486,z+75,3.2,16,21-i%3*2,mm,.2)
    box(130,425,z,100,30,1,'tela_clara',.4) if False else box(152,300,z,95,130,1,'tela_gris',.4)
    cuadro(102,230,z+140,55,40,'N','tela_azul')
    for x,y in ((105,330),(235,330),(170,440)): spot(x,y,z+260,12)
    for a,b in ((99,124),(256,281)): cortina(a,b,502,z+4,z+232)
    tube((92,502,z+233),(288,502,z+233),1,'negro')
    for a,b in ((548,580),(742,776)): cortina(a,b,501,z+4,z+232)
    tube((540,501,z+233),(784,501,z+233),1,'negro')
    # dormitorio principal
    placard(520,130,z,310,58,H2,4); cama(630,276,z,199,160,'E'); mesa_luz(789,234,z,40,38); mesa_luz(789,441,z,40,38)
    box(545,258,z,150,195,1,'yute',.4)
    box(495,462,z+72,120,47,3,'nogal',.6)
    for a in (498,608):
        for b in (466,502): box(a,b,z,4,4,72,'negro',.3)
    silla(550,445,z,90,'tela_clara','nogal'); lathe(515,485,[(6,z+75),(8,z+82),(4,z+92),(4.5,z+93)],'ceramica'); box(545,474,z+75,32,22,1.6,'acero',.4)
    cuadro(830,356,z+125,90,60,'E')
    for x,y in ((490,300),(600,215),(740,215),(560,440),(760,440)): spot(x,y,z+260,13)
H2=240
def recorta(poly, nx, ny, c):
    """Recorta un polígono con el semiplano nx*x+ny*y<=c"""
    o=[]
    for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
        a,b=nx*x0+ny*y0-c, nx*x1+ny*y1-c
        if a<=0: o.append((x0,y0))
        if a*b<0: u=a/(a-b); o.append((x0+(x1-x0)*u,y0+(y1-y0)*u))
    return o
def lajas(x0, y0, x1, y1, z, paso=52, seed=1, junta=7):
    """Lajas irregulares sueltas sobre tierra, como las que ya hay en el patio."""
    rnd=random.Random(seed); P=[]
    ny=max(1,round((y1-y0)/paso)); nx=max(1,round((x1-x0)/paso))
    for j in range(ny):
        for i in range(nx): P.append((x0+(i+.5+rnd.uniform(-.42,.42)+(.25 if j%2 else -.25))*(x1-x0)/nx, y0+(j+.5+rnd.uniform(-.42,.42))*(y1-y0)/ny))
    for k,(px,py) in enumerate(P):
        q=[(x0+2,y0+2),(x1-2,y0+2),(x1-2,y1-2),(x0+2,y1-2)]
        for m,(a,b) in enumerate(P):
            if m==k: continue
            dx,dy=a-px,b-py; L=math.hypot(dx,dy)
            if L>paso*4: continue
            q=recorta(q,dx/L,dy/L,(dx*px+dy*py)/L+L/2-junta*rnd.uniform(.35,.8))
            if len(q)<3: break
        if len(q)<3: continue
        # contorno quebrado, no recto
        r=[]
        for (ax,ay),(bx_,by_) in zip(q,q[1:]+q[:1]):
            L=math.hypot(bx_-ax,by_-ay); r.append((ax,ay)); n=int(L/11)
            for t in range(1,n+1): u=t/(n+1); d=rnd.uniform(-1.6,.6); r.append((ax+(bx_-ax)*u-(by_-ay)/L*-d*-1, ay+(by_-ay)*u+(bx_-ax)/L*d))
        n=len(r); h=rnd.uniform(2.2,3.6); v=[V(x,y,z) for x,y in r]+[V(x,y,z+h) for x,y in r]
        o=add('laja',v,[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],'laja',.7)
        o.rotation_euler=(0,0,0); o.pass_index=k
# Terreno completo, del croquis: y crece hacia la calle. Sólo el Dep 1 tiene medidas relevadas; el resto es proporción del croquis.
PASAJE=280
def contexto():
    use('CTX')
    box(-90000,-90000,-60,180000,180000,30,'pasto')
    box(0,0,-13,850,430,8,'vereda')   # piso del garaje actual
    box(0,430,-12,850,1700,8,'tierra'); box(0,2130,-12,850,620,8,'vereda'); box(0,1492,-6,440,638,3,'vereda')
    # patio Dep 1: vereda de cemento que ya existe junto a la cocina y al garaje, y lajas sobre tierra
    box(0,430,-6,378,112,3,'vereda'); box(292,542,-6,85,263,3,'vereda')
    lajas(50,545,290,803,-4.6,seed=4); lajas(20,806,134,1488,-4.6,seed=9)
    # pasaje comunero, con el muro del patio y los portones del croquis
    box(-PASAJE,-20,-8,PASAJE,2790,5,'vereda'); box(-PASAJE-18,-20,-4,18,2790,240,'revoque_viejo')
    # la cara de afuera del muro va en la línea medianera, a filo con la casa (x=0)
    for a,b in ((430,850),(1130,1560),(2070,2130)): box(0,a,-4,18,b-a,232,'revoque_viejo')
    porton(6,850,280); porton(6,1560,510)
    porton(-PASAJE,2752,PASAJE-10,False); porton(-PASAJE,-14,PASAJE-6,False)
    # Dep 2: una planta, pegado al patio y a la cocina
    use('DEP2'); H=338
    box(136,806,-4,304,684,H,'revoque_verde'); box(440,806,-4,412,1324,H-1,'revoque_verde')
    for x,y,w,d in ((132,802,308,692),(436,802,418,1332)): box(x,y,H-4,w,d,5,'cemento')
    lathe(640,1250,[(62,H+22),(66,H+28),(66,H+120),(58,H+138),(18,H+146),(18,H+152)],'blanco')
    for a in (-45,45):
        for b in (-45,45): box(635+a,1245+b,H,10,10,23,'hierro')
    # Dep 3 y su patio a la calle
    box(0,2130,-4,850,470,300,'revoque_viejo'); box(-3,2127,296,856,476,6,'cemento')
    box(0,2735,-4,850,18,200,'revoque_viejo'); box(832,2600,-4,18,136,200,'revoque_viejo')
    use('CTX')
    box(-1600,2752,-12,4200,190,9,'vereda'); box(-3000,2942,-20,7000,700,8,'asfalto')
    # vecinos: volúmenes genéricos
    for x,y,w,d,h,m in ((852,-4,560,900,300,'revoque_viejo'),(852,900,620,980,360,'fachada'),(852,1890,560,830,290,'revoque_verde'),(-300,-900,700,880,330,'revoque_viejo'),(402,-760,900,740,300,'fachada'),
                        (-1050,-300,730,900,310,'fachada'),(-980,640,660,1000,280,'revoque_verde'),(-1100,1700,780,1000,340,'revoque_viejo')):
        box(x,y,-4,w,d,h,m); box(x-3,y-3,h-4,w+6,d+6,5,'cemento')
def barrio():
    use('CTX'); rnd=random.Random(12); ms=('fachada','revoque_verde','revoque_viejo','cemento','bloque')
    for i in range(-9,10):
        for j in range(-9,10):
            x=i*1000+rnd.uniform(-60,60); y=j*1000+rnd.uniform(-60,60)
            if -1700<x+430<2300 and -1700<y<4000: continue
            if rnd.random()<.12: continue
            w,d,h=rnd.uniform(620,900),rnd.uniform(620,900),rnd.choice((290,300,320,340,560,590)); box(x,y,-30,w,d,h,rnd.choice(ms)); box(x-4,y-4,h-32,w+8,d+8,8,'cemento')
            if rnd.random()<.45: lathe(x+w/2,y+d/2,[(60,h+10),(62,h+110),(52,h+128),(16,h+135)],rnd.choice(('blanco','cemento','tela_azul')),seg=20)
    for i in range(46):
        a=rnd.uniform(0,6.28); q=rnd.uniform(2300,6500); x,y=430+q*math.cos(a),1000+q*math.sin(a); h=rnd.uniform(450,900); tube((x,y,-30),(x,y,h*.5),14,'nogal',8); bush(x,y,h*.38,h*.33,h*.62,300+i,900,'hoja' if i%3 else 'hoja2',h/150)
def porton(x, y, L, sobre_y=True, h=215):
    """Portón corredizo de caño y chapa"""
    B=(lambda a,l,z,hh,t=5,m='hierro': box(x+3-t/2,y+a,z,t,l,hh,m,.3)) if sobre_y else (lambda a,l,z,hh,t=5,m='hierro': box(x+a,y+3-t/2,z,l,t,hh,m,.3))
    n=max(2,round(L/95))
    for z in (0,h/2-3,h-6): B(0,L,z,6)
    for i in range(n+1): B(i*(L-6)/n,6,0,h)
    B(3,L-6,3,h-6,1.4,'chapa')
def patio():
    """Propuesta de uso: lo que ya hay (lajas, macetas, cantero) ordenado, con una mesa."""
    use('PATIO'); z=-1.5
    # cantero contra el muro del pasaje, con enredadera
    box(18,560,-4,30,240,46,'revoque_viejo',.5); box(20,564,38,24,232,3,'tierra')
    for i in range(7): bush(33,580+i*34,38,14,(60,42,75)[i%3],200+i,170,'hoja' if i%2 else 'hoja2',.8)
    rnd=random.Random(8); vs=[]; fs=[]
    for i in range(1500):
        yy=rnd.gauss(700,70); zz=40+190*rnd.random()**.8
        if 566<yy<840: leafmesh(vs,fs,(19+rnd.uniform(0,9),yy,zz),rnd.uniform(-1.2,1.2),rnd.uniform(-.9,.5),rnd.uniform(6,11),5,1,3)
    add('enredadera',vs,fs,'hoja',smooth=True)
    # banco contra el muro del Dep 2 y mesa
    box(158,762,z+40,140,40,5,'deck',.6)
    for x in (164,284): box(x,766,z,8,32,40,'hierro',.3)
    box(168,672,z+71,120,66,3.5,'deck',.6)
    for x in (173,275):
        for y in (677,725): box(x,y,z,7,7,71,'hierro',.3)
    silla(198,655,z,90,'tela_clara','negro'); silla(258,655,z,90,'tela_clara','negro')
    # estantes con macetas en el muro verde, como hoy
    for x0,zz in ((160,150),(235,185)): box(x0,787,zz,62,17,3,'deck',.3)
    for i,(x,zz) in enumerate(((172,153),(205,153),(248,188),(280,188))): plant(x,795,zz,'pothos',36,7,('barro','ceramica')[i%2],60+i)
    plant(352,665,z,'ficus',105,20,'barro',32); plant(352,722,z,'sansevieria',62,17,'ceramica',33); plant(350,775,z,'ficus',70,16,'barro',34); plant(182,455,z,'sansevieria',70,16,'ceramica',31)
def cielo(sun_el=36, sun_az=222, strength=.11, sun=5.5):
    """Luz de tarde ilustrativa: la orientación real del lote no está relevada. az desde el 'norte' del plano, sentido horario."""
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links
    s=n.new('ShaderNodeTexSky'); s.sun_disc=False; s.sun_elevation=math.radians(sun_el); s.sun_rotation=math.radians(sun_az)
    l.new(s.outputs[0],n['Background'].inputs[0]); n['Background'].inputs[1].default_value=strength
    L=bpy.data.lights.new('sol','SUN'); L.energy=sun; L.angle=math.radians(1.2); L.color=(1,.90,.76); o=bpy.data.objects.new('sol',L)
    a=math.radians(sun_az); e=math.radians(sun_el); d=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
    o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); bpy.context.scene.collection.objects.link(o)
def construir():
    bpy.ops.wm.read_factory_settings(use_empty=True); COL.clear(); M.clear(); materiales()
    planta_baja(); planta_alta(); techo(); cocina(); deck_muebles(); muebles_pb(); muebles_pa(); contexto(); barrio(); patio()
    import foto; foto.aplicar(M)
