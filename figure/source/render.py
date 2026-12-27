import bpy, numpy as np, sys
from mathutils import Vector, Matrix
def C(v): v=np.asarray(v,float); return np.stack([v[...,0],-v[...,2],v[...,1]],-1)*.1   # MH dm y-up -> Blender m z-up
def reset(w=700,h=700,samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=samples; s.cycles.use_denoising=True
    s.render.film_transparent=True; s.render.resolution_x=w; s.render.resolution_y=h; s.render.threads_mode='AUTO'
    s.view_settings.view_transform='Standard'; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
    s.cycles.max_bounces=2; s.render.use_persistent_data=True
    wd=bpy.data.worlds.new('w'); s.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); wd.node_tree.nodes['Background'].inputs[1].default_value=.38
    return s
def mat(name,rgb=(.8,.8,.8),alpha=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; b=n.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*rgb,1); b.inputs['Roughness'].default_value=.75
    if alpha:
        t=n.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(alpha); n.links.new(t.outputs['Alpha'],b.inputs['Alpha'])
    return m
def mesh(name,V,F,m,uv=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata(C(V).tolist(),[],[list(map(int,f)) for f in F]); me.validate()
    if uv is not None and len(me.polygons)==len(uv):
        l=me.uv_layers.new(); l.data.foreach_set('uv',np.concatenate([np.asarray(u) for u in uv]).ravel())
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); me.materials.append(m)
    if smooth:
        sd=o.modifiers.new('s','SUBSURF'); sd.levels=sd.render_levels=1
    return o
def cyl(a,b,r,m,seg=32,bevel=.0):
    a,b=Vector(C(a)),Vector(C(b)); bpy.ops.mesh.primitive_cylinder_add(radius=r*.1,depth=(b-a).length,vertices=seg,location=(a+b)/2)
    o=bpy.context.object; o.rotation_mode='QUATERNION'; o.rotation_quaternion=(b-a).to_track_quat('Z','Y'); o.data.materials.append(m)
    o.data.polygons.foreach_set('use_smooth',[len(p.vertices)==4 for p in o.data.polygons])
    if bevel: q=o.modifiers.new('b','BEVEL'); q.width=bevel*.1; q.segments=3
    return o
def box(c,size,m,bevel=.1):
    bpy.ops.mesh.primitive_cube_add(size=1,location=C(c)); o=bpy.context.object; o.scale=(size[0]*.1,size[2]*.1,size[1]*.1)
    bpy.ops.object.transform_apply(scale=True,location=False,rotation=False); o.data.materials.append(m); q=o.modifiers.new('b','BEVEL'); q.width=bevel*.1; q.segments=4; return o
def camera(pos,look,size):
    d=bpy.data.cameras.new('c'); d.type='ORTHO'; d.ortho_scale=size*.1; o=bpy.data.objects.new('c',d); bpy.context.collection.objects.link(o)
    o.location=C(pos); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector(C(look))-Vector(C(pos))).to_track_quat('-Z','Y'); bpy.context.scene.camera=o; return o
def light(pos,look,energy,size):
    d=bpy.data.lights.new('l','AREA'); d.energy=energy; d.size=size; o=bpy.data.objects.new('l',d); bpy.context.collection.objects.link(o)
    o.location=C(pos); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector(C(look))-Vector(C(pos))).to_track_quat('-Z','Y')
def shoot(path): bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)
