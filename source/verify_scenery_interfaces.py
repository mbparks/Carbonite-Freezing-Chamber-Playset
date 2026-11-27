#!/usr/bin/env python3
"""Verify CFC-375 R2 scenic mating interfaces against the assembled exact CAD.

This script checks real M3 shank passages and two nominal clearance envelopes.
It does not certify printed fit, load capacity, thread engagement or head access.
Run: python source/verify_scenery_interfaces.py
"""
from pathlib import Path
import sys,json,math,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'source'))
import cadquery as cq
SOURCE_FILES=('model.py','scenery_source.py','parameters.json','verify_scenery_interfaces.py')
SOURCE_HASHES={f:hashlib.sha256((ROOT/'source'/f).read_bytes()).hexdigest() for f in SOURCE_FILES}
import model
import scenery_source as scenery

THRESHOLD_MM3=.1
print('Building exact model for scenic interface checks',flush=True)
parts,hardware=model.build()
instances=[]
for name,data in parts.items():
    for i,p in enumerate(data.get('placements',[])):
        s=model.transformed(data['shape'],p)
        b=s.BoundingBox()
        instances.append(dict(name=f'{name}[{i}]',group=name,shape=s,
                              bounds=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax]))

probes=[]
def add(label,x,y,z0,z1,description):
    probes.append(dict(joint=label,world_xy_mm=[x,y],probe_z_mm=[z0,z1],description=description))
def rotate(x,y,a):
    a=math.radians(a)
    return x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)

# Pierce complete clamped printed stacks, including the actual root deck.
for x,y in scenery.PIERS:
    angle=math.degrees(math.atan2(y,x))
    for xx,yy in scenery.PIER_BASE_HOLES:
        dx,dy=rotate(xx,yy,angle)
        add('Pier foot / deck',x+dx,y+dy,201,215,'4mm foot and8mm deck')
    for yy in (-7.5,7.5):
        xx,yyw=rotate(145,yy,angle)
        add('Pier arm / hood',xx,yyw,371,389,'8mm arm and8mm hood floor')
for angle in (0,90,180,270):
    for yy in (-8,8):
        x,y=rotate(145,yy,angle)
        upper=429 if angle in (0,180) else 389
        label='Hood seam / standoff / bridge' if angle in (0,180) else'Hood seam'
        add(label,x,y,375,upper,'4+8+34+6mm shared stack, or4+8mm ordinary seam')
for angle in scenery.CANISTER_ANGLES:
    x,y=scenery.polar(145,angle)
    add('Hanging canister / hood',x,y,349,389,'30mm housing and8mm hood floor')
for angle in scenery.HOSE_ANGLES:
    x,y=scenery.polar(145,angle)
    add('Hose lug / hood',x,y,375,389,'4mm lug and8mm hood floor')
for x in (-12,12):
    add('Static claw plate / bridge',x,0,421,433,'4mm claw plate and6mm bridge')
for x in (-37,37):
    add('Rear stair front / deck',x,135,201,226,'15mm solid stair boss and8mm deck')
for x in (-175,-155):
    add('Console floor / deck',x,-35,201,214,'3 mm console floor and 8 mm deck')
for angle in (45,135,225,315):
    x,y=scenery.polar(67,angle)
    add('Circular pit collar / deck',x,y,201,217,'6 mm collar with counterbore and 8 mm deck')
for x in (-77,77):
    for y in (-72,72):
        add('Clear guard foot / deck',x,y,201,217,'6 mm guard foot and 8 mm deck; confirm current optical lands clear the fastener')
for x in (-30,30):
    add('Rear stair / stepped join',x,238,289,301,'4mm tread,2mm shim and4mm strap')
    add('Balcony / stepped join',x,252,289,301,'6mm deck and4mm strap')
for x in (-12,12):
    add('Balcony center seam',x,282,289,301,'6mm deck and4mm strap')
for x in (-122,-38,38,122):
    add('Balcony rail foot / deck',x,290,293,305,'4mm rail foot and6mm deck; shifted to clear rear leg pads')
for x in (-138,138):
    add('Rear foot / post halves / balcony',x,280,-9,301,'6+148+148+6mm tie rod stack')

print(f'Probing {len(probes)} nominal M3 shank paths',flush=True)
for record in probes:
    x,y=record['world_xy_mm'];z0,z1=record['probe_z_mm']
    probe=model.cyl(1.5,z1-z0,x,y,z0)
    hits=[];near=[]
    for obj in instances:
        b=obj['bounds']
        if x+1.5<=b[0] or x-1.5>=b[1] or y+1.5<=b[2] or y-1.5>=b[3] or z1<=b[4] or z0>=b[5]:continue
        near.append(obj['name'])
        volume=obj['shape'].intersect(probe).Volume()
        if volume>THRESHOLD_MM3:
            hits.append(dict(part=obj['name'],intersection_volume_mm3=volume))
    record.update(status='PASS' if not hits else'FAIL',candidate_parts=near,issues=hits)

# Check actual modeled collar inner-circle radii and clear axis passage.
collars=[o for o in instances if o['group'].startswith('08_circular_pit_collar')]
inner_edge_radii=[]
for obj in collars:
    for edge in obj['shape'].Edges():
        if edge.geomType()=='CIRCLE':
            radius=edge.radius()
            if abs(radius-60)<1e-6:inner_edge_radii.append(radius)
collar_diameter=2*min(inner_edge_radii) if inner_edge_radii else None
pit_probe=model.cyl(60,16,0,0,201)
pit_hits=[]
for obj in instances:
    if obj['group'].startswith(('05_deck_','08_circular_pit_collar')):
        v=obj['shape'].intersect(pit_probe).Volume()
        if v>THRESHOLD_MM3:pit_hits.append(dict(part=obj['name'],intersection_volume_mm3=v))
tray_bounds=parts['40_han_figure_tray']['shape'].BoundingBox()
tray_width=tray_bounds.xlen;tray_depth=tray_bounds.ylen
corner_radius=math.hypot(tray_width/2,tray_depth/2)
corner_clearance=collar_diameter/2-corner_radius if collar_diameter is not None else None
pit_check=dict(name='Circular pit / rectangular tray corner envelope',
    status='PASS' if collar_diameter is not None and not pit_hits and corner_clearance>0 else'FAIL',
    actual_collar_inner_edge_radii_mm=sorted(set(round(r,8) for r in inner_edge_radii)),
    nominal_clear_diameter_mm=collar_diameter,tray_width_mm=tray_width,tray_depth_mm=tray_depth,
    tray_corner_radius_mm=corner_radius,radial_corner_clearance_mm=corner_clearance,
    axis_probe_intersections=pit_hits,
    scope='Centered nominal84x74mm tray. This does not replace guide alignment, print tolerance, tray-seat tests or full motion checks.')

# Use the actual placed static claw and actual clear lid sheet reference.
claw=[o for o in instances if o['group']=='70_scenery_retracted_claw_static']
lid=[h for h in hardware if h['name']=='clear_guard_lid_sheet']
claw_min=min(o['bounds'][4] for o in claw) if claw else None
lid_top=max(h['shape'].BoundingBox().zmax for h in lid) if lid else None
gap=claw_min-lid_top if claw_min is not None and lid_top is not None else None
lid_check=dict(name='Actual clear lid sheet / static retracted claw',
    status='PASS' if gap is not None and gap>=4.5-1e-6 else'FAIL',
    lid_top_z_mm=lid_top,claw_lowest_z_mm=claw_min,clearance_mm=gap,
    scope='Installed1.5mm lid sheet is included. Remove the optional static claw before lifting the lid; this is not an operating claw.')

end_hashes={f:hashlib.sha256((ROOT/'source'/f).read_bytes()).hexdigest() for f in SOURCE_FILES}
if end_hashes!=SOURCE_HASHES:raise RuntimeError('Source changed during interface checks; rerun against a frozen source.')
passed=all(r['status']=='PASS' for r in probes+[pit_check,lid_check])
result=dict(part_id='CFC-375',revision='R2',units='mm',status='PASS' if passed else'FAIL',
    source_sha256=SOURCE_HASHES,
    nominal_probe_diameter_mm=3.0,intersection_threshold_mm3=THRESHOLD_MM3,
    shank_probe_count=len(probes),shank_probes=probes,clearance_checks=[pit_check,lid_check],
    assumptions=[
        'Analytic M3 shank cylinders are3.0mm diameter; intended holes are3.4mm nominal. These probes test aligned passages, not thread holding strength.',
        'All assembled printed parts are considered for interference along each shank path. Hardware envelopes are excluded from shank probes to avoid intentional bolt/nut self-intersections.',
        'Most fastener heads, washers and nuts are not modeled. Choose nominal lengths only after verifying actual clamp stack, nut engagement, tool access and head clearance.',
        'Rear leg rods require full lower-nut thread engagement with complete nut/washer/rod-end stack inside the3.4mm underside recess. Two exposed thread pitches apply to the upper nut only.',
        'Printed clearance, dimensional shrinkage, stiffness, loads, wiring and fastener tightening have not been physically tested.',
        'This is a focused interface check, not a continuous motion solver, slicer preview or certification.'
    ])
out=ROOT/'verification'/'scenery_interface_checks.json';out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2))
print('RESULT',result['status'],'shank_probes',len(probes),flush=True)
for r in probes:
    if r['issues']:print(r,flush=True)
print(json.dumps([pit_check,lid_check],indent=2),flush=True)
raise SystemExit(0 if passed else 1)
