#!/usr/bin/env python3
"""Generate the user guide and dimensioned reference sheets from release data."""
from pathlib import Path
import json,csv,math,sys,hashlib
from collections import Counter
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Image,KeepTogether,Flowable
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import reportlab

ROOT=Path(__file__).resolve().parents[1]
P=json.loads((ROOT/'source/parameters.json').read_text())
PARTS=json.loads((ROOT/'parts.json').read_text())
OUT=ROOT/'drawings';OUT.mkdir(exist_ok=True)

def fmt(value,places=1):
    """Compact millimetre formatting without truncating integer zeroes."""
    return f'{float(value):.{places}f}'.rstrip('0').rstrip('.')

def load_optional(path):
    p=ROOT/path
    return json.loads(p.read_text()) if p.exists() else {}

def placed_bounds():
    """Use export metadata, never an assumed scenic footprint or part origin."""
    boxes=[]
    for item in PARTS:
        if not item.get('placements'):
            continue  # Coupons, loose fittings and parking prop are not installed.
        raw=item.get('world_bounds_mm')
        if raw:
            if isinstance(raw,dict):
                boxes.append([raw['min'],raw['max']])
            elif len(raw)==2 and len(raw[0])==3 and isinstance(raw[0][0],(int,float)):
                boxes.append(raw)
            else:
                boxes.extend(raw)
    if not boxes:
        summary=load_optional('verification/assembly_bounds.json')
        raw=summary.get('bounds_mm') or summary.get('world_bounds_mm')
        if raw:
            boxes.append(raw)
    if not boxes:
        raise ValueError('R2 export must include exact world_bounds_mm for placed parts before generating the guide.')
    return [[min(b[0][i] for b in boxes) for i in range(3)],
            [max(b[1][i] for b in boxes) for i in range(3)]]

PART_COUNT=len(PARTS)
PRINT_COUNT=sum(int(r['qty']) for r in PARTS)
LARGEST=max(max(r['bounds_mm']) for r in PARTS)
ASSEMBLY_BOUNDS=placed_bounds()
ASSEMBLY_SIZE=[ASSEMBLY_BOUNDS[1][i]-ASSEMBLY_BOUNDS[0][i] for i in range(3)]
PIT_DIAMETER=float(P.get('pit_diameter',120))
DECK_Z=float(P['deck_top_z'])
FOOT_Z=ASSEMBLY_BOUNDS[0][2]
with (ROOT/'electronics/lighting-layout-R2.csv').open() as f:
    LIGHTING=list(csv.DictReader(f))
LIGHT_COUNTS=Counter(r['zone'] for r in LIGHTING)
PIXELS=len(LIGHTING)
PIXEL_RESERVE=48
GEOMETRY=load_optional('verification/geometry_summary.json')
MOTION=load_optional('verification/mechanism_assembly_checks.json')
SCENIC_INTERFACES=load_optional('verification/scenery_interface_checks.json')
GEOMETRY_OK=GEOMETRY.get('geometry_status','').upper()=='PASS' and GEOMETRY.get('part_count')==PART_COUNT
MOTION_OK=MOTION.get('status','').lower()=='pass'
for source_name,recorded_hash in MOTION.get('source_sha256',{}).items():
    source_file=ROOT/'source'/source_name
    if not source_file.exists() or hashlib.sha256(source_file.read_bytes()).hexdigest()!=recorded_hash:
        MOTION_OK=False
SCENIC_INTERFACES_OK=SCENIC_INTERFACES.get('status','').upper()=='PASS' and bool(SCENIC_INTERFACES.get('source_sha256'))
for source_name,recorded_hash in SCENIC_INTERFACES.get('source_sha256',{}).items():
    source_file=ROOT/'source'/source_name
    if not source_file.exists() or hashlib.sha256(source_file.read_bytes()).hexdigest()!=recorded_hash:
        SCENIC_INTERFACES_OK=False

CINEMA_SOURCES=[
    ('V1','StarWars.com / Bespin Databank: wide film frame',
     'https://www.starwars.com/databank/bespin/',
     'https://lumiere-a.akamaihd.net/v1/images/bespin-bio-8_e59ad37d.jpeg'),
    ('V2','StarWars.com / Carbon-freezing Databank: slab and floor close view',
     'https://www.starwars.com/databank/carbon-freezing',
     'https://lumiere-a.akamaihd.net/v1/images/carbon-freezing-main-image_92b3d8cd.jpeg'),
    ('V3','Lucasfilm / Defining Moments: I Know: photographed set at Elstree Studios',
     'https://www.lucasfilm.com/news/defining-moments-i-know/',
     'https://www.lucasfilm.com/app/uploads/gallery-1-22.jpg'),
    ('V4','StarWars.com / Studying Skywalkers: The Carbon Freeze Aftermath',
     'https://www.starwars.com/news/studying-skywalkers-carbon-freeze',''),
]

# Embed real font programs: some PDF renderers substitute the Base-14 Helvetica
# face with incompatible glyph metrics. Liberation Sans preserves its spacing;
# ReportLab's bundled Vera family is available when that system font is absent.
def register_document_fonts():
    roots=[Path('/usr/share/fonts/truetype/liberation'),Path('/usr/share/fonts/truetype/liberation2')]
    root=next((p for p in roots if (p/'LiberationSans-Regular.ttf').exists()),None)
    if root:
        files=['LiberationSans-Regular.ttf','LiberationSans-Bold.ttf','LiberationSans-Italic.ttf','LiberationSans-BoldItalic.ttf']
    else:
        root=Path(reportlab.__file__).resolve().parent/'fonts'
        files=['Vera.ttf','VeraBd.ttf','VeraIt.ttf','VeraBI.ttf']
    names=['CFCSans','CFCSans-Bold','CFCSans-Italic','CFCSans-BoldItalic']
    for name,filename in zip(names,files):
        pdfmetrics.registerFont(TTFont(name,str(root/filename)))
    pdfmetrics.registerFontFamily('CFCSans',normal=names[0],bold=names[1],italic=names[2],boldItalic=names[3])

register_document_fonts()
INK=colors.HexColor('#23333e');MUTED=colors.HexColor('#526371');AMBER=colors.HexColor('#cf7a25');LIGHT=colors.HexColor('#edf1f3')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyX',fontName='CFCSans',fontSize=9.5,leading=13.4,textColor=INK,spaceAfter=7))
styles.add(ParagraphStyle(name='SmallX',fontName='CFCSans',fontSize=7.6,leading=10,textColor=MUTED,spaceAfter=5))
styles.add(ParagraphStyle(name='SourceX',fontName='CFCSans',fontSize=7.4,leading=9.5,textColor=MUTED,spaceAfter=4,splitLongWords=True))
styles.add(ParagraphStyle(name='H1X',fontName='CFCSans-Bold',fontSize=21,leading=25,textColor=INK,spaceAfter=14))
styles.add(ParagraphStyle(name='H2X',fontName='CFCSans-Bold',fontSize=12.5,leading= 16,textColor=AMBER,spaceBefore=8,spaceAfter=7))
styles.add(ParagraphStyle(name='CellX',fontName='CFCSans',fontSize=8,leading=10.8,textColor=INK))
styles.add(ParagraphStyle(name='CellSmallX',fontName='CFCSans',fontSize=6.9,leading=8.8,textColor=INK))
styles['H1X'].keepWithNext=True
styles['H2X'].keepWithNext=True

def para(t,style='BodyX'):
    return Paragraph(t,styles[style])
def heading(t):return para(t,'H1X')
def sub(t):return para(t,'H2X')
def tab(rows,widths=None,small=False):
    ss='CellSmallX' if small else 'CellX'
    data=[[para(escape(str(x)),ss) for x in row] for row in rows]
    hs=ParagraphStyle('tablehead',parent=styles[ss],textColor=colors.white,fontName='CFCSans-Bold')
    data[0]=[Paragraph(escape(str(x)),hs) for x in rows[0]]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),INK),('TEXTCOLOR',(0,0),(-1,0),colors.white),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT]),('LINEBELOW',(0,0),(-1,0),.8,AMBER)]))
    return t
def footer(c,doc):
    c.setStrokeColor(AMBER);c.setLineWidth(.7);c.line(42,34,570,34)
    c.setFont('CFCSans',7);c.setFillColor(MUTED)
    c.drawString(42,23,'CFC-375  /  R2  /  26 NOV 2026  /  PROTOTYPE DESIGN')
    c.drawRightString(570,23,f'{doc.page}')
def image_if(name,w=528,h=355):
    f=ROOT/'previews'/name
    if not f.exists():return Spacer(1,25)
    from PIL import Image as PI
    with PI.open(f) as im:iw,ih=im.size
    scale=min(w/iw,h/ih)
    return Image(str(f),width=iw*scale,height=ih*scale,hAlign='CENTER')

class Sequence(Flowable):
    def __init__(self):Flowable.__init__(self);self.width=528;self.height=220
    def draw(self):
        c=self.canv
        titles=['1  Han displayed','2  Lower and dock','3  Fork moves clear','4  Shuttle indexes','5  Pick up carbonite','6  Frozen reveal']
        for i,title in enumerate(titles):
            x=(i%3)*176;y=110-(i//3)*110
            c.setFillColor(LIGHT);c.roundRect(x+2,y+4,168,100,4,fill=1,stroke=0)
            c.setFillColor(INK);c.setFont('CFCSans-Bold',8);c.drawString(x+9,y+90,title)
            c.setStrokeColor(MUTED);c.setLineWidth(2)
            c.line(x+14,y+61,x+66,y+61);c.line(x+105,y+61,x+158,y+61)
            # Diagram positions are scaled semantic states; the dimension sheet is controlling.
            low=21;high=61
            hanx=x+ 85 if i<3 else x+39
            carbx=x+131 if i<3 else x+ 85
            hz=high if i==0 else low
            cz=high if i==5 else low
            c.setFillColor(colors.HexColor('#b8a987'))
            c.circle(hanx,y+hz+22,3,fill=1,stroke=0);c.rect(hanx-3,y+hz+6,6,13,fill=1,stroke=0)
            c.setFillColor(colors.HexColor('#86949d'));c.rect(carbx-7,y+cz,14,29,fill=1,stroke=0)
            c.setStrokeColor(INK);c.line(hanx-11,y+hz,hanx+11,y+hz);c.line(carbx-11,y+cz,carbx+11,y+cz)
            forkz=high-4 if i in [0,5] else (low-13 if i in [2,3] else low-4)
            c.setStrokeColor(AMBER);c.setLineWidth(3);c.line(x+75,y+forkz,x+95,y+forkz)
            c.setFont('CFCSans',6.7);c.setFillColor(MUTED)
            c.drawString(x+9,y+10,['Z show','Z dock','Z clear','X only','Z dock','Z show'][i])

def make_guide(output_path=None, include_printable_appendix=True):
    s=[]
    s += [para('CFC-375','H2X'),heading('Carbon-freezing chamber'),para('A motor-ready playset for 3.75-inch Star Wars figures', 'H2X')]
    check_lead=('The exported solids and sampled assembly poses passed the supplied digital checks.'
                if GEOMETRY_OK and MOTION_OK else
                'Read the current verification reports before building; digital release checks are not all recorded as passing.')
    s += [image_if('chamber_carbonite.png',h=325),
          para('<b>R2 film-reference revision.</b> Actual STL parts, exact STEP models, editable CadQuery source and a build plan for a motor-ready chamber. A circular pit, radial illuminated grilles, large machinery hood and raised rear walkway follow photographs of the Empire Strikes Back set.'),
          para(escape(check_lead)+' Printed fits, the selected toy, motor performance, wiring, firmware and physical operation still require commissioning. No controller firmware or sliced printer job is supplied. Preview light glow is idealized; optical uniformity has not been tested.','SmallX')]
    s += [tab([['Stage','Lift','Hidden swap','Largest part'],
          [f"{fmt(P['deck_width'])} x {fmt(P['deck_depth'])} mm",f"{fmt(P['lift_stroke'])} mm visible travel",f"{fmt(P['tray_pitch'])} mm shuttle index",f'{fmt(LARGEST)} mm longest dimension']], [132]*4),PageBreak()]
    s += [heading('Movie study / R2 changes'),
          para('The visible design was revised after inspecting official film frames and a Lucasfilm behind-the-scenes photograph. The strongest evidence is the circular pit and grilles, the broad suspended hood, the rear stair leading upward and the orange/blue lighting contrast. Source labels below identify the actual photographs; full URLs are in the reference section.'),
          tab([['Observed in the film / set photographs','How R2 represents it'],
               ['Round opening and thick dark inner collar. [V1,V2]','120 mm round mouth; 148 mm OD collar in two printable halves.'],
               ['Concentric bands of long radial floor slots. [V2,V3]','Three annular grille bands with keyed translucent inserts and hidden point LEDs.'],
               ['Broad curved machinery hood, hanging housings and hoses. [V1,V3]','320 mm circular hood, split into four parts, with removable service access and static machinery.'],
               ['Rear stairs rise to an upper perimeter walkway with thin parallel rails. [V1,V3]','Six illuminated rear rises lead to a raised walkway with triple rails.'],
               ['Dark structure; amber/orange light below, cool blue behind. [V1,V2,V4]','Charcoal finish, amber floor/riser/fascia zones and two restrained blue rear washes.'],
               ['Overhead claw retrieves the frozen slab. [V3,V4]','A retracted static claw provides the visual cue; the concealed elevator performs the actual reveal.']], [252,276]),
          sub('Observed geometry and model packaging'),
          para('The photographs do not provide calibrated dimensions or a reliable full count of pylons. The four pipe supports, 400 x 360 mm structural deck, print seams, mounts, lamp count, rear walkway proportions and hidden lift are original packaging choices. The retained octagonal base is a practical support beneath the circular visual center. The exposed rear Z motor and its tower are model hardware, not a claim about the film set.'),
          para('R2 removes the four square luminous towers and the long front staircase from R1. Its rear stairs rise from the freezing floor, matching the relationship visible on screen. The supplied carbonite relief remains a stylized original sculpture; it is not a scan of the film prop. No film photographs are bundled in this fabrication package.','SmallX'),PageBreak()]
    s += [heading('1. What the playset does'),
          para('Place your standing Han figure on the figure tray and the supplied upright carbonite block on the second tray. At the start, Han is above the deck and the carbonite tray is hidden. One elevator lowers Han into the base. After the tray lands in its dock, the elevator continues down 15 mm to disengage its locating pins. The horizontal shuttle moves 110 mm, aligning the carbonite tray with the same opening. The elevator then picks up that tray and raises it.'),
          Sequence(),sub('Why the mechanism is arranged this way'),
          para('Both horizontal guide rods are in front of the lift. The shuttle has two U-shaped pockets, open at the rear. The 30 mm-wide elevator neck therefore rises through its dock without crossing a rail or a closed ring. The Z motor remains at (0,100), with its body top at z298, ahead of the rear staircase. Its coupler stays above the useful screw travel.'),
          para('The carbonite piece remains upright throughout the cycle. During the hidden index the lift is fully disengaged and both trays remain supported by the shuttle. The decorative overhead claw stays retracted; it does not carry the slab. [V4 describes the film action.]'),PageBreak(),
          heading('Design envelope and access'),
          tab([['Item','R2 design value'],
               ['Nominal figure height','3.75 in = 95.25 mm'],
               ['Maximum intended standing figure envelope','60 W x 44 D x 112 H mm, including the pose'],
               ['Supplied carbonite block','56 W x 112 H x 16 D mm'],
               ['Tray footprint / deck opening',f'84 x 74 mm / {fmt(PIT_DIAMETER)} mm diameter'],
               ['Tray-corner clearance at circular opening',f'{fmt((PIT_DIAMETER-math.hypot(84,74))/2,2)} mm nominal radial clearance'],
               ['Docked payload clearance below deck','15 mm for a 112 mm payload above the tray'],
               ['Stage height / table-to-stage height',f'z{fmt(DECK_Z)} / {fmt(DECK_Z-FOOT_Z)} mm'],
               ['Collar top / raised rear walkway','z216 / z300'],
               ['Complete placed-part footprint',f'{fmt(ASSEMBLY_SIZE[0])} W x {fmt(ASSEMBLY_SIZE[1])} D mm, including projecting support feet'],
               ['Complete placed-part height',f'{fmt(ASSEMBLY_SIZE[2])} mm from z{fmt(ASSEMBLY_BOUNDS[0][2])} to z{fmt(ASSEMBLY_BOUNDS[1][2])}, with the optional static claw as exported']], [210,318]),
          para('Footprint and height are calculated from the exported assembly placements. They exclude loose fit coupons, the service parking prop and unmodeled cable bends. Leave additional space for the actual power connector, removable covers and hands during servicing.','SmallX'),
          sub('Measure the actual toy'),
          para('These are design envelopes, not a claim that every figure sold as 3.75 inch will fit. Measure your exact Han before printing the chamber. A cape, outstretched arm, accessory, strap or oversized commercial carbonite block can exceed the clear space.'),
          sub('Guarded automation and open play'),
          para('The clear operating guard remains centered on the pit, with its corners at x +/-68 and y +/-63. Its lid frame reaches z348; a 1.5 mm clear sheet reaches z349.5. The scenic collar is outside the passing tray envelope, and the hood/claw must remain above the guard. The optional claw ends at z354, leaving 4.5 mm nominal clearance above that sheet. Remove the claw before lifting the guard lid. Use the secured guard for automatic operation; open it only with motion disabled for manual play.'),PageBreak()]
    s += [heading('Inside the base'),image_if('mechanism_cutaway.png',h=480),para('Cutaway from the actual CAD: the teal shuttle holds both payload trays while the amber lift is in its release position. Both guide rods and the belt drive are in front. The rear lift tower leaves the open backs of the docks clear.'),para('The standing mannequin is a 95.25 mm scale reference. It is not a supplied action-figure STL. The stylized carbonite relief is included.'),PageBreak()]
    s += [heading('2. Files and print strategy'),para('Start with fabrication/stl/00_dock_fit_coupon.stl, one payload tray, and the bearing coupon. Import all STL coordinates as millimeters. Print one item at a time until its interfaces are confirmed; the quantity column in parts.csv lists the planned assembly counts.'),tab([['Location','Contents'],['fabrication/stl/',f'{PART_COUNT} distinct printable STL models; {PRINT_COUNT} planned pieces including coupons and optional fittings'],['cad/step/','Matching analytic STEP model for each part'],['cad/CFC_375_R2_assembly.step','Assembly reference in the Han-display position; purchased hardware uses simplified envelopes'],['source/','Editable Python feature model, dimension record, exporter, guide and render scripts'],['parts.csv / parts.json','Part quantities, bounds, material suggestions, orientation and assembly placements'],['electronics/','Pin map, purchased-parts BOM, wiring diagrams and automation specification'],['verification/','STL/STEP round-trip reports, collision checks and explicit remaining tests']], [175,353]),sub('Suggested initial print setup'),tab([['Group','Starting settings to validate'],['Moving parts, motor brackets, docking trays','PETG; 0.4 mm nozzle; 0.20 mm layers; 5 walls; 35-45% infill; 5 top/bottom layers'],['Scenic walls, deck, hood and rear stairs','PLA or PETG; 0.20 mm layers; 3-4 walls; 15-20% infill'],['Carbonite relief','Back flat; 0.12-0.16 mm layers for relief detail'],['Light diffusers','Natural/translucent or orange PETG; 0.16-0.20 mm layers; floor backing flat on bed with keys upright'],['Feet','TPU, or use purchased 8 mm rubber feet'],['Bed allowance',f'Largest source bounding-box side: {fmt(LARGEST)} mm. Check the listed print orientation, actual plate, brim and support margins in the slicer.']], [190,338]),para('These settings are starting choices. Use the correct manufacturer filament profile for temperatures and drying. A configured Bambu Studio project, G-code, print-time estimate and layer preview are not supplied. The H2S published build volume is 340 x 320 x 340 mm; compare the listed part bounds and required support/brim area to the actual printer, nozzle and plate. [S17]'),sub('Orientation and finish'),para('Print flat wall panels with their outside faces on the plate. Print deck quadrants with their underside down; clear supports from mounting holes. Print the carbonite slab on its back. The lift yoke and belt-clamp extensions need support review. The hood channels, pipe sockets, rear stair cavities and thin railings need individual bridge/support review; avoid trapped internal supports. Keep paint, primer and filler off sliding fits, bearing bores, rod seats, screw threads and tray-location surfaces.'),PageBreak()]
    s += [heading('3. Fit tests before the large prints'),tab([['Test','Accept before continuing'],['Bearing coupon','Try 8.1/8.2/8.3 mm rod holes and 15.1/15.3 mm bearing holes, left to right. Choose a local fit correction based on the actual print.'],['Dock and tray','The tray locating rim enters the open U pocket without forcing and cannot rock enough to catch the pit edge. Nominal side clearance is 0.4 mm.'],['Pickup pad and dowels','54 x 46 mm pad enters the underside recess; two 5 mm dowels enter 5.5 mm blind holes. Four mm of pin engagement must release fully before X can move.'],['Actual figure','Strap the exact figure to its tray; measure the entire pose and confirm the 112 mm maximum height.'],['Nut and coupling','Measure the purchased nut flange, PCD, barrel and coupling bore depths. Confirm the 5 mm motor shaft and 8 mm screw enter their correct sides.'],['Light channel','Fit the actual strip before making all diffusers. Hood pockets suit bare 10 mm strip, not a silicone jacket. Test one complete keyed diffuser for fit and light spread before printing all quarters. Keep paint out of the 0.3 mm side clearances.']], [145,383]),sub('Do not scale the complete STL to cure a fit'),para('Global scaling also changes motor-hole spacing, rod separation and tray pitch. Adjust a local bore/clearance in the editable source, or carefully finish that feature after printing. The CAD source is authoritative. parameters.json records the R2 design dimensions; coordinated geometry changes belong in the feature definitions in model.py and must be regenerated and checked together.'),sub('Fastening philosophy'),para('<b>Required finishing:</b> match-countersink the two lower hard-stop fasteners so their heads are flush with z27. Also use flat-head screws flush with the yoke underside for the two nut-adapter attachments at x = +/-16; put their nuts above the adapter. Ordinary projecting heads would foul the hard stops at CLEAR. Limit the four nut-flange fasteners to 2.5 mm projection below the adapter. Verify these actual fasteners before any powered move.'),para('The enclosure uses M3 through bolts and nuts. Use washers against printed plastic. The motor tower uses two continuous M3 threaded rods cut to about 270 mm. Cross bolts through the tower joints are offset 5.5 mm from the post center so they clear these tie rods. Tighten the top and bottom gradually while checking that the guide rods remain parallel.'),para('The exact screw lengths are joint-dependent. The setup fastener schedule gives purchase allowances and places that must be measured. Do not bottom an M3 screw in a motor: the specified motor has a maximum 4.5 mm threaded engagement. [S2]'),sub('Completion status'),para('<b>Release status: CONCEPT / prototype.</b> '+escape(check_lead)+' The reports cover digital geometry and sampled poses; they do not validate real plastic strength, support removal, alignment, backlash, available motor torque, optics or wiring.'),PageBreak()]
    s += [heading('4. Assemble the chassis'),sub('A. Floor and removable skins'),para('Join the four 190 x 170 mm base quadrants with eight M3 joint straps under the floor. The inner strap centers are 40 mm from the centerline; the outer centers are 100 mm. Fit the eight-millimeter feet so the four-millimeter straps and underside nuts clear the table. After the open-access mechanism and wiring checks, attach four long front/back panels, four side panels and four diagonal corner panels in phase 08 of the illustrated sequence. Their mitered flanges meet around the octagonal base.'),para('Keep the front service panels removable. The deck later screws through the upper wall flanges; do not glue it permanently. Leave at least one rear panel removable for the controller and drivers. Arrange the rear-cover interlock to open before hands can reach the mechanism.'),sub('B. Horizontal guides'),para('Bolt the two dual-rod endstands to the base at x = -160 and +160 mm. Both hold rods with centers at y = -62 and -94 mm, z = 50 mm. Slide four LM8UU bearings onto the two 320 mm rods, then capture each bearing with two identical clamp halves. Each bearing should slide freely before the shuttle is installed. The rods remain in front of the lift neck.'),para('Install the shuttle on the four bearing clamps using M3 through bolts. Its station centers are 110 mm apart. At position A the stations are x = 0 and +110 mm; at position B they are x = -110 and 0. Gently move the assembly over the entire stroke with the belt disconnected. Adjust alignment until it moves without binding.'),sub('C. Belt drive'),para('Mount the X motor at (-108, -138), the idler at (+108, -138), and set both pulley belt centers to z56. The 20-tooth GT2 pulleys have 216 mm center spacing. Buy at least 700 mm of open-ended 6 mm GT2 belt and trim it after routing. The two belt ends clamp to the near run; the opposite run passes freely behind the pulleys.'),para('The clamp blocks are intentionally asymmetric on the shuttle. Their local X centers are -4.5 and +27.5 mm. Fit the separate vertical caps with four M3 bolts per cap so the belt is gripped across its broad face. Confirm the belt cannot pull through before fitting a payload. Keep tension just high enough to remove slack; do not bend the printed endstands or shafts.'),para('At the closest modeled positions, the revised clamps have nominal 3.5 mm clearance to the neighboring motor/idler supports. Real bolt heads, wire exits, idler spacers and belt thickness must remain inside the checked envelopes.','SmallX'),PageBreak()]
    s += [heading('5. Assemble the lift'),sub('A. Rods and rear tower'),para('Install the two lower guide-rod feet at x = +/-34, y = 100. Fit the 220 mm rods from z6 to z226. Stack two 124 mm post sections on each side of the tower at x = +/-60. The posts start at z6 and end at z254; the six-millimeter motor cap rests on them, placing the motor mounting face at z260. Join the post seams with the side straps and continuous M3 tie rods.'),sub('B. Yoke and screw nut'),para('Put one LM8UU bearing in each split yoke bore. The bores are open through their full length so the bearings can be installed. Retain each with two snug cable ties or a measured clamp arrangement; do not crush the bearing shell. Slip the yoke onto the rods. Fit the separate T8 nut adapter to the yoke and install the brass nut with its barrel pointing up.'),para('The source nut has a 22 mm flange, four mounting holes on a 16 mm pitch circle, a 3.5 mm flange thickness and approximately a 10.2 mm barrel diameter. Confirm the supplied part. Select a <b>T8x2 single-start screw with 2 mm lead</b>; a common four-start T8x8 screw moves four times farther per revolution and does not match this plan. [S11-S12]'),sub('C. Axial support and coupling'),para('The lead screw envelope is z3 to z232: 229 mm overall after cutting, deburring and verifying its end support. At the bottom, an 8 x 16 x 8 mm collar occupies z3-11; a thrust bearing z11-16; the stationary plate z16-21; the opposite bearing z21-26; and the upper collar z26-34. Use the proper metal bearing races. The base has a 20 mm opening and the yoke an 18.6 mm relief for these parts. [S13,S15]'),para('At the top, a 608 bearing in the rod bridge provides radial support. Retain its outer race from below with two M3 bolts and approximately 12 mm OD washers at x = +/-16; do not clamp its inner race. The 20.6 mm top counterbore clears the coupling. The coupling spans z223-248; the motor shaft spans z236-260, giving 12 mm insertion, while the screw end at z232 gives 9 mm insertion and a 4 mm shaft-end gap. Verify the actual coupling before tightening. [S14]'),para('The thrust stack carries axial load; the flexible coupling transmits torque. Screw journals, collar grip, bearing fit and alignment are physical build checks. Do not force threaded screw crests into a bearing or substitute a larger collar without checking the relief.'),PageBreak()]
    s += [heading('6. Docking, guarding and parking'),sub('Tray installation'),para('Install the two 5 mm pickup dowels with 4 mm exposed above the pickup pad. A purchased smooth dowel may work better than a printed pin. Lower the figure tray onto its U dock and verify that the small side, front and rear tabs register it while leaving the central rear opening clear for the lift arm.'),para('The figure tray uses soft strap slots and an optional rear waist support. It does not assume a particular manufacturer foot-peg diameter. The carbonite tray has a 56.8 x 17.2 mm socket for the supplied block. Add thin felt shims if needed and use a nylon-tipped clamp screw gently; the sculpture should be retained without distortion.'),tab([['Position','Bridge bottom','Tray top','Purpose'],['CLEAR','z28','z75, supported by dock','Fork fully disengaged; X may move'],['DOCK','z43','z75','Tray handed between lift and dock'],['SHOW','z178','z210','Payload flush with stage']], [86,90,142,210]),para('The lower hard-stop blocks sit on the thrust plate at z21-27. CLEAR leaves 1 mm nominal bridge-to-stop clearance. Set the independent Z-clear switch from the actual release geometry, not from a timer. The default 15 mm release movement provides clearance below the tray locating rim and pins; verify it with a gauge before energizing X.'),sub('Clear operating guard'),para('Four printed corners and a lid frame hold 1.5 mm clear PETG sheet around the pit. Measure the assembled slot-to-slot distances, then cut the panels and lid to fit. The screen is intentionally removable for manual figure play, but automatic motion requires the guard and service cover to be secured and their interlocks closed. The decorative railings are scenery, not a hand barrier.'),sub('Powered-off display and service'),para('The 195 mm tall U-shaped parking prop rests on the base at z6. Its two narrow legs support the pickup pad underside at z201 while clearing the 30 mm lift neck. For an initial parked display, start with power off and both trays docked. Open the service access, manually wind the screw to SHOW while maintaining support, and fit the prop before releasing the load. Do not depend on holding current while opening an interlocked guard. Remove the prop before motion and mark it REMOVE BEFORE RUN.'),para('A low-lead screw is not assumed to be self-locking. STOP, an open guard or a power failure removes holding torque. Verify power-loss behavior with a dummy load; fit a positive catch or other restraint if it can descend. The parking prop is for a stationary display and service, not an automatic brake.'),PageBreak()]
    s += [heading('7. Assemble the revised scenery'),sub('A. Circular stage, collar and floor light backing'),
          para('Bench-assemble the four deck quadrants with eight underside straps at 70 and 145 mm from the centerlines. The clear mouth is 120 mm. Fit the two collar halves using four M3 mounts on radius 67 at 45, 135, 225 and 315 degrees; the collar rises 6 mm. Keep the tray-clearance surfaces free of paint and adhesive.'),
          para('<b>Deck installation access:</b> the closed rod, screw and tower openings cannot pass the assembled upper Z hardware. After the initial open-access alignment trial, disconnect power, remove both payload trays, lower and support the empty lift, and temporarily remove the Z motor/cap, flexible coupling and upper rod bridge. Lower the prepared deck over the bare rods, screw and tower posts onto the wall flanges. Refit the bridge, coupling and motor/cap, restore the shaft insertion depths and tie-rod nuts, then repeat manual full-travel and docking checks before powering motion.'),
          para('Three radial slot bands occupy radii 77-99, 105-129 and 135-159 mm. Their nominal slot width is 3.2 mm at 5-degree pitch, interrupted by solid mounting lands. Each diffuser quarter has a 1.2 mm backing seated in the 1.4 mm underside recess at z202. Its 6.2 mm-tall translucent keys rise into the floor slots; key width 2.6 mm leaves 0.3 mm per side inside each 3.2 mm slot. Total diffuser height is 7.4 mm, with key tops at z209.4, 0.6 mm below the stage. Align all keys before seating the backing and dry-fit gently. Retain it with small adhesive dots on the solid bands. The 24 pixel cups and open mixing standoffs extend from z192 to z202, with about 7 mm LED-to-diffuser space; use the final placements and lighting-layout CSV rather than assuming a uniform pattern near the rear lift hardware.'),
          sub('B. Pipe supports, console and removable hood'),
          para('The R2 deck already contains the four 8 mm support wire passages at (+/-175,+/-90) and the console passage at (-165,-35). Each 34 mm support flange has two M3 bolt holes at local (-7,-10) and (-7,+10) mm, where local +X points radially outward. The holes are therefore 7 mm inward from the pier center and 10 mm either side tangentially. The console bolts at (-175,-35) and (-155,-35). These are modeled openings; deburr and protect their edges before routing wires.'),
          para('Fit the one-piece hollow supports and their cantilever arms before bolting the hood onto them. Assemble the four hood quadrants into the 320 mm OD / 260 mm ID ring, with its bottom at z380 and skirt top at z422; decorative beads reach 322 mm diameter. Use the supplied underside seam straps and hardware schedule. Keep the hood joints bolted and the open-top wire trough accessible, with plugs that permit removal. Fit hanging housings and hoses only to fixed scenery. The two bridge halves sit at z422-428 on four 34 mm spacers. The static claw plate tops out at z432; its lowest point is z354. Check the 4.5 mm nominal gap above the 1.5 mm guard lid sheet. Remove the claw before lifting the lid. It never carries the payload.'),
          PageBreak(),heading('Rear stair and raised walkway'),sub('C. Stair-to-walkway joints and supports'),
          para('The 90 mm-wide stair begins at y125 on the z210 stage and climbs six 15 mm rises over six 20 mm goings. Its top meets the z300 walkway at y245. The 320 mm-wide walkway continues to y295. Join the two 160 mm walkway halves with their underside center strap, then connect the stair using the two stepped straps at x +/-30 (holes y238/252). Bolt the stair front to the deck at x +/-37, y135. Assemble the rear legs at x +/-138, y280: each has two 148 mm post sections above a 34 mm-square foot. Their table plane is z-8; the six-millimeter walkway deck sits at z294-300. Secure all joints before adding the thin triple rails, which reach z350. The step and walkway volumes are display scenery, not handles for carrying the model.'),
          para('Each rear leg uses one M3 threaded rod about 315 mm long, trimmed after a dry assembly. The lower nut, washer and rod end must fit wholly inside the 3.4 mm foot recess with full nut engagement and a flush/recessed rod end; no metal may project below the table plane. At the upper nut leave at least two thread pitches exposed. Use the hardware schedule and level all feet before tightening.'),
          para('The rear Z motor remains ahead of the stair at y100, top z298. Preserve access to its wiring, coupling and service cover. Lift the assembled model by the base; remove the detachable hood and delicate railings before transport. Check the complete placed-part envelope on the dimension sheet, including support-foot projections.','SmallX'),PageBreak(),
          heading('Lighting, paint and service access'),
          tab([['Lighting zone','Pixels','Purpose'],
               ['Radial floor grilles',str(LIGHT_COUNTS['floor_grille']),'Amber idle glow and deeper orange during lowering'],
               ['Hood downlights',str(LIGHT_COUNTS['hood_downlight']),'Restrained downward reveal light'],
               ['Rear stair risers',str(LIGHT_COUNTS['rear_stair_riser']),'One point source behind each broad riser diffuser'],
               ['Rear walkway fascia',str(LIGHT_COUNTS['balcony_fascia']),'Warm apertures along the raised edge'],
               ['Background wash',str(LIGHT_COUNTS['background_wash']),'Dim blue light aimed behind the chamber'],
               ['Total actual / wiring allowance',f'{PIXELS} / {PIXEL_RESERVE}','Separate 5 V branch; brightness limited in future firmware']], [164,70,294]),
          para('Cut strip only at its marked boundaries. Use nominal 10 mm bare strip and verify solder joints, insulation and bend space in a real pocket. The hood downlight pockets are 20.6 x 11.4 x 6 mm with 7.5 mm through-windows. Small floor and hood segments need flexible soldered leads; do not force strip sideways around a ring. Confirm polarity at every segment. [S6,S9-S10]'),
          para('Feed floor, hood, stair/walkway and blue wash from separate fixed power branches. The data line can continue through those zones with a common ground. Run the hood harness through a hollow support and the open-top hood channel. Add keyed connectors for removable deck/hood sections and strain relief at every feedthrough. Keep the stair wiring away from the rear motor and all cables outside the complete motion envelope.'),
          sub('Print and light one quadrant first'),
          para('Many grille slots are illuminated by relatively few point LEDs. Diffuser material, frosting and distance determine whether the glow looks continuous. Optical uniformity has not been tested. Check one complete floor quadrant and one wide riser diffuser for bright spots and light leaks before completing the set. The two blue washes are an installation allowance: choose their fixed location after a sightline and clearance check.'),
          sub('Film-informed finish'),
          para('Use dark charcoal or black for the main structure, with muted steel on worn edges and a metallic gray carbonite slab. Keep the broad inner pit collar dark. Let amber/orange light define the floor slots, risers and walkway apertures; add a restrained cool blue background. [V1-V4] Keep the inside of light cups pale for reflection and mask unintended seams with matte black. Avoid paint on sliding fits, screw seats and wire passages.'),
          para('The address map and routing plan are in electronics/lighting-layout-R2.csv and lighting-routing-R2.txt. They describe 43 installed pixels within a 48-pixel supply allowance; no animation firmware, powered claw, smoke generator or sound system is supplied.','SmallX'),PageBreak()]
    s += [heading('8. Electronics and power'),para('Use an Arduino UNO R4 Minima, two socketed Pololu DRV8825 drivers, two matching NEMA17 motors and a separate five-volt LED regulator. The UNO is a 5 V logic board and supports the planned 12 V supply at VIN/barrel. Its board supply must not carry the motor or LED loads. [S1-S5]'),tab([['Branch','Design provision'],['Main input','External regulated 12 V DC, 5 A adapter; master switch; preliminary 4 A fuse'],['Controller','12 V to UNO VIN/barrel; USB remains a programming/service interface'],['Motor rail','12 V through latching hardware STOP to both driver VMOT pins'],['LED rail','Separate Pololu D36V50F5 5 V buck; verify at least 4 A continuous capacity in enclosure'],['Local suppression','100 uF / 25 V at each driver; 1000 uF / 10 V at LED input; 330 ohm data resistor'],['Ground','Common DC ground; keep high-current returns out of signal-only wiring'],['Board space','Two 110 x 72 x 50 mm envelopes around 108 x 70 mm slotted trays']], [140,388]),para('At the conservative 60 mA per full-white RGB pixel allowance, 43 pixels require 2.58 A at 5 V; the 48-pixel wiring budget is 2.88 A. The future brightness cap is 80/255, but wire and supply selection must still tolerate the full planning load. The approximately 43.4 W total supply allowance is calculated, not measured. Verify current, driver temperature and regulator temperature after assembly. [S9]'),sub('Driver setup'),para('Start around a 0.70 A phase-current limit and verify the exact module method before adjusting VREF. The genuine Pololu DRV8825 current-limit relationship is device-specific; do not transfer the setting blindly to an unidentified carrier. Use the 1/8 microstep configuration from the driver documentation and never disconnect a motor while its driver is powered. [S4,S7-S8]'),para('The cited motor has 200 full steps/revolution, a 31 mm square M3 mounting pattern, a 42.3 mm body and a 5 mm shaft. Its nominal holding torque at rated current is not the torque guaranteed at this lower starting current or while moving. [S1-S2]'),sub('Electronics mounting'),para('Use compact individual driver sockets on a small protoboard, insulated standoffs and secure terminal blocks. The exact populated board and cable-bend envelope must be checked inside the bays. Keep connectors, heatsinks and wires away from the shuttle, screw and belt. Add cable strain relief and a labeled external power socket; keep mains wiring outside. The sculpted console is decorative. Match-drill a removable fascia for the actual START, HOME/ACK, STOP and DC connector bodies after checking their data sheets and wire clearance.'),PageBreak()]
    s += [heading('9. Wiring and hardware interlocks')]
    pinrows=list(csv.DictReader((ROOT/'electronics/pin-map.csv').open()))
    s += [tab([['UNO pin','Signal','Connection / mode']]+[[r['pin'],r['signal'],r['connection']] for r in pinrows],[45,124,359],small=True),Spacer(1,9),para('The complete wire-by-wire rationale and vector overview are in electronics/. All signal names above are proposed assignments for the future controller. No firmware is supplied.'),PageBreak()]
    s += [heading('10. Motion permission and faults'),sub('Independent shuttle permission'),para('Put a separate normally open Z-clear switch in series between D7 and the X driver active-low ENABLE pin. A 10 kohm pull-up at the driver holds it disabled when that contact is open. Only when the pickup is physically below the dock does the switch close, permitting the controller to enable X. This is separate from the NC lower travel switch.'),sub('Guard loop'),para('Wire the secured pit-guard and rear-cover contacts in series from UNO 5 V to both drivers RESET and SLEEP inputs. A 1 kohm pull-down at the driver end forces the node low if a contact or wire opens. A2 reads this GUARDED_5V node as a plain INPUT. HIGH means the contacts are secured; LOW inhibits both drivers. Evaluate driver FAULT inputs only when their supply and guard state are valid.'),sub('STOP and recovery'),para('The latching STOP opens the motor-positive branch while leaving the controller and lights powered. Its auxiliary contact tells the controller that motion was interrupted. Any STOP, guard opening, driver fault, unexpected limit or travel timeout latches a fault. Clearing a fault must not automatically resume movement. Inspect the mechanism, acknowledge deliberately, then rehome.'),tab([['State','Allowed action / required proof'],['BOOT_LOCKED','No motion at power-on. Verify controls, guard and driver state.'],['HOME_Z','Deliberate homing downward with timeout; prove release and reapproach of the NC switch.'],['HOME_X','Only while physical Z-clear permission is closed. Find one index and verify switch transitions.'],['READY_HAN','Figure at SHOW, other tray docked; await START.'],['LOWER_AND_DOCK','Z only: SHOW to DOCK, tray rests on shuttle.'],['PICKUP_CLEAR','Z only: DOCK to CLEAR; verify independent permission contact.'],['INDEX_CARBONITE','X only: 110 mm shift; verify destination switch.'],['REVEAL','Z only: pick up tray and rise to SHOW.'],['FROZEN_DISPLAY','Hold until deliberate reset, or use the stationary parking procedure.'],['FAULT','Latched stop; inspect and home before any new cycle.']], [140,388]),para('A single microswitch loop is a practical hobby interlock, not a redundant certified machine-safety system. Treat this as an adult-built animated model with small parts and pinch points. Manual play and automatic operation require different access states.','SmallX'),PageBreak()]
    s += [heading('11. Controller implementation contract'),para('This package defines the automation so the hardware can be built and later programmed without changing the mechanical idea. It does not contain an Arduino sketch. The eventual firmware must use a nonblocking state machine and enforce one-axis-at-a-time motion.'),tab([['Calculation','R2 value'],['Z steps/mm','200 steps/rev x 8 microsteps / 2 mm lead = 800 microsteps/mm'],['Z dock-to-show','135 mm = 108,000 microsteps'],['Z release movement','15 mm = 12,000 microsteps'],['Z clear-to-show','150 mm = 120,000 microsteps'],['X steps/mm','200 x 8 / (20 teeth x 2 mm) = 40 microsteps/mm'],['X index','110 mm = 4,400 microsteps']], [220,308]),para('Use signed 32-bit or wider position counters. These command counts do not prove that motion happened: end switches, timing limits and mechanical observation are still required. Confirm direction and calibrated travel on the assembled machine, then save configuration values intentionally.'),sub('Commissioning speeds and show timing'),para('For initial tests, start around 1-2 mm/s Z and 3-5 mm/s X with low acceleration. A later show-speed target could be 5-8 mm/s Z and 10-15 mm/s X after repeated successful loaded cycles. These are proposed starting ranges, not tested motor performance. Ramp the lights before lowering, keep a short dark/amber interval during the hidden swap, and reveal the frozen block with a brief overhead cue.'),sub('Implementation requirements'),para('Debounce controls; detect impossible simultaneous limits; use maximum travel and elapsed-time limits; require a new button edge after any interruption; prove that NC switches change state rather than trusting a static open input; do not move X while the lift is engaged. Guard opening and STOP must halt motion even if the animation code is busy. Use a timer-driven stepping implementation whose pulse generation is not disrupted by addressable LED updates.'),sub('Force estimate and limits'),para('The design allowance is 0.35 kg total moving mass. Its weight is about 3.43 N. With a 2 mm lead and an assumed 30% screw efficiency, ideal lift torque is about 0.0036 N m; a fivefold allowance gives about 0.018 N m. This is only a preliminary sizing calculation. It omits misalignment, bearing preload, breakaway friction, acceleration, printed compliance and coupling losses. The 100 mm cantilever produces about 0.34 N m of static pitch moment at that load. Physical stiffness and motor tests remain necessary.'),PageBreak()]
    s += [heading('12. Commissioning and acceptance'),tab([['Stage','Required result'],['1. Measure and dry-fit','Actual figure, carbonite block, rods, bearings, nut, collars, coupling and LED strip match the intended interfaces.'],['2. Unpowered X motion','Shuttle completes its full 110 mm stroke without a catch, belt slip or rubbing wires.'],['3. Unpowered Z motion','Turn the screw manually from CLEAR through DOCK to SHOW; trays register and release consistently.'],['4. Dock clearance','Confirm pins, underside rim and fork are entirely clear before the independent Z-clear switch permits X.'],['5. Electrical checks','Verify polarity, common ground, fused branches, voltage rails and driver current limit with motors initially disabled.'],['6. Input failure checks','Open each NC limit wire and each guard contact; controller treats it as unsafe/unknown, never a valid automatic continuation.'],['7. First powered motion','One empty axis at a time, low speed, hand clear, STOP immediately available. Establish real homing coordinates.'],['8. No-figure exchange','Run both empty trays repeatedly; check all transitions and return sequence.'],['9. Dummy-load exchange','Use a securely retained dummy load up to the intended moving mass. Monitor stalls, wobble, temperature and drift.'],['10. Power-loss behavior','At multiple Z heights, verify that loss of torque cannot produce an uncontrolled harmful descent; add restraint if needed.'],['11. Full guarded show','With actual figure and block secured, complete at least 25 consecutive cycles before routine display use.'],['12. Recheck after finishing','Paint, new filament, changed wiring or new hardware requires the affected fit and motion checks again.']], [136,392]),para('The suggested 25 cycles are a practical acceptance exercise, not a durability certification. Record the actual payload mass, current setting, speed, acceleration and any faults. Keep the first successful configuration with the project source.','SmallX'),sub('If something fails'),para('Binding is a mechanical problem to correct before increasing current. A missed step invalidates the assumed position; stop and home. A tray that rocks or catches needs a local fit correction. A driver that overheats needs lower current, better airflow or a more suitable driver. Never mask a failed interlock or increase travel limits to push through a collision.'),PageBreak()]
    geometry_result=(f'{PART_COUNT} distinct parts passed the exported analytic/STL/STEP checks.' if GEOMETRY_OK else 'Current R2 geometry PASS is not recorded for every listed part; inspect the verification folder.')
    motion_result=('Current-source sampled-pose and assembled printed-part checks passed.' if MOTION_OK else 'Current-source motion/assembly PASS is not recorded; inspect and rerun the supplied check before proceeding.')
    interface_result=(f'{SCENIC_INTERFACES.get("shank_probe_count",0)} nominal M3 shank paths through the assembled model passed. Pit-to-tray and claw-to-lid clearances also passed.' if SCENIC_INTERFACES_OK else 'Current-source scenic interface PASS is not recorded; inspect and rerun the supplied check before proceeding.')
    s += [heading('13. Verification and open items'),
          tab([['Check','Recorded scope and limits'],
               ['Geometry release',geometry_result],
               ['STL / STEP report scope','Closed triangle meshes, finite coordinates, winding/topology, positive-volume analytic bodies, reopened STEP bounds and volume. Read the per-part reports for their actual result.'],
               ['Mechanism and scenery',motion_result+' Discrete poses are samples, not a continuous swept-volume proof.'],
               ['Scenic mounts and access',interface_result+' These checks do not validate bolt-head access or actual printed fits.'],
               ['Hardware envelopes','Motors, rods, screw, coupling, pulley/belt and bearing envelopes are modeled where listed. Most actual screw heads, wire exits and manufacturing tolerances remain to verify.'],
               ['Print envelope',f'Largest exported bounding-box side: {fmt(LARGEST)} mm. Actual orientations, brims, supports and printer exclusions still require slicing.'],
               ['Placed assembly envelope',f'{fmt(ASSEMBLY_SIZE[0])} x {fmt(ASSEMBLY_SIZE[1])} x {fmt(ASSEMBLY_SIZE[2])} mm from installed printed parts; excludes loose coupons and unmodeled external wiring.'],
               ['Not performed','Physical prints; actual toy fit; real assembly; firmware build; powered motion; optical or thermal measurements; endurance testing; child-product compliance testing.']], [146,382]),
          sub('Critical measurements still needed'),
          para('Measure the exact Han and any alternate carbonite accessory; bearings and rods; nut and coupling; idler bolt and pulley hub; collar-to-screw journal grip; switches and lever travel; populated electronics and cable bends; actual LED strip and solder joints; printer, nozzle, filament and plate. These can change local fits or mounts, so R2 remains a prototype.'),
          sub('Useful next print order'),
          para('<b>First:</b> coupons, one tray and the carbonite block. <b>Second:</b> lower rod feet, bearing clamps, yoke, nut adapter and shuttle. <b>Third:</b> floor, motor supports and enclosure skins. <b>Fourth:</b> one lit deck quadrant and one stair-riser sample. <b>Last:</b> remaining deck, diffusers, rear supports, rails, hood and scenery.'),
          sub('Source editing'),
          para('Use CadQuery 2.7 and the included exporter. model.py and scenery_source.py contain the parametric feature construction; parameters.json records the release dimensions and is not a stand-alone graphical configurator. Regenerate geometry, verification, previews and documentation together after a dimensional change. Source coordinates are millimeters; +Y is rear, +Z is up, and (0,0) is the pit center. Purchased hardware envelopes are assembly references, not printable parts.'),PageBreak()]
    s += [heading('14. Reference sources'),para('Official film/set photographs and manufacturer documentation were checked on 26 November 2026. V-labels identify movie evidence; S-labels identify engineering sources. All reduced model dimensions, lamp counts and packaging decisions are project choices. The electrical source register is electronics/sources.csv.','SmallX')]
    s += [sub('Film and photographed set evidence')]
    for sid,title,url,img_url in CINEMA_SOURCES:
        source_text=f'<b>{sid}.</b> {escape(title)}<br/>{escape(url)}'
        if img_url:
            source_text+='<br/>Image inspected: '+escape(img_url)
        s += [KeepTogether([para(source_text,'SourceX')])]
    s += [para('V1-V3 support the geometry and finish observations on the movie-study page. V4 independently describes the orange/blue lighting and the overhead claw action. These are visual references, not dimensioned manufacturing drawings.','SmallX'),sub('Hardware and electronics documentation')]
    refs=list(csv.DictReader((ROOT/'electronics/sources.csv').open()))
    for r in refs:
        vals=list(r.values());sid=r.get('id',r.get('source_id',vals[0] if vals else ''))
        if not sid.startswith('S'):
            continue
        title=r.get('title',r.get('name',vals[1] if len(vals)>1 else 'Source'))
        url=r.get('url',next((v for v in vals if str(v).startswith('http')),''))
        s += [KeepTogether([para(f'<b>{escape(sid)}.</b> {escape(title)}<br/>{escape(url)}','SourceX')])]
    s += [KeepTogether([para('<b>S17.</b> Bambu Lab H2S official product announcement: published build volume 340 x 320 x 340 mm.<br/>https://blog.bambulab.com/h2s-the-ultimate-single-nozzle-3d-printer-now-bigger-than-ever/','SourceX')])]
    if include_printable_appendix:
        s += [PageBreak(),heading('Appendix / Printable parts'),para('Quantities include fit coupons, optional fittings and scenery. Print only the fittings used in your build. Dimensions are measured CAD bounding boxes; orientation and detailed notes are in parts.csv.','SmallX')]
        pr=[['STL name (extension omitted)','Qty','Bounds, mm','Material']]
        for r in PARTS:
            dims=' x '.join(f'{v:.1f}'.rstrip('0').rstrip('.') for v in r['bounds_mm'])
            pr.append([r['name'],r['qty'],dims,r['material']])
        s += [tab(pr,[246,28,126,128],small=True)]
    SimpleDocTemplate(str(output_path or OUT/'Carbon-Freezing-Chamber-Build-Plan-R2.pdf'),pagesize=(612,792),rightMargin=42,leftMargin=42,topMargin=40,bottomMargin=48,title='Carbon-freezing chamber - CFC-375 R2 build plan',author='Prepared for Mike Parks').build(s,onFirstPage=footer,onLaterPages=footer)

def line(c,x1,y1,x2,y2,color=INK,w=.7):c.setStrokeColor(color);c.setLineWidth(w);c.line(x1,y1,x2,y2)
def label(c,x,y,t,size=8,color=INK):c.setFont('CFCSans',size);c.setFillColor(color);c.drawString(x,y,str(t))
def dim(c,x1,y1,x2,y2,t):
    line(c,x1,y1,x2,y2,AMBER)
    if abs(y2-y1)<.1:
        for x in [x1,x2]:line(c,x,y1-4,x,y1+4,AMBER)
        c.setFont('CFCSans',8);c.setFillColor(AMBER);c.drawCentredString((x1+x2)/2,y1+5,t)
    else:
        for y in [y1,y2]:line(c,x1-4,y,x1+4,y,AMBER)
        c.saveState();c.translate(x1-6,(y1+y2)/2);c.rotate(90);c.setFont('CFCSans',8);c.setFillColor(AMBER);c.drawCentredString(0,0,t);c.restoreState()
def title_sheet(c,no,title):
    c.setFillColor(INK);c.rect(0,744,612,48,fill=1,stroke=0);c.setFillColor(colors.white);c.setFont('CFCSans-Bold',16);c.drawString(30,763,title)
    label(c,30,727,'CFC-375 / R2 / mm / COORDINATE REFERENCE / DO NOT SCALE DRAWING',8)
    label(c,30,24,f'Design/inspection reference - prototype status - 26 Nov 2026 | Sheet {no}',8,MUTED)
def poly(c,pts,fill=LIGHT,stroke=INK):
    p=c.beginPath();p.moveTo(*pts[0]);
    for a in pts[1:]:p.lineTo(*a)
    p.close();c.setFillColor(fill);c.setStrokeColor(stroke);c.setLineWidth(.7);c.drawPath(p,fill=1,stroke=1)

def draw_scene_plan(c):
    title_sheet(c,1,'01 / Circular stage and rear walkway plan')
    sc=.78;ox=306;oy=404
    def xy(x,y):return ox+x*sc,oy+y*sc
    def rect(x,y,w,h,fill=LIGHT):
        c.setFillColor(fill);c.setStrokeColor(INK);c.setLineWidth(.55)
        c.rect(ox+x*sc,oy+y*sc,w*sc,h*sc,fill=1,stroke=1)
    # The structural deck remains clipped at its corners. The central face is circular.
    w=P['deck_width']/2;d=P['deck_depth']/2;cut=P['deck_corner_cut']
    pp=[(-w,-d+cut),(-w+cut,-d),(w-cut,-d),(w,-d+cut),(w,d-cut),(w-cut,d),(-w+cut,d),(-w,d-cut)]
    poly(c,[xy(x,y) for x,y in pp])
    for r0,r1 in P['floor_grille_bands']:
        for a in range(5,360,5):
            if a%90==0:continue
            t=math.radians(a)
            line(c,*xy(r0*math.cos(t),r0*math.sin(t)),*xy(r1*math.cos(t),r1*math.sin(t)),AMBER,P['floor_grille_slot_width']*sc)
    c.setFillColor(INK);c.circle(ox,oy,P['pit_collar_outer_diameter']/2*sc,fill=1,stroke=0)
    c.setFillColor(colors.white);c.circle(ox,oy,PIT_DIAMETER/2*sc,fill=1,stroke=0)
    c.setFillColor(INK);c.setFont('CFCSans-Bold',9);c.drawCentredString(ox,oy+3,f'{fmt(PIT_DIAMETER)} DIA')
    c.setFont('CFCSans',7);c.drawCentredString(ox,oy-9,'CLEAR MOUTH')
    # Above-deck silhouette and actual support/console penetrations.
    c.setDash(5,3);c.setStrokeColor(MUTED);c.setLineWidth(.9)
    c.circle(ox,oy,P['hood_outer_diameter']/2*sc,fill=0,stroke=1);c.setDash()
    for x,y in P['canopy_support_centers']:
        c.setFillColor(MUTED);c.circle(*xy(x,y),17*sc,fill=1,stroke=0)
        c.setFillColor(colors.white);c.circle(*xy(x,y),4*sc,fill=1,stroke=0)
        a=math.atan2(y,x)
        for tangential in [-10,10]:
            bx=x-7*math.cos(a)-tangential*math.sin(a)
            by=y-7*math.sin(a)+tangential*math.cos(a)
            c.circle(*xy(bx,by),1.7*sc,fill=1,stroke=0)
    for x in [-68,68]:
        for y in [-63,63]:
            rect(x-4,y-4,8,8,colors.HexColor('#8ba1ae'))
    for x in [-175,-155]:
        c.setFillColor(INK);c.circle(*xy(x,-35),1.7*sc,fill=1,stroke=0)
    c.setFillColor(colors.white);c.circle(*xy(-165,-35),4*sc,fill=1,stroke=1)
    # Retained model motor envelope is ahead of the rear stair; it is not film hardware.
    rect(-21.15,78.85,42.3,42.3,colors.HexColor('#a6afb5'))
    sw=P['rear_stair_width'];sy=P['rear_stair_start_y'];going=P['rear_stair_going']
    for i in range(P['rear_stair_rises']):
        rect(-sw/2,sy+i*going,sw,going,colors.HexColor('#d1b18b'))
    bw=P['balcony_width'];bd=P['balcony_depth'];by=P['balcony_center_y']
    rect(-bw/2,by-bd/2,bw,bd,colors.HexColor('#aebdc7'))
    # Show projected rear foot extents from exported geometry, not an assumed footprint.
    for part in PARTS:
        if 'foot' not in part['name']:
            continue
        for b in part.get('world_bounds_mm',[]):
            if b[0][1]>P['deck_depth']/2:
                c.setDash(2,2);c.setStrokeColor(MUTED)
                c.rect(ox+b[0][0]*sc,oy+b[0][1]*sc,(b[1][0]-b[0][0])*sc,(b[1][1]-b[0][1])*sc,fill=0,stroke=1)
                c.setDash()
    mn,mx=ASSEMBLY_BOUNDS
    dim(c,ox+mn[0]*sc,676,ox+mx[0]*sc,676,f'{fmt(ASSEMBLY_SIZE[0])} overall placed width')
    dim(c,103,oy+mn[1]*sc,103,oy+mx[1]*sc,f'{fmt(ASSEMBLY_SIZE[1])} overall depth incl. feet')
    dim(c,ox-45*sc,oy+sy*sc-13,ox+45*sc,oy+sy*sc-13,'90 stair')
    c.setFont('CFCSans-Bold',8);c.setFillColor(INK);c.drawCentredString(ox,oy+(by+3)*sc,'RAISED REAR WALKWAY / z300')
    label(c,ox-18,oy-192*sc,'FRONT (-Y)',8)
    notes=[
      f"Deck {fmt(P['deck_width'])} x {fmt(P['deck_depth'])}; corners clipped {fmt(P['deck_corner_cut'])}; surface z{fmt(DECK_Z)}.",
      f"Circular collar OD{fmt(P['pit_collar_outer_diameter'])} / ID{fmt(PIT_DIAMETER)}; top z{fmt(DECK_Z+P['pit_collar_height'])}.",
      'Grille bands r77-99 / 105-129 / 135-159; nominal 3.2 mm slots, 5-degree pitch.',
      'Dashed circle: OD320 hood above. Gray squares: clear-guard corner datums.',
      'Pipe supports (+/-175,+/-90); console wire port (-165,-35); all ports diameter 8.',
      'Rear stair y125..245; walkway x +/-160, y245..295; actual feet may project.',
      'Nominal grille pattern is diagrammatic; detailed solid lands and all holes follow CAD.',
    ]
    for i,t in enumerate(notes):label(c,42,206-i*17,t,9)


def draw_scene_elevation(c):
    title_sheet(c,2,'02 / Stage, rear stair and canopy elevation')
    sc=.98;ox=217;oy=126
    def pt(y,z):return ox+y*sc,oy+z*sc
    def rect(y,z,w,h,col=LIGHT):
        c.setFillColor(col);c.setStrokeColor(INK);c.setLineWidth(.6)
        c.rect(ox+y*sc,oy+z*sc,w*sc,h*sc,fill=1,stroke=1)
    # Side profile; small hardware is intentionally omitted from this scenic sheet.
    rect(-170,0,340,202,colors.HexColor('#edf1f3'))
    rect(-180,202,120,8);rect(60,202,120,8)
    rect(-74,210,14,6,INK);rect(60,210,14,6,INK)
    # Clear operating guard, including its lid frame.
    c.setDash(3,3);c.setStrokeColor(colors.HexColor('#5c859c'))
    c.rect(*pt(-70,210),140*sc,139.5*sc,fill=0,stroke=1);c.setDash()
    # Pipe pairs coincide in this projection. Hood arms and service covers follow CAD.
    for y in [-90,90]:rect(y-8,210,16,170,MUTED)
    rect(-160,P['hood_bottom_z'],320,P['hood_top_z']-P['hood_bottom_z'],colors.HexColor('#aab7bf'))
    # Uppermost placed-part datum is dynamically derived; optional equipment is not assumed.
    for i in range(P['rear_stair_rises']):
        y=P['rear_stair_start_y']+i*P['rear_stair_going']
        z=DECK_Z+(i+1)*P['rear_stair_rise']
        rect(y,z-4,P['rear_stair_going'],4,colors.HexColor('#d1b18b'))
        line(c,*pt(y,z-P['rear_stair_rise']),*pt(y,z),AMBER,1.8)
    rect(P['balcony_center_y']-P['balcony_depth']/2,P['balcony_top_z']-6,P['balcony_depth'],6,colors.HexColor('#aebdc7'))
    # Use exact exported bounds for rear support legs and feet when available.
    for part in PARTS:
        if not any(t in part['name'] for t in ['balcony_leg','balcony_support','balcony_foot','rear_support','rear_foot','rear_leg']):
            continue
        for b in part.get('world_bounds_mm',[]):
            if b[0][1]>P['deck_depth']/2:
                rect(b[0][1],b[0][2],b[1][1]-b[0][1],b[1][2]-b[0][2],colors.HexColor('#ccd4d9'))
    # Exact installed bounds identify the optional claw; outline is an envelope, not a profile.
    for part in PARTS:
        if 'retracted_claw_static' in part['name']:
            for b in part.get('world_bounds_mm',[]):
                c.setDash(2,2);c.setStrokeColor(AMBER);c.setLineWidth(.8)
                c.rect(*pt(b[0][1],b[0][2]),(b[1][1]-b[0][1])*sc,(b[1][2]-b[0][2])*sc,fill=0,stroke=1)
                c.setDash()
    rect(78.85,260,42.3,38,INK)
    line(c,*pt(-190,FOOT_Z),*pt(ASSEMBLY_BOUNDS[1][1]+ 8,FOOT_Z),MUTED,.8)
    dim(c,24,oy+FOOT_Z*sc,24,oy+ASSEMBLY_BOUNDS[1][2]*sc,f'{fmt(ASSEMBLY_SIZE[2])} installed height')
    # Right-side datum labels are kept separate from the object outline.
    for z,t in [(210,'Stage z210'),(300,'Walkway z300'),(349.5,'Lid sheet z349.5'),(380,'Hood bottom z380'),(422,'Hood skirt z422')]:
        xx,yy=pt(165,z)
        line(c,xx,yy,535,yy,colors.HexColor('#9facb5'),.45)
        label(c,538,yy-2,t,6.7)
    label(c,48,650,'Side coordinate profile: front (-Y) at left; rear (+Y) at right.',9)
    label(c,48,632,'Scenic hood, stairs and guard shown schematically; final STL/STEP geometry controls.',8)
    label(c,48,611,f"Hood OD{fmt(P['hood_outer_diameter'])}, ID{fmt(P['hood_inner_diameter'])}, skirt z{fmt(P['hood_bottom_z'])}..{fmt(P['hood_top_z'])}.",9)
    label(c,48,593,'Rear stair: 6 x 15 rise, 20 going, 90 width; y125..245; stage-to-walkway rise 90.',9)
    label(c,48,575,'Z motor top z298 at y100; maintain access ahead of the stair. Hood support is stationary.',8.7)
    label(c,44,80,f'Table plane z{fmt(FOOT_Z)}; clear stage-to-table height {fmt(DECK_Z-FOOT_Z)} mm. Allow service and cable space.',8.7)
    label(c,44,63,'Dotted amber box: static claw envelope. Its bottom z354 clears the lid sheet by 4.5 mm nominal.',8.5)
    label(c,44,46,'Remove claw before lifting the lid. The under-floor lift/shuttle performs the reveal.',8.5)


def make_drawings():
    c=canvas.Canvas(str(OUT/'Carbon-Freezing-Chamber-Dimensioned-Reference-R2.pdf'),pagesize=(612,792))
    c.setTitle('CFC-375 R2 dimensioned reference sheets')
    draw_scene_plan(c)
    c.showPage();draw_scene_elevation(c)
    c.showPage();title_sheet(c,3,'03 / Lift section and hidden exchange')
    ox=240;oy=100;s=1.45
    def rect(x,y,w,h,col=LIGHT):c.setFillColor(col);c.setStrokeColor(INK);c.rect(ox+x*s,oy+y*s,w*s,h*s,fill=1,stroke=1)
    rect(-95,0,190,6)
    rect(-100,202,40,8);rect(60,202,40,8)
    rect(-74,210,14,6,INK);rect(60,210,14,6,INK)
    rect(-42,70,84,5,AMBER);rect(-28,75,56,112,colors.HexColor('#bac3c9'))
    rect(-27,51,54,4,MUTED);rect(-15,38,30,13,MUTED);rect(-15,28,30,10,MUTED)
    # Rear tower shown offset to the right in a diagrammatic section.
    rect(66,6,8,220,colors.HexColor('#b1bbc2'));rect(92,3,4,229,colors.HexColor('#8d9ba3'))
    rect(86,223,16,25,MUTED);rect(78,260,32,38,INK)
    dim(c,74,oy+75*s,74,oy+210*s,'135 lift travel')
    dim(c,96,oy+28*s,96,oy+43*s,'15 release')
    for z,t in [(28,'CLEAR: bridge bottom 28'),(43,'DOCK: bridge bottom 43'),(75,'Dock tray top 75'),(187,'Payload top 187; 15 clear'),(202,'Deck underside 202'),(210,'SHOW tray top 210'),(232,'Screw top 232'),(260,'Motor face 260'),(298,'Motor body top 298')]:
        yy=oy+z*s;line(c,ox+115*s,yy,550,yy,colors.HexColor('#aeb9c0'),.4);label(c,416,yy+3,t,7)
    label(c,42,669,'Kinematic section; rear hardware offset for clarity. Dimensions control the coordinate stack.',8)
    label(c,42,650,'Guide rods: diameter 8 x 220, z6..226, x +/-34 at y100.',9)
    label(c,42,634,'Screw: T8x2, single start, 229 envelope; physical end fits to verify.',9)
    label(c,42,618,'Both payloads stay upright. Shuttle only moves when pickup is below both docks.',9)
    label(c,42,65,'All moving positions are design coordinates. Switch trip positions require physical calibration.',8)
    c.showPage();title_sheet(c,4,'04 / Tray, pickup and docking interfaces')
    x0,y0,sc=170,533,2.5
    c.setFillColor(LIGHT);c.rect(x0-42*sc,y0-37*sc,84*sc,74*sc,fill=1,stroke=1)
    c.setDash(3,3);c.rect(x0-31.6*sc,y0-29.1*sc,63.2*sc,58.2*sc,fill=0,stroke=1);c.setDash()
    for x in [-15,15]:c.circle(x0+x*sc,y0,2.75*sc,fill=0,stroke=1)
    dim(c,x0-42*sc,y0+45*sc,x0+42*sc,y0+45*sc,'84 tray width')
    dim(c,x0-49*sc,y0-37*sc,x0-49*sc,y0+37*sc,'74 tray depth')
    label(c,333,620,'Tray top plate: 5 mm',10);label(c,333,602,'Underside locating rim: 3 mm',10)
    label(c,333,584,'Rim outside: 63.2 x 58.2',10);label(c,333,566,'Rim inside: 55.4 x 47.4',10)
    label(c,333,548,'Pickup pad: 54 x 46',10);label(c,333,530,'Two pin holes: diameter 5.5',10)
    label(c,333,512,'Pin centers (-15, 0), (+15, 0)',10);label(c,333,494,'Pin hole depth 4.4 from bottom',10)
    label(c,333,476,'5 mm dowels protrude 4',10)
    # U pocket plan, derived directly from current feature rectangles.
    x0=170;y0=270;s=2
    for x,y,w,h in [(-46,-42,14,84),(32,-42,14,84),(-46,-42,92,12)]:
        c.setFillColor(LIGHT);c.rect(x0+x*s,y0+y*s,w*s,h*s,fill=1,stroke=1)
    dim(c,x0-32*s,y0+52*s,x0+32*s,y0+52*s,'64 open width')
    label(c,95,405,'OPEN TO REAR (+Y)',10,AMBER)
    label(c,333,337,'U ledge plane: z70',10);label(c,333,319,'Side stops: x +/-42.6, inner face',9)
    label(c,333,301,'Front stop: y-37.6, inner face',9);label(c,333,283,'Rear tabs: y+37.6, inner face',9)
    label(c,333,265,'Side ledges: 14 wide',10);label(c,333,247,'Rim/pocket clearance: 0.4 per side',9)
    label(c,333,229,'Lift neck: 30 wide, passes open rear',9)
    label(c,42,105,'Required fit: free engagement with controlled registration; finish only local mating surfaces.',9)
    label(c,42,87,'Carbonite socket: 56.8 x 17.2; slab: 56 x 16 x 112. Strap the actual figure.',9)
    c.showPage();title_sheet(c,5,'05 / Hardware coordinates and fastener details')
    data=[['Feature','World coordinate / interface'],['X guide rods','x -160..160; y -62, -94; z50; diameter 8'],['X motor / idler','(-108, -138) / (+108, -138); belt center z56'],['Belt clamps, relative to shuttle','x -4.5, +27.5; front face y -130.9'],['Shuttle A / B origin','x +55 / -55; payload station pitch 110'],['Z guide rods','x -34, +34; y100; z6..226'],['Z motor face','(0, 100, 260); 31 mm square M3 pattern'],['Tower posts / tie rods','x +/-60, y100; posts to z254; M3 rods ~270'],['Tower horizontal bolts','Post center X + 5.5; world z118, 142, 220'],['Nut adapter','40 x 30 x 6; 4 x 3.4 on PCD16; center bore 11'],['Adapter to yoke','Two M3 through holes x +/-16, y100'],['Lower collar / thrust / plate','z3..11 / 11..16 / 16..21'],['Upper thrust / collar','z21..26 / 26..34'],['Radial 608 bearing','OD22, ID8, width7; z214..221'],['Coupler / motor shaft','Coupler 223..248; shaft 236..260'],['Coupler relief in top bridge','Diameter 20.6; z222.8..226'],['Lower hard stops','Centers x +/-14, y100; z21..27'],['Electronics trays','Centers (+/-126, 85, 18); 108 x 70 x 3'],['Rear motor mount screw engagement','M3; maximum 4.5 mm into specified motor'],['Clear guard','1.5 mm sheet; fit panels to assembled slots']]
    y=686
    for i,(a,b) in enumerate(data):
        c.setFillColor(INK if i==0 else (LIGHT if i%2==0 else colors.white));c.rect(30,y-23,552,23,fill=1,stroke=0)
        label(c,36,y-15,a,8,colors.white if i==0 else INK);label(c,247,y-15,b,7.5,colors.white if i==0 else INK);y-=23
    label(c,32,169,'Clearance bores and fit allowances are nominal CAD values, subject to print calibration.',8)
    label(c,32,152,'Critical bores: measure coupons, hardware and the actual shaft/bearing fits.',8)
    label(c,32,135,'STL/STEP files control geometry. Check bolt lengths, head projections and cable exits.',8)
    label(c,32,118,'Finish wire holes and flush stop/yoke screw seats; see the guide and fastener schedule.',8)
    c.showPage();title_sheet(c,6,'06 / Scenic interfaces and light provisions')
    scene_rows=[['Feature','Dimension or assembly datum'],
        ['Circular clear mouth',f'Diameter {fmt(PIT_DIAMETER)}; centered (0,0); circular opening through 8 mm stage.'],
        ['Collar',f'OD{fmt(P["pit_collar_outer_diameter"])} / ID{fmt(PIT_DIAMETER)}; z210..216; 2 halves; 4 M3 mounts on radius 67 at 45/135/225/315 degrees.'],
        ['Floor grille bands','r77..99, r105..129, r135..159; nominal 3.2 wide radial slots, 5-degree pitch; solid mounting lands interrupt pattern.'],
        ['Floor diffusers / cups','4 keyed quarters: 1.2 backing + 6.2 keys = 7.4 height. Key width 2.6 in 3.2 slots; tops z209.4. Backing z202..203.2 in 1.4 recess. 24 cups/standoffs z192..202; about 7 mm LED gap.'],
        ['Pipe support feet','Centers (+/-175,+/-90), z210. OD34 foot, OD16/ID10 stem; deck wire port diameter 8. Base M3 holes local (-7,+/-10), with local +X radially outward: 7 mm inward, 10 mm tangential offset.'],
        ['Pipe arms to hood','Arms end on radius 145 at z380; two M3 holes tangential +/-7.5. Arm 8 + hood floor 8 = 16 mm clamped stack.'],
        ['Hood ring and seams','Nominal OD320 / ID260; decorative bead OD322; z380..422; floor 8. Four under-seam straps at r145; each 4 thick, holes 16 apart.'],
        ['Bridge / static claw','4 x 34 mm spacers from z388..422; bridge 422..428; claw plate to 432, jaw bottom 354. Static scenery, not a lifting mechanism.'],
        ['Guard / claw clearance','Frame top 348; clear lid sheet top 349.5; static claw bottom 354: 4.5 mm nominal gap. Remove claw before lifting guard lid.'],
        ['Rear stair','90 wide; y125..245, z210..300; 6 rises 15 and goings 20. Front M3 mounts (+/-37,135), 15 mm boss + 8 mm deck stack.'],
        ['Rear stair joins','Two stepped straps at x+/-30; hole pairs at y238/252; both clamped stacks 10 mm. Install before final leg tightening.'],
        ['Raised walkway','x-160..160, y245..295; deck z294..300. Center joint strap at (0,282,290); holes x+/-12. Fascia windows x-120,-40,40,120.'],
        ['Rear support legs','Centers (+/-138,280). Foot 34x34x6 at z-8; two 148 mm posts per leg from z-2..294. Approx 315 mm M3 tie rod, trim to actual nut stacks.'],
        ['Rear foot nut recess','Diameter 7.6 x 3.4 deep. Full lower-nut thread engagement; washer, nut and rod end wholly above table plane. Upper nut: two thread pitches exposed.'],
        ['Triple rails / console','Two rear rails centered (+/-80,290),z300..350; each has M3 mounts local x +/-42. Console (-165,-35,210), 44x28x35; M3 mounts (-175,-35)/(-155,-35), wire port diameter 8.'],
        ['Lighting allocation',f'{LIGHT_COUNTS["floor_grille"]} floor +{LIGHT_COUNTS["hood_downlight"]} hood +{LIGHT_COUNTS["rear_stair_riser"]} risers +{LIGHT_COUNTS["balcony_fascia"]} fascia +{LIGHT_COUNTS["background_wash"]} blue = {PIXELS}; reserve {PIXEL_RESERVE}. Use final CSV for positions.']]
    # Keep all dimensions readable as text, not a dense miniature drawing.
    st=tab(scene_rows,[162,390],small=True);tw,th=st.wrap(552,650);st.drawOn(c,30,696-th)
    label(c,32,68,'All values are model design dimensions. The inspected film photographs provide visual evidence, not scale drawings.',8)
    label(c,32,51,'Hardware schedule controls nominal bolt lengths; check actual washers, nuts, cable bends and print fits before use.',8)
    c.save()

if __name__=='__main__':
    # The illustrated edition adds real-STL exploded views and one page per
    # printable design. Its wrapper reuses this technical content without the
    # obsolete unsorted part appendix. Geometry and dimension sheets stay R2.
    if (ROOT/'source/assembly_sequence.json').exists() and (ROOT/'previews/catalog/catalog_views.json').exists():
        from make_illustrated_guide import build_illustrated_guide
        build_illustrated_guide()
        print('Generated illustrated assembly build plan; existing dimensioned reference retained')
    else:
        make_guide();make_drawings();print('Generated build plan and dimensioned reference PDFs')
