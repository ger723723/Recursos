# -*- coding: utf-8 -*-
"""Modelo 3D del dúplex (opción A). Medidas en cm, tomadas del plano:
x = hacia el este, y = hacia el sur (igual que en los planos), z = altura."""
import bpy, math, random
from mathutils import Vector
S = .01
R = 285/16            # alzada 17,8
PA = 285              # nivel planta alta
COL = {}

def V(x, y, z): return (x*S, -y*S, z*S)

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
    cyl(x, y, zc-.8, 4.6, 1, 'blanco'); cyl(x, y, zc-1.0, 3.4, .3, 'foco'); light(x, y, zc-2, 8, 8, power, spread=2.4); use(prev)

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
    box(381,430,-20,468,374,18.5,'corte'); box(400,430,-1.5,430,355,1.5,'terracota'); box(500,410,-1.4,240,20,1.41,'terracota')
    wall(380,430,20,375,0,265,'muro'); wall(830,430,20,375,0,265,'muro')
    wall(400,785,430,20,0,265,'muro',[(600,90,0,205),(415,170,118,168)]); window(415,791,170,8,118,50)
    frame_door(600,785,90,20,0,205,'puerta_ext'); leaf(604,796,82,0,0,201,'puerta_ext',True)
    # revoque exterior
    box(378,532,0,2,273,281,'fachada'); wall(378,805,472,2,0,281,'fachada',[(600,90,0,205),(415,170,118,168)])
    # muebles en L: oeste + sur, como en la foto de referencia
    box(400,520,0,57,265,8,'nogal'); box(400,520,8,60,85,80,'roble',.2); box(400,665,8,60,120,80,'roble',.2); box(460,728,0,125,57,8,'nogal'); box(460,725,8,125,60,80,'roble',.2)
    box(400,518,88,63,87,4,'mesada',.4); box(400,665,88,63,120,4,'mesada',.4); box(463,722,88,125,63,4,'mesada',.4)
    for y in (562,): box(460,y,10,.5,.5,76,'negro'); 
    for x in (502,543): box(x,724.6,10,.4,.5,76,'negro')
    for x in (497,506,538,547): box(x,722.5,52,1.2,1.5,26,'negro',.2)
    for y in (556,567): box(460.5,y,52,1.5,1.2,26,'negro',.2)
    box(400,606,2,62,58,88,'acero',.6); box(462,611,16,1,48,48,'pantalla',.3); box(463,612,68,2.5,46,2,'acero',.5); box(402,608,90,58,54,1.5,'negro',.4)
    for a in (418,446):
        for b in (622,649): cyl(a,b,91.5,7.5,1.6,'hierro'); box(a-9,b-.6,93,18,1.2,1,'hierro'); box(a-.6,b-9,93,1.2,18,1,'hierro')
    prism=[(400,165),(446,165),(446,170),(425,182),(400,182)]; prism_xz(prism,606,664,'acero'); box(400,623,182,24,24,83,'acero',.3)
    box(400,480,0,.6,305,0.1,'subway'); box(400,518,92,.8,267,73,'subway'); box(400,784.2,92,190,.8,26,'subway')
    box(400,672,140,20,100,3,'roble_y',.3); box(480,738,91,58,38,1.3,'acero',.5); tube((510,780,92),(510,780,122),1.2,'negro'); tube((510,780,122),(510,762,120),1.1,'negro')
    plant(409,690,143,'pothos',45,7,'ceramica',4); 
    for i,y in enumerate((718,731,744)): cyl(410,y,143,4.5,13,('tela_ocre','ceramica','tela_clara')[i])
    plant(560,755,92,'ficus',28,8,'blanco',8); box(432,768,92,22,2,32,'roble',.5)
    cyl(436,535,92,6,15,'ceramica')
    box(762,640,2,66,72,182,'acero',1); box(761.4,640,120,1,72,.8,'negro'); box(757,644,60,3,2,55,'negro',.4); box(757,644,126,3,2,40,'negro',.4)
    lathe(600,640,[(19,205),(17,212),(6,222),(2,224)],'negro'); tube((600,640,224),(600,640,265),.4,'negro'); cyl(600,640,207,5,5,'foco'); light(600,640,204,20,20,22)
    for x,y in ((500,560),(720,560),(500,720),(720,720)): spot(x,y,265,16)
    box(560,590,0,130,70,.9,'yute')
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
    placard(520,130,z,310,58,H2,4); cama(630,236,z,199,160,'E'); mesa_luz(789,193,z,40,38); mesa_luz(789,401,z,40,38)
    box(545,220,z,150,195,1,'yute',.4)
    box(495,462,z+72,120,47,3,'nogal',.6)
    for a in (498,608):
        for b in (466,502): box(a,b,z,4,4,72,'negro',.3)
    silla(550,445,z,90,'tela_clara','nogal'); lathe(515,485,[(6,z+75),(8,z+82),(4,z+92),(4.5,z+93)],'ceramica'); box(545,474,z+75,32,22,1.6,'acero',.4)
    plant(700,485,z,'ficus',80,15,'yute',21); cuadro(830,316,z+125,90,60,'E')
    for x,y in ((490,300),(600,215),(740,215),(560,440),(760,440)): spot(x,y,z+260,13)
H2=240
def contexto():
    use('CTX')
    box(-700,430,-30,1080,1400,28,'laja'); box(380,805,-30,900,1000,28,'laja'); box(-70,-500,-30,70,930,28,'vecino')
    box(-90,-400,0,20,2100,230,'bloque')                                  # muro del pasillo comunero
    box(0,-600,-2,1500,597,430,'vecino'); box(853,0,-2,650,1500,310,'vecino')  # vecinos
    box(-900,-500,-2,700,1500,300,'vecino')
    box(-90000,-90000,-40,180000,180000,9,'pasto'); box(0,0,-30,850,430,9,'vecino'); box(-90,1480,0,1000,20,250,'bloque')
    for i in range(9): bush(-20+i*105,1440,-2,58,(250,330,280)[i%3],50+i,900,'hoja' if i%3 else 'hoja2')
    for i,(x,y,r,h) in enumerate(((-45,560,24,130),(-45,680,28,190),(-40,860,32,160),(-45,1000,36,220),(820,870,32,130),(825,990,34,170),(820,1130,30,120))): bush(x,y,-2,r,h,i,520,'hoja' if i%2 else 'hoja2')
    rnd=random.Random(3)
    for i in range(26): bush(-1500+i*170+rnd.uniform(-60,60),1900+rnd.uniform(0,900),150,170,rnd.uniform(300,560),80+i,1100,'hoja' if i%3 else 'hoja2',3.2)
    plant(170,455,-2,'sansevieria',70,16,'ceramica',31); plant(395,840,-2,'ficus',90,18,'tela_ocre',32); plant(560,835,-2,'ficus',60,16,'ceramica',33); plant(735,838,-2,'sansevieria',60,16,'tela_ocre',34)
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
    planta_baja(); planta_alta(); techo(); cocina(); deck_muebles(); muebles_pb(); muebles_pa(); contexto()
