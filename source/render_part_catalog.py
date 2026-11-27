#!/usr/bin/env python3
"""Render each authoritative R2 STL in isolation for the assembly catalog.

This script reads the actual binary STL bytes (millimeters), leaves the mesh
unmodified, and uses orthographic cameras with fitted projected bounds.
The reference views are not slicer orientation instructions.
Run: python source/render_part_catalog.py [--only SUBSTRING[,SUBSTRING...]]
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, struct, subprocess, sys
from pathlib import Path

# Blender does not consistently add the --python script directory to sys.path.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from portable_support import blender_executable, pillow_font

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'previews'/'catalog'
BG='#f3f5f6'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def view_settings(part):
    name=part['name']; dims=part['bounds_mm']
    # An oblique reference view keeps Z up, except the paper-thin overlays which
    # still use the same supplied STL axes and are only enlarged by the camera.
    iso=(1.2,-1.6,1.15)
    iso_label='Oblique reference / supplied STL orientation'
    if name=='55_clear_guard_corner':
        detail=(0,0,1);label='Channel end / looking along -Z'
    elif name in ['35_x_idler_pedestal','51_electronics_standoff','70_scenery_claw_bridge_standoff']:
        detail=(0,0,1);label='Bore and end face / looking along -Z'
    elif name.startswith('01_wall_'):
        iso=(1.2,1.6,1.0)
        detail=(0,-1,0); label='Outside face / looking along +Y'
    elif name.startswith('05_deck_'):
        detail=(-1,1,-1.1);label='Underside reference / oblique'
    elif name.startswith('07_grille_'):
        detail=(0,0,1);label='Keyed face / looking along -Z'
    elif name=='18_lift_yoke':
        iso=(1.4,-1.6,1.2)
        detail=(0,0,-1);label='Underside / looking along +Z'
    elif name=='32_two_station_shuttle':
        detail=(0,0,-1);label='Underside / looking along +Z'
    elif name=='70_scenery_rear_illuminated_stair':
        iso=(1.4,-1.8,1.2)
        detail=(1.4,1.8,-1.2);label='Open underside / oblique'
    elif name=='70_scenery_hanging_hose_loop' or name=='70_scenery_retracted_claw_static':
        detail=(0,-1,0);label='Broad face / looking along +Y'
    elif name=='70_scenery_carbonite_block_stylized':
        iso=(1.0,-1.5,2.0)
        detail=(0,0,1);label='Relief face / looking along -Z'
    elif name=='70_scenery_balcony_triple_rail':
        detail=(0,-1,0);label='Front face / looking along +Y'
    elif name=='70_scenery_tubular_hood_pier':
        detail=(0,-1,0);label='Side profile / looking along +Y'
    elif 'hood_quadrant' in name or 'rear_balcony_half' in name:
        detail=(0,0,-1);label='Underside / looking along +Z'
    elif dims[2]>max(dims[0],dims[1])*1.1 or dims[1]<min(dims[0],dims[2])*.35:
        detail=(0,-1,0);label='Front face / looking along +Y'
    else:
        detail=(0,0,1);label='Top face / looking along -Z'
    return iso,iso_label,detail,label


def blender_main(args):
    import bpy
    import numpy as np
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.film_transparent=False
    scene.render.threads_mode='FIXED';scene.render.threads=4
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0;scene.view_settings.gamma=1
    scene.world.color=(.897,.913,.922)
    sh=scene.display.shading
    sh.light='STUDIO';sh.studiolight_rotate_z=math.radians(20)
    sh.color_type='MATERIAL';sh.show_shadows=True
    sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.6;sh.curvature_valley_factor=1.3
    sh.cavity_ridge_factor=1.0;sh.cavity_valley_factor=1.1
    sh.show_object_outline=True;sh.object_outline_color=(.15,.21,.25)
    sh.show_specular_highlight=True
    sh.background_type='WORLD'
    scene.display.render_aa='16'
    cam=bpy.data.cameras.new('Catalog camera')
    camera=bpy.data.objects.new('Catalog camera',cam)
    scene.collection.objects.link(camera);scene.camera=camera
    cam.type='ORTHO';cam.clip_start=.01;cam.clip_end=100000
    all_parts=json.loads((ROOT/'parts.json').read_text())
    OUT.mkdir(parents=True,exist_ok=True)
    records=[]
    for part in all_parts:
        name=part['name']
        if args.only and not any(token in name for token in args.only.split(',')):continue
        path=ROOT/part['stl']; raw=path.read_bytes()
        count=struct.unpack_from('<I',raw,80)[0]
        if len(raw)!=84+50*count:raise ValueError('Expected binary STL: '+str(path))
        dtype=np.dtype([('normal','<f4',(3,)),('verts','<f4',(3,3)),('attr','<u2')])
        triangles=np.frombuffer(raw, dtype=dtype, count=count,offset=84)['verts']
        # Keep exactly the STL vertex coordinates; duplicate face-local vertices
        # are harmless for this flat-shaded reference rendering.
        verts=triangles.reshape((-1,3))
        faces=np.arange(len(verts),dtype=np.int32).reshape((-1,3))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts.tolist(),[],faces.tolist());mesh.update()
        obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj)
        mat=bpy.data.materials.new(name+' neutral reference')
        # Amber differentiates translucent pieces while preserving cavity detail.
        rgb=(.61,.69,.73)
        if 'diffuser' in name:rgb=(.86,.66,.34)
        elif 'carbonite' in name and 'block' in name:rgb=(.62,.66,.69)
        elif 'coupon' in name:rgb=(.38,.63,.64)
        mat.diffuse_color=(*rgb,1);obj.data.materials.append(mat)
        lo=verts.min(axis=0);hi=verts.max(axis=0);center=(lo+hi)/2
        corners=[Vector((x,y,z)) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
        iso,iso_label,detail,detail_label=view_settings(part)
        record={'name':name,'stl':part['stl'],'stl_sha256':sha(path),'bounds_mm':(hi-lo).tolist(),'vertex_count':len(verts),'triangle_count':count,'views':{}}
        for key,direction,label,size in [('iso',iso,iso_label,(1400,1000)),('detail',detail,detail_label,(1000,750))]:
            scene.render.resolution_x=size[0];scene.render.resolution_y=size[1];scene.render.resolution_percentage=100
            direction=Vector(direction).normalized();target=Vector(center)
            camera.location=target+direction*max(hi-lo)*5
            camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            inv=camera.matrix_world.inverted()
            q=[inv@corner for corner in corners]
            minx=min(v.x for v in q);maxx=max(v.x for v in q)
            miny=min(v.y for v in q);maxy=max(v.y for v in q)
            aspect=size[0]/size[1]
            cam.ortho_scale=max((maxy-miny)*aspect,maxx-minx)*1.17
            out=OUT/(name+'_'+key+'.png')
            scene.render.filepath=str(out)
            bpy.ops.render.render(write_still=True)
            record['views'][key]={'path':str(out.relative_to(ROOT)),'label':label,'camera_direction_from_center':list(direction),'orthographic_scale_mm':cam.ortho_scale,'image_size_px':list(size),'image_sha256':sha(out),'projected_extent_fit_fraction':1/1.17}
        records.append(record)
        bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh);bpy.data.materials.remove(mat)
        print('CATALOG_RENDERED '+name,flush=True)
    previous=OUT/'catalog_views.json'
    if args.only and previous.exists():
        d=json.loads(previous.read_text()); byname={v['name']:v for v in d['parts']}
        byname.update({v['name']:v for v in records});records=[byname[p['name']] for p in all_parts if p['name'] in byname]
    result={'revision':'R2','scope':'Isolated views of existing STL bytes. Reference views only; no mesh edits and no slicing.','renderer':'Blender '+bpy.app.version_string+' / Workbench','background':BG,'units':'mm','part_count':len(records),'image_count':len(records)*2,'parts':records}
    previous.write_text(json.dumps(result,indent=2)+'\n')
    print('CATALOG_COMPLETE '+str(len(records)),flush=True)


def encode_images():
    """Compact render color encoding; does not move or alter geometry pixels.

    Blender dithers even the plain background. Normalize RGB values within four
    levels of the specified background, then retain a 256-color no-dither
    palette. The geometry cameras, resolution and mesh remain unchanged.
    """
    from PIL import Image
    import numpy as np
    path=OUT/'catalog_views.json'
    data=json.loads(path.read_text())
    total_before=0;total_after=0;max_error=0;mean_error=[]
    for record in data['parts']:
        record['views']['iso']['label']='Oblique reference / supplied STL orientation'
        for view in record['views'].values():
            fp=ROOT/view['path'];total_before+=fp.stat().st_size
            with Image.open(fp) as image:
                rgb=image.convert('RGB');a=np.asarray(rgb).copy();original=a.copy()
            background=np.array([243,245,246])
            near=np.max(np.abs(a.astype(int)-background),axis=2)<=4
            a[near]=background
            result=Image.fromarray(a).quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
            difference=np.abs(original.astype(int)-np.asarray(result.convert('RGB')).astype(int))
            max_error=max(max_error,int(difference.max()));mean_error.append(float(difference.mean()))
            result.save(fp,optimize=True)
            view['image_sha256']=sha(fp);total_after+=fp.stat().st_size
    data['encoding']={'method':'Near-background RGB normalization (maximum 4/255 per channel), then 256-color PNG palette without dithering. No resampling, geometry changes or camera changes.', 'byte_count_before':total_before,'byte_count_after':total_after,'max_color_channel_difference_255':max_error,'mean_color_channel_difference_255':sum(mean_error)/len(mean_error)}
    path.write_text(json.dumps(data,indent=2)+'\n')
    print('Encoded '+str(len(data['parts'])*2)+' images; bytes '+str(total_after),flush=True)


def make_contact_sheets():
    from PIL import Image,ImageDraw
    data=json.loads((OUT/'catalog_views.json').read_text())
    dest=ROOT/'build'/'catalog_review';dest.mkdir(parents=True,exist_ok=True)
    font=pillow_font(12)
    files=[]
    for view in ['iso','detail']:
        for start in range(0,len(data['parts']),12):
            batch=data['parts'][start:start+12]
            page=Image.new('RGB',(1600,975),'white');draw=ImageDraw.Draw(page)
            for i,part in enumerate(batch):
                with Image.open(ROOT/part['views'][view]['path']) as src:
                    im=src.convert('RGB');im.thumbnail((400,292))
                x=(i%4)*400;y=(i//4)*325
                page.paste(im,(x+(400-im.width)//2,y+(292-im.height)//2))
                draw.text((x+5,y+298),str(start+i+1).zfill(2)+' '+part['name'],font=font,fill='#23333e')
            path=dest/(view+'_'+str(start//12+1).zfill(2)+'.jpg')
            page.save(path,quality=90,subsampling=0)
            files.append(str(path))
    (dest/'contact_sheets.json').write_text(json.dumps({'files':files,'purpose':'Visual review only; 12 isolated part renders per sheet'},indent=2)+'\n')
    return files


def inspect_outputs():
    from PIL import Image
    records=json.loads((OUT/'catalog_views.json').read_text())
    expected=json.loads((ROOT/'parts.json').read_text())
    found={v['name'] for v in records['parts']}
    assert len(found)==len(records['parts'])
    checks=[]
    for record in records['parts']:
        assert sha(ROOT/record['stl'])==record['stl_sha256']
        assert set(record['views'])=={'iso','detail'}
        for key,v in record['views'].items():
            p=ROOT/v['path']
            assert sha(p)==v['image_sha256']
            with Image.open(p) as im:
                assert list(im.size)==v['image_size_px']
                rgb=im.convert('RGB'); bg=rgb.getpixel((0,0))
                # Bounding box of pixels differing materially from the plain background.
                import numpy as np
                a=np.asarray(rgb).astype(int);delta=np.max(np.abs(a-np.array(bg)),axis=2)
                yy,xx=np.where(delta>15)
                assert len(xx)>100,(record['name'],key,'empty image')
                bbox=[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]
                margin=min(bbox[0],bbox[1],im.width-bbox[2],im.height-bbox[3])
                assert margin>=8,(record['name'],key,'clipping',bbox,im.size)
                checks.append({'name':record['name'],'view':key,'content_bbox_px':bbox,'edge_margin_px':int(margin),'status':'pass'})
    report={'revision':'R2','status':'pass' if found=={v['name'] for v in expected} else 'incomplete','method':'Actual STL hashes, image presence, image dimensions, nonempty-content and unclipped-content bounds; final PDF visual review separate.','part_count':len(found),'expected_part_count':len(expected),'image_count':len(checks),'missing':sorted({v['name'] for v in expected}-found),'extra':sorted(found-{v['name'] for v in expected}),'geometry_modifications':'none','renderer_source_sha256':sha(Path(__file__)), 'parts_json_sha256':sha(ROOT/'parts.json'), 'checks':checks}
    (ROOT/'verification'/'part_catalog_render_checks.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='checks'},indent=2))


def main():
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    p=argparse.ArgumentParser();p.add_argument('--blender',action='store_true');p.add_argument('--only');p.add_argument('--inspect-only',action='store_true');p.add_argument('--encode-existing',action='store_true');a=p.parse_args(argv)
    if a.blender:return blender_main(a)
    if not a.inspect_only and not a.encode_existing:
        cmd=[blender_executable(),'-b','--threads','4','--python',str(Path(__file__).resolve()),'--','--blender']
        if a.only:cmd+=['--only',a.only]
        subprocess.run(cmd,check=True)
    if not a.inspect_only:encode_images()
    inspect_outputs()
    make_contact_sheets()
if __name__=='__main__':main()
