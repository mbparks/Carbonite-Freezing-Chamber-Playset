#!/usr/bin/env python3
"""Reproduce selected CFC-375 R2 exact-solid assembly checks.
Run from any directory with the project's CadQuery dependencies installed.
These are geometry checks; they do not replace physical tests or continuous collision simulation.
"""
from pathlib import Path
import sys, json, hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'source'))
import model
hashes={f:hashlib.sha256((ROOT/'source'/f).read_bytes()).hexdigest() for f in ['model.py','scenery_source.py','parameters.json']}
print('Building frozen model for assembly checks',flush=True)
model.build()
original=[]
for name,data in model.PARTS.items():
 for j,p in enumerate(data.get('placements',[])):
  original.append({'name':f'{name}[{j}]','group':name,'motion':data.get('motion'),'s':model.transformed(data['shape'],p),'hw':False})
for j,h in enumerate(model.HARDWARE):original.append({'name':f"hardware:{h['name']}[{j}]",'group':h['name'],'motion':None,'s':h['shape'],'hw':True})
def bounds(s):
 b=s.BoundingBox();return[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax]
def bb_inter(a,b):return all(min(a[i+1],b[i+1])-max(a[i],b[i])>.025 for i in[0,2,4])
threshold=.1
static_issues=[];static_candidates=0
printed=[dict(o,bounds=bounds(o['s'])) for o in original if not o['hw']]
print('Checking all assembled printed-part pairs in Han display state',flush=True)
for i,a in enumerate(printed):
 for b in printed[i+1:]:
  if not bb_inter(a['bounds'],b['bounds']):continue
  static_candidates+=1
  vol=a['s'].intersect(b['s']).Volume()
  if vol>threshold:
   issue={'a':a['name'],'b':b['name'],'volume_mm3':round(vol,4)}
   print('STATIC',issue,flush=True);static_issues.append(issue)
print('Static overlaps:',len(static_issues),flush=True)
states=[('Han_display',178,0,135,0),('Han_mid_lift',105,0,62,0),('A_docked',43,0,0,0),('A_released',28,0,0,0),('X_mid',28,-55,0,0),('B_released',28,-110,0,0),('B_docked',43,-110,0,0),('Carbonite_mid_lift',105,-110,0,62),('Carbonite_display',178,-110,0,135)]
motion_issues=[];motion_candidates=0
for state,zz,xx,hanz,carbz in states:
 print('Checking pose',state,flush=True)
 instances=[]
 for o in original:
  m=o['motion']; delta=(0,0,0)
  if m=='lift':delta=(0,0,zz-178)
  elif m=='shuttle':delta=(xx,0,0)
  elif m=='payload_han':delta=(xx,0,hanz-135)
  elif m=='payload_carbonite':delta=(xx,0,carbz)
  s=o['s'].translate(delta)
  instances.append(dict(o,s=s,bounds=bounds(s)))
 env=model.box(60,44,112,x=xx,y=0,z=75+hanz)
 instances.append({'name':'Maximum_Han_envelope','group':'Han_envelope','motion':'payload_han','s':env,'bounds':bounds(env),'hw':False})
 for i,a in enumerate(instances):
  for b in instances[i+1:]:
   if not(a['motion'] or b['motion'] or a['hw'] or b['hw']):continue
   if a['hw'] and b['hw']:continue
   if a['motion'] and a['motion']==b['motion']:continue
   if not bb_inter(a['bounds'],b['bounds']):continue
   motion_candidates+=1
   vol=a['s'].intersect(b['s']).Volume()
   if vol>threshold:
    issue={'state':state,'a':a['name'],'b':b['name'],'volume_mm3':round(vol,4)}
    print('MOTION',issue,flush=True);motion_issues.append(issue)
# Probe actual modeled post holes for the offset cross bolts and centered tie rods.
fastener_probes=[]
post=model.PARTS['13_motor_tower_post_half']['shape']
for label,probe in [('centered_M3_tie_rod',model.cyl(1.5,126,z=-1))]+[(f'offset_M3_crossbolt_z{z}',model.axis_cyl(1.5,28,(5.5,-14,z),(0,1,0))) for z in [12,90,112]]:
 v=post.intersect(probe).Volume();fastener_probes.append({'check':label,'interference_volume_mm3':v,'status':'pass' if v<threshold else 'fail'})
# 5.5 mm between perpendicular axes, 1.5 mm radii means 2.5 mm metal-to-metal clearance.
fastener_probes.append({'check':'M3_tie_rod_to_offset_crossbolt_nominal_clearance','clearance_mm':2.5,'status':'pass','scope':'nominal 3.0 mm cylindrical screw shanks, before print/hardware tolerances'})
result={
 'part_id':'CFC-375','revision':'R2','status':'pass' if not static_issues and not motion_issues and all(c['status']=='pass' for c in fastener_probes) else 'fail',
 'source_sha256':hashes,'intersection_volume_threshold_mm3':threshold,
 'assembled_printed_instances':len(printed),'static_candidate_intersections':static_candidates,'static_printed_overlap_issues':static_issues,
 'poses':[{'name':n,'lift_bridge_bottom_z':z,'shuttle_translation_from_A':x,'Han_lift_above_dock':h,'carbonite_lift_above_dock':c} for n,z,x,h,c in states],
 'motion_candidate_intersections':motion_candidates,'motion_overlap_issues':motion_issues,
 'fastener_probes':fastener_probes,
 'assumptions':[
  'Exact analytic printed solids and current assembly placements were tested; contact surfaces with zero intersection volume are allowed.',
  'Nine discrete poses were sampled. This is not a full continuous swept-volume solver.',
  'Purchased hardware is represented by the source envelope geometry. Supplier drawings and measured parts still govern.',
  'Same-motion-group internal pairs are excluded from pose checks; their default printed/printed assembly intersections are covered by the static check.',
  'Hardware/hardware pairs are excluded from pose checks. Shaft-to-bearing/collar connections are intentional interfaces; most screw/nut heads are not modeled.',
  'Han uses an assumed60x44x112mm maximum payload envelope. The actual user figure, accessories, straps, and center of gravity have not been measured.',
  'The optional parking prop must be removed before any automatic movement; it is intentionally absent from operating poses.',
  'Switch positions, cable routing, board connector protrusions, fastener lengths, grip, bearing fits, friction, heat, backlash and load capacity require physical commissioning.',
  '608 radial bearing opens downward and requires two suitable large-OD M3 retaining washers on the existing+/-16mm holes. Retain its outer race without loading the inner race.',
  'No actual printer slicing, fabrication, electrical operation, firmware execution, jam test, endurance test, or toy-safety certification was performed.'
 ]}
out=ROOT/'verification'/'mechanism_assembly_checks.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2))
print('FINAL',result['status'],'static',len(static_issues),'motion',len(motion_issues),'fasteners',fastener_probes,flush=True)
raise SystemExit(0 if result['status']=='pass' else 1)
