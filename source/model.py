#!/usr/bin/env python3
"""CFC-375 R2: exact parametric solids, millimetres. Run with CadQuery 2.7.
No physical qualification or slicer project is implied by this generator.
"""
from pathlib import Path
import json, math, shutil, csv, sys
import cadquery as cq
from cad_bundle import export_bundle

ROOT=Path(__file__).resolve().parents[1]
P=json.loads((Path(__file__).parent/'parameters.json').read_text())
PARTS={}; HARDWARE=[]; FLOOR_HOLES=[]; DECK_HOLES=[]

def box(w,d,h,x=0,y=0,z=0):
    return cq.Workplane('XY').box(w,d,h,centered=(True,True,False)).translate((x,y,z)).val()
def cyl(r,h,x=0,y=0,z=0):
    return cq.Solid.makeCylinder(r,h,cq.Vector(x,y,z))
def axis_cyl(r,length,origin,axis):
    return cq.Solid.makeCylinder(r,length,cq.Vector(*origin),cq.Vector(*axis))
def union(*items):
    a=items[0]
    for b in items[1:]: a=a.fuse(b)
    return a.clean()
def cut(a,*items):
    for b in items: a=a.cut(b)
    return a.clean()
def holes(a,coords,r=1.7,z=-1,h=1000):
    return cut(a,*[cyl(r,h,x,y,z) for x,y in coords])
def pos(x=0,y=0,z=0,rx=0,ry=0,rz=0,**kw):
    return dict(xyz=[x,y,z],rx=rx,ry=ry,rz=rz,**kw)
def transformed(shape,p):
    a=shape
    for key,axis in [('rx',(1,0,0)),('ry',(0,1,0)),('rz',(0,0,1))]:
        if p.get(key,0): a=a.rotate((0,0,0),axis,p[key])
    return a.translate(tuple(p['xyz']))
def add(name,shape,qty=1,material='PETG',orientation='As supplied; largest flat face to plate',description='',placements=None,color='#45525a',**extra):
    if len(shape.Solids())!=1 or not shape.isValid() or shape.Volume()<=0:
        raise RuntimeError(f'{name}: invalid or disconnected solid ({len(shape.Solids())})')
    PARTS[name]=dict(shape=shape,qty=qty,material=material,orientation=orientation,description=description,placements=placements or [],color=color,**extra)
def hw(name,shape,color='#bbc1c6'):
    HARDWARE.append(dict(name=name,shape=shape,color=color))
def local_xy(x,y,tx,ty,a):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    return tx+c*x-s*y,ty+s*x+c*y

def walls_and_interfaces():
    groups={
      'front_back':(139.4,[(x,-170,0) for x in [-70,70]]+[(x,170,180) for x in [-70,70]]),
      'sides':(119.4,[(190,y,90) for y in [-60,60]]+[(-190,y,-90) for y in [-60,60]]),
      'corners':(math.sqrt(5000)-.6,[(165,145,135),(-165,145,225),(-165,-145,315),(165,-145,45)])}
    for name,(w,locations) in groups.items():
        panel=union(box(w,3,196,y=1.5),box(w,9.5,6,y=4.75),box(w,9.5,6,y=4.75,z=190),
                    box(4,8,196,x=-w/4,y=4),box(4,8,196,x=w/4,y=4))
        inset=9.5*math.tan(math.radians(22.5))
        mask=cq.Workplane('XY').polyline([(-w/2,0),(w/2,0),(w/2-inset,9.5),(-w/2+inset,9.5)]).close().extrude(196).val()
        panel=panel.intersect(mask).clean()
        hp=[(-w/2+12,6),(w/2-12,6)]
        panel=holes(panel,hp)
        for x in [-12,0,12]:
            panel=cut(panel,box(5,10,18,x=x,y=2,z=151))
        # recessed decorative panels retain at least 2 mm face thickness
        panel=cut(panel,box(max(18,w/2-10),1,88,x=0,y=.4,z=35))
        places=[]
        for x,y,a in locations:
            places.append(pos(x,y,6,rz=a))
            for u,v in hp:
                xy=local_xy(u,v,x,y,a);FLOOR_HOLES.append(xy);DECK_HOLES.append(xy)
        add('01_wall_'+name,panel,4,'PLA or PETG','Outside face down (rotate +90 degrees about X)',
            'Removable skin with structural top/bottom flanges; M3 through bolts and nuts.',places)

def z_mechanism():
    # Bottom guide crossbar: nine mm clamp engagement, separate from thrust stack.
    lower=holes(box(26,30,9),[(0,0)],4.15)
    lower=holes(lower,[(x,y) for x in [-9,9] for y in [-10,10]])
    add('10_z_lower_rod_mount',lower,2,placements=[pos(x,100,6) for x in [-34,34]],description='Two separate 8 mm rod feet clear the thrust stool. Retain rods after fit test.')
    FLOOR_HOLES.extend([(cx+x,100+y) for cx in [-34,34] for x in [-9,9] for y in [-10,10]])
    # Thrust bearing stool and plate (opposed F8-16M, purchased steel collars).
    stool=cut(box(40,40,10),cyl(10,12,z=-1))
    stool=holes(stool,[(x,y) for x in [-15,15] for y in [-15,15]]+[(-14,0),(14,0)])
    add('11_thrust_stool',stool,placements=[pos(0,100,6)],description='Open center clears lower shaft collar and thrust bearing; four M3 through bolts.')
    plate=holes(box(40,40,5),[(x,y) for x in [-15,15] for y in [-15,15]]+[(-14,0),(14,0)])
    plate=cut(plate,cyl(4.3,7,z=-1))
    add('12_thrust_support_plate',plate,placements=[pos(0,100,16)],description='Stationary plate between two 8x16x5 thrust bearings. Use metal washers; no printed bearing races.')
    FLOOR_HOLES.extend([(x,100+y) for x in [-15,15] for y in [-15,15]])
    # Printed tower posts joined end-to-end using external straps.
    post=box(20,24,124)
    post=holes(post,[(0,0)],1.7)
    for z in [12,90,112]:
        post=cut(post,axis_cyl(1.7,28,(5.5,-14,z),(0,1,0)))
    add('13_motor_tower_post_half',post,4,placements=[pos(x,100,z) for x in [-60,60] for z in [6,130]],description='Stack two per side. M3 end screws plus external joint straps; assembled tops at z254.')
    strap=holes(box(18,6,42),[(0,0)],r=1.7) if False else box(18,6,42)
    for z in [9,33]: strap=cut(strap,axis_cyl(1.7,8,(5.5,-4,z),(0,1,0)))
    add('14_tower_joint_strap',strap,2,placements=[pos(x,115,109) for x in [-60,60]],description='Two transverse M3 bolts join each stacked motor-tower post pair.')
    FLOOR_HOLES.extend([(-60,100),(60,100)])
    # Motor support cap. Motor face z260; mounting ears on posts.
    cap=box(140,60,6,z=0)
    cap=cut(cap,cyl(11.4,8,z=-1))
    cap=holes(cap,[(x,y) for x in [-15.5,15.5] for y in [-15.5,15.5]]+[(-60,0),(60,0)])
    add('15_z_motor_mount',cap,placements=[pos(0,100,254)],description='NEMA17 M3 pattern 31x31; 22.8 mm pilot. Motor face at z260; use screws with <=4.5 mm motor penetration.')
    # Top crossbar attaches to tower posts with tabs; rods are 220 mm long.
    top=box(140,30,12)
    top=holes(top,[(-34,0),(34,0)],4.15)
    top=cut(top,cyl(11.2,7.1,z=-.1),cyl(4.3,14,z=-1))
    top=cut(top,cyl(10.3,4,z=8.8))
    top=holes(top,[(-60,0),(60,0),(-16,0),(16,0)])
    # clearance windows let posts pass; retain separate split ears / drill through-bolts
    top=cut(top,box(20.6,24.6,14,x=-60,z=-1),box(20.6,24.6,14,x=60,z=-1))
    # Reinforce ends and give horizontal fasteners into tower posts at z220.
    for x in [-60,60]:
        top=union(top,box(28,6,12,x=x,y=15,z=0))
        top=cut(top,axis_cyl(1.7,8,(x+5.5,11,6),(0,1,0)))
    add('16_z_top_rod_bridge',top,placements=[pos(0,100,214)],description='Top rod support and floating 608 radial bearing pocket; screw into tower posts at z220 after matching/drilling.')
    # Lower stops contact wide bridge body before bearing housings touch rod mount.
    stop=box(12,16,6)
    stop=holes(stop,[(0,0)])
    add('17_z_lower_hard_stop',stop,2,placements=[pos(x,100,21) for x in [-14,14]],description='Mounted on thrust plate; top at z27, nominal release bridge bottom z28. Add thin compliant pad only after clearance calibration.')
    FLOOR_HOLES.extend([(-14,100),(14,100)])
    # Yoke in local world XY: arm neck passes through the open rear of U docks.
    bridge=union(box(94,30,10,y=100),box(30,110,10,y=45),box(30,32,13,y=0,z=10),box(54,46,4,z=23))
    for x in [-34,34]:
        bridge=union(bridge,box(26,26,30,x=x,y=100,z=-10))
        bridge=cut(bridge,cyl(7.65,34,x,100,-12))
        # split the pocket to allow loading the LM8UU bearing from top
        bridge=cut(bridge,box(1,28,33,x=x,y=100,z=-11))
    bridge=cut(bridge,cyl(9.3,12,0,100,-1))
    bridge=holes(bridge,[(-16,100),(16,100)],1.7)
    bridge=holes(bridge,[(-15,0),(15,0)],2.6,z=22,h=6)
    add('18_lift_yoke',bridge,orientation='Arm underside down; support bearing housings and pickup pad only',description='Rear-guided lift, 30 mm neck, 54x46 pickup pad; needs two separate 5 mm pickup dowels. Split LM8UU pockets clamp with cable ties through grooves.',placements=[pos(0,0,178)],motion='lift')
    # Split clamping grooves for removable cable ties around bearing bosses.
    adapter=holes(box(40,30,6),[(-16,0),(16,0)])
    adapter=cut(adapter,cyl(5.5,8,z=-1))
    adapter=holes(adapter,[(8,0),(-8,0),(0,8),(0,-8)])
    add('19_t8_nut_adapter',adapter,placements=[pos(0,100,188)],motion='lift',description='22 mm flange / 16 mm PCD / 4x3.4 holes; nut barrel faces UP. Through mount to yoke at x+/-16.')
    dowel=cyl(2.5,8)
    add('20_pickup_dowel',dowel,2,placements=[pos(x,0,201) for x in [-15,15]],motion='lift',description='Seat 4 mm into pickup pad; protrudes 4 mm. Prefer smooth purchased 5 mm dowels if printed pins bind.')
    # Manual parking bridge fits across pit only after motion is stopped.
    park=union(box(54,20,5),box(6,16,190,x=-24,z=5),box(6,16,190,x=24,z=5))
    add('21_manual_parking_bar',park,1,'PETG','Lay on its broad side with supports as needed','195 mm U-shaped prop: place on base at z6, beneath pickup-pad underside z201 for powered-off display. Remove before motion.',color='#d78c32')
    # Purchased hardware reference solids (not fabrication files).
    for x in [-34,34]: hw('Z guide rod',cyl(4,220,x,100,6))
    hw('T8x2 screw envelope',cyl(4,229,0,100,3),'#999b9e')
    hw('Z motor',box(42.3,42.3,38,y=100,z=260),'#171c20')
    hw('Z coupling',cyl(10,25,0,100,223))
    for z in [11,21]: hw('F8-16M thrust bearing',cut(cyl(8,5,0,100,z),cyl(4,7,0,100,z-1)))
    for z in [3,26]: hw('8 mm shaft collar',cut(cyl(8,8,0,100,z),cyl(4,10,0,100,z-1)))
    hw('608 floating radial bearing',cut(cyl(11,7,0,100,214),cyl(4,9,0,100,213)))

def x_mechanism():
    # Each endstand locates both front-side guide rods.
    end=box(24,68,6)
    for y in [-16,16]:
        end=union(end,box(14,18,52,y=y,z=6))
        end=cut(end,axis_cyl(4.15,18,(-9,y,44),(1,0,0)),box(1,1,1)) if False else end
        end=cut(end,axis_cyl(4.15,18,(-9,y,44),(1,0,0)),box(16,.8,14,y=y,z=44))
        end=cut(end,axis_cyl(1.7,22,(0,y-11,53.5),(0,1,0)))
    hp=[(x,y) for x in [-7,7] for y in [-27,27]]
    end=holes(end,hp)
    add('30_x_dual_rod_endstand',end,2,placements=[pos(x,-78,6) for x in [-160,160]],description='Two 8 mm rods at y=-62/-94,z50. Clamp slits use transverse M3 bolts and nuts.')
    for xx in [-160,160]:FLOOR_HOLES.extend([(xx+x,-78+y) for x,y in hp])
    # One clamshell half, used twice around each of four LM8UU bearings.
    half=box(28,26,11)
    half=cut(half,axis_cyl(7.65,24.4,(-12.2,0,11),(1,0,0)),axis_cyl(4.25,32,(-16,0,11),(1,0,0)))
    hp2=[(x,y) for x in [-9,9] for y in [-10,10]]
    half=holes(half,hp2)
    places=[]
    for x in [0,110]:
        for y in [-62,-94]:
            places.extend([pos(x,y,39),pos(x,y,61,rx=180)])
    add('31_x_lm8uu_clamp_half',half,8,placements=places,description='Two identical halves capture each purchased 8x15x24 bearing. M3x35 bolts through shuttle; 15.3 mm nominal cavity.',motion='shuttle')
    # U docks open to +Y (rear); spine and all guide rods are in front.
    shuttle=box(202,73,5,y=-71.5,z=65)
    for x in [-55,55]:
        shuttle=union(shuttle,box(14,84,5,x=x-39,y=0,z=65),box(14,84,5,x=x+39,y=0,z=65),box(92,12,5,x=x,y=-36,z=65))
        # Locate the tray, while leaving the rear neck path open.
        shuttle=union(shuttle,box(3,68,4,x=x-44.1,y=-3,z=70),box(3,68,4,x=x+44.1,y=-3,z=70),box(84,3,4,x=x,y=-39.1,z=70),
                      box(9,3,4,x=x-37.5,y=39.1,z=70),box(9,3,4,x=x+37.5,y=39.1,z=70))
        for y in [-62,-94]:
            shuttle=union(shuttle,box(28,26,4,x=x,y=y,z=61))
            shuttle=holes(shuttle,[(x+dx,y+dy) for dx,dy in hp2])
    # Two vertical sandwich clamps grip the belt's broad 6 mm face.
    for x in [-4.5,27.5]:
        shuttle=union(shuttle,box(20,23.9,23,x=x,y=-118.95,z=47))
        for xx in [x-6,x+6]:
            for zz in [50,64]:shuttle=cut(shuttle,axis_cyl(1.7,26,(xx,-132,zz),(0,1,0)))
    add('32_two_station_shuttle',shuttle,orientation='Underside pads down; support under belt clamp arms',placements=[pos(55,0,0)],motion='shuttle',description='110 mm pitch; slide center from +55 to -55. Open U docks avoid the rear lift arm. Tray seat plane z70; do not close rear gaps.')
    cap=holes(box(20,20,4,y=10),[(x,y) for x in [-6,6] for y in [3,17]])
    add('33_belt_clamp_cap',cap,2,placements=[pos(x,-132.33,47,rx=90) for x in [50.5,82.5]],motion='shuttle',description='20 mm vertical plates sandwich belt; four M3x35 bolts per cap. Asymmetric X placement clears motor at B and idler at A.')
    # NEMA17 faces up at z44; top plate does not overlap motor body.
    motor=union(box(70,58,6),box(8,58,38,x=-31),box(8,58,38,x=31),box(70,58,6,z=38))
    motor=cut(motor,box(45,45,38,z=-.1),cyl(11.4,8,z=37))
    mask=cq.Workplane('XY').polyline([(-35,-11),(-24.3,-21.7),(35,-21.7),(35,29),(-35,29)]).close().extrude(44).val()
    motor=motor.intersect(mask).clean()
    motor=holes(motor,[(x,y) for x in [-15.5,15.5] for y in [-15.5,15.5]],z=37,h=8)
    hpm=[(-24,-18),(-29,22),(29,-18),(29,22)]
    motor=holes(motor,hpm)
    add('34_x_motor_cradle',motor,placements=[pos(-108,-138,6)],description='Clipped front corner clears octagonal wall. Motor face z44, plate44..50, pulley51..67. M3 motor engagement <=4.5 mm.')
    FLOOR_HOLES.extend([(-108+x,-138+y) for x,y in hpm])
    idler=union(box(40,40,6),box(24,24,39,z=6))
    idler=holes(idler,[(-14,-14),(-14,14),(14,-14),(14,14)])
    idler=holes(idler,[(0,0)],2.6)
    add('35_x_idler_pedestal',idler,placements=[pos(108,-138,6)],description='M5 shoulder bolt / spacers set 20T idler belt center z56; top of pedestal z51.')
    FLOOR_HOLES.extend([(108+x,-138+y) for x in [-14,14] for y in [-14,14]])
    for y in [-62,-94]: hw('X guide rod',axis_cyl(4,320,(-160,y,50),(1,0,0)))
    hw('X motor',box(42.3,42.3,38,x=-108,y=-138,z=6),'#171c20')
    for x in [-108,108]:hw('20T belt pulley envelope',cyl(9,16,x,-138,51),'#707981')
    # Belt shown as two straight pitch lines, hardware reference only.
    for y in [-131.63,-144.37]:hw('GT2 belt run',box(216,1.4,6,y=y,z=53),'#161a1c')

def trays():
    base=box(84,74,5)
    ring=cut(box(63.2,58.2,3,z=-3),box(55.4,47.4,5,z=-4))
    base=union(base,ring)
    base=holes(base,[(-15,0),(15,0)],2.75,z=-1,h=5.4)
    fig=base
    for x in [-27,27]:
        for y in [-19,19]:fig=cut(fig,box(12,3,8,x=x,y=y,z=-1))
    # rear support can be fitted to an adjustable two-hole row, no figure peg assumed.
    fig=holes(fig,[(-12,27),(12,27)])
    add('40_han_figure_tray',fig,placements=[pos(0,0,205)],motion='payload_han',description='84x74 tray; universal strap slots, no assumed foot-peg diameter. Strap figure at ankles and use optional rear support.',color='#626f74')
    cb=union(base,box(64,25,8,y=-8,z=5))
    cb=cut(cb,box(56.8,17.2,10,y=-8,z=5))
    # two side clamp screw holes are perpendicular to block faces.
    cb=cut(cb,axis_cyl(1.7,28,(0,-22,10),(0,1,0)))
    add('41_carbonite_tray',cb,placements=[pos(110,0,70)],motion='payload_carbonite',description='Socket accepts supplied 56x16 block, upright face toward front; add thin felt shims and M3 nylon-tipped clamp.',color='#626f74')
    support=union(box(34,12,4),box(6,6,69,y=3,z=4),box(24,6,4,y=3,z=69))
    support=holes(support,[(-12,0),(12,0)])
    add('42_figure_back_support',support,placements=[pos(0,27,210)],motion='payload_han',description='Optional discreet figure support; thread elastic/soft tie around waist. Remove if a figure fits straps alone.')
    # Fit coupon contains actual pocket/pad contact dimensions but no mechanism.
    coupon=union(box(92,12,5,y=-36),box(14,78,5,x=-39,y=-3),box(14,78,5,x=39,y=-3))
    coupon=union(coupon,box(92,8,3,y=-45))
    add('00_dock_fit_coupon',coupon,description='Print with one tray first. 64 mm opening; accepts tray locating rim with nominal 0.4 mm side clearance.',color='#d78c32')
    holes_coupon=box(115,28,8)
    for x,diam in zip([-43,-22,0,22,44],[8.1,8.2,8.3,15.1,15.3]):holes_coupon=cut(holes_coupon,cyl(diam/2,10,x,0,-1))
    add('00_bearing_fit_coupon',holes_coupon,description='Left-to-right holes 8.1/8.2/8.3/15.1/15.3 mm. Measure actual print and hardware; avoid global scaling.',color='#d78c32')

def generic_parts():
    join=holes(box(52,16,4),[(-18,0),(18,0)])
    add('02_joint_strap',join,16,description='M3 joining strap for deck/base quadrant seams; positions shown in assembly drawing.')
    # Flexible universal brackets; screw/insert choice remains at assembly.
    lb=union(box(28,24,4,y=0),box(28,4,24,y=10))
    lb=holes(lb,[(-8,-4),(8,-4)])
    for x in [-8,8]:lb=cut(lb,axis_cyl(1.7,7,(x,7,16),(0,1,0)))
    add('03_m3_angle_bracket',lb,8,description='Deck/frame fixing or switch-board support, 3.4 mm holes.')
    # Universal board mounts with slots and tie channels, avoids invented UNO hole pattern.
    board=box(108,70,3)
    for x in [-40,-20,0,20,40]:
        board=cut(board,box(3.5,52,5,x=x,z=-1))
    board=holes(board,[(x,y) for x in [-45,45] for y in [-27,27]])
    add('50_electronics_mounting_tray',board,2,placements=[pos(x,85,18) for x in [-126,126]],description='108x70 slotted board tray; insulated standoffs/nylon ties. Reserved bay each 110x72x50; keep wires inside.',color='#313d44')
    spacer=holes(box(10,10,12),[(0,0)])
    add('51_electronics_standoff',spacer,8,placements=[pos(cx+x,85+y,6) for cx in [-126,126] for x in [-45,45] for y in [-27,27]],description='M3 through bolts, controller underside clear of metal fasteners.')
    FLOOR_HOLES.extend([(cx+x,85+y) for cx in [-126,126] for x in [-45,45] for y in [-27,27]])
    # Adjustable switch mount for common miniature lever microswitch; drill final switch pattern.
    sb=union(box(32,22,4),box(32,4,24,y=9))
    for x in [-9,9]:sb=cut(sb,box(3.4,12,6,x=x,y=-2,z=-1))
    for x in [-9,9]:sb=cut(sb,axis_cyl(1.3,7,(x,6,14),(0,1,0)))
    add('52_adjustable_switch_bracket',sb,7,description='18 mm switch-hole pitch is provisional; elongated base holes. Match actual switch and striker before use.')
    striker=union(box(22,12,4),box(6,12,22,x=8))
    striker=holes(striker,[(-5,0)])
    add('53_limit_switch_striker',striker,5,description='Adjustable mechanical flag for X A/B, Z upper/lower, and independent Z-clear permission switch.')
    # cable clips printed as open U, secured by one M3.
    clip=union(box(22,12,3),box(3,12,9,x=-7,z=3),box(3,12,9,x=7,z=3))
    clip=holes(clip,[(0,0)])
    add('54_wire_clip',clip,12,'PETG',description='Loose wire routing clips; keep wiring clear of both swept motion envelopes.')
    # guarded pit: four corner columns hold 1.5 mm clear sheet in slots, removable lid.
    guard=union(box(24,24,6),box(12,12,128,z=6))
    guard=cut(guard,box(1.8,6,127,x=0,y=3,z=7),box(6,1.8,127,x=3,y=0,z=7))
    guard=holes(guard,[(-9,-9)],1.7,z=-1,h=8)
    guard=holes(guard,[(-3,-3)],1.3,z=124,h=11)
    add('55_clear_guard_corner',guard,4,'PETG','Upright, brim as needed','Holds 1.5 mm PETG sheet; cut panels after measuring assembled slot spacing. Fit guard interlock before automatic operation.',placements=[pos(x,y,210,rz=a) for x,y,a in [(-68,-63,0),(68,-63,90),(68,63,180),(-68,63,270)]],color='#6c7780')
    lid=cut(box(148,138,4),box(127,117,6,z=-1))
    lid=holes(lid,[(x,y) for x in [-71,71] for y in [-66,66]])
    add('56_clear_guard_lid_frame',lid,1,'PETG',description='Screw a measured clear sheet lid to frame, or lift entire guard for manual figure play. Automation requires guards closed.',placements=[pos(0,0,344)],color='#6c7780')
    hw('clear_guard_lid_sheet',box(148,138,1.5,z=348),'#c8dce8')
    foot=cut(cyl(10,8),cyl(1.7,10,z=-1),cyl(3.2,3.2,z=-.1))
    places=[pos(x,y,-8) for x in [-150,150] for y in [-140,140]]
    add('62_base_and_stair_foot',foot,4,'TPU or bought rubber feet','Flat','8 mm feet clear underside joint straps. Rear balcony uses its own support feet; table plane z=-8.',placements=places,color='#1a2024')
    FLOOR_HOLES.extend([(x,y) for x in [-150,150] for y in [-140,140]])

def plates():
    """Movie-informed circular grille on the established rectangular mechanism chassis.

    The 120 mm clear mouth is a toy packaging choice, not a film measurement.
    Distinct rear/front quadrants avoid R1's unused front tower cut-outs.
    """
    floor_abs={(round(abs(x),4),round(abs(y),4)) for x,y in FLOOR_HOLES if abs(x)>2 and abs(y)>2}
    floor_abs.update([(18,40),(18,100),(40,18),(100,18)])
    base=cq.Workplane('XY').polyline([(0,0),(190,0),(190,120),(140,170),(0,170)]).close().extrude(6).val()
    base=holes(base,list(floor_abs))
    base=cut(base,cyl(10,8,0,100,-1))
    floor_outline=cq.Workplane('XY').polyline([(-140,-180),(140,-180),(200,-120),(200,120),(140,180),(-140,180),(-200,120),(-200,-120)]).close().extrude(8).val()
    deck=cut(floor_outline,cyl(60,10,z=-1))
    bolt_holes=list(DECK_HOLES)
    for t in [-145,-70,70,145]:
        bolt_holes.extend([(-18,t),(18,t),(t,-18),(t,18)])
    bolt_holes += [(x,y) for x in [-77,77] for y in [-72,72]]
    collar_holes=[(67*math.cos(math.radians(a)),67*math.sin(math.radians(a))) for a in [45,135,225,315]]
    bolt_holes += collar_holes
    for x in [-175,175]:
        for y in [-90,90]:
            a=math.atan2(y,x)
            bolt_holes += [(x-7*math.cos(a)-10*math.sin(a),y-7*math.sin(a)+10*math.cos(a)),(x-7*math.cos(a)+10*math.sin(a),y-7*math.sin(a)-10*math.cos(a))]
            deck=cut(deck,cyl(4,10,x,y,-1))
    bolt_holes += [(-175,-35),(-155,-35),(-37,135),(37,135)]
    deck=cut(deck,cyl(4,10,-165,-35,-1))
    deck=holes(deck,bolt_holes)
    # Only the rear (+Y) receives the mechanism's tower/guide clearance.
    for x in [-60,60]:deck=cut(deck,box(21,25,10,x=x,y=100,z=-1))
    for x in [-34,0,34]:deck=cut(deck,cyl(4.5,10,x,100,-1))
    # Keep solid lands at guard, structural joint bolts, rear mechanism and console.
    lands=[]
    lands += [box(28,28,12,x=x,y=y,z=-2) for x in [-68,68] for y in [-63,63]]
    lands += [box(25,29,12,x=x,y=100,z=-2) for x in [-60,60]]
    lands += [cyl(7,12,x,100,-2) for x in [-34,0,34]]
    lands += [cyl(5.2,12,x,y,-2) for x,y in bolt_holes]
    lands += [cyl(28,12,x=-165,y=-35,z=-2)]
    lands_shape=union(*lands)
    # Extra 0.3 mm around opaque lands prevents the raised translucent keys binding.
    tongue_lands=[]
    for land in lands:
        lb=land.BoundingBox()
        tongue_lands.append(box(lb.xlen+.6,lb.ylen+.6,12,x=(lb.xmin+lb.xmax)/2,y=(lb.ymin+lb.ymax)/2,z=-2))
    tongue_keepout=union(*tongue_lands)
    # Cut three bands of narrow radial slots. Each band is connected by circular ribs.
    bands=[(77,99),(105,129),(135,159)]
    tongues=[]
    for inner,outer in bands:
        for a in range(5,360,5):
            if a%90==0:continue
            slot=box(3.2,outer-inner,12,y=(inner+outer)/2,z=-2).rotate((0,0,0),(0,0,1),a-90)
            slot=slot.cut(lands_shape)
            deck=deck.cut(slot)
            tongue=box(2.6,outer-inner-.6,6.2,y=(inner+outer)/2,z=1.2).rotate((0,0,0),(0,0,1),a-90)
            tongue=tongue.cut(tongue_keepout)
            if tongue.Volume()>0: tongues.append(tongue)
    deck=deck.clean()
    # Recess backing quadrants into the underside, 0.2 mm deeper than diffuser thickness.
    backing=cut(cyl(160,1.2),cyl(76,1.4,z=-.1))
    backing=backing.cut(lands_shape)
    # Four 1 mm radial separation lanes leave robust full-depth deck ribs on the seams.
    backing=backing.cut(box(1,330,3,z=-1)).cut(box(330,1,3,z=-1)).clean()
    keyed_backing=union(backing,*tongues)
    quadrants=[(1,1,'NE'),(-1,1,'NW'),(-1,-1,'SW'),(1,-1,'SE')]
    for sx,sy,name in quadrants:
        b=base
        if sx<0:b=b.mirror('YZ')
        if sy<0:b=b.mirror('XZ')
        mask=box(200,180,12,x=sx*100,y=sy*90,z=-2)
        d=deck.intersect(mask).clean()
        diffuser=keyed_backing.intersect(mask).clean()
        # Pocket cutter follows this exact backing footprint, with 0.2 mm vertical relief.
        pocket_base=backing.intersect(mask).clean()
        pocket=pocket_base.fuse(pocket_base.translate((0,0,.2))).clean()
        d=d.cut(pocket).clean()
        add('04_base_'+name,b,placements=[pos()],description='Retained R1 base quadrant and mechanical hole pattern; six mm thick.')
        add('05_deck_'+name,d,material='PLA or PETG',placements=[pos(0,0,202)],description='R2 stage quadrant, eight mm thick. 120 mm circular mouth; three radial grille bands; rear tower holes only. Actual canopy/console wire feedthroughs included.',color='#252e34')
        add('07_grille_diffuser_'+name,diffuser,material='Translucent natural or amber PETG',orientation='Flat backing down; raised keys upward, no supports',placements=[pos(0,0,202)],description='1.2 mm backing in a 1.4 mm underside recess plus translucent 2.6 mm-wide keys rising through the 3.2 mm grille slots. Key tops z209.4, 0.6 mm below deck; 0.3 mm nominal side clearance. Makes glow visible at shallow viewing angles. Guard, screw and mechanism lands clear; dry-fit before adhesive.',color='#ff9a31')
    # Two half collars preserve removable deck assembly and give the mouth a thick dark rim.
    collar=cut(cyl(74,6),cyl(60,8,z=-1))
    collar=holes(collar,collar_holes)
    collar=cut(collar,*[cyl(3.2,3.2,x,y,3) for x,y in collar_holes])
    for sign,name in [(1,'right'),(-1,'left')]:
        c=collar.intersect(box(75,150,8,x=sign*37.5,z=-1)).clean()
        add('08_circular_pit_collar_'+name,c,material='PETG',placements=[pos(0,0,210)],description='Circular mouth collar: 148 mm OD, 120 mm ID, 6 mm high. Two M3 counterbored mounts per half on radius67. Tray-corner radial clearance nominal4.03 mm.',color='#20272c')
    # Twenty-four individually wired pixel cups, two at each of three radii per quadrant.
    light=box(18,26,5)
    light=cut(light,box(13.5,22.6,4,z=1.2),box(4,28,3,z=2))
    # Five mm open corner standoffs increase LED-to-diffuser mixing distance.
    for x in [-7.5,7.5]:
        for y in [-11.5,11.5]:light=union(light,box(3,3,5,x=x,y=y,z=5))
    light_places=[]
    # Rear pixels avoid the bearing housings and tower-post envelope.
    floor_angles={88:[30,150,210,240,300,330],96:[12,168],117:[25,45,135,155,210,240,300,330],147:[30,60,120,150,210,240,300,330]}
    for r,angles in floor_angles.items():
        for a in angles:
            light_places.append(pos(r*math.cos(math.radians(a)),r*math.sin(math.radians(a)),192,rz=a-90))
    add('06_led_window_cup',light,24,'PETG','Bottom down','Nominal 13.5 x 22.6 mm cavity for one bare strip segment or pixel. 5 mm open standoffs bond to underside lands/diffuser at z202; body bottom192. Approx7 mm LED-face to backing depends on actual strip. Verify optical spread, retention and strain relief; ideal uniform glow is not validated.',light_places,color='#292f34')
    locs=[]
    for z,ts in [(-4,[-100,-40,40,100]),(198,[-145,-70,70,145])]:
        for t in ts:locs.extend([pos(0,t,z),pos(t,0,z,rz=90)])
    PARTS['02_joint_strap']['placements']=locs
    PARTS['02_joint_strap']['qty']=16


def scenery():
    try:
        from scenery_source import build_scenery
    except ImportError:
        print('Scenery module absent; generate again after scenery_source.py is present',file=sys.stderr);return
    for name,data in build_scenery().items():
        shape=data['shape'];places=[]
        for loc in data.get('assembly',[]):
            x,y,z=loc.get('xyz',[0,0,0])
            places.append(pos(x,y,z,rx=loc.get('rotate_x_deg',0),rz=loc.get('rotate_z_deg',0)))
        if 'carbonite' in name:
            places=[pos(110,0,75,rx=90)]
        add('70_'+name,shape,data.get('qty',1),data.get('material','PLA or PETG'),data.get('orientation','Largest flat face down'),data.get('description',''),places,
            data.get('color','#8a9296' if 'carbonite' in name else '#303941'),motion='payload_carbonite' if 'carbonite' in name else None)

def build():
    PARTS.clear();HARDWARE.clear();FLOOR_HOLES.clear();DECK_HOLES.clear()
    walls_and_interfaces();z_mechanism();x_mechanism();trays();generic_parts();plates();scenery()
    return PARTS,HARDWARE

def export_all():
    build(); reports=[]; records=[]
    checkroot=ROOT/'verification'/'per_part';checkroot.mkdir(parents=True,exist_ok=True)
    for idx,(name,item) in enumerate(PARTS.items()):
        print(f'{idx+1}/{len(PARTS)} {name}',flush=True)
        temp=ROOT/'_export_temp'/name
        if temp.exists():shutil.rmtree(temp)
        report=export_bundle(item['shape'],temp,name,'R2',mesh_formats=('stl',),metadata={'units':'mm','target':'bambulab','status':'concept'},linear_tolerance_mm=.04,angular_tolerance_rad=.15)
        if report['geometry_status']!='PASS':
            raise RuntimeError(f'Export failed: {name}: {report}')
        for f in temp.rglob('*.stl'):shutil.copy2(f,ROOT/'fabrication'/'stl'/f'{name}.stl')
        for f in temp.rglob('*.step'):shutil.copy2(f,ROOT/'cad'/'step'/f'{name}.step')
        svg_dest=ROOT/'previews'/'parts';svg_dest.mkdir(parents=True,exist_ok=True)
        for f in temp.rglob('*.svg'):shutil.copy2(f,svg_dest/f'{name}.svg')
        for f in report.get('files',[]):
            ext=Path(f['path']).suffix
            if ext=='.step':f['path']=f'cad/step/{name}.step'
            elif ext=='.stl':f['path']=f'fabrication/stl/{name}.stl'
            elif ext=='.svg':f['path']=f'previews/parts/{name}.svg'
        report['path_base']='Paths in files are relative to the project root; verified bytes were relocated without changes.'
        (checkroot/f'{name}.json').write_text(json.dumps(report,indent=2))
        bb=item['shape'].BoundingBox()
        rec={k:v for k,v in item.items() if k!='shape'}
        rec.update(name=name,bounds_mm=[bb.xlen,bb.ylen,bb.zlen],volume_mm3=item['shape'].Volume(),stl=f'fabrication/stl/{name}.stl',step=f'cad/step/{name}.step')
        rec['local_bounds_mm']=[[bb.xmin,bb.ymin,bb.zmin],[bb.xmax,bb.ymax,bb.zmax]]
        rec['world_bounds_mm']=[]
        for p in item['placements']:
            wb=transformed(item['shape'],p).BoundingBox()
            rec['world_bounds_mm'].append([[wb.xmin,wb.ymin,wb.zmin],[wb.xmax,wb.ymax,wb.zmax]])
        records.append(rec);reports.append({'name':name,'status':report['geometry_status']})
    (ROOT/'parts.json').write_text(json.dumps(records,indent=2))
    with (ROOT/'parts.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['part','quantity','material','x_mm','y_mm','z_mm','orientation','description','stl'])
        for r in records:w.writerow([r['name'],r['qty'],r['material'],*r['bounds_mm'],r['orientation'],r['description'],r['stl']])
    # True STEP assembly, in display-Han state. Hardware is reference envelope only.
    assy=cq.Assembly(name='CFC_375_R2_Han_display')
    for name,item in PARTS.items():
        for i,p in enumerate(item['placements']):
            assy.add(transformed(item['shape'],p),name=f'{name}_{i}')
    for i,h in enumerate(HARDWARE):assy.add(h['shape'],name=f'hardware_{i}')
    assy.save(str(ROOT/'cad'/'CFC_375_R2_assembly.step'))
    (ROOT/'verification'/'geometry_summary.json').write_text(json.dumps({'geometry_status':'PASS','part_count':len(reports),'checks':reports,'units':'mm','linear_deflection_mm':.04,'angular_deflection_rad':.15,'physical_test':'not_run','slicer_preview':'not_run'},indent=2))
    shutil.rmtree(ROOT/'_export_temp',ignore_errors=True)
    print(f'COMPLETE: {len(reports)} valid single-solid STL/STEP parts',flush=True)

if __name__=='__main__':export_all()
