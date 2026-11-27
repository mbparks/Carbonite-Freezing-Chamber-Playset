from pathlib import Path
import sys
from xml.sax.saxutils import escape
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from portable_support import register_pdf_font_pair

out=Path(__file__).parent
font_regular,font_bold=register_pdf_font_pair()
W,H=600,900
c=Canvas(str(out/'wiring-overview.pdf'),pagesize=(432,648))
c.setTitle('Carbon-Freezing Chamber - Power and Interlock Wiring')
c.setAuthor('Project design package')
c.scale(.72,.72)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="6in" height="9in" viewBox="0 0 600 900">']

def rect(x,y,w,h,fill='#FFFFFF',stroke='#CCD3D8',r=7):
 c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke));c.setLineWidth(1)
 c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=1)
 svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')

def line(x1,y1,x2,y2,color='#50616E',width=1.6):
 c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.line(x1,H-y1,x2,H-y2)
 svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')

def text(x,y,s,size=13,bold=False,color='#23313D',anchor='start'):
 f=font_bold if bold else font_regular
 c.setFont(f,size);c.setFillColor(HexColor(color))
 if anchor=='middle':c.drawCentredString(x,H-y,s)
 else:c.drawString(x,H-y,s)
 svg.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{color}">{escape(s)}</text>')

def node(x,y):
 c.setFillColor(HexColor('#23313D'));c.circle(x,H-y,3,stroke=0,fill=1)
 svg.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#23313D"/>')

def box(x,y,w,h,lines,fill='#FFFFFF',size=13):
 rect(x,y,w,h,fill)
 total=len(lines)*16
 for i,s in enumerate(lines): text(x+w/2,y+(h-total)/2+12+i*16,s,size,i==0,anchor='middle')

rect(0,0,600,900,'#F5F3EE','#F5F3EE',0)
text(24,33,'POWER & INTERLOCK WIRING',23,True)
text(24,55,'Carbon-Freezing Chamber R2  |  Module plan  |  No firmware supplied',12)

rect(18,76,564,256)
text(32,99,'1  POWER DISTRIBUTION',14,True)
box(32,118,122,52,['12 V DC / 5 A','External adapter'],'#FAEBD6')
box(177,118,134,52,['F1 4 A + MASTER','Preliminary fuse'],'#FAEBD6')
line(154,144,177,144,'#B77521',2)
line(311,144,337,144,'#B77521',2);node(337,144)
line(337,130,337,246,'#B77521',2)
box(394,110,171,42,['UNO VIN / barrel'],'#EAF1F6')
line(337,130,394,130,'#B77521',2)
box(354,174,83,44,['STOP NC','Motor +'],'#FBE3DD',12)
box(468,174,97,44,['VMOT','Both drivers'],'#EAF1F6',12)
line(337,196,354,196,'#B77521',2);line(437,196,468,196,'#B77521',2)
box(354,227,102,42,['5 V BUCK'],'#EAF1F6')
box(481,227,84,42,['LEDs'],'#FAEBD6')
line(337,246,354,246,'#B77521',2);line(456,246,481,246,'#B77521',2)
text(32,195,'Ground stays connected.',12,True)
text(32,214,'Controller and LEDs stay',12)
text(32,232,'powered when STOP opens.',12)
text(32,287,'At each driver: 100 uF / 25 V across VMOT and GND.',12)
text(32,305,'All grounds common. LED 5 V is separate from the UNO 5 V pin.',12)

rect(18,345,564,172)
text(32,369,'2  GUARDS: HARDWARE RESET / SLEEP INHIBIT',14,True)
box(32,388,78,44,['UNO 5 V'],'#EAF1F6',12)
box(129,388,101,44,['PIT GUARD','Closed = secure'],'#E7F2EB',11)
box(250,388,110,44,['REAR COVER','Closed = secure'],'#E7F2EB',11)
box(435,388,130,44,['RESET + SLEEP','Both drivers'],'#EAF1F6',12)
line(110,410,129,410);line(230,410,250,410);line(360,410,435,410);node(395,410)
line(395,410,395,451)
rect(382,451,26,25,'#FFFFFF','#50616E',1)
text(420,468,'1 kohm',12)
line(395,476,395,489);line(383,489,407,489);line(387,494,403,494);line(391,499,399,499)
text(32,457,'GUARDED_5V is the shared node at the dot.',12,True)
text(32,477,'A2 reads it as INPUT, without a pull-up.',12)
text(32,497,'HIGH = secured; LOW = open guard / broken wire.',11)

rect(18,530,564,163)
text(32,553,'3  SHUTTLE PERMISSION AT THE LOW POSITION',14,True)
box(32,588,64,43,['D7'],'#EAF1F6')
box(122,588,150,43,['Z-CLEAR NO CONTACT','Closed only at CLEAR'],'#E7F2EB',11)
box(437,588,128,43,['X nENABLE'],'#EAF1F6')
line(96,609,122,609);line(272,609,437,609);node(358,609)
line(358,573,358,583);rect(345,583,26,17,'#FFFFFF','#50616E',1);line(358,600,358,609)
text(358,570,'UNO 5 V',11,True,anchor='middle');text(378,596,'10 kohm',11)
text(32,653,'Open contact or D7 HIGH disables X. D7 LOW requests X enable.',11)
text(32,674,'Z nENABLE connects to D6, with its own 10 kohm pull-up to 5 V.',11)

rect(18,706,564,139)
text(32,730,'4  OTHER CONNECTIONS',14,True)
text(32,752,'D2 / D3: Z STEP / DIR.  D4 / D5: X STEP / DIR.',12)
text(32,772,'MODE0 = 5 V, MODE1 = 5 V, MODE2 = GND: 1/8 microsteps.',12)
text(32,792,'D12 to 330 ohm to LED DIN.  1000 uF / 10 V across LED power.',12)
text(32,812,'A3 / A4: driver FAULT, INPUT without MCU pull-ups.',12)
text(32,832,'Full endstop / button wiring: pin-map.csv and the electronics chapter.',11)
text(24,867,'Guard / STOP removes Z holding torque. Verify power-loss restraint.',12,True)
text(24,885,'Functional overview; not a PCB schematic. Wiring and motion remain untested.',10)

svg.append('</svg>')
(out/'wiring-overview.svg').write_text('\n'.join(svg)+'\n')
c.showPage();c.save()
print('Wrote vector wiring-overview.svg and wiring-overview.pdf (6 x 9 inches).')
