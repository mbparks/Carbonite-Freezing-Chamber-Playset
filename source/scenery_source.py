"""CFC-375 R2 movie-informed scenery, exact CadQuery solids in millimetres.

Features are an original printable interpretation of official film/set imagery,
not measured production-set dimensions. The dark hood, suspended equipment,
rear illuminated stair, and elevated railings follow the observed silhouette.
The four structural piers and all absolute dimensions are model design choices.
"""
from __future__ import annotations
import math
import cadquery as cq

HOOD_R_OUT=160.0
HOOD_R_IN=130.0
HOOD_BASE_Z=380.0
HOOD_TOP_Z=422.0
PIERS=[(x,y) for x in (-175,175) for y in (-90,90)]
PIER_R=math.hypot(175,90)
PIER_BASE_HOLES=[(-7,-10),(-7,10)]
HOOD_LED_ANGLES=[15,65,115,165,195,245,295]
CANISTER_ANGLES=[45,135,225,315]
HOSE_ANGLES=[55,125,235,305]


def box(x,y,z,center=(0,0,0)):
    return cq.Workplane('XY').box(x,y,z).translate(center)

def zhole(x,y,z0,length,diameter=3.4):
    return cq.Workplane('XY').center(x,y).circle(diameter/2).extrude(length).translate((0,0,z0))

def capsule(a,b,width,z0,height):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy);angle=math.degrees(math.atan2(dy,dx))
    return cq.Workplane('XY').slot2D(length+width,width,angle).extrude(height).translate(((a[0]+b[0])/2,(a[1]+b[1])/2,z0))

def annulus(ro,ri,h,z=0):
    return cq.Workplane('XY').circle(ro).circle(ri).extrude(h).translate((0,0,z))

def polar(r,a):
    a=math.radians(a)
    return r*math.cos(a),r*math.sin(a)

def _solid(w):
    s=w.val() if isinstance(w,cq.Workplane) else w
    s=s.clean()
    if len(s.Solids())!=1 or not s.isValid() or s.Volume()<=0:
        raise ValueError(f'Scenery must be one valid connected solid; got {len(s.Solids())}')
    return s

def build_scenery():
    parts={}
    def add(name,shape,qty,description,assembly=(),orientation='As modeled, flat bottom on bed',material='PETG, dark charcoal',**extra):
        parts[name]=dict(shape=_solid(shape),qty=qty,material=material,description=description,assembly=list(assembly),orientation=orientation,**extra)

    # Four slender hollow supports; flange and triangulated arm print as one part.
    # Local +X points radially outward; arm reaches from pier radius to r145.
    reach=PIER_R-145.0
    pier=cq.Workplane('XY').circle(17).extrude(4)
    pier=pier.union(annulus(8,5,158,4))
    arm=box(reach+18,24,8,(-reach/2+1,0,166))
    pier=pier.union(arm)
    # A pair of open triangular webs strengthens the cantilever without sealing wires.
    web=(cq.Workplane('XZ').polyline([(0,108),(-reach-5,162),(5,162)]).close().extrude(3))
    pier=pier.union(web.translate((0,8,0))).union(web.translate((0,-5,0)))
    # A clear passage from base into the horizontal top arm remains accessible.
    pier=pier.cut(zhole(0,0,-1,172,8))
    pier=pier.cut(box(reach+4,10,4,(-reach/2,0,168)))
    for x,y in PIER_BASE_HOLES:pier=pier.cut(zhole(x,y,-1,6))
    for y in (-7.5,7.5):pier=pier.cut(zhole(-reach,y,160,12))
    add('scenery_tubular_hood_pier',pier,4,
        '170 mm one-piece hollow support with OD34 foot, OD16/ID10 stem, twin cantilever webs and open top wire slot. Two base M3 bolts at local radial -7 and tangential +/-10; two top bolts at tangential +/-7.5 on hood radius145. Four piers are engineering supports, not a counted film feature.',
        [dict(xyz=[x,y,210],rotate_z_deg=math.degrees(math.atan2(y,x))) for x,y in PIERS],
        orientation='Lay on side with webs in bed plane; support stem bore and arm only; deburr wire path',
        interfaces={'base_holes_local_mm':[list(p) for p in PIER_BASE_HOLES],'wire_bore_mm':8,'arm_holes_local_mm':[[-reach,-7.5],[-reach,7.5]],'base_flange_thickness_mm':4,'top_arm_thickness_mm':8})

    # Open-top, four-quadrant drum. Its inner/outer walls form a usable wire trough.
    full=annulus(160,130,8).union(annulus(160,157,34,8)).union(annulus(133,130,30,8))
    # Two shallow horizontal exterior beads reproduce the broad layered skirt.
    full=full.union(annulus(161,157,1.6,14)).union(annulus(161,157,1.6,29))
    # Access remains completely open at top; no trapped support or closed cavity.
    for angle in HOOD_LED_ANGLES:
        x,y=polar(145,angle)
        pocket=box(11.4,20.6,6,(145,0,5)).rotate((0,0,0),(0,0,1),angle)
        full=full.cut(pocket).cut(zhole(x,y,-1,5,7.5))
    # Four under-seam straps use two bolts each, centered at radius145 and +/-8 tangent.
    for ang in (0,90,180,270):
        for yy in (-8,8):
            p=zhole(145,yy,-1,10).rotate((0,0,0),(0,0,1),ang)
            full=full.cut(p)
    # Pier fasteners; two top bolts on each radial arm.
    for x,y in PIERS:
        angle=math.degrees(math.atan2(y,x))
        for yy in (-7.5,7.5):full=full.cut(zhole(145,yy,-1,10).rotate((0,0,0),(0,0,1),angle))
    # Through fasteners for canisters and hose loops.
    for ang in CANISTER_ANGLES+HOSE_ANGLES:
        x,y=polar(145,ang);full=full.cut(zhole(x,y,-1,10))
    for q,label in enumerate(('NE','NW','SW','SE')):
        # 0.30mm butt clearance; straps provide positive mechanical joins.
        mask=box(162,162,46,(81.15,81.15,21)).rotate((0,0,0),(0,0,1),q*90)
        part=full.intersect(mask)
        add('scenery_hood_quadrant_'+label,part,1,
            'One quarter of open-top machinery drum: nominal OD320, inner diameter260, height42; thin exterior beads OD322. Print flat on bottom. Butt gaps 0.30 mm. Under-seam straps and pier arms bolt through floor; retain access to LED pockets and wire trough.',
            [dict(xyz=[0,0,380])],
            interfaces={'nominal_od_mm':320,'bead_od_mm':322,'id_mm':260,'height_mm':42,'floor_mm':8,'wire_trough_radial_mm':[133,157],'LED_pocket_mm':[20.6,11.4,6]})
    strap=box(22,36,4,(0,0,2))
    for y in (-8,8):strap=strap.cut(zhole(0,y,-1,6))
    add('scenery_hood_seam_strap',strap,4,
        '22 x 36 x 4 under-seam strap, two M3 holes16 apart tangentially. Eight M3 x 20 nominal bolts clamp 4 mm strap+8 mm drum floor; nuts accessible in open trough.',
        [dict(xyz=[*polar(145,a),376],rotate_z_deg=a) for a in (0,90,180,270)],
        interfaces={'hole_centers_mm':[[0,-8],[0,8]],'stack_mm':12})
    diffuser=cq.Workplane('XY').circle(4.5).extrude(1)
    add('scenery_hood_downlight_diffuser',diffuser,7,
        '9 mm diameter x 1 mm translucent disc sits in pocket above 7.5 mm downlight opening. Bond lightly; install bare LED above facing downward. Keep diffuser removable for LED access.',
        [dict(xyz=[*polar(145,a),382]) for a in HOOD_LED_ANGLES],material='Natural translucent PETG',
        interfaces={'diameter_mm':9,'thickness_mm':1,'angles_deg':HOOD_LED_ANGLES})

    # Four short hanging pressure-canister/tool housings, with through-bolt mounting.
    can=cq.Workplane('XY').circle(9).extrude(30)
    for z in (0,5,23,27):can=can.union(cq.Workplane('XY').circle(11).extrude(3).translate((0,0,z)))
    can=can.cut(zhole(0,0,-1,32))
    # A shallow side panel is connected to the body and does not contain hidden parts.
    can=can.union(box(3,10,17,(8.4,0,14)))
    add('scenery_hanging_tool_canister',can,4,
        '30 mm tall collared industrial housing. Four copies hang below drum, bottom z350. Central M3 through bolt clamps canister30+hood8=38 mm; choose M3 x 45 after washer/nut fit. Decorative only.',
        [dict(xyz=[*polar(145,a),350],rotate_z_deg=a) for a in CANISTER_ANGLES],
        interfaces={'body_height_mm':30,'mount_bore_mm':3.4,'stack_mm':38})
    # Printable U-shaped hose loop. Continuous 4mm cross-section, attached to its top lug.
    hose=(cq.Workplane('XZ').center(0,17).circle(11).circle(7).extrude(4))
    hose=hose.union(box(20,8,4,(0,-2,28)))
    hose=hose.cut(zhole(0,-2,25,7)).translate((0,2,0))
    add('scenery_hanging_hose_loop',hose,4,
        'Flat industrial hose-loop silhouette; four continuous printable loops with bolted top lugs. Lowest pointz356, open interior. Print on broad face. Add real flexible cosmetic tubing only outside all moving/guard envelopes.',
        [dict(xyz=[*polar(145,a),350],rotate_z_deg=a) for a in HOSE_ANGLES],
        orientation='Lay broad XZ face flat; no support required for loop opening',
        interfaces={'lug_thickness_mm':4,'mount_bore_mm':3.4,'stack_mm':12})

    # A high bridge carries a retracted static claw above the clear guard.
    # Four standoffs span the open wiring trough at the x-axis seam locations.
    stand=annulus(4,1.7,34)
    add('scenery_claw_bridge_standoff',stand,4,
        'OD8/ID3.4 spacer 34 mm tall, inside hood trough fromz388to422. Shared bolts clamp seam strap, drum, spacer and bridge. Use long M3 bolts/threaded rod; retain open LED access.',
        [dict(xyz=[sx*145,yy,388]) for sx in (-1,1) for yy in (-8,8)],
        interfaces={'length_mm':34,'bore_mm':3.4,'complete_stack_mm':52})
    for side in ('left','right'):
        sign=-1 if side=='left' else 1
        bridge=box(160,24,6,(sign*80,0,3))
        bridge=bridge.cut(zhole(0,0,-1,8,14))
        for xx,yy in [(sign*145,-8),(sign*145,8),(sign*12,0)]:bridge=bridge.cut(zhole(xx,yy,-1,8))
        add('scenery_claw_bridge_'+side,bridge,1,
            '160 mm half of high cross-bridge. Ends clamp to four trough spacers; center 14 mm bore clears 12 mm static claw stem. Central claw mounting plate joins halves. Topz428, clear of scene below.',
            [dict(xyz=[0,0,422])],interfaces={'thickness_mm':6,'outer_mount_holes_mm':[[sign*145,-8],[sign*145,8]],'center_joint_hole_mm':[sign*12,0]})
    claw=box(36,24,4,(0,0,76)).union(cq.Workplane('XY').circle(6).extrude(42).translate((0,0,32)))
    claw=claw.union(box(24,16,12,(0,0,26)))
    jaw=(cq.Workplane('XZ').polyline([(8,20),(12,20),(24,8),(20,0),(15,0),(19,8)]).close().extrude(10).translate((0,5,0)))
    claw=claw.union(jaw).union(jaw.mirror('YZ'))
    for x in (-12,12):claw=claw.cut(zhole(x,0,73,7))
    add('scenery_retracted_claw_static',claw,1,
        'Optional static retracted claw, lowest z354; maximum figure envelope z322 and guard frame plus 1.5 mm sheet top349.5. This does not lift the carbonite block. The hidden elevator provides the effect. Two M3 x 16 nominal screws through 4 mm claw plate+6 mm bridge. Remove claw before lifting guard lid.',
        [dict(xyz=[0,0,354])],orientation='Lay broad XZ face flat, support transverse stem and top mounting plate as needed',
        optional=True,interfaces={'bottom_z_mm':354,'top_z_mm':432,'guard_gap_mm':4.5,'plate_holes_mm':[[-12,0],[12,0]],'stack_mm':10})

    # Six illuminated risers, upward toward the rear perimeter rather than down off the front.
    stairs=None
    for i in range(6):
        y=20*i;z=15*i
        tread=box(90,20,4,(0,y+10,z+13))
        riser=box(90,3,15,(0,y+1.5,z+7.5)) if i==0 else box(90,3.2,16,(0,y+1.4,z+7))
        slot=(cq.Workplane('XZ').center(0,z+6.5).slot2D(56,6,0).extrude(5).translate((0,y+4,0)))
        riser=riser.cut(slot)
        for x in (-35,35):
            hole=cq.Solid.makeCylinder(2.5,5,cq.Vector(x,y-1,z+6.5),cq.Vector(0,1,0))
            riser=riser.cut(hole)
        item=tread.union(riser)
        for x in (-42.5,42.5):item=item.union(box(5,20,z+15,(x,y+10,(z+15)/2)))
        stairs=item if stairs is None else stairs.union(item)
    # Side base rails, cross rails, and front mounts; underside remains open for wiring.
    for x in (-42.5,42.5):stairs=stairs.union(box(5,120,4,(x,60,2)))
    for y in (10,110):stairs=stairs.union(box(90,10,4,(0,y,2)))
    for x in (-37,37):
        stairs=stairs.union(zhole(x,10,0,15,8)).cut(zhole(x,10,-1,18))
    for x in (-30,30):stairs=stairs.cut(zhole(x,113,84,8))
    add('scenery_rear_illuminated_stair',stairs,1,
        '90wide x120run x90rise, six 15 mm rises with 20 mm treads. Front worldy125,z210; rear y245,z300. Each riser has one56 x 6 rounded slot plus two 5 mm side lamps. Open underside allows 10 mm bare LED-strip access. Front twoM3 holes in solid 15 mm bosses at x+/-37,y135 bolt to deck; rear joins walkway with stepped straps.',
        [dict(xyz=[0,125,210])],orientation='Bottom rails down; inspect supports under treads and remove through open underside',
        interfaces={'front_deck_holes_world_mm':[[-37,135],[37,135]],'rear_tread_holes_world_mm':[[-30,238],[30,238]],'run_mm':120,'rise_mm':90,'width_mm':90})
    riser_diff=box(79,10,1.2,(0,0,.6))
    add('scenery_stair_riser_diffuser',riser_diff,6,
        '79 x 10 x 1.2 translucent strip bridges the three riser openings from behind. Bond to rear face of each 3 mm riser; lowestlocalz1.5. Fit LED behind it with insulating carrier; maintain accessible underside and avoid wire pinch at deck edge.',
        [dict(xyz=[0,129.2+20*i,216+15*i],rotate_x_deg=90) for i in range(6)],
        material='Natural translucent PETG')

    # Rear balcony: two identical decks; luminous fascia follows the set photograph.
    balcony=box(160,50,6,(0,0,3)).union(box(160,4,18,(0,-23,-9)))
    balcony=balcony.union(box(160,3,16,(0,-8,-8)))
    for x in (-40,40):
        slot=cq.Workplane('XZ').center(x,-9).slot2D(48,7,0).extrude(8).translate((0,-21,0))
        balcony=balcony.cut(slot)
    # Central seam and four railing-foot holes; leg position mirrored on each module.
    for x,y in [(-68,12),(68,12),(-58,10),(58,10),(-42,20),(42,20),(-50,-18),(50,-18)]:
        balcony=balcony.cut(zhole(x,y,-1,8))
    for x in (-50,50):balcony=balcony.cut(box(14.6,6,4.4,(x,-23,-2)))
    add('scenery_rear_balcony_half',balcony,2,
        '160 x 50 x 6 elevated deck with two rounded48 x 7 fascia light windows, open-bottom light channel and backing rail. Two copies make320wide walkway y245..295, top z300. Center seam joins with strap; legs at x+/-138,y280. Inner spare leg holes intentional.',
        [dict(xyz=[x,270,294]) for x in (-80,80)],
        interfaces={'width_mm':160,'depth_mm':50,'deck_mm':6,'assembled_top_z_mm':300,'light_window_centers_world_mm':[[-120,245,285],[-40,245,285],[40,245,285],[120,245,285]],'leg_world_mm':[[-138,280],[138,280]]})
    fascia_diff=box(140,9.6,1.2,(0,0,.6))
    add('scenery_balcony_fascia_diffuser',fascia_diff,2,
        '140 x 9.6 x 1.2 translucent panel behind two walkway fascia windows. Bond behind front wall; light channel remains accessible below. Two LED segments per panel.',
        [dict(xyz=[x,250.2,285],rotate_x_deg=90) for x in (-80,80)],material='Natural translucent PETG')
    join=box(38,14,4,(0,0,2))
    for x in (-12,12):join=join.cut(zhole(x,0,-1,6))
    add('scenery_balcony_join_strap',join,1,
        '38 x 14 x 4 center seam strap under balcony, bolt holesx+/-12. Two M3 x 16 nominal bolts through4+6 mm stack. No closed cavity.',
        [dict(xyz=[0,282,290])],interfaces={'stack_mm':10})
    stair_join=box(14,28,4,(0,0,2)).union(box(14,14,2,(0,-7,5)))
    for y in (-7,7):stair_join=stair_join.cut(zhole(0,y,-1,8))
    add('scenery_stair_balcony_join',stair_join,2,
        'Stepped connector under rear stair and balcony:4 mm strap plus 2 mm stair-side shim. Both M3 clamping stacks 10 mm; four M3 x 16 nominal bolts. Install before fastening legs.',
        [dict(xyz=[x,245,290]) for x in (-30,30)],interfaces={'hole_y_world_mm':[238,252],'stack_mm':10})
    # Two rear legs rest on the same table plane as the existing base feet.
    foot=box(34,34,6,(0,0,3)).cut(zhole(0,0,-1,8))
    foot=foot.cut(zhole(0,0,-.1,3.5,7.6))
    add('scenery_rear_leg_foot',foot,2,
        '34 x 34 x 6 foot at table plane z-8, underside counterbore diameter7.6 x 3.4deep keeps an M3 nut+washer stack up to 3.4 mm above table. Two rear legs support elevated walkway and rear stair. Add thin nonslip pad consistently to all feet after leveling.',
        [dict(xyz=[x,280,-8]) for x in (-138,138)],interfaces={'table_z_mm':-8,'thickness_mm':6})
    leg=box(16,16,148,(0,0,74)).cut(zhole(0,0,-1,150))
    for z in (0,144):leg=leg.union(box(20,20,4,(0,0,z+2)).cut(zhole(0,0,z-1,6)))
    add('scenery_rear_leg_half',leg,4,
        '148 mm post with 16 mm body and 20 mm end pads, continuousM3 bore. Stack two fromz-2to294, clamped by one approx 315 mm M3 threaded rod per leg through foot and balcony. Leave at least two thread pitches beyond the upper nut only. At the recessed lower nut use full thread engagement with rod end flush to the nut or recessed above the table; measured complete lower nut/washer/end projection stack must fit the 3.4 mm counterbore. Trim to measured assembly; no load rating.',
        [dict(xyz=[x,280,z]) for x in (-138,138) for z in (-2,146)],
        interfaces={'height_mm':148,'body_mm':16,'end_pad_mm':20,'rod_bore_mm':3.4,'assembled_post_top_mm':294})
    # Triple tube rails along rear edge. Printing flat avoids supports under rails.
    rail=box(144,10,4,(0,0,2))
    for x in (-65,0,65):rail=rail.union(box(4,4,46,(x,0,27)))
    for z in (18,32,46):
        tube=cq.Solid.makeCylinder(2,136,cq.Vector(-68,0,z),cq.Vector(1,0,0))
        rail=rail.union(tube)
    for x in (-42,42):rail=rail.cut(zhole(x,0,-1,6))
    add('scenery_balcony_triple_rail',rail,2,
        '144wide x50high rear balcony railing with three horizontal 4 mm tubes, matching the triple-rail visual language of the set. Scenic railing only; not a pinch guard. Four M3 x 16 nominal mounting bolts through4+6 mm stack.',
        [dict(xyz=[x,290,300]) for x in (-80,80)],orientation='Lay broad face down; support rounded tube undersides as needed',
        interfaces={'mount_holes_mm':[[-42,0],[42,0]],'height_mm':50,'stack_mm':10})

    # Carbonite prop: original relief on a completely flat-backed block.
    block=box(56,112,8,(0,56,4))
    border=(cq.Workplane("XY").center(0,56).rect(56,112).rect(48,104)
            .extrude(3).translate((0,0,8)))
    block=block.union(border)
    torso=cq.Workplane("XY").polyline([(-10,54),(10,54),(9,64),(13,78),(10,83),(-10,83),(-13,78),(-9,64)]).close().extrude(5.4).translate((0,0,8))
    block=block.union(torso)
    for s in (-1,1):
        block=block.union(capsule((s*5.5,55),(s*7.0,36),8.0,8,5))
        block=block.union(capsule((s*7.0,36),(s*8.5,17),6.8,8,4.8))
        block=block.union(capsule((s*8.5,16),(s*12,14),7.3,8,5.8))
        block=block.union(capsule((s*11,77),(s*17,66),6.0,8,5.4))
        block=block.union(capsule((s*17,66),(s*20,80),5.6,8,5.4))
        palm=(cq.Workplane("XY").center(s*20,85).ellipse(3.6,6).extrude(6).translate((0,0,8)))
        block=block.union(palm)
        block=block.union(capsule((s*18.3,82),(s*16.2,85),2.6,8,5.7))
    neck=box(6,8,5,(0,83,10.5))
    head=cq.Workplane("XY").center(0,92).ellipse(6.3,8.5).extrude(6.2).translate((0,0,8))
    hair=cq.Workplane("XY").polyline([(-6.3,90),(-7,96),(-4.8,100.5),(0,102),(5.7,99),(6.4,95),(3.5,96),(-0.5,98),(-4,96)]).close().extrude(6.8).translate((0,0,8))
    block=block.union(neck).union(head).union(hair)
    # Abstract facial relief, deliberately tooled rather than a likeness scan.
    block=block.union(box(2.6,4.6,2.2,(0,92,14.9)))
    block=block.union(box(8.0,1.5,1.0,(0,95.4,14.6)))
    block=block.union(box(4.5,1.4,0.8,(0,88.8,14.5)))
    # Raised frozen-flow ridges and edge control pads stay inside 56 x112.
    for x,y,length in [(-17,28,12),(-18,46,9),(18,30,10),(18,49,12),(-15,99,7),(15,101,6)]:
        block=block.union(capsule((x,y),(x+1.5,y+length),3.0,8,1.7))
    for x in (-25,25):
        for y in (31,42,53):
            block=block.union(box(3,6,1.2,(x,y,11.6)))
    for x in (-18,18):
        block=block.cut(zhole(x,7,-1,18))
    add("scenery_carbonite_block_stylized",block,1,
        "56 x 112 x 16 mm flat-backed carbonite prop with original simplified human relief, raised hands, inset slab border and side controls. Two lower holes are optional removable mounts. A detailed licensed/scanned portrait is not supplied.",
        [dict(xyz=[110,8,75],rotate_x_deg=90)],material="Grey PETG or PLA; optional metallic paint",
        interfaces={"width_mm":56,"height_mm":112,"maximum_thickness_mm":16,"optional_mount_holes_local_mm":[[-18,7],[18,7]],"hole_diameter_mm":3.4,"assembled_face_direction":"negative Y","datum":"local y=0 is bottom edge; local z=0 is flat back"})

    # Optional console: a solid shell with connected internal cavity and service opening.
    console=(cq.Workplane("YZ").polyline([(-14,0),(14,0),(14,35),(-14,26)]).close().extrude(44).translate((-22,0,0)))
    console=console.cut(box(32,18,20,(0,0,13)))
    console=console.cut(box(22,9,12,(0,13,14)))
    console=console.cut(zhole(0,0,-1,6,8))
    for x in (-10,10):
        console=console.cut(zhole(x,0,-1,6))
    angle=math.degrees(math.atan(9/28))
    panel=box(36,20,1.2,(0,0,0.3))
    # One display and four broad buttons, with no disconnected artwork.
    panel=panel.union(box(20,7,1.0,(0,4,1.2)))
    for x in (-12,-4,4,12):
        panel=panel.union(cq.Workplane("XY").center(x,-5).circle(1.8).extrude(2).translate((0,0,0.4)))
    panel=panel.rotate((0,0,0),(1,0,0),angle).translate((0,0,30.5))
    console=console.union(panel)
    add("scenery_control_console",console,1,
        "44 x 28 mm console with a sloping control surface, rear service opening, internal cavity and 8 mm underside cable route. Two floor mounts at x+/-10,y0, with nuts accessible from the rear cavity. Buttons are static scenery; an external pushbutton can be fitted to a revised panel after measuring its datasheet.",
        [dict(xyz=[-165,-35,210])],
        interfaces={"mount_holes_mm":[[-10,0],[10,0]],"hole_diameter_mm":3.4,"wire_hole_diameter_mm":8})


    return parts

if __name__=="__main__":
    import json
    result={}
    for name,d in build_scenery().items():
        s=d["shape"];b=s.BoundingBox()
        result[name]={"valid":s.isValid(),"solids":len(s.Solids()),"bounds_mm":[b.xlen,b.ylen,b.zlen],"qty":d["qty"]}
    print(json.dumps(result,indent=2))
