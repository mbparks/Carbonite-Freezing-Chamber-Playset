#!/usr/bin/env python3
"""Reproduce the R2 illustrated assembly explosions from the released STL bytes.

Normal Python prepares explicit explosion transforms and a hardware mesh cache,
then invokes Blender Workbench. No fabrication geometry is modified. The
illustrative translation vectors are not assembly trajectories or dimensions.
"""
from __future__ import annotations
import argparse, collections, hashlib, json, math, os, subprocess, sys
from pathlib import Path

# Blender does not consistently add the --python script directory to sys.path.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from portable_support import blender_executable, pillow_font

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'previews'/'exploded'
PARTS=json.loads((ROOT/'parts.json').read_text())
BYNAME={p['name']:p for p in PARTS}

def quad(name):
    return {'NE':(1,1),'NW':(-1,1),'SW':(-1,-1),'SE':(1,-1)}[name.rsplit('_',1)[-1]]

def sign(x): return 1 if x>=0 else -1

def group(name):
    if name.startswith(('04_base','01_wall','62_base')): return 'Chassis'
    if name=='02_joint_strap': return 'Chassis / deck seams'
    if name.startswith(tuple(f'{x:02d}_' for x in range(10,21))): return 'Z lift'
    if name.startswith(tuple(f'{x:02d}_' for x in range(30,36))): return 'X shuttle'
    if name.startswith(('40_','41_','42_')) or 'carbonite_block' in name:return 'Payloads'
    if name.startswith(('50_','51_')):return 'Electronics mounts'
    if name.startswith(('05_','06_','07_','08_')):return 'Illuminated deck'
    if name.startswith(('55_','56_')) or 'control_console' in name:return 'Guard / console'
    if any(s in name for s in ['rear_','balcony','stair_riser']):return 'Rear walkway'
    return 'Overhead machinery'

COLORS={'Chassis':'#95a5ad','Chassis / deck seams':'#b6c1c8','Z lift':'#dca35a','X shuttle':'#6fa9b1','Payloads':'#8597a6','Electronics mounts':'#9c9cb7','Illuminated deck':'#687f91','Guard / console':'#84a4b0','Rear walkway':'#839993','Overhead machinery':'#8499a8','Loose fitting':'#b6a58c'}

def make_item(part,idx,p,delta=(0,0,0),origin_shift=(0,0,0),guide=True):
    xyz=p.get('xyz',[0,0,0])
    xyz=[xyz[i]+origin_shift[i] for i in range(3)]
    color=COLORS.get(group(part['name']),'#97a8af')
    if 'diffuser' in part['name']:color='#edc477'
    return {'name':part['name'],'instance':idx,'stl':part['stl'],'source_placement':p,
            'base_xyz':xyz,'xyz':[xyz[i]+delta[i] for i in range(3)],
            'rotation':[p.get(k,0) for k in ['rx','ry','rz']],
            'delta':list(delta),'color':color,'guide':guide,'group':group(part['name'])}

def selected(names,delta,filter_instance=None):
    items=[]
    for name in names:
        part=BYNAME[name]
        for i,p in enumerate(part.get('placements',[])):
            if filter_instance and not filter_instance(name,i,p):continue
            d=delta(name,i,p)
            items.append(make_item(part,i,p,d))
    return items

def all_delta(name,i,p):
    x,y,z=p['xyz'];g=group(name)
    if name.startswith('04_base'):
        a,b=quad(name);return (a*45,b*45,-75)
    if name.startswith('62_'):return (sign(x)*45,sign(y)*45,-120)
    if name=='02_joint_strap':return (0,0,-110 if z<0 else 280)
    if name.startswith('01_wall'):return (sign(x)*95 if abs(x)>100 else sign(x)*30,sign(y)*95 if abs(y)>100 else sign(y)*30,5)
    if g=='Z lift':return (0,35,30 if z<50 else 40)
    if g=='X shuttle':return (0,-55,30)
    if g=='Electronics mounts':return (sign(x)*160,50,60 if 'tray' in name else 30)
    if g=='Illuminated deck':
        if name.startswith('05_'):a,b=quad(name);return (a*50,b*50,380)
        if name.startswith('07_'):a,b=quad(name);return(a*50,b*50,290)
        if name.startswith('06_'):return(sign(x)*50,sign(y)*50,230)
        if name.startswith('08_'):return(65 if 'right' in name else -65,0,435)
    if g=='Payloads':
        if name.startswith(('40_','42_')):return(-40,-85,495)
        return (40,-85,630)
    if g=='Guard / console':
        if name.startswith('55_'):return(sign(x)*40,sign(y)*40,595)
        if name.startswith('56_'):return(0,0,675)
        return(-180,-95,420)
    if g=='Rear walkway':
        if 'rear_leg_foot' in name:return(-270,160,360)
        if 'rear_leg_half' in name:return(-270,160,385 if z<50 else 415)
        if 'balcony_triple' in name:return(-270+sign(x)*25,160,530)
        if 'rear_balcony' in name:return(-270+sign(x)*25,160,455)
        if 'fascia_diffuser' in name:return(-270+sign(x)*25,100,435)
        if 'stair_riser' in name:return(-270,120,390)
        if 'join' in name:return(-270,160,410)
        return(-270,160,400)
    # Spread the hood pieces radially above the guard.
    if 'tubular_hood_pier' in name:return(sign(x)*100,sign(y)*65,770)
    if 'hood_quadrant' in name:a,b=quad(name);return(a*55,b*55,930)
    if 'hood_seam' in name:return(sign(x)*40 if abs(x)>10 else 0,sign(y)*40 if abs(y)>10 else 0,865)
    if 'hood_downlight' in name:return(sign(x)*55,sign(y)*55,850)
    if 'hanging_' in name:return(sign(x)*55,sign(y)*55,785 if 'canister' in name else 740)
    if 'claw_bridge_standoff' in name:return(sign(x)*40,0,1000)
    if 'claw_bridge_left' in name:return(-40,0,1060)
    if 'claw_bridge_right' in name:return(40,0,1060)
    if 'retracted_claw' in name:return(0,-65,1140)
    return(0,0,0)

def scenes():
    result=[]
    def scene(sid,title,caption,names,delta,filter_instance=None,camera=(1,-1,0.8),wh=(2400,1600),loose=None):
        items=selected(names,delta,filter_instance)
        if loose:
            for name,xyz,rot in loose:
                item=make_item(BYNAME[name],0,{'xyz':xyz,**dict(zip(['rx','ry','rz'],rot))},guide=False)
                item['loose']=True;items.append(item)
        result.append(dict(id=sid,title=title,caption=caption,items=items,camera=list(camera),wh=list(wh),hardware=[]))
    placed=[p['name'] for p in PARTS if p.get('placements')]
    scene('00_overall','Complete printed assembly / exploded overview',
          'All 179 placed printed instances are shown in an exploded reference arrangement. Clear sheets, electronics, motors, rods, purchased bearings, wiring and standard fasteners are not printed parts and are omitted here. Detailed plates resolve individual callouts. Loose fittings and fit coupons have their own plate; they are not assigned fictitious installed positions.',placed,all_delta,camera=(1.0,-1.7,0.75),wh=(1800,2500))
    chassis=[n for n in placed if n.startswith(('04_base','01_wall','62_'))]+['02_joint_strap']
    def chassis_delta(n,i,p):
        x,y,z=p['xyz']
        if n.startswith('04_'):a,b=quad(n);return(a*35,b*35,0)
        if n.startswith('62_'):return(sign(x)*35,sign(y)*35,-45)
        if n=='02_joint_strap':return(0,0,-35)
        return(sign(x)*90 if abs(x)>100 else 0,sign(y)*90 if abs(y)>100 else 0,400)
    scene('01_chassis','Base, feet and removable wall skins',
          'Base quarters move outward; underside seam straps and feet move down. Wall skins move outward and up. The eight other seam straps belong beneath the deck and appear on the deck plate. Standard fasteners are not exploded.',chassis,chassis_delta,
          filter_instance=lambda n,i,p:n!='02_joint_strap' or p['xyz'][2]<0,camera=(1.05,-1.5,1.15))
    zn=[n for n in placed if n.startswith(tuple(f'{x:02d}_' for x in range(10,21)))]
    def zdelta(n,i,p):
        x,y,z=p['xyz']
        if n.startswith('10_'):return(sign(x)*30,0,-30)
        if n.startswith('11_'):return(0,0,-65)
        if n.startswith('12_'):return(0,0,-55)
        if n.startswith('13_'):return(sign(x)*65,0,45 if z>100 else 0)
        if n.startswith('14_'):return(sign(x)*65,55,20)
        if n.startswith('15_'):return(0,0,120)
        if n.startswith('16_'):return(0,0,75)
        if n.startswith('17_'):return(0,-25,18)
        if n.startswith('18_'):return(0,-70,0)
        if n.startswith('19_'):return(0,-70,40)
        if n.startswith('20_'):return(0,-70,55)
        return(0,0,0)
    scene('02_z_lift','Vertical lift and screw support',
          'The guide rods and screw remain on their assembled axes. Gray motor, coupling and bearing envelopes are separated along the screw axis; amber printed items move apart to expose the nut adapter, pickup dowels, hard stops and stacked tower posts. Hardware envelopes are simplified; standard fasteners are not exploded.',zn,zdelta,camera=(1.25,-2.0,0.95))
    xn=[n for n in placed if n.startswith(tuple(f'{x:02d}_' for x in range(30,36)))]
    def xdelta(n,i,p):
        x,y,z=p['xyz']
        if n.startswith('30_'):return(sign(x)*35,0,-10)
        if n.startswith('31_'):return(0,0,-30 if p.get('rx')==0 else 40)
        if n.startswith('32_'):return(0,0,115)
        if n.startswith('33_'):return(0,-45,115)
        if n.startswith('34_'):return(-45,-25,-30)
        if n.startswith('35_'):return(45,-25,-25)
        return(0,0,0)
    scene('03_x_shuttle','Horizontal shuttle and bearing clamps',
          'Four purchased linear bearings sit on the two gray guide rods. Eight printed clamp halves separate above and below them; the shuttle rises clear of the clamps. Pulley, idler and belt shapes are reference envelopes. Standard fasteners are not exploded.',xn,xdelta,camera=(0.65,-1.8,1.25))
    pn=[n for n in placed if n.startswith(('40_','41_','42_')) or 'carbonite_block' in n]
    def pdelta(n,i,p):
        if n.startswith('40_'):return(-80,0,-205)
        if n.startswith('42_'):return(-80,25,-180)
        if n.startswith('41_'):return(30,0,-70)
        return(30,0,-20)
    scene('04_payloads','Two interchangeable payload trays',
          'Standing-figure tray at left; carbonite tray at right. The back support lifts out from the Han tray. The stylized carbonite block lifts out of its slotted tray. The actual action figure, its retaining tie and adhesive are not modeled. Both trays are shown at a common bench level.',pn,pdelta,camera=(0.6,-1.8,1.05))
    en=['50_electronics_mounting_tray','51_electronics_standoff']
    loose=[('03_m3_angle_bracket',[-150,-90,0],(0,0,0)),('52_adjustable_switch_bracket',[-55,-90,0],(0,0,0)),('53_limit_switch_striker',[45,-90,0],(0,0,0)),('54_wire_clip',[140,-90,0],(0,0,0))]
    scene('05_electronics','Electronics trays and adjustable fittings',
          'The two electronics trays lift off eight standoffs. One representative of each adjustable fitting is shown along the front: angle bracket, switch bracket, striker and wire clip. Their final positions depend on the actual switches and routed harness; these are deliberately unplaced in the CAD. Read each part page for its total print quantity.',en,lambda n,i,p:(0,0,55 if n.startswith('50_') else 0),camera=(0.3,-1.8,1.2),loose=loose)
    dn=[n for n in placed if n.startswith(('05_','06_','07_','08_'))]+['02_joint_strap']
    def ddelta(n,i,p):
        x,y,z=p['xyz']
        if n.startswith('05_'):a,b=quad(n);return(a*40,b*40,170)
        if n.startswith('07_'):a,b=quad(n);return(a*40,b*40,0)
        if n.startswith('06_'):return(sign(x)*40,sign(y)*40,-150)
        if n.startswith('08_'):return(55 if 'right' in n else -55,0,300)
        return(0,0,100)
    scene('06_deck','Illuminated deck, diffuser keys and pit collar',
          'Four deck quarters separate above four keyed translucent inserts. Twenty-four LED cups move down; eight seam straps sit below the deck. The two collar halves move outward above the pit. Actual LEDs and wiring are purchased parts and are omitted. Diffuser keys enter the slots from below; do not drill their thin backing.',dn,ddelta,filter_instance=lambda n,i,p:n!='02_joint_strap' or p['xyz'][2]>0,camera=(0.85,-1.5,.8))
    rn=[n for n in placed if group(n)=='Rear walkway']
    def rdelta(n,i,p):
        x,y,z=p['xyz']
        if 'rear_leg_foot' in n:return(0,0,-40)
        if 'rear_leg_half' in n:return(0,0,0 if z<50 else 40)
        if 'rear_illuminated_stair' in n:return(0,-35,45)
        if 'stair_riser' in n:return(0,-80,45)
        if 'rear_balcony' in n:return(sign(x)*30,0,85)
        if 'balcony_fascia' in n:return(sign(x)*30,-45,85)
        if 'balcony_join' in n:return(0,0,40)
        if 'stair_balcony' in n:return(0,-10,55)
        if 'triple_rail' in n:return(sign(x)*30,0,155)
        return(0,0,0)
    scene('07_rear_walkway','Rear illuminated stairs and raised walkway',
          'Riser diffusers pull forward from the stair. The two balcony halves lift off their support legs; rails lift from the balcony. Fascia inserts and joining straps are separated. Four leg halves form two columns above two feet. Long metal tie rods and other fasteners are listed in the hardware schedule.',rn,rdelta,camera=(1.05,-2.0,0.9))
    hn=[n for n in placed if group(n)=='Overhead machinery' and 'claw' not in n]
    def hdelta(n,i,p):
        x,y,z=p['xyz']
        if 'tubular' in n:return(sign(x)*50,sign(y)*30,-75)
        if 'quadrant' in n:a,b=quad(n);return(a*45,b*45,65)
        if 'seam_strap' in n:return(sign(x)*30 if abs(x)>10 else 0,sign(y)*30 if abs(y)>10 else 0,0)
        if 'downlight' in n:return(sign(x)*45,sign(y)*45,-45)
        if 'canister' in n:return(sign(x)*45,sign(y)*45,-80)
        if 'hose' in n:return(sign(x)*45,sign(y)*45,-125)
        return(0,0,0)
    scene('08_hood','Overhead ring, hollow piers and hanging machinery',
          'Four hood quadrants move outward above four hollow support piers. Seam straps, seven translucent downlight windows, four canisters and four hose loops separate below the ring. The open hood trough and hollow piers carry wiring. Actual LEDs and fasteners are omitted.',hn,hdelta,camera=(1.0,-1.65,0.95))
    cn=[n for n in placed if 'claw' in n]
    def cdelta(n,i,p):
        x,y,z=p['xyz']
        if 'standoff' in n:return(0,0,-35)
        if 'bridge_left' in n:return(-35,0,15)
        if 'bridge_right' in n:return(35,0,15)
        return(0,-25,100)
    scene('09_claw','Bridge and optional static retracted claw',
          'Four standoffs support the two bridge halves above the ring. The static claw separates upward from the bridge. This decorative claw has no actuator and does not lift the slab; the hidden elevator performs the reveal. Remove the claw before lifting the clear lid.',cn,cdelta,camera=(0.65,-1.8,1.0))
    gn=[n for n in placed if n.startswith(('55_','56_')) or 'control_console' in n]
    def gdelta(n,i,p):
        x,y,z=p['xyz']
        if n.startswith('55_'):return(sign(x)*35,sign(y)*35,0)
        if n.startswith('56_'):return(0,0,55)
        return(-65,-35,0)
    scene('10_guard','Clear guard framework and side console',
          'Four corner posts locate the cut clear side panels. The lid frame lifts off the posts; the console is separate at the left. Clear sheet material, its lid insert and interlock hardware are purchased/cut items and are not STLs. Fit the guard and verify the interlock before powered motion.',gn,gdelta,camera=(1.0,-1.8,0.95))
    scene('11_fit_tools','Fit coupons and removable parking prop',
          'These three items are loose references, not installed geometry. Print the two coupons before the mechanism parts. Use the parking prop only for a powered-off display and remove it before homing or motion. Apparent positions on this plate are a bench arrangement, not installation coordinates.',[],lambda n,i,p:(0,0,0),camera=(0.55,-1.8,1.2),loose=[('00_dock_fit_coupon',[-145,0,0],(0,0,0)),('00_bearing_fit_coupon',[-20,0,0],(0,0,0)),('21_manual_parking_bar',[145,0,0],(90,0,0))])
    return result

def prepare_hardware():
    import cadquery as cq
    sys.path.insert(0,str(ROOT/'source'))
    import model
    model.PARTS.clear();model.HARDWARE.clear();model.z_mechanism();z=list(model.HARDWARE)
    model.HARDWARE.clear();model.x_mechanism();x=list(model.HARDWARE)
    # Reference-only nominal LM8UU rings, matching the assembly's stated hardware.
    for xx in (-34,34):
        shp=model.cut(model.cyl(7.5,24,xx,100,168),model.cyl(4,26,xx,100,167))
        z.append(dict(name='Z LM8UU envelope',shape=shp))
    for xx in (0,110):
        for yy in (-62,-94):
            shp=model.cut(model.axis_cyl(7.5,24,(xx-12,yy,50),(1,0,0)),model.axis_cyl(4,26,(xx-13,yy,50),(1,0,0)))
            x.append(dict(name='X LM8UU envelope',shape=shp))
    out={}
    for key,items in [('02_z_lift',z),('03_x_shuttle',x)]:
        out[key]=[]
        for idx,item in enumerate(items):
            vv,ff=item['shape'].tessellate(.08,angularTolerance=.2)
            out[key].append(dict(name=item['name'],vertices=[[v.x,v.y,v.z] for v in vv],faces=[list(t) for t in ff]))
    (OUT/'hardware_reference.json').write_text(json.dumps(out))
    return out

def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    data=scenes()
    hwp=OUT/'hardware_reference.json'
    hw=json.loads(hwp.read_text()) if hwp.exists() else prepare_hardware()
    for s in data:
        s['hardware']=json.loads(json.dumps(hw.get(s['id'],[])))
        if s['id']=='04_payloads':
            # Both payload subassemblies are deliberately normalized to the
            # same bench plane. Leaders must refer to that plane, not back to
            # the different original show/dock heights outside this detail.
            for item in s['items']:
                name=item['name']
                if name.startswith('42_'):delta=[0,25,25]
                elif 'carbonite_block' in name:delta=[0,0,50]
                else:delta=[0,0,0]
                item['delta']=delta
                item['base_xyz']=[item['xyz'][i]-delta[i] for i in range(3)]
        if s['id']=='02_z_lift':
            for h in s['hardware']:
                zavg=sum(v[2] for v in h['vertices'])/len(h['vertices'])
                dz=0
                if h['name']=='Z motor':dz=200
                elif h['name']=='Z coupling':dz=90
                elif h['name']=='608 floating radial bearing':dz=40
                elif h['name']=='F8-16M thrust bearing':dz=-57 if zavg<20 else -45
                elif h['name']=='8 mm shaft collar':dz=-60 if zavg<20 else -38
                h['illustrative_delta_mm']=[0,0,dz]
                if dz:
                    h['vertices']=[[v[0],v[1],v[2]+dz] for v in h['vertices']]
    (OUT/'scene_specs.json').write_text(json.dumps(data,indent=2))
    print('Prepared',len(data),'exploded plates; overall installed instances',len(data[0]['items']),flush=True)

def blender_main(only=None,anchors_only=False):
    import bpy, struct, numpy as np
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_WORKBENCH'
    shade=scene.display.shading;shade.light='STUDIO';shade.studiolight_rotate_z=.2
    shade.color_type='MATERIAL';shade.show_shadows=True;shade.show_cavity=True;shade.cavity_type='BOTH'
    shade.curvature_ridge_factor=1.1;shade.curvature_valley_factor=.8
    shade.show_object_outline=True;shade.object_outline_color=(.15,.20,.24)
    shade.background_type='WORLD';scene.world.color=(.94,.955,.96)
    scene.display.render_aa='16';scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=False
    scene.render.threads_mode='FIXED';scene.render.threads=6
    scene.view_settings.view_transform='Standard'
    camera_data=bpy.data.cameras.new('Exploded camera');camera=bpy.data.objects.new('Exploded camera',camera_data);scene.collection.objects.link(camera);scene.camera=camera;camera_data.type='ORTHO';camera_data.clip_start=.1;camera_data.clip_end=20000
    meshes={};materials={};objects=[]
    def mat(color):
        if color not in materials:
            m=bpy.data.materials.new(color);m.diffuse_color=tuple(int(color[i:i+2],16)/255 for i in (1,3,5))+(1,);materials[color]=m
        return materials[color]
    def mesh_stl(name,path):
        if name not in meshes:
            raw=path.read_bytes();count=struct.unpack('<I',raw[80:84])[0]
            dt=np.dtype([('normal','<f4',(3,)),('v','<f4',(3,3)),('attr','<u2')])
            tri=np.frombuffer(raw,dt,count=count,offset=84)['v'].reshape(-1,3)
            verts,inv=np.unique(tri,axis=0,return_inverse=True)
            mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts.tolist(),[],inv.reshape(-1,3).tolist());mesh.update();meshes[name]=mesh
        return meshes[name]
    specs=json.loads((OUT/'scene_specs.json').read_text())
    for spec in specs:
        if only and spec['id'] not in only:continue
        for ob in objects:bpy.data.objects.remove(ob,do_unlink=True)
        objects=[];partobjects=[]
        for item in spec['items']:
            mesh=mesh_stl(item['name'],ROOT/item['stl'])
            ob=bpy.data.objects.new(item['name']+'_'+str(item['instance']),mesh);scene.collection.objects.link(ob)
            ob.rotation_euler=tuple(math.radians(v) for v in item['rotation']);ob.location=item['xyz']
            if len(mesh.materials)==0:mesh.materials.append(mat(item['color']))
            ob.color=mat(item['color']).diffuse_color
            objects.append(ob);partobjects.append((ob,item))
        for j,hw in enumerate(spec['hardware']):
            mesh=bpy.data.meshes.new('HW_'+str(j));mesh.from_pydata(hw['vertices'],[],hw['faces']);mesh.update();mesh.materials.append(mat('#bfc7cb'))
            ob=bpy.data.objects.new('HW_'+hw['name'],mesh);scene.collection.objects.link(ob);objects.append(ob)
        bpy.context.view_layer.update()
        corners=[ob.matrix_world@Vector(c) for ob in objects for c in ob.bound_box]
        lo=Vector([min(p[i] for p in corners) for i in range(3)]);hi=Vector([max(p[i] for p in corners) for i in range(3)]);target=(lo+hi)/2
        direction=Vector(spec['camera']).normalized();camera.location=target+direction*5000
        camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
        # Camera-space fit, reserving side gutters for numbered labels.
        inv=camera.matrix_world.inverted();cp=[inv@c for c in corners]
        xmin,xmax=min(p.x for p in cp),max(p.x for p in cp);ymin,ymax=min(p.y for p in cp),max(p.y for p in cp)
        w,h=spec['wh'];scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
        aspect=w/h;fit=max((ymax-ymin)/.84,(xmax-xmin)/(aspect*.73))
        camera.data.ortho_scale=fit
        right=camera.matrix_world.to_quaternion()@Vector((1,0,0));up=camera.matrix_world.to_quaternion()@Vector((0,1,0))
        camera.location+=right*((xmin+xmax)/2)+up*((ymin+ymax)/2)
        bpy.context.view_layer.update()
        # Blender's AUTO sensor fit changes which dimension the orthographic
        # scale follows. Fit by the actual camera projection, not an assumption.
        projected=[world_to_camera_view(scene,camera,c) for c in corners]
        factor=max((max(v.x for v in projected)-min(v.x for v in projected))/.73,
                   (max(v.y for v in projected)-min(v.y for v in projected))/.84)
        camera.data.ortho_scale*=factor
        bpy.context.view_layer.update()
        def project(v):
            p=world_to_camera_view(scene,camera,Vector(v));return [float(p.x*w),float((1-p.y)*h)]
        anchors=[]
        for ob,item in partobjects:
            local_center=sum((Vector(c) for c in ob.bound_box),Vector())/8
            # Open frames and U-shaped tools have empty bounding-box centres;
            # point their leaders at actual material instead of the void.
            leader_targets={'56_clear_guard_lid_frame':(0,-67,2),
                            '00_dock_fit_coupon':(0,-36,5),
                            '00_bearing_fit_coupon':(-10,10,8),
                            '21_manual_parking_bar':(-24,0,95),
                            '08_circular_pit_collar_right':(67,0,3),
                            '08_circular_pit_collar_left':(-67,0,3)}
            if item['name'] in leader_targets:local_center=Vector(leader_targets[item['name']])
            center=ob.matrix_world@local_center
            orig=center-Vector(item['delta'])
            bounds=[project(ob.matrix_world@Vector(c)) for c in ob.bound_box]
            anchors.append({**item,'anchor':project(center),'origin_anchor':project(orig),'bbox':[min(p[0] for p in bounds),min(p[1] for p in bounds),max(p[0] for p in bounds),max(p[1] for p in bounds)]})
        if not anchors_only:
            scene.render.filepath=str(OUT/(spec['id']+'_raw.png'));bpy.ops.render.render(write_still=True)
        (OUT/(spec['id']+'_anchors.json')).write_text(json.dumps({'items':anchors,'wh':[w,h]},indent=2))
        print('Rendered',spec['id'],flush=True)

def annotate(only=None):
    from PIL import Image,ImageDraw
    seqpath=ROOT/'source'/'assembly_sequence.json'
    if not seqpath.exists():raise SystemExit('Assembly sequence is required before annotation.')
    seq=json.loads(seqpath.read_text());sm={r['name']:r for r in seq['parts']}
    specs=json.loads((OUT/'scene_specs.json').read_text());metadata=[]
    for spec in specs:
        if only and spec['id'] not in only:continue
        raw=OUT/(spec['id']+'_raw.png')
        if not raw.exists():continue
        im=Image.open(raw).convert('RGB');d=ImageDraw.Draw(im);w,h=im.size
        data=json.loads((OUT/(spec['id']+'_anchors.json')).read_text());items=data['items']
        # Light dashed projection lines link the displaced part to its assembled
        # reference position. They are illustrative, never dimension leaders.
        def dashed(a,b,color=(161,176,182),width=2,dash=8,gap=7):
            dx,dy=b[0]-a[0],b[1]-a[1];dist=math.hypot(dx,dy)
            if dist<5:return
            for off in range(0,int(dist),dash+gap):
                q=min(dist,off+dash);d.line((a[0]+dx*off/dist,a[1]+dy*off/dist,a[0]+dx*q/dist,a[1]+dy*q/dist),fill=color,width=width)
        if spec['id']!='00_overall':
            for item in items:
                if item['guide'] and not item.get('loose'):
                    dashed(item['anchor'],item['origin_anchor'],width=2)
        byname=collections.defaultdict(list)
        for item in items:byname[item['name']].append(item)
        f=pillow_font(29 if spec['id']!='00_overall' else 26,bold=True)
        sf=pillow_font(24)
        labels=[]
        if spec['id']=='00_overall':
            bygroup=collections.defaultdict(list)
            for item in items:bygroup[item['group']].append(item)
            for g,its in bygroup.items():
                # Anchor a visible edge member rather than an empty group mean.
                it=min(its,key=lambda v:v['anchor'][0])
                anchor=it['anchor'];labels.append({'text':g,'anchor':anchor,'color':COLORS.get(g,'#7e919e')})
        else:
            for name,its in byname.items():
                # Prefer the foremost/lowest visible exemplar for repeat parts.
                it=max(its,key=lambda v:v['anchor'][1])
                count=len(its);tail=f' x{count}' if count>1 else ''
                if it.get('loose'):tail=' (1 shown)'
                labels.append({'text':sm[name]['callout']+tail,'anchor':it['anchor'],'name':name,'color':it['color']})
        # Vertical label gutters prevent part-number overlap. Long overall
        # system labels are set on two lines where necessary.
        left=[];right=[]
        for label in labels:(left if label['anchor'][0]<w/2 else right).append(label)
        for side,arr in [('left',left),('right',right)]:
            arr.sort(key=lambda x:x['anchor'][1]);spacing=82 if len(arr)<10 else 65
            ys=[]
            for i,label in enumerate(arr):
                yp=max(70,min(h-75,label['anchor'][1]));yp=max(yp,ys[-1]+spacing if ys else 70);ys.append(yp)
            if ys and ys[-1]>h-65:
                offset=ys[-1]-(h-65);ys=[y-offset for y in ys]
            for label,y in zip(arr,ys):
                if spec['id']=='00_overall':
                    txt=label['text'];limit=18
                    words=txt.split();lines=['']
                    for word in words:
                        if len(lines[-1])+len(word)>limit:lines.append(word)
                        else:lines[-1]+=(' ' if lines[-1] else '')+word
                else:lines=[label['text']]
                textw=max(d.textbbox((0,0),line,font=f)[2] for line in lines)
                x=26 if side=='left' else w-26-textw
                bx0=x-10;bx1=x+textw+10;by0=y-16;by1=y+len(lines)*35+5
                end=(bx1+5,y+15) if side=='left' else (bx0-5,y+15)
                knee=(end[0]+34 if side=='left' else end[0]-34,end[1]);a=label['anchor']
                d.line([tuple(a),knee,end],fill='#51636e',width=3)
                d.ellipse((a[0]-4,a[1]-4,a[0]+4,a[1]+4),fill='#51636e')
                d.rounded_rectangle((bx0,by0,bx1,by1),radius=6,fill='#f6f8fa',outline='#d9e1e5',width=2)
                for j,line in enumerate(lines):d.text((x,y-8+j*35),line,font=f,fill='#243845')
        # Art contains labels only: the guide owns titles, captions and legends.
        filename=spec['id']+'.png'
        # A technical illustration uses a compact palette; no noisy raster
        # dither is needed in the white field or the rendered surface shading.
        im.quantize(colors=256,dither=Image.Dither.NONE).save(OUT/filename,optimize=True)
        partlist=[]
        for name,its in byname.items():
            partlist.append({'name':name,'callout':sm[name]['callout'],'title':sm[name]['title'],'instances_shown':len(its),'print_quantity':BYNAME[name]['qty'],'loose_reference':any(i.get('loose',False) for i in its)})
        partlist.sort(key=lambda p:p['callout'])
        metadata.append({'id':spec['id'],'filename':'previews/exploded/'+filename,'title':spec['title'],'caption':spec['caption'],'orientation':'portrait' if h>w else 'landscape','pixel_size':[w,h],'printed_instances_shown':len(items),'hardware_reference_count':len(spec['hardware']),'parts':partlist})
    path=OUT/'plates.json'
    if only and path.exists():
        prior=json.loads(path.read_text())['plates'];replace={x['id']:x for x in metadata};metadata=[replace.get(x['id'],x) for x in prior]
    path.write_text(json.dumps({'plates':metadata,'labels':'A-number leader labels only; filenames and titles are supplied in metadata for a separate guide legend.'},indent=2))
    allnames=set(BYNAME);shown={p['name'] for s in metadata if s['id']!='00_overall' for p in s['parts']}
    overall=next((s for s in metadata if s['id']=='00_overall'),None)
    hashes={p['name']:hashlib.sha256((ROOT/p['stl']).read_bytes()).hexdigest() for p in PARTS}
    report={'status':'pass' if shown==allnames and overall and overall['printed_instances_shown']==179 else 'fail',
      'design_revision':'R2','method':'Actual released STL geometry rendered with Blender Workbench; illustrative explosion translations; no fabrication geometry edits',
      'unique_stl_designs':len(PARTS),'detail_unique_designs':len(shown),'missing_designs':sorted(allnames-shown),'unexpected_designs':sorted(shown-allnames),
      'overall_placed_instance_count':overall['printed_instances_shown'] if overall else 0,'expected_placed_instance_count':sum(len(p['placements']) for p in PARTS),
      'all_print_quantities':sum(p['qty'] for p in PARTS),'hardware_reference_scope':'Simplified Z/X rods, motors, couplings, pulleys, belts and purchased bearing envelopes. Standard fasteners not exploded.',
      'stl_sha256':hashes,'plates':metadata,'visual_review':'pending'}
    (ROOT/'verification'/'exploded_view_coverage.json').write_text(json.dumps(report,indent=2))
    print('Annotated',len(metadata),'plates; coverage',report['status'],len(shown),'of',len(PARTS),flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--blender',action='store_true');ap.add_argument('--prepare-only',action='store_true');ap.add_argument('--annotate-only',action='store_true');ap.add_argument('--anchors-only',action='store_true');ap.add_argument('--only',nargs='*');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if args.blender:return blender_main(args.only,args.anchors_only)
    if args.annotate_only:return annotate(args.only)
    prepare()
    if args.prepare_only:return
    cmd=[blender_executable(),'-b','--python',str(Path(__file__).resolve()),'--','--blender']
    if args.only:cmd+=['--only']+args.only
    subprocess.run(cmd,check=True);annotate(args.only)

if __name__=='__main__':main()
