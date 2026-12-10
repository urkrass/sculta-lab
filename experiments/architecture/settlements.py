"""Deterministic layout and parameters. Sculta generates all geometry."""
from dataclasses import asdict, dataclass
from math import acos, atan, cos, degrees, sin, sqrt
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game"))
from forms import Scene, star


@dataclass(frozen=True)
class Building:
    kind: str
    width: float
    depth: float
    wall_height: float
    roof_rise: float
    masonry: str
    roof_base: str
    roof_highlight: str
    bays: int
    chimney_count: int
    detail: int
    interior: bool = False


KINDS = ("cottage", "merchant", "outfitter", "storehouse", "watch")
PLASTERS = ("plaster", "plaster_mint", "plaster_ochre", "plaster_rose")
ROOFS = (("roof_green","roof_glaze"), ("roof_slate","roof_blue"),
         ("roof_iron","roof_clay"), ("roof_brown","roof_umber"))


def parameters(seed):
    rng = Random(seed)
    kind = KINDS[seed % len(KINDS)]
    specs = {
        "cottage": (3.7, 3.4, 2.55, 1.15, 2),
        "merchant": (4.65, 3.78, 3.72, 1.49, 3),
        "outfitter": (4.3, 4.13, 2.78, 1.75, 3),
        "storehouse": (4.8, 4.46, 3.21, 1.21, 3),
        "watch": (3.2, 2.75, 4.43, 1.68, 2),
    }
    w,d,h,r,bays = specs[kind]
    colors = ROOFS[rng.randrange(len(ROOFS))]
    return Building(kind, w+rng.uniform(-.25,.4), d+rng.uniform(-.22,.34),
                    h+rng.uniform(-.19,.34), r+rng.uniform(-.18,.31),
                    ("limestone" if kind in ("watch","storehouse") else rng.choice(PLASTERS)),
                    *colors, bays, 1 + int(kind in ("merchant","outfitter") and seed%2==0), rng.randrange(2,4))


APOTHECARY = Building("apothecary", 5.4, 4.3, 3.5, 1.58, "plaster_mint",
                      "roof_green","roof_glaze", 3, 1, 4, True)


def build(scene, design, prefix, offset=(0,0,0), *, flip=False):
    """Add a building with an unsealed doorway, separately removable roof and trim."""
    w,d,h,r,bay_count=(design.width,design.depth,design.wall_height,design.roof_rise,design.bays)
    ox,oy,oz=offset
    sign=-1 if flip else 1
    half,front=w/2,-d/2
    door_half=.52 if w>3.7 else .46
    if design.kind=="storehouse":
        door_half=.73
    wall=.17
    roof_edge=half+.19
    roof_rise=r+.09
    pitch=degrees(atan(roof_rise/roof_edge))
    door_height=2.12
    base=.14

    def place(x,y,z):
        return (ox+sign*x,oy+sign*y,oz+z)

    def block(name, size, xyz, mat, group, *, bevel=0, tilt=0, spin=0, uv=None):
        scene.box(f"{prefix}_{name}", size, place(*xyz), mat, f"{prefix}/{group}",
                  bevel=bevel, rotation=(0,tilt,spin+(180 if flip else 0)) if tilt or spin else None, uv=uv)

    def panel(name, pts, depth, xyz, mat, group):
        rotation=(90,0,0)
        position=place(*xyz)
        if flip:
            pts=[(-x,z) for x,z in pts[::-1]]
        scene.panel(f"{prefix}_{name}",pts,depth,position,mat,f"{prefix}/{group}",rotation=rotation)

    def line(name, first, second, radius, mat, group):
        scene.segment(f"{prefix}_{name}",place(*first),place(*second),radius,mat,f"{prefix}/{group}",segs=7,uv=False)

    block("foundations",(w+.16,d+.16,base),(0,0,base/2),"limestone_dark","Structure",bevel=.04)
    if design.interior:
        plank_count=12
        plank_w=(w-.26)/plank_count
        scene.boxes(f"{prefix}_floorboard",plank_count,(plank_w-.012,d-.09,.036),
                    [place((i+.5)*plank_w-(w-.26)/2,0,base+.018) for i in range(plank_count)],
                    "endgrain",f"{prefix}/Interior")
    wall_height=h-base
    block("west_wall",(wall,d,wall_height),(-half+wall/2,0,base+wall_height/2),design.masonry,"Structure")
    block("east_wall",(wall,d,wall_height),(half-wall/2,0,base+wall_height/2),design.masonry,"Structure")
    block("rear_wall",(w-2*wall,wall,wall_height),(0,-front-wall/2,base+wall_height/2),design.masonry,"Structure")
    wing_width=half-wall-door_half
    wing_cx=(half-wall+door_half)/2
    for side in (-1,1):
        block(f"front_wing_{side+1}",(wing_width,wall,wall_height),(side*wing_cx,front+wall/2,base+wall_height/2),
              design.masonry,"Structure")
    block("door_lintel_fill",(2*door_half,wall,h-door_height),(0,front+wall/2,(h+door_height)/2),
          design.masonry,"Structure")
    for side in (-1,1):
        block(f"door_jamb_{side+1}",(.104,.228,door_height-base),(side*(door_half+.054),front+.056,(door_height+base)/2),
              "walnut","Portals",bevel=.008)
    block("door_header",(2*door_half+.21,.25,.128),(0,front+.047,door_height+.014),"walnut","Portals",bevel=.009)
    block("entry_step",(2*door_half+.30,.39,.08),(0,front-.19,.048),"dressed_stone","Structure",bevel=.025)
    if design.interior:
        # Open leaf is attached to its jamb and folds against the interior wall.
        block("open_door",(2*door_half-.044,.07,1.973),(2*door_half-.052,front+.225,1.166),
              "endgrain","Portals/Leaf",bevel=.012)
        for i in range(4):
            block(f"door_plank_line_{i}",(.014,.008,1.88),(door_half+.18+i*.16,front+.264,1.164),
                  "walnut","Portals/Leaf")
        block("door_handle",(.045,.043,.048),(door_half*2.81,front+.29,1.15),
              "old_gold","Portals/Leaf",bevel=.008)

    for i,y in enumerate((front-.02,-front+.02)):
        panel(f"gable_infill_{i}",[(-half,h),(half,h),(0,h+r)],.17,(0,y,0),design.masonry,"Roof/Gables")
        block(f"gable_tie_{i}",(w+.057,.16,.15),(0,y,h-.01),"walnut","Timber")
        block(f"gable_kingpost_{i}",(.096,.084,r*.9),(0,y+(-.101 if i==0 else .101),h+r*.47),
              "walnut","Timber")
    roof_half_len=sqrt(roof_edge**2+roof_rise**2)
    for side in (-1,1):
        slope=side*pitch
        block(f"roof_skin_{side+1}",(roof_half_len,d+.51,.137),(side*roof_edge/2,0,h+roof_rise/2+.049),
              design.roof_base,"Roof/Panels",tilt=slope)
        course_count=6 if design.detail>=3 else 4
        for course in range(course_count):
            t=(course+.53)/course_count
            z=h+roof_rise*(1-t)+.083
            x=side*roof_edge*t
            block(f"shingle_course_{side+1}_{course}",(roof_half_len/course_count*1.14,d+.562,.069),(x,0,z),
                  design.roof_highlight if course%3==1 else design.roof_base,
                  "Roof/Shingles",tilt=slope)
            tile_count=round(d/.52)
            start=-d/2+.1+(course%2)*.26
            batten_positions=[place(x,start+j*.52,z+.04) for j in range(tile_count) if start+j*.52<d/2+.17]
            if design.detail>=3:
                scene.boxes(f"{prefix}_tile_seam_{side+1}_{course}",len(batten_positions),
                            (roof_half_len/course_count*.79,.021,.014),batten_positions,
                            design.roof_highlight,f"{prefix}/Roof/Seams",rotation=(0,slope,180 if flip else 0))
        for i,y in enumerate([front-.303,-front+.303]):
            block(f"verge_{side+1}_{i}",(roof_half_len+.05,.099,.182),(side*roof_edge/2,y,h+roof_rise/2+.033),
                  "walnut","Roof/Fascia",tilt=slope)
    block("ridge",( .16,d+.633,.138),(0,0,h+roof_rise+.071),design.roof_highlight,"Roof/Fascia",bevel=.026)

    for i in range(design.chimney_count):
        x=(.19+.22*i)*w*(-1 if i%2 else 1)
        y=.16*d if i==0 else -.23*d
        height=h+r+.28+i*.08
        foot=h+roof_rise*(1-abs(x)/roof_edge)-.18
        block(f"chimney_stack_{i}",(.46,.48,height-foot),(x,y,(height+foot)/2),
              "limestone_dark","Roof/Chimney",bevel=.024)
        for ring in range(4):
            block(f"chimney_band_{i}_{ring}",(.473,.493,.029),(x,y,height-.71+ring*.16),
                  "limestone","Roof/Chimney",bevel=.017)
        block(f"chimney_coping_{i}",(.55,.56,.146),(x,y,height-.018),"dressed_stone","Roof/Chimney",bevel=.031)
        pot=f'pipe(.104,.073,.157) | move({place(x,y,height+.125)[0]},{place(x,y,height+.125)[1]},{place(x,y,height+.125)[2]})'
        scene.put(f"{prefix}_chimney_pot_{i}",pot,"roof_clay",f"{prefix}/Roof/Chimney")

    for side in (-1,1):
        for i,y in enumerate((front-.029,-front+.029)):
            block(f"corner_post_{side+1}_{i}",(.164,.147,wall_height+.04),(side*(half-.049),y,base+wall_height/2),
                  "walnut","Timber",bevel=.012)
        block(f"side_rafter_{side+1}",(.113,d+.073,.139),(side*(half+.017),0,h-.08),"walnut","Timber")
        for j in range(2):
            y=(j-.5)*d*.40
            block(f"side_midpost_{side+1}_{j}",(.104,.112,h-.18),(side*(half+.021),y,h/2+.016),
                  "walnut","Timber")
        if design.detail>=3:
            block(f"side_stone_sill_{side+1}",(.138,d-.025,.21),(side*(half-.01),0,.229),
                  "limestone","Timber",bevel=.02)
            block(f"side_rail_{side+1}",(.106,d-.032,.115),(side*(half+.02),0,.87),
                  "walnut","Timber")
            if design.interior:
                for j in range(2):
                    y=(j-.5)*d*.43
                    block(f"side_glazing_{side+1}_{j}",(.075,.67,.62),(side*(half+.027),y,1.49),
                          "peacock_enamel","Fenestration",bevel=.009)
                    for k in (-1,1):
                        block(f"side_glazing_post_{side+1}_{j}_{k+1}",(.106,.057,.67),
                              (side*(half+.045),y+k*.335,1.49),"endgrain","Fenestration")
                        block(f"side_glazing_rail_{side+1}_{j}_{k+1}",(.108,.72,.056),
                              (side*(half+.045),y,1.49+k*.31),"endgrain","Fenestration")
                    block(f"side_muntin_{side+1}_{j}",(.097,.059,.59),(side*(half+.057),y,1.49),
                          "old_gold","Fenestration")
    if design.kind=="watch":
        for level in range(3):
            z=base+.67+level*1.07
            for j in range(4):
                size=(w-.03,.06,.064) if j<2 else (.06,d-.04,.064)
                xyz=(0,(-1 if j==0 else 1)*(d/2+.02),z) if j<2 else ((-1 if j==2 else 1)*(half+.013),0,z)
                block(f"stone_string_{level}_{j}",size,xyz,"dressed_stone","Timber")

    def window(label,x,z,ww,hh,*, round_window=False):
        y=front-.082
        # Recess reads as unlit glass with a faceted lattice. These are glazing
        # inserts in the visual shell and are deliberately not traversable holes.
        if round_window:
            scene.put(f"{prefix}_{label}_oculus",f"cyl({ww/2},.096,segs=8,axis=y) | move({place(x,y,z)[0]},{place(x,y,z)[1]},{place(x,y,z)[2]})",
                      "peacock_enamel",f"{prefix}/Fenestration")
            scene.put(f"{prefix}_{label}_ring",f"torus({ww/2},.04) | rot(90,0,0) | move({place(x,y-.035,z)[0]},{place(x,y-.035,z)[1]},{place(x,y-.035,z)[2]})",
                      "dressed_stone",f"{prefix}/Fenestration",uv=False)
        else:
            block(f"{label}_glass",(ww,.064,hh),(x,y,z),"peacock_enamel","Fenestration",bevel=.012)
            for side in (-1,1):
                block(f"{label}_border_v{side+1}",(.063,.097,hh+.08),(x+side*ww/2,y-.021,z),
                      "endgrain","Fenestration",bevel=.003)
                block(f"{label}_border_h{side+1}",(ww+.061,.099,.064),(x,y-.02,z+side*hh/2),
                      "endgrain","Fenestration",bevel=.003)
            block(f"{label}_sill",(ww+.18,.218,.068),(x,y-.05,z-hh/2-.036),"dressed_stone","Fenestration",bevel=.017)
        block(f"{label}_muntin_v",(.044,.079,hh*.88),(x,y-.052,z),"old_gold","Fenestration")
        block(f"{label}_muntin_h",(ww*.87,.079,.043),(x,y-.052,z),"old_gold","Fenestration")

    for side in (-1,1):
        x=side*(half*.58)
        width=min(.60,max(.34,wing_width*.49))
        z=min(1.42,h*.55)
        window(f"ground_window_{side+1}",x,z,width,.64 if design.kind!="watch" else .37)
        if design.detail>=3:
            line(f"brace_{side+1}",(side*(half-.15),front-.095,base+.34),(side*(door_half+.12),front-.095,min(1.06,z-.41)),
                 .053,"walnut","Timber")
        if h>3.05:
            window(f"upper_window_{side+1}",x,h-.61,width,.53)
    if bay_count==3:
        window("gable_window",0,h+r*.40,.52,.52,round_window=True)
    else:
        window("gable_window",0,h+r*.38,.37,.40)

    if design.kind in ("merchant","outfitter","apothecary"):
        width=1.18 if design.kind!="apothecary" else 1.49
        block("canopy",(width,.83,.083),(0,front-.357,2.28),"roof_iron","Fittings",spin=0,bevel=.017)
        for i in range(5):
            block(f"awning_seam_{i}",(.027,.844,.026),(-width*.4+i*width*.2,front-.36,2.323),
                  "old_gold","Fittings")
        block("awning_valance",(width,.065,.16),(0,front-.778,2.215),"roof_clay","Fittings",bevel=.022)
        for side in (-1,1):
            line(f"awning_tie_{side+1}",(side*(width*.45),front-.79,2.31),(side*(width*.45),front-.047,min(h-.02,2.63)),
                 .024,"antique_bronze","Fittings")
        if design.kind=="apothecary":
            line("signhanger",(1.98,front-.03,2.72),(1.98,front-.69,2.72),.031,"antique_bronze","Fittings")
            panel("sign_background", [(-.26,-.17),(.26,-.17),(.28,0),(.20,.18),(-.20,.18),(-.28,0)], .079,
                  (1.98,front-.53,2.47),"peacock_enamel","Fittings")
            panel("sign_badge",star(6,.137,.073),.039,(1.98,front-.577,2.47),"old_gold","Fittings")
    if design.interior:
        block("right_shelf",(.37,2.14,.065),(half-.287,.45,1.08),
              "endgrain","Interior/Cabinet",bevel=.021)
        block("left_counter",(.63,1.52,.13),(-half+.5,-.13,1.05),
              "endgrain","Interior/Counter",bevel=.031)
        block("counter_base",(.52,1.38,.9),(-half+.5,-.13,.55),
              "walnut","Interior/Counter",bevel=.02)
        for i in range(4):
            block(f"counter_frame_{i}",(.54,.029,.84),(-half+.494,-.68+i*.36,.55),
                  "antique_bronze","Interior/Counter")
        block("back_bench",(2.27,.53,.075),(0,d/2-.46,.63),"walnut","Interior",bevel=.02)
        jar_positions=[(-.91,1.70,.6675),(-.64,1.70,.6675),(-.37,1.70,.6675),
                       (half-.287,.71,1.1125),(half-.287,.38,1.1125)]
        for i,(x,y,z) in enumerate(jar_positions):
            profile=[(0,0),(.063,0),(.083,.051),(.078,.142),(.037,.179),(.034,.219),(.046,.221),(.025,.24),(0,.24)]
            scene.lathe(f"{prefix}_jar_{i}",profile,place(x,y,z),
                        "glazed_cream" if i%2==0 else "deep_aqua",f"{prefix}/Interior/Stock",segs=14)


def apothecary():
    s=Scene("The Lanternwright's apothecary. Open entry, usable interior and removable shingled roof.")
    build(s,APOTHECARY,"Apothecary")
    return s.finish()


def apothecary_interior():
    lines=apothecary().splitlines()
    return "\n".join(line for line in lines if '"Apothecary/Roof/' not in line) + "\n"


def single(seed):
    s=Scene(f"Settlement building seed {seed:03d}. Geometry generated by Sculta.",uv=False)
    build(s,parameters(seed),f"Building_{seed:03d}")
    return s.finish()


def collision(kind):
    s=Scene(f"{kind} compound box collision proxy. Units metres. Export separately from visible mesh.",uv=False)
    if kind == "gothic-arch":
        for side, sign in [("west",-1),("east",1)]:
            s.box(side+"_pier",(.48,.84,1.9),(sign*1.43,0,.95),"limestone","GateCollision")
            for i in range(4):
                corners=[]
                for radius, fractions in [(2.76,(i/4,(i+1)/4)),(2.4,((i+1)/4,i/4))]:
                    for fraction in fractions:
                        a=acos(1.2/radius)*fraction
                        corners.append((sign*(radius*cos(a)-1.2),1.9+radius*sin(a)))
                s.panel(f"{side}_arch_{i}", corners, .75, (0,0,0), "limestone","GateCollision")
    if kind == "apothecary":
        w,d,h=APOTHECARY.width,APOTHECARY.depth,APOTHECARY.wall_height
        s.box("floor",(w+.16,d+.16,.156),(0,0,.078),"limestone","ApothecaryCollision")
        s.box("west_wall",(.17,d,h),(-w/2+.085,0,h/2),"limestone","ApothecaryCollision")
        s.box("east_wall",(.17,d,h),(w/2-.085,0,h/2),"limestone","ApothecaryCollision")
        s.box("rear_wall",(w-.34,.17,h),(0,d/2-.085,h/2),"limestone","ApothecaryCollision")
        wing=w/2-.17-.52
        cx=(w/2-.17+.52)/2
        for side in (-1,1):
            s.box(f"front_wing_{side+1}",(wing,.17,h),(side*cx,-d/2+.085,h/2),"limestone","ApothecaryCollision")
        s.box("entry_header",(1.04,.25,h-2.12),(0,-d/2+.047,(h+2.12)/2),"limestone","ApothecaryCollision")
        s.box("entry_step",(1.34,.39,.08),(0,-d/2-.19,.048),"limestone","ApothecaryCollision")
        s.box("counter",(.58,1.51,1.04),(-w/2+.50,-.13,.64),"limestone","ApothecaryCollision")
    return s.finish()


SETTLEMENTS = {
    "river-market": {
        "title":"River Market", "base":(30,24), "buildings":[(2,-9,-5,True),(8,-2,-5,True),(11,5,-5,True),
                                                                   (6,-10,4,False),(17,-3,4,False),(21,5,4,False)],
        "river":True,"terrace":False,
    },
    "ridge-ward": {
        "title":"Ridge Ward", "base":(29,23), "buildings":[(9,-8,-5,True),(14,-2,-5,True),(19,4,-5,True),
                                                                 (26,-8,4,False),(16,-2,4,False),(44,5,4,False),(4,10,4,False)],
        "river":False,"terrace":True,
    },
    "abbey-close": {
        "title":"Abbey Close", "base":(31,24), "buildings":[(38,-9,-5,True),(23,-2,-5,True),(13,5,-5,True),
                                                                  (24,-9,4,False),(43,-2,4,False),(48,5,4,False)],
        "river":False,"terrace":False,
    },
}


def settlement(name):
    plan=SETTLEMENTS[name]
    s=Scene(f"{plan['title']}. Shared building generator, six or seven seed variants, and settlement layout.",uv=False)
    width,depth=plan["base"]
    s.box("terrain",(width,depth,.67),(0,0,-.43),"earth","Landscape",bevel=.40)
    s.box("market_lane",(width-.54,3.03,.08),(0,0,-.063),"road","Landscape",bevel=.135)
    for i in range(2):
        s.box(f"market_kerb_{i}",(width-.72,.17,.12),(0,-1.64+3.28*i,-.014),"limestone_dark","Landscape",bevel=.054)
    if plan["river"]:
        s.box("river",(3.15,depth-.93,.041),(11.8,0,-.035),"pond","Landscape/River",bevel=.15)
        for i in range(2):
            s.box(f"river_wall_{i}",(.24,depth-1.16,.29),(10.17+3.27*i,0,-.105),"limestone","Landscape/River",bevel=.066)
        for i in range(9):
            s.box(f"bridge_plank_{i}",(3.55,.279,.14),(11.79,-1.12+.28*i,.114),"endgrain","Landscape/River")
        for i in range(2):
            s.box(f"bridge_rail_{i}",(3.54,.093,.102),(11.79,-1.29+2.54*i,.69),"walnut","Landscape/River")
            for j in range(4):
                s.box(f"bridge_post_{i}_{j}",(.129,.129,.581),(10.16+j*1.08,-1.29+2.54*i,.43),"walnut","Landscape/River",bevel=.016)
    if plan["terrace"]:
        s.box("retaining_terrace",(width-3,7,.72),(0,5.3,.25),"limestone_dark","Landscape/Terrace",bevel=.089)
        for i in range(5):
            s.box(f"broad_stair_{i}",(3,.39,.123*(i+1)),(0,.24+.38*i,(-.07+.123*(i+1)/2)),"limestone","Landscape/Terrace",bevel=.024)
    for i,(seed,x,y,flip) in enumerate(plan["buildings"]):
        height=.61 if plan["terrace"] and y>0 else 0
        build(s,parameters(seed),f"House_{i+1:02d}",(x,y,height),flip=flip)
    if name=="abbey-close":
        s.lathe("cloister_cistern",[(0,0),(.82,0),(.92,.11),(.87,.44),(.80,.46),(.70,.41),(.64,.14),(0,.14)],
                (10.4,0,0),"dressed_stone","Landscape/Well",segs=24)
        s.lathe("cistern_water",[(0,0),(.68,0),(.68,.022),(0,.022)],(10.4,0,.24),"pond","Landscape/Well",segs=24)
        for i in range(4):
            x=9.98+i*1.1
            s.box(f"retaining_pier_{i}",(.34,.49,1.48),(x,2.7,.74),"limestone","Landscape/Well",bevel=.043)
            s.box(f"retaining_cap_{i}",(.50,.56,.15),(x,2.7,1.541),"dressed_stone","Landscape/Well",bevel=.032)
        for i in range(3):
            s.box(f"garden_wall_{i}",(1.1,.25,.70),(10.53+i*1.1,2.7,.44),"limestone_dark","Landscape/Well",bevel=.016)
            s.box(f"garden_wall_cap_{i}",(1.14,.30,.126),(10.53+i*1.1,2.7,.84),"dressed_stone","Landscape/Well",bevel=.017)
    if name=="river-market":
        for i,(x,y) in enumerate([(-12.7,.12),(.82,.5),(7.94,-.1)]):
            s.box(f"stall_counter_{i}",(1.3,.52,.09),(x,y,.82),"endgrain","Landscape/Market",bevel=.025)
            for j in (-1,1):
                s.box(f"stall_front_pole_{i}_{j+1}",(.083,.085,1.64),(x+j*.57,y-.32,.81),"walnut","Landscape/Market")
                s.box(f"stall_rear_pole_{i}_{j+1}",(.083,.085,1.86),(x+j*.57,y+.27,.92),"walnut","Landscape/Market")
            for j in range(5):
                s.box(f"stall_canopy_stripe_{i}_{j}",(.275,.81,.054),(x+(j-2)*.275,y,1.733),
                      "roof_clay" if j%2 else "linen","Landscape/Market",rotation=(19,0,0))
    for i,(x,y) in enumerate([(-12,7.9),(2,8.1),(-12,-7.3),(7.9,-8.4)]):
        z=.61 if plan["terrace"] and y>0 else 0
        s.lathe(f"tree_trunk_{i}",[(0,0),(.12,0),(.071,1.23),(0,1.23)],(x,y,z),
                "walnut","Landscape/Trees",segs=8)
        for j in range(3):
            r=.77-j*.15
            profile=[(0,0),(r,0),(r*.67,.40),(0,1.28-j*.15)]
            s.lathe(f"tree_crown_{i}_{j}", profile,(x,y,z+.86+j*.49),
                    "roof_green" if j%2 else "plaster_mint","Landscape/Trees",segs=8)
    rng=Random(5059+len(name))
    for i in range(27):
        x=rng.uniform(-width/2+1,width/2-1)
        y=rng.uniform(-1.1,1.1)
        if plan["river"] and x>9.6:
            continue
        s.box(f"cobble_{i}",(.29,.18,.038),(x,y,.006),
              rng.choice(["limestone_dark","road","limestone"]), "Landscape/Paving",bevel=.048,rotation=(0,0,rng.uniform(-28,28)))
    return s.finish()


def parameter_record(seed):
    return {"seed":seed, **asdict(parameters(seed))}
