"""Path-traced (Cycles) render of the M1lash engine. Geometry: CAD meshes (mesh.bin/json), motion: state.json.gz (from web/main.js).
usage: python render.py --state FILE --frames A B --out DIR [--spp 48] [--scale 100]"""
import bpy, json, gzip, sys, math, argparse, os, time
import numpy as np
from mathutils import Matrix, Vector
H=os.path.dirname(os.path.abspath(__file__)); S=.01
ap=argparse.ArgumentParser(); ap.add_argument('--state'); ap.add_argument('--frames',type=int,nargs=2); ap.add_argument('--out'); ap.add_argument('--spp',type=int,default=48); ap.add_argument('--scale',type=int,default=100); A=ap.parse_args()
ST=json.load(gzip.open(A.state,'rt') if A.state.endswith('.gz') else open(A.state)); stat=json.load(open(f'{H}/static.json')); meta=json.load(open(f'{H}/m.json')); blob=gzip.open(f'{H}/m.bin.gz','rb').read()
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; col=sc.collection
r=sc.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y=1080,1920; r.resolution_percentage=A.scale; r.fps=30; r.use_persistent_data=True; r.use_motion_blur=True; r.motion_blur_shutter=.5; r.motion_blur_position='START'
c=sc.cycles; c.device='CPU'; c.samples=A.spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.adaptive_min_samples=12; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
c.max_bounces=7; c.diffuse_bounces=2; c.glossy_bounces=4; c.transmission_bounces=2; c.transparent_max_bounces=6; c.volume_bounces=0; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4; c.blur_glossy=.6
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'; sc.view_settings.exposure=.5
r.image_settings.file_format='JPEG'; r.image_settings.quality=96
# ---------- shader helpers
def nodes(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; return m,t.nodes,t.links,t.nodes['Principled BSDF']
def rgb(h): 
    v=[int(h[i:i+2],16)/255 for i in(1,3,5)]; return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v]+[1]
def N(n,t,**k):
    x=n.new(t)
    for a,b in k.items(): setattr(x,a,b)
    return x
def ramp(n,l,src,a,b,ca,cb):
    m=N(n,'ShaderNodeMapRange'); m.inputs['From Min'].default_value=a; m.inputs['From Max'].default_value=b; m.inputs['To Min'].default_value=ca; m.inputs['To Max'].default_value=cb; l.new(src,m.inputs['Value']); return m.outputs['Result']
def metal(name,colr,rough,bump=.0,bscale=60,var=.10,metallic=1.,edge=.35,grime=.34,coat=0.,stretch=None,spec=None):
    m,n,l,b=nodes(name); co=N(n,'ShaderNodeTexCoord'); mp=N(n,'ShaderNodeMapping'); l.new(co.outputs['Object'],mp.inputs['Vector'])
    if stretch: mp.inputs['Scale'].default_value=stretch
    big=N(n,'ShaderNodeTexNoise'); big.inputs['Scale'].default_value=2.2; big.inputs['Detail'].default_value=5; l.new(co.outputs['Object'],big.inputs['Vector'])
    fine=N(n,'ShaderNodeTexNoise'); fine.inputs['Scale'].default_value=bscale; fine.inputs['Detail'].default_value=3; l.new(mp.outputs['Vector'],fine.inputs['Vector'])
    ro=N(n,'ShaderNodeMath',operation='ADD'); l.new(ramp(n,l,big.outputs['Fac'],.3,.7,rough-var,rough+var),ro.inputs[0]); l.new(ramp(n,l,fine.outputs['Fac'],.3,.7,-var*.4,var*.4),ro.inputs[1]); l.new(ro.outputs[0],b.inputs['Roughness'])
    g=N(n,'ShaderNodeNewGeometry'); base=N(n,'ShaderNodeMix',data_type='RGBA'); base.inputs['A'].default_value=[x*(1-grime*.75) for x in rgb(colr)[:3]]+[1]; base.inputs['B'].default_value=rgb(colr); gr=ramp(n,l,big.outputs['Fac'],.32,.55,0,1); pt=ramp(n,l,g.outputs['Pointiness'],.43,.5,0,1); mu=N(n,'ShaderNodeMath',operation='MULTIPLY'); l.new(gr,mu.inputs[0]); l.new(pt,mu.inputs[1]); mx=N(n,'ShaderNodeMath',operation='MAXIMUM'); l.new(mu.outputs[0],mx.inputs[0]); mx.inputs[1].default_value=.45; l.new(mx.outputs[0],base.inputs['Factor'])
    ed=N(n,'ShaderNodeMix',data_type='RGBA'); l.new(base.outputs['Result'],ed.inputs['A']); ed.inputs['B'].default_value=[min(1,x*1.5+.12) for x in rgb(colr)[:3]]+[1]; l.new(ramp(n,l,g.outputs['Pointiness'],.53,.60,0,edge),ed.inputs['Factor']); l.new(ed.outputs['Result'],b.inputs['Base Color'])
    b.inputs['Metallic'].default_value=metallic; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    if bump: 
        bp=N(n,'ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.006; l.new(fine.outputs['Fac'],bp.inputs['Height']); l.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
MT=dict(block=metal('block','#94999d',.55,.55,55,metallic=.82,grime=.28),head=metal('head','#adb1b4',.5,.45,60,metallic=.86,grime=.25),cover=metal('cover','#a81006',.42,.75,90,.05,0.,.15,.25,.15),pan=metal('pan','#33373c',.5,.5,60,.08,.4),
 crank=metal('crank','#c2c5c8',.32,.10,30,.08,stretch=(14,1,1)),cam=metal('cam','#b4b8bc',.2,.08,30,.06,stretch=(14,1,1)),piston=metal('piston','#cfd1d2',.27,.12,40,.07,stretch=(1,1,16)),rings=metal('rings','#3c3f43',.35),rod=metal('rod','#7f858c',.36,.35,70),
 valve=metal('valve','#c4c2bd',.17,.0),bucket=metal('bucket','#8d9196',.22,.05,30),spring=metal('spring','#c98a1c',.34,.0,metallic=.75),cam_gear=metal('cam_gear','#c98a2a',.3,.1,40,.06),dark=metal('dark','#24272b',.42,.25,60,metallic=.6),fly=metal('fly','#7b8087',.33,.12,40,stretch=(1,1,1)),
 spark=metal('spark','#efece4',.18,0,metallic=0,edge=0,grime=.15,coat=.5),coil=metal('coil','#121315',.45,.3,80,metallic=0,edge=.1),intake=metal('intake','#b4b8bc',.48,.5,55),filter=metal('filter','#0d3fae',.28,.0,metallic=.0,coat=.6,grime=.2,edge=.1),alt=metal('alt','#a9adb1',.42,.45,55),
 bolt=metal('bolt','#c9cbcc',.25),plug=metal('plug','#c59a3c',.3,.05),belt=metal('belt','#121214',.62,.35,60,metallic=0,edge=.1),mk1=metal('mk1','#d9a520',.55,metallic=0,grime=.2),mk2=metal('mk2','#c9ccce',.55,metallic=0,grime=.2),cut=metal('cut','#a30d04',.3,.0,metallic=0,edge=.1,grime=.12,coat=.55))
m,n,l,b=nodes('ex'); co=N(n,'ShaderNodeTexCoord'); sp=N(n,'ShaderNodeSeparateXYZ'); l.new(co.outputs['Object'],sp.inputs[0]); no=N(n,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=3; ad=N(n,'ShaderNodeMath',operation='ADD'); l.new(sp.outputs['Z'],ad.inputs[0]); l.new(ramp(n,l,no.outputs['Fac'],.3,.7,-.14,.14),ad.inputs[1]); l.new(co.outputs['Object'],no.inputs['Vector']); cr=N(n,'ShaderNodeValToRGB'); l.new(ramp(n,l,ad.outputs[0],-.4,2.9,0,1),cr.inputs[0]); e=cr.color_ramp.elements; e[0].position=0; e[0].color=rgb('#a8a39a'); e[1].position=1; e[1].color=rgb('#b08d58')
for p_,h_ in((.42,'#a59d90'),(.56,'#7d8fa0'),(.66,'#3f5b9a'),(.76,'#6e4078'),(.86,'#a0582c')): q=e.new(p_); q.color=rgb(h_)
l.new(cr.outputs[0],b.inputs['Base Color']); b.inputs['Metallic'].default_value=1; l.new(ramp(n,l,no.outputs['Fac'],.3,.7,.16,.32),b.inputs['Roughness']); MT['ex']=m
GM=dict(block='block',head='head',cover='cover',pan='pan',crank='crank',cam_in='cam',cam_ex='cam',piston='piston',rings='rings',rod='rod',valve='valve',bucket='bucket',cam_gear='cam_gear',crank_gear='dark',alt_pulley='dark',flywheel='fly',spark='spark',coil='coil',intake='intake',filter='filter',alternator='alt',bolt='bolt',plug='plug',exhaust='ex',filler='coil',spring='spring',belt1='belt',belt2='belt')
def mk(name,P,F,mats,mi=None,ang=35):
    me=bpy.data.meshes.new(name); me.from_pydata([],[],[]); me.vertices.add(len(P)); me.vertices.foreach_set('co',(P*S).astype(np.float32).ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,len(F)*3,3,dtype=np.int32))
    for q in mats: me.materials.append(q)
    if mi is not None: me.polygons.foreach_set('material_index',mi.astype(np.int32))
    me.update(calc_edges=True); me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(ang)); return me
def soup(T):
    P=np.round(T.reshape(-1,3),3); U,inv=np.unique(P,axis=0,return_inverse=True); F=inv.reshape(-1,3); ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); return U,F[ok],ok
ME={}
for k,(o,ln) in meta.items():
    T=np.frombuffer(blob,np.float32,ln,o).reshape(-1,3,3).copy(); ax=0 if k.endswith('_x') else 1 if k.endswith('_y') else -1; cut=np.zeros(len(T),bool)
    if ax==0:
        v=-150.5 if k.startswith('crank') else -162.5 if k.startswith('cam') else -154; cut=(np.abs(T[:,:,0]-v)<.05).all(1)
        if k[:4] in('head','cove'): cut|=((np.abs(T[:,:,0]+138)<.05)&(np.abs(T[:,:,1])<13.2)).all(1)|((np.abs(np.abs(T[:,:,1])-13)<.05).all(1)&(T[:,:,0]<-137.9).all(1))
    if ax==1: cut=(np.abs(T[:,:,1])<.05).all(1)
    U,F,ok=soup(T); g=k[:-2] if ax>=0 else k; ME[k]=mk(k,U,F,[MT[GM[g]],MT['cut']],cut[ok])
for k in('spring','belt1','belt2'):
    g=stat[k]; P=np.array(g['p'],float).reshape(-1,3); F=np.array(g['i'] if g['i'] else range(len(P))).reshape(-1,3)
    if not g['i']: U,F,_=soup(P.reshape(-1,3,3)); P=U
    ME[k]=mk(k,P,F,[MT[GM[k]]])
OB=[]
for i,g in enumerate(stat['names']):
    o=bpy.data.objects.new(f'{g}_{i}',ME[g]); o.rotation_mode='QUATERNION'; col.objects.link(o); OB.append(o)
IN={}
for d in stat['inst']:
    w,a,b_=[x*S/2 for x in d['s']]; me=bpy.data.meshes.new(d['n']); me.from_pydata([(x*w,y*a,z*b_) for x in(-1,1) for y in(-1,1) for z in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.materials.append(MT['belt' if d['n']=='tooth' else d['n']]); L=[]
    for i in range(d['c']): o=bpy.data.objects.new(d['n'],me); col.objects.link(o); L.append(o)
    IN[d['n']]=L
# fuel droplets / smoke dots
import bmesh
bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=S); dm=bpy.data.meshes.new('drop'); bm.to_mesh(dm); [setattr(p,'use_smooth',True) for p in dm.polygons]
m,n,l,b=nodes('drop'); oi=N(n,'ShaderNodeObjectInfo'); l.new(oi.outputs['Color'],b.inputs['Base Color']); l.new(oi.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.9; b.inputs['Roughness'].default_value=.15; dm.materials.append(m); DR=[]
for i in range(190): o=bpy.data.objects.new('drop',dm); col.objects.link(o); o.visible_shadow=False; DR.append(o)
# gas: three noise sheets inside the cut chamber (clean, no volume noise)
def gasmat(i):
    m=bpy.data.materials.new(f'gas{i}'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); out=N(n,'ShaderNodeOutputMaterial'); co=N(n,'ShaderNodeNewGeometry'); mp=N(n,'ShaderNodeMapping'); l.new(co.outputs['Position'],mp.inputs['Vector']); nz=N(n,'ShaderNodeTexNoise',noise_dimensions='4D'); nz.inputs['Scale'].default_value=4.6; nz.inputs['Detail'].default_value=6; nz.inputs['Roughness'].default_value=.58; nz.inputs['Distortion'].default_value=1.1; l.new(mp.outputs['Vector'],nz.inputs['Vector'])
    pw=ramp(n,l,nz.outputs['Fac'],.34,.66,0,1); cr=N(n,'ShaderNodeValToRGB'); l.new(pw,cr.inputs[0]); e=cr.color_ramp.elements; e[0].position=.12; e[1].position=1.; e.new(.55); em=N(n,'ShaderNodeEmission'); l.new(cr.outputs[0],em.inputs['Color']); tr=N(n,'ShaderNodeBsdfTransparent'); al=N(n,'ShaderNodeMapRange'); l.new(pw,al.inputs['Value']); ms=N(n,'ShaderNodeMixShader'); l.new(al.outputs[0],ms.inputs[0]); l.new(tr.outputs[0],ms.inputs[1]); l.new(em.outputs[0],ms.inputs[2]); l.new(ms.outputs[0],out.inputs['Surface'])
    return nz,mp,cr,em,al,m
GA=[]
for i in range(4):
    g=gasmat(i); me=bpy.data.meshes.new(f'gas{i}'); me.materials.append(g[5]); o=bpy.data.objects.new(f'gas{i}',me); col.objects.link(o); o.visible_shadow=False; o.visible_glossy=True; GA.append((o,g))
def gasmesh(me,mode,cx,crown):
    V=[];F=[];K=24
    for d in((-153.3,-140.,-124.) if mode=='x' else (.8,13.,26.)):
        w=math.sqrt(39.1**2-((d+138)**2 if mode=='x' else d*d)); o0=len(V)
        for j in range(K+1):
            a=-w+2*w*j/K; zt=(214+max(0.,37.5-abs(a))*.364) if mode=='x' else ((227.5-d*.364) if abs(a)<30.8 else 214)
            V+=[(d,a,crown+.1),(d,a,zt)] if mode=='x' else [(cx+a,d,crown+.1),(cx+a,d,zt)]
        F+=[(o0+2*j,o0+2*j+2,o0+2*j+3,o0+2*j+1) for j in range(K)]
    me.clear_geometry(); me.from_pydata([(a*S,b*S,c_*S) for a,b,c_ in V],[],F); me.update()
def ss(a,b,x): x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def lerp(a,b,t): return [x+(y-x)*t for x,y in zip(a,b)]
def gasset(g,cyc,t,op):
    nz,mp,cr,em,al,_=g; e=cr.color_ramp.elements
    def c3(a,b,c_,st,a0,a1,sp): 
        for q,v in zip(e,(a,b,c_)): q.color=(*v,1)
        em.inputs['Strength'].default_value=st; al.inputs['To Min'].default_value=a0*op; al.inputs['To Max'].default_value=a1*op; nz.inputs['W'].default_value=t*sp; mp.inputs['Location'].default_value=(0,0,-t*sp*.5)
    H=((.55,.022,.001),(1.,.13,.006),(1.,.47,.07)); C_=((.16,.010,.002),(.42,.035,.004),(.80,.12,.012)); G=((.035,.036,.040),(.10,.10,.11),(.26,.26,.28)); B0=((.012,.05,.16),(.04,.16,.50),(.16,.42,.95)); B1=((.05,.02,.30),(.16,.07,.80),(.50,.36,1.))
    if cyc<180: k=ss(45,175,cyc); q=[lerp(x,y,k) for x,y in zip(H,C_)]; c3(*q,2.2+20*math.exp(-cyc/16)-.9*k,.62-.25*k,.97-.22*k,2.6)
    elif cyc<360: k=ss(180,245,cyc); q=[lerp(x,y,k) for x,y in zip(C_,G)]; c3(*q,1.3-.3*k,.30,.72-.12*k,1.2)
    elif cyc<540: k=ss(362,430,cyc); c3(*B0,1.0,.05*k,.42*k,1.1)
    else: k=ss(560,715,cyc); q=[lerp(x,y,k) for x,y in zip(B0,B1)]; c3(*q,1.+1.2*k,.05+.40*k,.42+.45*k,1.1+k*.5)
# ---------- set
m,n,l,b=nodes('floor'); no=N(n,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=1.1; no.inputs['Detail'].default_value=9; no2=N(n,'ShaderNodeTexNoise'); no2.inputs['Scale'].default_value=14; no2.inputs['Detail'].default_value=8; co=N(n,'ShaderNodeTexCoord'); [l.new(co.outputs['Object'],q.inputs['Vector']) for q in(no,no2)]
l.new(ramp(n,l,no.outputs['Fac'],.3,.7,.13,.42),b.inputs['Roughness']); mx=N(n,'ShaderNodeMix',data_type='RGBA'); mx.inputs['A'].default_value=(.018,.020,.024,1); mx.inputs['B'].default_value=(.034,.037,.043,1); l.new(ramp(n,l,no2.outputs['Fac'],.35,.7,0,1),mx.inputs['Factor']); l.new(mx.outputs['Result'],b.inputs['Base Color']); bp=N(n,'ShaderNodeBump'); bp.inputs['Strength'].default_value=.05; bp.inputs['Distance'].default_value=.02; l.new(no2.outputs['Fac'],bp.inputs['Height']); l.new(bp.outputs['Normal'],b.inputs['Normal'])
ge=N(n,'ShaderNodeNewGeometry'); ln_=N(n,'ShaderNodeVectorMath',operation='LENGTH'); fl2=N(n,'ShaderNodeVectorMath',operation='MULTIPLY'); fl2.inputs[1].default_value=(1,1,0); l.new(ge.outputs['Position'],fl2.inputs[0]); l.new(fl2.outputs[0],ln_.inputs[0]); fa=N(n,'ShaderNodeMapRange'); fa.interpolation_type='SMOOTHSTEP'; fa.inputs['From Min'].default_value=3.5; fa.inputs['From Max'].default_value=13; l.new(ln_.outputs['Value'],fa.inputs['Value'])
tc=N(n,'ShaderNodeTexCoord'); vm=N(n,'ShaderNodeVectorMath',operation='DISTANCE'); vm.inputs[1].default_value=(.5,.54,0); l.new(tc.outputs['Window'],vm.inputs[0]); BR=N(n,'ShaderNodeValToRGB'); l.new(vm.outputs['Value'],BR.inputs[0]); be=N(n,'ShaderNodeEmission'); l.new(BR.outputs[0],be.inputs['Color']); mxs=N(n,'ShaderNodeMixShader'); l.new(fa.outputs[0],mxs.inputs[0]); l.new(b.outputs[0],mxs.inputs[1]); l.new(be.outputs[0],mxs.inputs[2]); l.new(mxs.outputs[0],n['Material Output'].inputs['Surface'])
fm=bpy.data.meshes.new('floor'); R_=60; fm.from_pydata([(-R_,-R_,0),(R_,-R_,0),(R_,R_,0),(-R_,R_,0)],[],[(0,1,2,3)]); fm.materials.append(m); FL=bpy.data.objects.new('floor',fm); col.objects.link(FL)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; bgn=n['Background']; lp=N(n,'ShaderNodeLightPath'); tc=N(n,'ShaderNodeTexCoord'); vm=N(n,'ShaderNodeVectorMath',operation='DISTANCE'); vm.inputs[1].default_value=(.5,.54,0); l.new(tc.outputs['Window'],vm.inputs[0]); cr=N(n,'ShaderNodeValToRGB'); l.new(vm.outputs['Value'],cr.inputs[0]); 
for q in(cr,BR): q.color_ramp.elements[0].color=(.060,.085,.125,1); q.color_ramp.elements[1].color=(.004,.006,.010,1); q.color_ramp.elements[1].position=.72
mix=N(n,'ShaderNodeMix',data_type='RGBA'); mix.inputs['A'].default_value=(.035,.045,.065,1); l.new(cr.outputs[0],mix.inputs['B']); l.new(lp.outputs['Is Camera Ray'],mix.inputs['Factor']); l.new(mix.outputs['Result'],bgn.inputs['Color'])
def area(name,sx,sy,pw,colr):
    L=bpy.data.lights.new(name,'AREA'); L.shape='RECTANGLE'; L.size=sx; L.size_y=sy; L.energy=pw; L.color=colr; o=bpy.data.objects.new(name,L); o.visible_camera=False; col.objects.link(o); return o
top=area('top',9,5,1500,(1,.96,.90)); keyL=area('key',4,7,1500,(1,.93,.84)); rimL=area('rim',1.6,9,1500,(.62,.78,1)); fill=area('fill',8,8,620,(.75,.86,1)); warm=area('warm',1.4,8,650,(1,.62,.34))
def aim(o,p,q): o.location=p; o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
FX=bpy.data.lights.new('fx','POINT'); FX.color=(1,.50,.18); FX.shadow_soft_size=.18; FXo=bpy.data.objects.new('fx',FX); col.objects.link(FXo)
# spark arc
import random
m=bpy.data.materials.new('arc'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); out=N(n,'ShaderNodeOutputMaterial'); AE=N(n,'ShaderNodeEmission'); AE.inputs['Color'].default_value=(.55,.72,1,1); l.new(AE.outputs[0],out.inputs[0])
ac=bpy.data.curves.new('arc','CURVE'); ac.dimensions='3D'; ac.bevel_depth=.0065; ac.bevel_resolution=1; ac.materials.append(m); ARC=bpy.data.objects.new('arc',ac); col.objects.link(ARC); ARC.visible_shadow=False
def arcs(f):
    rn=random.Random(f); ac.splines.clear()
    for b_ in range(4):
        p0=Vector((-1.56,rn.uniform(-.02,.02),2.225)); ang=rn.uniform(-1.1,1.1) if b_ else 0; L_=rn.uniform(.05,.13) if b_ else .07; q=ac.splines.new('POLY'); q.points.add(6)
        for i in range(7): u=i/6; q.points[i].co=(p0.x,p0.y+math.sin(ang)*L_*u+rn.uniform(-.012,.012)*(0<i<6),p0.z-math.cos(ang)*L_*u*.8+rn.uniform(-.010,.010),1); q.points[i].radius=(1-.6*u)*(1.3 if b_==0 else .6)
# slicing plane
m=bpy.data.materials.new('laser'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); out=N(n,'ShaderNodeOutputMaterial'); em=N(n,'ShaderNodeEmission'); em.inputs['Color'].default_value=(1,.16,.04,1); tr=N(n,'ShaderNodeBsdfTransparent'); ms=N(n,'ShaderNodeMixShader'); co=N(n,'ShaderNodeTexCoord'); br=N(n,'ShaderNodeTexBrick'); br.offset=0; br.inputs['Scale'].default_value=1; br.inputs['Brick Width'].default_value=.4; br.inputs['Row Height'].default_value=.4; br.inputs['Mortar Size'].default_value=.006; br.inputs['Color1'].default_value=(.010,)*3+(1,); br.inputs['Color2'].default_value=(.010,)*3+(1,); br.inputs['Mortar'].default_value=(.42,)*3+(1,); l.new(co.outputs['Object'],br.inputs['Vector']); l.new(br.outputs['Color'],ms.inputs[0]); l.new(tr.outputs[0],ms.inputs[1]); l.new(em.outputs[0],ms.inputs[2]); l.new(ms.outputs[0],out.inputs[0])
sm_=bpy.data.meshes.new('laser'); sm_.from_pydata([(-3.8,-2.8,0),(3.8,-2.8,0),(3.8,2.8,0),(-3.8,2.8,0)],[],[(0,1,2,3)]); sm_.materials.append(m); SLo=bpy.data.objects.new('laser',sm_); SLo.rotation_euler=(0,math.pi/2,0); col.objects.link(SLo); SLo.visible_shadow=False
cd=bpy.data.cameras.new('cam'); cd.sensor_fit='VERTICAL'; cd.angle_y=math.radians(28); cd.clip_start=.3; cd.clip_end=300; cam=bpy.data.objects.new('cam',cd); cam.rotation_mode='QUATERNION'; col.objects.link(cam); sc.camera=cam; cd.dof.use_dof=True
BO=bpy.data.meshes.new('bool'); BO.from_pydata([(x,y,z) for x in(-12,0) for y in(-12,12) for z in(-12,20)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); BOo=bpy.data.objects.new('bool',BO); BOo.hide_render=True; col.objects.link(BOo); MODS=[]
def M4(e): m=Matrix((e[0:4],e[4:8],e[8:12],(0,0,0,1))); m.translation=m.translation*S; return m
def key(o,m0,m1,f):
    o.animation_data_clear()
    for m,ff in((m0,f),(m1,f+.5)):
        loc,q,s=m.decompose()
        if ff!=f and q.dot(o.rotation_quaternion)<0: q.negate()
        o.location=loc; o.rotation_quaternion=q; o.scale=s
        if m0!=m1: [o.keyframe_insert(p,frame=ff) for p in('location','rotation_quaternion')]
    if m0!=m1:
        try: fcs=o.animation_data.action.fcurves
        except AttributeError: fcs=[f_ for ly in o.animation_data.action.layers for s_ in ly.strips for bag in s_.channelbags for f_ in bag.fcurves]
        for fc in fcs:
            for k in fc.keyframe_points: k.interpolation='LINEAR'
            fc.extrapolation='LINEAR'
os.makedirs(A.out,exist_ok=True)
for f in range(*A.frames):
    fn=f'{A.out}/f{f:05d}.jpg'
    if os.path.exists(fn): continue
    t0=time.time(); a,b=ST[str(f)]; t=f/30; sc.frame_set(f); md=a['mode']; pos0=dict(zip(a['v'],range(len(a['v'])))); pos1=dict(zip(b['v'],range(len(b['v']))))
    for md_ in MODS: md_[0].modifiers.remove(md_[1])
    MODS.clear()
    for i,o in enumerate(OB):
        v=i in pos0; o.hide_render=not v
        if v:
            q=a['m'][pos0[i]*12:pos0[i]*12+12]; j=pos1.get(i); key(o,M4(q),M4(b['m'][j*12:j*12+12]) if j is not None else M4(q),f)
            if a['clip'] is not None:
                xs=[(o.matrix_basis@Vector(c_)).x for c_ in o.bound_box]; cx=-a['clip']*S
                if max(xs)<cx: o.hide_render=True
                elif min(xs)<cx: mo=o.modifiers.new('cut','BOOLEAN'); mo.object=BOo; mo.operation='DIFFERENCE'; mo.solver='FLOAT'; MODS.append((o,mo)); BOo.location=(cx,0,0)
    for L in IN.values(): [setattr(o,'hide_render',True) for o in L]
    for d,d1 in zip(a['inst'],b['inst']):
        for i,o in enumerate(IN[d['n']]):
            if a['clip'] is not None and d['x']<-a['clip']: continue
            o.hide_render=False; y,z,g=d['L'][3*i:3*i+3]; y1,z1,g1=d1['L'][3*i:3*i+3]; g1=g+((g1-g+math.pi)%(2*math.pi)-math.pi); o.animation_data_clear()
            for (yy,zz,gg),ff in(((y,z,g),f),((y1,z1,g1),f+.5)): o.location=(d['x']*S,yy*S,zz*S); o.rotation_euler=(gg,0,0); o.keyframe_insert('location',frame=ff); o.keyframe_insert('rotation_euler',frame=ff)
    pt=a.get('pt'); p1=b.get('pt')
    for i,o in enumerate(DR):
        o.hide_render=not pt or pt[7*i+3]<=.2 or a['cyc'][0]<186
        if not o.hide_render:
            q=pt[7*i:7*i+7]; q1=(p1 or pt)[7*i:7*i+7]; o.scale=[q[3]*.62]*3; o.color=(*q[4:7],1); o.animation_data_clear()
            for u,ff in((q,f),(q1 if q1[3]>.2 else q,f+.5)): o.location=[x*S for x in u[:3]]; o.keyframe_insert('location',frame=ff)
    op=ss(17.2,17.7,t) if md=='x' else ss(34.5,34.9,t)
    for i,(o,g) in enumerate(GA):
        o.hide_render=not((md=='x' and i==0 and op>0) or (md=='y' and op>0))
        if not o.hide_render: gasmesh(o.data,md,-138+92*i,a['crowns'][i]); gasset(g,a['cyc'][i],t+i,op)
    fl=a['flash']; FX.energy=fl[0]*.016; FXo.location=[x*S for x in fl[1:4]]; FXo.hide_render=fl[0]<=0
    if md=='x' and fl[0]>0: FXo.location.x=-1.60
    sp=md=='x' and fl[0]>0 and a['cyc'][0]>600; ARC.hide_render=not sp; FX.color=(.45,.62,1) if sp else (1,.50,.18)
    if sp: arcs(f); k_=min(1,fl[0]/2800); AE.inputs['Strength'].default_value=25+120*k_; FX.energy=60+260*k_; FXo.location=(-1.62,0,2.2)
    elif md=='x': FX.energy*=2.2
    SLo.hide_render=a['slice'] is None
    if a['slice']: SLo.location=(a['slice'][0]*S,0,1.1); em.inputs['Strength'].default_value=3.5*a['slice'][1]
    FL.location.z=a['floor']*S; key(cam,M4(a['cam']),M4(b['cam']),f)
    C=M4(a['cam']); p=C.translation; fw=-(C.to_3x3()@Vector((0,0,1))); tgt=Vector((-1.54,0,p.z)) if md=='x' else Vector((0,0,p.z+fw.z*p.length)); dist=(tgt-p).dot(fw); cd.dof.focus_distance=dist-(0 if md=='x' else 1.6); cd.dof.aperture_fstop=(5.6 if md=='x' else 2.4)*S*10
    z=1.2 if a['ex']<.3 else (p+fw*dist).z
    kx=.58 if md=='x' else .75 if md=='y' else 1.; top.data.energy=1500*kx; keyL.data.energy=1500*kx; rimL.data.energy=1500*(.6 if md=='x' else kx); fill.data.energy=620*kx; warm.data.energy=650*(.7 if md=='x' else kx)
    if md=='x': aim(top,(-7,0,z+9),(-1.5,0,1.3)); aim(keyL,(-13,6.5,z+4),(-1.5,0,1.2)); aim(rimL,(-6,-8,z+1),(-1.5,0,1.2)); aim(warm,(-5,8,z-1),(-1.5,0,1)); aim(fill,(-15,-4,z+1),(-1.5,0,1.2)); FL.hide_render=True
    else:
        FL.hide_render=False; side=-1 if md!='y' else -1; r2=(C.to_3x3()@Vector((1,0,0))); bk=Vector((fw.x,fw.y,0)).normalized(); P0=Vector((0,0,z)); aim(top,P0+Vector((0,0,8.5))-bk*1.5,P0); aim(keyL,P0-bk*9-r2*4.5+Vector((0,0,5)),P0); aim(rimL,P0+bk*7+r2*7+Vector((0,0,3)),P0); aim(warm,P0+bk*6-r2*8+Vector((0,0,1.5)),P0); aim(fill,P0-bk*13+r2*4+Vector((0,0,1.5)),P0)
    r.filepath=fn; bpy.ops.render.render(write_still=True); print('FRAME',f,round(time.time()-t0,1),flush=True)
