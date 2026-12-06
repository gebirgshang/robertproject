"""Rebuild RC-00 in millimetres. Requires cadquery-ocp-novtk 8.0.1.1.0.

Coordinates: X from input to output axis, Y toward the output stub, Z up.
The DWG plan origin is (400.05082, 218.18090), elevation Z0 is 454.60947.
"""
import math
from pathlib import Path
from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax1, gp_Ax2, gp_Trsf
from OCP.GC import GC_MakeArcOfCircle
from OCP.BRep import BRep_Builder
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_MakeFace, BRepBuilderAPI_Transform)
from OCP.BRepPrimAPI import (BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakeCone, BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse, BRepAlgoAPI_Common
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.TopoDS import TopoDS_Compound
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.BRepCheck import BRepCheck_Analyzer
from export import export_assembly

OUT = Path(__file__).resolve().parent
PI = math.pi
H = 206.428571
parts = []


def part(pos, name, category, material, shape, explode=(0, 0, 0)):
    if shape.IsNull() or not BRepCheck_Analyzer(shape).IsValid():
        raise ValueError(f"Invalid B-rep: {name}")
    parts.append(dict(pos=pos, name=name, category=category, material=material,
                      shape=shape, explode=explode))


def box(x, y, z, w, d, h):
    return BRepPrimAPI_MakeBox(gp_Pnt(x,y,z), w,d,h).Shape()


def cyl(r, length, origin, axis=(0,1,0)):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*origin),gp_Dir(*axis)),r,length).Shape()


def cut(body, *tools):
    for tool in tools:
        body = BRepAlgoAPI_Cut(body, tool).Shape()
    return body


def union(*items):
    shape = items[0]
    for item in items[1:]:
        shape = BRepAlgoAPI_Fuse(shape,item).Shape()
    clean = ShapeUpgrade_UnifySameDomain(shape, True, True, True)
    clean.Build()
    return clean.Shape()


def compound(items):
    shape = TopoDS_Compound()
    builder = BRep_Builder()
    builder.MakeCompound(shape)
    for item in items:
        builder.Add(shape,item)
    return shape


def wire(points):
    """A pair (midpoint, endpoint) denotes a circular arc."""
    w = BRepBuilderAPI_MakeWire()
    start = current = gp_Pnt(*points[0])
    for point in points[1:]:
        if isinstance(point[0], tuple):
            mid,end = map(lambda v:gp_Pnt(*v),point)
            edge = BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(current,mid,end).Value()).Edge()
        else:
            end = gp_Pnt(*point)
            edge = BRepBuilderAPI_MakeEdge(current,end).Edge()
        w.Add(edge)
        current = end
    if current.Distance(start)>1e-7:
        w.Add(BRepBuilderAPI_MakeEdge(current,start).Edge())
    return w.Wire()


def prism(points, v):
    return BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(wire(points)).Face(),gp_Vec(*v)).Shape()


def rotated(shape, origin, axis, angle):
    tr=gp_Trsf()
    tr.SetRotation(gp_Ax1(gp_Pnt(*origin),gp_Dir(*axis)),angle)
    return BRepBuilderAPI_Transform(shape,tr,True).Shape()


def turned(x, z, section):
    # Section is a closed sequence of (axial Y, radius).
    face=BRepBuilderAPI_MakeFace(wire([(x+r,y,z) for y,r in section])).Face()
    return BRepPrimAPI_MakeRevol(face,gp_Ax1(gp_Pnt(x,0,z),gp_Dir(0,1,0))).Shape()


def hexagon(x,y,z,r,depth,axis='z'):
    coords=[(r*math.cos(i*PI/3),r*math.sin(i*PI/3)) for i in range(6)]
    if axis=='z':
        return prism([(x+a,y+b,z) for a,b in coords],(0,0,depth))
    return prism([(x+a,y,z+b) for a,b in coords],(0,depth,0))


def round_base(x0,x1,y0,y1,z,r,h):
    k=1-math.sqrt(.5)
    return prism([(x0+r,y0,z),(x1-r,y0,z),((x1-k*r,y0+k*r,z),(x1,y0+r,z)),
        (x1,y1-r,z),((x1-k*r,y1-k*r,z),(x1-r,y1,z)),(x0+r,y1,z),
        ((x0+k*r,y1-k*r,z),(x0,y1-r,z)),(x0,y0+r,z),
        ((x0+k*r,y0+k*r,z),(x0+r,y0,z))],(0,0,h))


def roof_profile(left, radius, bottom, left_height, y, depth):
    def roof(deg):
        a=math.radians(deg)
        return (160+radius*math.cos(a),y,H+radius*math.sin(a))
    return prism([(left,y,bottom),(160+radius,y,bottom),roof(0),
        (roof(62.5),roof(125)),(left,y,left_height)],(0,depth,0))


# DWG 37B–398 and 353–355: arc, sloping cover, split flange and footprint.
flange_locations=[(x,y,5.5) for x in (-82.143,325) for y in (-62.5,0,62.5)]
flange_locations += [(72.857,y,6.6) for y in (-65.714,65.714)]
base=round_base(-100.714,343.571,-82.5,82.5,0,17.143,28.571)
base=cut(base,*[cyl(7,31,(x,y,-1),(0,0,1)) for x in (-82.143,325) for y in (-62.5,62.5)])
outer=roof_profile(-63.571,146.428571,26,275,-82.5,165)
flange=round_base(-100.714,343.571,-82.5,82.5,H-17.143,17.143,34.286)
cast=union(outer,base,flange)
cast=cut(cast,roof_profile(-52.143,135,28.571,266,-48.571,97.142))
# Bearing pockets follow the designated catalogue outer diameters.
for x,r in [(0,31),(160,40)]:
    cast=cut(cast,cyl(r,190,(x,-95,H)))
for x,y,r in flange_locations:
    cast=cut(cast,cyl(r,100,(x,y,H-50),(0,0,1)))
    if x==72.857:
        # Side-access pockets leave a full crown above the two central bolts.
        for bottom in (H+40,H-60):
            slot=union(cyl(13.5,20,(x,y,bottom),(0,0,1)),
                       box(x-13.5,y if y>0 else y-30,bottom,27,30,20))
            cast=cut(cast,slot)
for x,rad in [(0,52.857),(160,67.143)]:
    for side in (-1,1):
        for i in range(4):
            a=(i+.5)*PI/2
            cast=cut(cast,cyl(4.3,18,(x+rad*math.cos(a),side*65,H+rad*math.sin(a)),(0,side,0)))
lower=BRepAlgoAPI_Common(cast,box(-150,-150,-1,520,300,H+1)).Shape()
upper=BRepAlgoAPI_Common(cast,box(-150,-150,H,520,300,200)).Shape()
# Elevation ribs 3C2–3C4. The rear face is inferred symmetrically.
for x,z0,z1,top in [(0,28.571,140.714,False),(160,28.571,126.429,False),
                     (160,286.429,352.857,True)]:
    for side in (-1,1):
        a=side*81.8
        b=side*91
        rib=prism([(x-5.714,a,z0),(x-5.714,b,z0),(x-5.714,a,z1)],(11.428,0,0))
        if top: upper=union(upper,rib)
        else: lower=union(lower,rib)
slope=math.atan2(51.429,139.57)

inspection_opening=rotated(round_base(-16,55,-25,25,262,4,50),
                           (-24.18,0,289.51),(0,1,0),-slope)
upper=cut(upper,inspection_opening)
lower=cut(lower,cyl(16,25,(-70,0,102.857),(1,0,0)),
          cyl(7,22,(290,0,47.143),(1,0,0)))
part(1,"Lower housing and mounting foot","Housing","casting",lower,(0,0,-40))
part(2,"Arched upper housing","Housing","cover",upper,(0,0,135))

# The 18:81 tooth pair is a reconstruction from ratio and centre distance.
# The two diagonal marks 2E7–2E8 suggest tan(beta)=0.2.
z1,z2=18,81
mt=320/(z1+z2)
beta=math.atan(.2)
mn=mt*math.cos(beta)
alpha=math.atan(math.tan(math.radians(20))/math.cos(beta))


def tooth_wire(teeth, y, phase, x):
    pitch=mt*teeth/2
    rb=pitch*math.cos(alpha)
    root=pitch-1.25*mn
    tip=pitch+mn
    lower=max(root,rb)
    period=2*PI/teeth
    def half(r):
        t=math.acos(min(1,rb/r))
        return PI/(2*teeth)+math.tan(alpha)-alpha-(math.tan(t)-t)
    def p(r,a):
        return (x+r*math.cos(a+phase),y,H+r*math.sin(a+phase))
    w=BRepBuilderAPI_MakeWire()
    def line(a,b):
        w.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge())
    def arc(a,b,c):
        w.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(gp_Pnt(*a),gp_Pnt(*b),gp_Pnt(*c)).Value()).Edge())
    for i in range(teeth):
        a=i*period
        angle=half(lower)
        if lower>root: line(p(root,a-angle),p(lower,a-angle))
        # Two arcs per flank interpolate five points on the involute.
        radii=[lower+(tip-lower)*j/4 for j in range(5)]
        left=[p(r,a-half(r)) for r in radii]
        right=[p(r,a+half(r)) for r in reversed(radii)]
        arc(*left[:3]); arc(*left[2:])
        arc(left[-1],p(tip,a),right[0])
        arc(*right[:3]); arc(*right[2:])
        if lower>root: line(p(lower,a+angle),p(root,a+angle))
        arc(p(root,a+angle),p(root,a+period/2),p(root,a+period-angle))
    return w.Wire()


def gear(teeth,width,x,hand,phase):
    pitch=mt*teeth/2
    loft=BRepOffsetAPI_ThruSections(True,False,1e-4)
    loft.CheckCompatibility(False)
    for j in range(5):
        y=width*(j/4-.5)
        loft.AddWire(tooth_wire(teeth,y,phase+hand*y*math.tan(beta)/pitch,x))
    loft.Build()
    return loft.Shape()


def key_shape(x,y,z,width,length,height):
    r=width/2
    return prism([(x-r,y+r,z),((x,y,z),(x+r,y+r,z)),(x+r,y+length-r,z),
        ((x,y+length,z),(x-r,y+length-r,z))],(0,0,height))


input_key=key_shape(0,-176,H+15,12,70,8)
output_key=key_shape(160,93,H+19.5,14,90,9)
wheel_key=key_shape(160,-20,H+24.57,8,40,7)
shaft=turned(0,H,[(-182.214,0),(-182.214,18.5),(-180.714,20),(-66,20),
    (-66,15),(-48.75,15),(-48.75,25.714),(-34.286,25.714),(-34.286,20),
    (34.286,20),(34.286,25.714),(48.75,25.714),(48.75,15),(66,15),(66,0)])
print("Forming helical pinion",flush=True)
pinion=union(gear(z1,68.571,0,1,0),shaft)
part(3,"Integral pinion shaft","Transmission","gear",cut(pinion,input_key),(-20,-55,30))
driven=turned(160,H,[(-68.5,0),(-68.5,20),(-48.75,20),(-48.75,35.714),
    (-32.143,35.714),(-32.143,28.571),(32.143,28.571),(32.143,35.714),
    (48.75,35.714),(48.75,20),(68.5,20),(68.5,25),(185.32,25),
    (186.817,23.5),(186.817,0)])
part(4,"Driven shaft","Transmission","steel",cut(driven,output_key,wheel_key),(0,80,40))
print("Forming helical wheel",flush=True)
wheel=gear(z2,64.286,160,-1,0) # odd wheel: gap centred on the negative X axis
wheel=cut(wheel,cyl(28.571,68,(160,-34,H)),wheel_key)
for side in (-1,1):
    relief=turned(160,H,[(side*11.429,48.571),(side*34,48.571),(side*34,91.429),(side*11.429,91.429)])
    wheel=cut(wheel,relief)
part(5,"Recessed helical wheel","Transmission","gear",wheel,(0,0,40))

for x,rad,bolt_r,open_side,small in [(0,65.714,52.857,-1,True),(160,80,67.143,1,False)]:
    for side in (-1,1):
        through=side==open_side
        pos=(7 if through else 6) if small else (9 if through else 8)
        bore=(20 if small else 25) if through else 0
        section=[(82.5,bore),(82.5,rad-1.2),(83.7,rad),(97.9,rad),(99.643,rad-1.743)]
        if through:
            seal_r=31 if small else 36
            if small:
                section += [(99.643,seal_r),(91.643,seal_r),(91.643,bore)]
            else:
                # Inboard seat clears the full-length keyed output projection.
                section[0]=(82.5,seal_r)
                section += [(99.643,29.6),(90.5,29.6),(90.5,seal_r)]
        else: section.append((99.643,0))
        cap=turned(x,H,[(side*y,r) for y,r in section])
        fasteners=[]
        for i in range(4):
            a=PI/4+i*PI/2
            cx,cz=x+bolt_r*math.cos(a),H+bolt_r*math.sin(a)
            cap=cut(cap,cyl(4.6,20,(cx,side*81,cz),(0,side,0)))
            fasteners.extend([hexagon(cx,side*101.3,cz,7.4 if small else 8.2,side*6.6,'y'),
                cyl(7.7 if small else 8.5,1.66,(cx,side*99.643,cz),(0,side,0)),
                cyl(4,29,(cx,side*72.3,cz),(0,side,0))])
        label=('Input' if small else 'Output')+(' open cover' if through else ' blind cover')
        offset=(0,side*(80 if through else 115),0)
        part(pos,label,"Bearing covers","cap",cap,offset)
        part(pos,label+" screws and washers","Bearing covers","fastener",compound(fasteners),(0,side*(abs(offset[1])+18),0))
        if through:
            shift=0 if small else -9.143
            seal=turned(x,H,[(side*(y+shift),r) for y,r in [(91.643,bore),(92.6,bore+2),(96,bore+2),
                (97.5,bore),(99.643,bore+1),(99.643,seal_r),(91.643,seal_r)]])
            part(12 if small else 13,label+" radial seal","Seals and keys","rubber",seal,(0,side*65,0))
        # Bearing envelope is nominal. Cone, cup and rollers are schematic.
        ri,ro,w=(15,31,17.25) if small else (20,40,19.75)
        start=48.75
        def race(profile):
            return turned(x,H,[(side*(start+w-y),r) for y,r in profile])
        inner=race([(0,ri),(0,ri+2.7),(w-2,ri+5.1),(w-2,ri+7),(w,ri+7),(w,ri)])
        cup=race([(0,ro-6.3),(0,ro),(w-1.5,ro),(w-1.5,ro-3.5)])
        rollers=[]
        for i in range(16 if small else 18):
            a=2*PI*i/(16 if small else 18)
            r=(ri+ro)/2-1.25
            origin=(x+r*math.cos(a),side*(start+w-1.6),H+r*math.sin(a))
            direction=gp_Dir(.15*math.cos(a),-side,.15*math.sin(a))
            rollers.append(BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(*origin),direction),2.65 if small else 3.7,
                 3.35 if small else 4.35,w-5).Shape())
        part(10 if small else 11,("30206" if small else "30208")+(" front" if side<0 else " rear")+" bearing",
             "Bearings","bearing",compound([inner,cup,*rollers]),(0,side*42,20))

for pos,name,key,vec in [(14,"Wheel key 8 x 7 x 40",wheel_key,(0,40,80)),
    (15,"Input key 12 x 8 x 70",input_key,(-20,-55,50)),(16,"Output key 14 x 9 x 90",output_key,(0,80,65))]:
    part(pos,name,"Seals and keys","steel",key,vec)

for i,(x,y,r) in enumerate(flange_locations):
    large=r>6
    reach=40 if large else 17.143
    z=H+reach
    screw=union(cyl(6 if large else 5,2*reach+14,(x,y,H-reach-12),(0,0,1)),
        hexagon(x,y,z+1.8,12.85 if large else 11.43,9.3 if large else 7.5))
    nut=cut(hexagon(x,y,H-reach-9.5,12 if large else 10,8),cyl(6 if large else 5,12,(x,y,H-reach-11),(0,0,1)))
    washers=[cut(cyl(r+4.2,1.8,(x,y,v),(0,0,1)),cyl(r,2,(x,y,v-.1),(0,0,1))) for v in (z,H-reach-1.8)]
    part(17,f"Split flange fastener {i+1}","Flange hardware","fastener",compound([screw,nut,*washers]),(0,0,170))

# Two lifting eyes and sloped inspection plate from the elevation.
for x,z,pad in [(-45,315,289.286),(286.429,332.143,306.429)]:
    ring=cut(cyl(20,12,(x,-6,z)),cyl(10.714,16,(x,-8,z)))
    pad_bottom=275 if x<0 else 241.5
    foot=box(x-15.714,-13,pad_bottom,31.428,26,pad-pad_bottom+8.57)
    # Trim the foot to the outside of the cover.
    foot=cut(foot,outer)
    part(18,("Input" if x<0 else "Output")+" lifting eye","Accessories","cap",union(foot,ring),(0,0,140))
plate_origin=(-24.18,0,289.51)
plate=cut(round_base(-24.18,64.4,-35,35,289.51,5,12.86),cyl(8,15,(20,0,289),(0,0,1)))
plug=union(cyl(11.43,18.5,(20,0,302.37),(0,0,1)),hexagon(20,0,320.87,17.14,10))
plate_screws=compound([hexagon(x,y,302.37,5.5,5) for x in (-15,55) for y in (-25,25)])
for name,shape,mat in [("Inspection plate",plate,"cap"),("Oil filler plug",plug,"fastener"),("Inspection screws",plate_screws,"fastener")]:
    part(18,name,"Accessories",mat,rotated(shape,plate_origin,(0,1,0),-slope),(0,0,160))
part(18,"Oil level sight glass","Accessories","brass",cut(cyl(24,16,(-79.571,0,102.857),(1,0,0)),
     cyl(17,18,(-80,0,102.857),(1,0,0))),(-35,0,-25))
part(18,"Sight glass lens","Accessories","glass",cyl(17,4,(-78,0,102.857),(1,0,0)),(-35,0,-25))
drain_face=(317.858571,0,47.143)
drain_head=rotated(hexagon(*drain_face,10,12.85),drain_face,(0,1,0),PI/2)
drain=union(cyl(12.85,11.43,(306.428571,0,47.143),(1,0,0)),drain_head)
part(18,"Oil drain plug","Accessories","fastener",drain,(35,0,-25))
export_assembly(parts,OUT)

