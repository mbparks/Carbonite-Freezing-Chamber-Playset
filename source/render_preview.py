#!/usr/bin/env python3
"""CAD-derived stills and optional mechanism animation for CFC-375 R2.

Usage (normal Python): python source/render_preview.py [--prepare-only]
    [--animation] [--engine CYCLES|BLENDER_EEVEE_NEXT] [--samples 32]
The JSON mesh cache and PNGs are previews, not fabrication inputs.
The simple figure is a 95.25 mm reference envelope, not an included STL.
"""
from __future__ import annotations
import sys, os, json, math, gzip, argparse, subprocess, hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def prepare_scene():
    import cadquery as cq
    sys.path.insert(0, str(Path(__file__).parent))
    import model
    parts, hardware = model.build()
    meshes=[]
    def pack(name, shape, color, placements, motion=None, hardware=False, reference=False):
        vv,ff=shape.tessellate(0.08,angularTolerance=0.15)
        meshes.append(dict(name=name,vertices=[[v.x/1000,v.y/1000,v.z/1000] for v in vv],
                           faces=[list(t) for t in ff],color=color,placements=placements,
                           motion=motion,hardware=hardware,reference=reference))
    for name,item in parts.items():
        if item.get('placements'):
            pack(name,item['shape'],item.get('color','#58656e'),item['placements'],item.get('motion'))
    for i,item in enumerate(hardware):
        pack('hardware_%02d_%s'%(i,item['name']),item['shape'],item.get('color','#b7bdc2'),[dict(xyz=[0,0,0])],hardware=True)
    # A deliberate simplified display figure, solely as a dimensional reference.
    def bb(w,d,h,x=0,y=0,z=0):
        return cq.Workplane('XY').box(w,d,h,centered=(True,True,False)).translate((x,y,z)).val()
    refs=[]
    for x in (-5.8,5.8):
        refs.append(('boot',bb(9.5,16,8,x,-3,0),'#343a40'))
        refs.append(('leg',cq.Solid.makeCylinder(4,35,cq.Vector(x,0,7)),'#a5a0a0'))
    refs.append(('pelvis',bb(20,12,11,z=38),'#a5a0a0'))
    body=(cq.Workplane('XY').rect(17,11).workplane(offset=24).rect(25,13).loft().translate((0,0,47)).val())
    refs.append(('torso',body,'#e5dfcc'))
    refs.append(('neck',cq.Solid.makeCylinder(3.5,7,cq.Vector(0,0,70)),'#d6bda4'))
    head=(cq.Workplane('XY').polygon(16,13).extrude(18.25).translate((0,0,77)).val())
    refs.append(('head',head,'#d6bda4'))
    for x in (-15,15):
        refs.append(('arm',cq.Solid.makeCylinder(3.3,25,cq.Vector(x,0,45)),'#e5dfcc'))
        refs.append(('hand',cq.Solid.makeCylinder(3.4,7,cq.Vector(x,0,39)),'#d6bda4'))
    for i,(name,shape,color) in enumerate(refs):
        pack('reference_figure_%02d_%s'%(i,name),shape,color,[dict(xyz=[0,0,210])],motion='payload_han',reference=True)
    destination=ROOT/'previews';destination.mkdir(parents=True,exist_ok=True)
    cache=destination/'scene_meshes.json.gz'
    hashes={n:hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in ('model.py','scenery_source.py','parameters.json')}
    with gzip.open(cache,'wt') as f:json.dump(dict(meshes=meshes,units='m',source_revision='R2',source_sha256=hashes),f)
    (destination/'render_provenance.json').write_text(json.dumps(dict(source_sha256=hashes,method='CadQuery tessellation rendered in Blender',geometry_deflection_mm=.08,reference_figure_height_mm=95.25,reference_figure_included_in_stl=False,guard_omitted_for_explanation=True,illumination='Idealized emitting diffuser surfaces; physical LED spread, hotspots and brightness are untested',physical_motion_validation='not_run'),indent=2))
    print('Prepared',len(meshes),'mesh definitions at',cache,flush=True)
    return cache


def blender_main(args):
    import bpy
    from mathutils import Vector
    cache=Path(args.cache)
    with gzip.open(cache,'rt') as f:data=json.load(f)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.render.engine=args.engine
    scene.render.resolution_x=1600;scene.render.resolution_y=1400;scene.render.resolution_percentage=args.percent
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    if args.engine=='CYCLES':
        # This bundled Blender build has no OpenImageDenoise support.
        scene.cycles.samples=args.samples;scene.cycles.use_denoising=False
        scene.cycles.max_bounces=6;scene.cycles.transparent_max_bounces=4
    elif args.engine=='BLENDER_WORKBENCH':
        shade=scene.display.shading
        shade.light='STUDIO';shade.color_type='MATERIAL';shade.show_shadows=True
        shade.show_cavity=True;shade.cavity_type='BOTH'
        shade.curvature_ridge_factor=1.4;shade.curvature_valley_factor=1.1
        shade.background_type='WORLD';scene.display.render_aa='8'
    elif hasattr(scene,'eevee'):
        scene.eevee.taa_render_samples=args.samples
    scene.render.threads_mode='FIXED';scene.render.threads=8
    scene.world.color=(.7,.73,.75) if args.engine=='BLENDER_WORKBENCH' else (.045,.065,.12)
    scene.view_settings.view_transform='AgX'
    try:scene.view_settings.look='AgX - Medium High Contrast'
    except:pass
    scene.view_settings.exposure=0
    objects=[];materials={}

    def linear(value):return value/12.92 if value<=.04045 else ((value+.055)/1.055)**2.4
    def material(name,color,emission=0,metallic=.28,roughness=.38):
        key=(name,color,emission,metallic,roughness)
        if key in materials:return materials[key]
        rgb=[linear(int(color[i:i+2],16)/255) for i in (1,3,5)]
        viewport_rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)] if args.engine=='BLENDER_WORKBENCH' else rgb
        mat=bpy.data.materials.new(name);mat.diffuse_color=(*viewport_rgb,1);mat.use_nodes=True
        p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1)
        p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=roughness
        if emission:
            p.inputs['Emission Color'].default_value=(*rgb,1);p.inputs['Emission Strength'].default_value=emission
        materials[key]=mat;return mat

    for definition in data['meshes']:
        name=definition['name']
        # Reference images deliberately remove the guard, never imply operation without it.
        if '55_clear_guard' in name or '56_clear_guard' in name or 'clear_guard_lid_sheet' in name:continue
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(definition['vertices'],[],definition['faces']);mesh.update()
        color=definition['color'];emission=0
        if 'diffuser' in name:color='#ff9a2c';emission=3.8
        if 'carbonite_block' in name:color='#747e86'
        mat=material(name,color,emission,metallic=.5 if definition['hardware'] or 'carbonite' in name else .25)
        for i,p in enumerate(definition['placements']):
            obj=bpy.data.objects.new(name+'_%d'%i,mesh);scene.collection.objects.link(obj);obj.data.materials.append(mat) if len(obj.data.materials)==0 else None
            xyz=[v/1000 for v in p['xyz']];obj.location=xyz
            obj.rotation_euler=[math.radians(p.get(k,0)) for k in ('rx','ry','rz')]
            obj['base_location']=xyz;obj['motion']=definition.get('motion') or '';obj['part_name']=name;obj['reference']=definition.get('reference',False)
            # Flat CAD faces remain flat; curved small facets get their exact normal geometry.
            objects.append(obj)

    groundmat=material('Backdrop','#111b2b',0,0,.75)
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0081))
    ground=bpy.context.object;ground.name='Studio ground';ground.data.materials.append(groundmat)

    def aim(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    def area(name,where,power,size,color,target=(0,-.03,.15)):
        lamp=bpy.data.lights.new(name,'AREA');lamp.energy=power;lamp.shape='DISK';lamp.size=size;lamp.color=color
        obj=bpy.data.objects.new(name,lamp);scene.collection.objects.link(obj);obj.location=where;aim(obj,target);return obj
    area('Large warm key',(.55,-.65,.9),12,.9,(1,.85,.67))
    area('Cool broad fill',(-.6,-.3,.65),7,.8,(.48,.67,1))
    area('Blue rear atmosphere',(.15,.55,.65),17,.65,(.16,.35,1))
    area('Illustrative amber downlight',(0,0,.365),.06,.08,(1,.26,.02),(0,0,.20))
    camdata=bpy.data.cameras.new('Camera');camera=bpy.data.objects.new('Camera',camdata);scene.collection.objects.link(camera);scene.camera=camera
    camera.data.type='ORTHO';camera.data.lens=55

    def pose(t):
        # Complete release before X motion; complete indexing before pickup.
        def ramp(x,a,b):return min(1,max(0,(x-a)/(b-a)))
        down=ramp(t,.10,.34);release=ramp(t,.34,.42);index=ramp(t,.42,.62)
        pick=ramp(t,.62,.70);up=ramp(t,.70,.94)
        lift=-.135*down-.015*release+.015*pick+.135*up
        han=( -.110*index,0,-.135*down )
        frozen=( -.110*index,0,.135*up )
        for obj in objects:
            xyz=list(obj['base_location']);motion=obj['motion']
            delta=(0,0,0)
            if motion=='lift':delta=(0,0,lift)
            elif motion=='shuttle':delta=(-.110*index,0,0)
            elif motion=='payload_han':delta=han
            elif motion=='payload_carbonite':delta=frozen
            obj.location=[xyz[i]+delta[i] for i in range(3)]

    def view(cutaway=False):
        ground.active_material=material('Engineering backdrop','#dce1e3',0,0,.65) if cutaway else groundmat
        for obj in objects:
            n=obj['part_name'];p=obj['base_location'];hide=False
            if cutaway:
                if n.startswith('60_') or n.startswith('61_') or n.startswith('70_') and 'carbonite' not in n:hide=True
                if n.startswith(('05_deck_','06_led_','07_grille_','08_circular_')):hide=True
                if n.startswith('02_joint_strap') and p[2]>.18:hide=True
                if n.startswith('62_base_and_stair_foot') and p[1]<-.18:hide=True
                if n.startswith('01_wall') and (p[1]<0 or p[0]>0):hide=True
                # Color is explanatory; the underlying CAD remains unchanged.
                if obj['motion']=='lift':obj.active_material=material('Lift highlight','#cf8d32',0,.3,.4)
                elif obj['motion']=='shuttle':obj.active_material=material('Shuttle highlight','#3f878b',0,.3,.4)
            obj.hide_render=hide
        if cutaway:
            camera.location=(.61,-.83,.57)
            camera.data.ortho_scale=.57 if args.animation else .62
            aim(camera,(0,.015,.135 if args.animation else .145))
        else:
            camera.location=(.65,-1.08,.59);camera.data.ortho_scale=.71;aim(camera,(0,.04,.215))

    out=cache.parent
    if args.animation:
        # Separate, explicit cutaway illustration so the hidden shuttle is visible.
        view(True);scene.render.resolution_x=960;scene.render.resolution_y=800
        frames=out/'animation_frames';frames.mkdir(exist_ok=True)
        if args.engine=='CYCLES':scene.cycles.samples=min(args.samples,12)
        for i in range(37):
            pose(i/36);scene.render.filepath=str(frames/('frame_%03d.png'%i));bpy.ops.render.render(write_still=True)
    else:
        if not args.only or args.only=='han':
            view(False);pose(0);scene.render.filepath=str(out/'chamber_han.png');bpy.ops.render.render(write_still=True)
        if not args.only or args.only=='carbonite':
            view(False);pose(1);scene.render.filepath=str(out/'chamber_carbonite.png');bpy.ops.render.render(write_still=True)
        if not args.only or args.only=='cutaway':
            view(True);pose(.42);scene.render.filepath=str(out/'mechanism_cutaway.png');bpy.ops.render.render(write_still=True)
    # Mesh cache and renderer source are sufficient for reproducibility; no bulky .blend output.


def annotate_stills():
    from PIL import Image,ImageDraw,ImageFont
    font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=ImageFont.truetype(font_path,20) if Path(font_path).exists() else ImageFont.load_default()
    small=ImageFont.truetype(font_path,17) if Path(font_path).exists() else font
    for filename,label in [('chamber_han.png','Standing figure / display position'),('chamber_carbonite.png','Carbonite block / display position'),('mechanism_cutaway.png','Release position / both trays docked')]:
        path=ROOT/'previews'/filename
        if not path.exists():continue
        im=Image.open(path).convert('RGB');d=ImageDraw.Draw(im)
        d.rectangle((0,im.height-78,im.width,im.height),fill='#eef1f2')
        d.text((34,im.height-65),'CFC-375  /  R2 CONCEPT  /  '+label,font=font,fill='#283641')
        detail='GUARD REMOVED FOR EXPLANATION  |  95.25 mm figure is a size reference, not an included STL'
        if 'cutaway' in filename:detail='DECK AND FRONT SKIN REMOVED  |  Lift shown in amber; indexing shuttle shown in teal'
        d.text((34,im.height-34),detail,font=small,fill='#52616b')
        im.save(path)


def create_gif():
    from PIL import Image,ImageDraw,ImageFont
    files=sorted((ROOT/'previews'/'animation_frames').glob('frame_*.png'))
    if not files:return
    images=[];fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=ImageFont.truetype(fontpath,17) if Path(fontpath).exists() else ImageFont.load_default()
    for i,f in enumerate(files):
        original=Image.open(f).convert('RGB')
        im=Image.new('RGB',(original.width,original.height+52),'#eef1f2');im.paste(original,(0,0))
        d=ImageDraw.Draw(im);t=i/(len(files)-1)
        label='Han displayed' if t<.1 else 'Lower figure' if t<.34 else 'Release tray' if t<.42 else 'Index hidden shuttle' if t<.62 else 'Pick up carbonite tray' if t<.70 else 'Raise carbonite block' if t<.94 else 'Carbonite displayed'
        d.rectangle((0,im.height-52,im.width,im.height),fill='#eef1f2')
        d.text((20,im.height-43),'CFC-375 R2  |  '+label,font=font,fill='#283641')
        d.text((20,im.height-22),'Reference figure not included. Timing compressed; deck and guards removed.',font=font,fill='#52616b')
        images.append(im)
    palette=images[0].quantize(colors=128)
    indexed=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
    indexed[0].save(ROOT/'previews'/'freezing_sequence.gif',save_all=True,append_images=indexed[1:],duration=[600]+[130]*(len(images)-2)+[800],loop=0,optimize=True,disposal=1)
    print('Created freezing_sequence.gif',flush=True)


def main():
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    parser=argparse.ArgumentParser();parser.add_argument('--blender',action='store_true');parser.add_argument('--cache');parser.add_argument('--prepare-only',action='store_true');parser.add_argument('--animation',action='store_true');parser.add_argument('--reuse-cache',action='store_true');parser.add_argument('--engine',default='CYCLES');parser.add_argument('--samples',type=int,default=32);parser.add_argument('--percent',type=int,default=100);parser.add_argument('--only',choices=['han','carbonite','cutaway'])
    args=parser.parse_args(argv)
    if args.blender:return blender_main(args)
    cache=ROOT/'previews'/'scene_meshes.json.gz'
    if not args.reuse_cache or not cache.exists():cache=prepare_scene()
    if args.prepare_only:return
    cmd=['blender','-b','--threads','8','--python',str(Path(__file__).resolve()),'--','--blender','--cache',str(cache),'--engine',args.engine,'--samples',str(args.samples),'--percent',str(args.percent)]
    if args.only:cmd.extend(['--only',args.only])
    if args.animation:cmd.append('--animation')
    subprocess.run(cmd,check=True)
    if args.animation:create_gif()
    else:annotate_stills()


if __name__=='__main__':main()
