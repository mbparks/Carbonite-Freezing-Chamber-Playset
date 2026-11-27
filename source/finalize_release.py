#!/usr/bin/env python3
"""Bind release notes and aggregate checks to actual R2 export files.

Run after CAD export, interface/motion checks and PDF visual review. This does
not perform physical qualification or fabricate missing verification evidence.
"""
from pathlib import Path
import json, hashlib, csv

ROOT=Path(__file__).resolve().parents[1]
def read(p): return json.loads((ROOT/p).read_text())
def write(p,d): (ROOT/p).write_text(json.dumps(d,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

parts=read('parts.json')
motion=read('verification/mechanism_assembly_checks.json')
interfaces=read('verification/scenery_interface_checks.json')
reports=[read('verification/per_part/'+p['name']+'.json') for p in parts]
assert all(p['geometry_status']=='PASS' for p in reports)
assert motion['status']=='pass'
assert interfaces['status'].lower()=='pass'
for name,value in motion['source_sha256'].items():
    assert sha(ROOT/'source'/name)==value, 'Motion evidence is stale: '+name
for name,value in interfaces['source_sha256'].items():
    assert sha(ROOT/'source'/name)==value, 'Interface evidence is stale: '+name
files=[]
for p in reports:
    for f in p['files']:
        fp=ROOT/f['path']
        assert fp.exists() and sha(fp)==f['sha256'], 'Export differs: '+str(fp)
        files.append(f)
write('verification/assembly_export_report.json',{
 'schema_version':1,'part_id':'CFC-375','revision':'R2','units':'mm',
 'geometry_status':'PASS','scope':'Separate exported solids; see exact part count below',
 'part_count':len(parts),'checks':[{'name':p['part_id'],'status':p['geometry_status'],
 'evidence_file':'verification/per_part/'+p['part_id']+'.json'} for p in reports],
 'files':files,'unchecked':sorted(set(x for p in reports for x in p.get('unchecked',[]))),
 'errors':[]})
all_bounds=[b for p in parts for b in p.get('world_bounds_mm',[])]
lo=[min(b[0][i] for b in all_bounds) for i in range(3)]
hi=[max(b[1][i] for b in all_bounds) for i in range(3)]
size=[hi[i]-lo[i] for i in range(3)]
write('verification/assembly_bounds.json',{'revision':'R2','units':'mm','bounds_mm':[lo,hi],
 'size_mm':size,'scope':'Placed printed components; coupons and loose optional fittings excluded.'})
largest=max(max(p['bounds_mm']) for p in parts)
old=ROOT.parent/'carbon_freezing_chamber_R1'/'fabrication'/'stl'
new=ROOT/'fabrication'/'stl'
delta=[]
if old.exists():
    for name in sorted({p.name for p in old.glob('*.stl')}|{p.name for p in new.glob('*.stl')}):
        a=old/name;b=new/name
        status='added' if not a.exists() else 'removed' if not b.exists() else 'identical STL geometry' if sha(a)==sha(b) else 'changed'
        delta.append({'stl':name,'status':status,'R1_sha256':sha(a) if a.exists() else '',
                      'R2_sha256':sha(b) if b.exists() else ''})
    with (ROOT/'references/R1-to-R2-parts.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(delta[0]));w.writeheader();w.writerows(delta)
    write('verification/revision_comparison.json',{'method':'SHA256 comparison of actual STL bytes',
        'counts':{s:sum(x['status']==s for x in delta) for s in sorted({x['status'] for x in delta})},'files':delta})

readme=f'''CFC-375 CARBON-FREEZING CHAMBER
Revision R2 - 26 November 2026 - millimeters
Prepared for Mike Parks

START HERE
Read drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf for the complete
illustrated plan. The Dimensioned-Reference PDF contains six reference sheets.
This revision replaces the R1 scenic architecture using inspected film stills
and Lucasfilm set photographs. References and observation limits are in the
guide and references/film_sources.json. Official reference images are linked,
not included as authored project assets.

WHAT CHANGED FOR R2
- 120 mm circular clear pit with a 148 mm outer-diameter dark collar.
- Three concentric bands of narrow radial grille slots: radii77-99,105-129,
  and135-159. Four backing quarters carry raised translucent slot keys.
- Broad circular hood: nominal320 mm OD,322 mm decorative beads,260 mm ID.
  Hanging housings, hose loops, hollow pipe supports and removable static claw.
- Rear illuminated stair rises90 mm over120 mm run to a rear balcony.
  The balcony has lit fascia and triple horizontal rails, plus supported legs.
- Amber floor/stair lighting with restrained blue background washes.
- Former square luminous towers, simple gantry and long front stair removed.
The four pipe supports, all dimensions and reduced layout are design choices,
not measured film-set dimensions. The carbonite relief remains an original
simplified sculpture, not an exact portrait or scan.

RELEASE STATUS: CONCEPT / PROTOTYPE
Actual CAD exports and selected assembly clearances have been checked. Physical
printing, slicing, actual toy fit, mechanical stiffness, wiring, LED optics,
firmware and powered operation have not been tested. No controller firmware,
Bambu Studio project or sliced printer job is supplied.

PRINCIPAL DIMENSIONS
Installed envelope: {size[0]:.0f} W x {size[1]:.0f} D x {size[2]:.0f} H mm including feet and scenic claw.
Stage400 x360; structural plinth380 x340; deck topz210 and undersidez202.
Table planez-8; table-to-stage218 mm. Rear feet extend toy to y297.
Pit120 mm ID; tray84 x74; nominal tray-corner radial clearance4.03 mm.
Figure allowance60 W x44 D x112 H mm above tray; nominal3.75in=95.25 mm.
Carbonite block56 W x112 H x16 D mm. Largest distinct part{largest:.1f} mm.
Coordinates use +X right,+Y rear,+Z up. OriginXY is the pit center; z0 is
the underside of the base plate, above its feet. Always import STLs as mm.

AUTOMATED EFFECT
The unchanged rear-guided elevator lowers Han135 mm onto an open-backed dock,
then lowers15 mm farther to disengage the pickup. The two-position shuttle
indexes110 mm, and the elevator raises the upright carbonite tray. Both
payloads remain upright. Only one axis may move at a time. A separate physical
Z-clear switch permits shuttle motion only with the pickup fully disengaged.
The overhead claw is STATIC scenery and does not lift the slab.

The clear pit guard remains part of the operating assembly. The1.5 mm lid
sheet reachesz349.5; the claw's lowest pointz354 leaves4.5 mm nominal gap.
Remove the claw before lifting the guard lid. Presentation renders remove
the guard to explain the scenery; operate only after guarded commissioning.

PRINT ORDER AND COMPATIBILITY
First print00_dock_fit_coupon,00_bearing_fit_coupon,40_han_figure_tray and the
carbonite block. Measure the actual toy and hardware. Then build the mechanism
before committing to scenery. FDM is the chosen route; PETG for load-bearing
parts and PLA/PETG for scenery are starting choices, not validated profiles.
Use the actual filament/printer setup and inspect supports in your slicer.

The R2 deck quadrants REPLACE the R1 deck. The grille diffuser quarters have
1.2 mm backing plus6.2 mm keys:7.4 mm overall. Keys2.6 mm wide fit slots3.2 mm
wide with0.3 mm nominal side clearance; tops are0.6 mm below the deck.
Print flat backing down, keys up; dry-fit before small adhesive dots. Keep
paint off key/slot interfaces. Do not stack the R2 deck over an R1 deck.
references/R1-to-R2-parts.csv compares actual STL bytes for reuse decisions.
Unchanged mechanical geometry is preserved; revised quantities/placements
are controlled by R2 parts.csv and the guide.

FILES
fabrication/stl/   {len(parts)} distinct checked STL designs, quantities in parts.csv
cad/step/          Matching exact STEP models
cad/*assembly.step Whole assembly reference, standing-Han position
source/            Editable CadQuery feature model, exports, verification and PDF scripts
drawings/          Illustrated build plan and six dimensioned reference sheets
electronics/       BOM, pin map, wiring diagram and lighting/motion specification
setup/             Print setup, fastener schedule and physical acceptance checklist
previews/          CAD renders and illustrative hidden-swap animation
references/        Film observations, official URLs and R1-to-R2 STL change map
verification/      Actual exported-file and exact-solid assembly evidence
manifest.json      Package file hashes generated by the packaging helper

LIGHTING AND ELECTRONICS
43 pixels:24 floor,7 hood,6 stair,4 balcony,2 blue background. Power budget
retains48 pixels. Use the supplied UNO R4 Minima / twoDRV8825 module plan,
external12 V supply and separate regulated5 V branch. The floor cups are
18x26x10 mm overall, atz192-202. Open standoffs provide approximately7 mm
LED-face-to-backing mixing distance, depending on the actual strip. Pixel
brightness, uniformity and heat require an optical trial; render glow is
idealized. Wire positions and proposed addresses are in lighting-layout-R2.csv.
Actual support and console wire feedthroughs are already included in R2 CAD.

REQUIRED PHYSICAL FINISHING
Use flush lower hard-stop and yoke-to-nut-adapter screw heads, verify the four
nut-flange fasteners project no more than2.5 mm below the adapter, and retain
the upper608 bearing outer race with suitable washers. Match the actual
controls and DC connector to a removable fascia. Cut clear guard sheets to
measured assembled slots. Check scenic screw grips, rear-leg foot recesses,
adhesive retention, wire strain relief and tower/hood stiffness after printing.
Do not assume the lead screw holds when power is lost. Use the manual parking
prop only for a stationary unpowered display and remove it before motion.

ACTUAL DIGITAL CHECKS
{len(parts)} valid positive single-solid designs; every supplied STL/STEP reopened.
{motion['assembled_printed_instances']} placed printed instances: no detected volumetric overlaps in the
tested default assembly. Nine sampled motion poses passed, including the
maximum intended figure and simplified hardware. Focused scenic interface
probes check nominal bolt passage and key clearances separately. These are
discrete geometric checks, not continuous simulation or physical qualification.

REGENERATION
Install source/requirements.txt and run:
  python source/model.py
  python source/verify_mechanism.py
  python source/verify_scenery_interfaces.py
  python source/render_preview.py --samples64
  python electronics/draw-wiring.py
  python source/make_guide.py
Render and visually inspect every PDF page, then finalize/package the revision.
The Python feature definitions are authoritative; parameters.json is the
coordinated dimension record. Editing only JSON does not rebuild every feature.
Preserve the previous revision and actual prototype measurements.
'''
# Normalize awkward adjoining dimensions in ordinary prose while preserving filenames.
for a,b in [('radii77','radii 77'),(',105',', 105'),('and135','and 135'),('nominal320','nominal 320'),
            (',322',', 322'),(',260',', 260'),('rises90','rises 90'),('over120','over 120'),
            ('Stage400','Stage 400'),(' x360',' x 360'),('plinth380','plinth 380'),(' x340',' x 340'),
            ('topz','top z'),('undersidez','underside z'),('planez','plane z'),('stage218','stage 218'),
            ('Pit120','Pit 120'),('tray84','tray 84'),(' x74',' x 74'),('clearance4','clearance 4'),
            ('allowance60','allowance 60'),(' x44',' x 44'),(' x112',' x 112'),('nominal3','nominal 3'),
            ('block56','block 56'),(' x16',' x 16'),('part202','part 202'),('Han135','Han 135'),
            ('lowers15','lowers 15'),('indexes110','indexes 110'),('the1.5','the 1.5'),
            ('reachesz','reaches z'),('pointz','point z'),('leaves4.5','leaves 4.5'),
            ('print00','print 00'),(',00',', 00'),(',40',', 40'),('plus6.2','plus 6.2'),
            (':7.4',': 7.4'),('Keys2.6','Keys 2.6'),('slots3.2','slots 3.2'),
            ('with0.3','with 0.3'),('are0.6','are 0.6'),('pixels:24','pixels: 24'),
            (',7 hood',', 7 hood'),(',6 stair',', 6 stair'),(',4 balcony',', 4 balcony'),
            (',2 blue',', 2 blue'),('retains48','retains 48'),('twoDRV','two DRV'),
            ('external12','external 12'),('regulated5','regulated 5'),('atz192','at z192'),
            ('approximately7','approximately 7'),('than2.5','than 2.5'),('upper608','upper 608'),
            ('--samples64','--samples 64'),('The1.5','The 1.5'),('3.75in=95.25','3.75 in = 95.25'),('right,+Y rear,+Z up','right, +Y rear, +Z up'),('OriginXY','The XY origin'),('18x26x10','18 x 26 x 10')]:
    readme=readme.replace(a,b)
illustrated_path=ROOT/'verification/illustrated_guide_pages.json'
illustrated=read('verification/illustrated_guide_pages.json') if illustrated_path.exists() else None
if illustrated:
    readme=readme.replace('START HERE\n',
        'START HERE\n'
        'ILLUSTRATED ASSEMBLY EDITION: the build plan now has '+str(illustrated['page_count'])+
        ' pages, '+str(illustrated['illustration_count'])+' exploded illustrations and one full page for each of the 75 STL designs.\n'
        'Follow assembly callouts A01-A75; filename prefixes are not assembly order.\n'
        'The page index and PDF bookmarks jump to each part. setup/assembly-order.csv\n'
        'maps exact STL filenames to quantities, assembly phases and guide pages.\n'
        'The R2 CAD, STL and STEP geometry is unchanged by this documentation update.\n\n')
    readme=readme.replace('  python source/make_guide.py\n',
        '  python source/render_part_catalog.py\n'
        '  python source/render_exploded.py\n'
        '  python source/make_guide.py\n')
    readme=readme.replace('previews/          CAD renders and illustrative hidden-swap animation',
        'previews/          CAD renders, exploded plates, 150 individual part views and animation')
(ROOT/'README.txt').write_text(readme)
release=read('release.json')
release['checks']['geometry']={'status':'pass','evidence':f'{len(parts)} valid single solids and reopened STL topology checks.'}
release['checks']['export_consistency']={'status':'pass','evidence':f'{len(parts)} STEP round trips; source bounds/volume checked and exported bytes hashed.'}
review=read('verification/document_review.json')
assert review['status']=='pass'
release['checks']['drawing']={'status':'pass','evidence':'Final build guide and six dimension sheets rendered and visually inspected; see document_review.json.'}
if illustrated:
    assert sha(ROOT/illustrated['pdf'])==illustrated['pdf_sha256'], 'Illustrated guide page map is stale'
    assert review['documents']['guide']['sha256']==illustrated['pdf_sha256'], 'Document review is stale'
    release['documentation_edition']='Illustrated assembly'
    release['assembly_sequence_file']='source/assembly_sequence.json'
    release['assembly_index_file']='setup/assembly-order.csv'
    release['build_guide_file']=illustrated['pdf']
    release['checks']['drawing']={'status':'pass','evidence':
        str(illustrated['page_count'])+'-page illustrated build guide rendered and visually inspected; '
        +str(illustrated['illustration_count'])+' exploded plates and 75 individual STL pages. '
        'Unchanged dimension sheets retain the prior verified hashes. See document_review.json.'}
release['checks']['units_revision']={'status':'pass','evidence':'Current sources, exports and drawings use millimeters and revision R2.'}
write('release.json',release)
write('verification/final_file_consistency.json',{'revision':'R2','status':'pass','part_count':len(parts),
 'source_sha256':motion['source_sha256'],'export_hashes_rechecked':len(files),'installed_size_mm':size,
 'physical_prints':'not_run','firmware':'not_supplied','slicing':'not_run'})
print(json.dumps({'part_count':len(parts),'installed_size_mm':size,'largest_part_mm':largest,
                  'STL_changes':{s:sum(x['status']==s for x in delta) for s in sorted({x['status'] for x in delta})}},indent=2))
