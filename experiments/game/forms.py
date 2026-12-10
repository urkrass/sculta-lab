"""Author game art as text. Sculta creates every mesh and exports each scene."""
from math import acos, cos, pi, sin, sqrt


def number(value):
    result = f"{value:.7f}".rstrip("0").rstrip(".")
    return "0" if result in ("", "-0") else result


def tuple3(*values):
    return "(" + ",".join(number(value) for value in values) + ")"


def sketch(points):
    return "[" + ",".join(tuple3(*point) for point in points) + "]"


PALETTE = {
    "walnut": ((.31, .16, .105), .0, .75),
    "endgrain": ((.53, .31, .17), .0, .84),
    "burnished_brass": ((.83, .54, .23), .68, .29),
    "old_gold": ((.97, .75, .35), .54, .29),
    "antique_bronze": ((.49, .28, .16), .65, .48),
    "saddle_leather": ((.21, .14, .12), .0, .83),
    "peacock_enamel": ((.09, .45, .48), .44, .34),
    "lagoon_crystal": ((.13, .82, .77), .21, .21),
    "agate": ((.84, .28, .25), .22, .3),
    "gunmetal": ((.30, .35, .42), .72, .34),
    "inset_steel": ((.54, .61, .68), .68, .3),
    "pale_steel": ((.74, .78, .79), .59, .29),
    "violet_enamel": ((.30, .20, .43), .34, .41),
    "linen": ((.82, .75, .57), .0, .82),
    "plaster": ((.90, .72, .52), .0, .87),
    "plaster_mint": ((.65, .75, .63), .0, .88),
    "plaster_ochre": ((.83, .57, .32), .0, .87),
    "plaster_rose": ((.71, .49, .47), .0, .88),
    "roof_green": ((.22, .38, .36), .05, .73),
    "roof_glaze": ((.32, .50, .44), .09, .58),
    "roof_slate": ((.25, .33, .43), .03, .75),
    "roof_blue": ((.35, .46, .55), .04, .65),
    "roof_iron": ((.52, .26, .22), .03, .75),
    "roof_clay": ((.61, .34, .28), .03, .68),
    "roof_brown": ((.38, .31, .23), .03, .81),
    "roof_umber": ((.50, .42, .33), .03, .72),
    "limestone": ((.66, .62, .53), .0, .84),
    "limestone_lit": ((.79, .73, .60), .0, .8),
    "limestone_dark": ((.52, .49, .45), .0, .9),
    "dressed_stone": ((.87, .76, .59), .0, .77),
    "basalt": ((.33, .35, .35), .0, .88),
    "mortar": ((.37, .35, .31), .0, .95),
    "pond": ((.18, .42, .50), .18, .33),
    "earth": ((.35, .31, .25), .0, .92),
    "road": ((.54, .47, .37), .0, .9),
    "ink": ((.16, .19, .17), .0, .92),
    "redwax": ((.62, .22, .16), .0, .74),
    "yellowwax": ((.80, .62, .32), .0, .75),
    "tincture": ((.79, .31, .13), .05, .31),
    "deep_aqua": ((.13, .69, .58), .04, .27),
    "glazed_cream": ((.90, .81, .62), .03, .32),
    "glass": ((.54, .86, .81), .0, .18),
    "lantern": ((.97, .69, .29), .0, .38),
}

TRANSPARENCY = {
    "glass": ', alpha=.53, transmission=.6, ior=1.46',
    "lagoon_crystal": ', emissive=(.04,.18,.13), emissive_strength=1.25',
    "lantern": ', emissive=(.59,.27,.065), emissive_strength=1.2',
}


class Scene:
    def __init__(self, title, uv=True):
        self.lines = [f"# {title}", 'units("m")']
        self.uv = uv

    def finish(self):
        return "\n".join(self.lines) + "\n"

    def put(self, name, expression, material, group, *, uv=None, extra=""):
        color, metallic, roughness = PALETTE[material]
        options = TRANSPARENCY.get(material, "")
        pipe = f' | mat("{material}", color={tuple3(*color)}, metallic={metallic}, roughness={roughness}{options})'
        apply_uv = self.uv if uv is None else uv
        if apply_uv:
            pipe += " | unwrap()"
        pipe += extra
        if group:
            pipe += f' | group("{group}")'
        self.lines.append(f"{name} = {expression}{pipe}")

    def boxes(self, name, count, dimensions, positions, material, group, *, bevel=0.0, rotation=None):
        if count != len(positions):
            raise ValueError("The instance count must match the position count")
        if not positions:
            return
        expr = f"box{tuple3(*dimensions)}"
        if bevel:
            expr += f" | bevel(vertical,{number(bevel)})"
        if rotation:
            expr += f" | rot{tuple3(*rotation)}"
        proto = f"_{name}_proto"
        self.put(proto, expr, material, None)
        self.lines.append(f'inst({proto}, at={sketch(positions)}, group="{group}", name="{name}")')

    def box(self, name, dimensions, position, material, group, *, bevel=0.0, rotation=None, uv=None):
        expr = f"box{tuple3(*dimensions)}"
        if bevel:
            expr += f" | bevel(vertical,{number(bevel)})"
        if rotation:
            expr += f" | rot{tuple3(*rotation)}"
        self.put(name, expr + f" | move{tuple3(*position)}", material, group, uv=uv)

    def lathe(self, name, profile, position, material, group, *, segs=32, rotation=None, uv=None):
        expr = f"revolve({sketch(profile)},segs={segs})"
        if rotation:
            expr += f" | rot{tuple3(*rotation)}"
        self.put(name, expr + f" | move{tuple3(*position)}", material, group, uv=uv)

    def panel(self, name, outline, depth, place, material, group, *, rotation=(90, 0, 0), uv=None):
        expression = f"extrude2d({sketch(outline)},{number(-depth/2)},{number(depth/2)})"
        if rotation:
            expression += f" | rot{tuple3(*rotation)}"
        self.put(name, expression + f" | move{tuple3(*place)}", material, group, uv=uv)

    def tube(self, name, points, radius, material, group, *, curve=False, uv=None):
        path = f"bezier({sketch(points)},segs=16)" if curve else sketch(points)
        self.put(name, f"tube({path}, r={number(radius)})", material, group, uv=uv)

    def segment(self, name, start, end, radius, material, group, *, segs=10, uv=None):
        from math import atan2, degrees
        dx, dy, dz = (b-a for a, b in zip(start, end))
        midpoint = tuple((a+b)/2 for a, b in zip(start, end))
        length = sqrt(dx*dx+dy*dy+dz*dz)
        tilt = degrees(atan2(sqrt(dx*dx+dy*dy), dz))
        azimuth = degrees(atan2(dy, dx))
        expr = f"cyl({number(radius)},{number(length)},segs={segs})"
        # A two-step Euler rotation avoids dependence on Euler composition order.
        expr += f" | rot(0,{number(tilt)},0) | rot(0,0,{number(azimuth)}) | move{tuple3(*midpoint)}"
        self.put(name, expr, material, group, uv=uv)


def star(n, outer, inner, *, phase=pi/2):
    return [
        ((outer if i % 2 == 0 else inner)*cos(phase+pi*i/n),
         (outer if i % 2 == 0 else inner)*sin(phase+pi*i/n))
        for i in range(n*2)
    ]


def staff():
    s = Scene("Astrolabe Staff. Hand-held fantasy prop with a rotating-armature-ready hierarchy.")
    g = "Staff/Haft"
    s.lathe("thornwood_haft", [(0,.10),(.041,.10),(.037,.17),(.038,.35),(.027,1.42),(.043,1.70),(.033,1.79),(0,1.79)],
            (0,0,0), "walnut", g, segs=18)
    s.lathe("ferrule", [(0,.02),(.033,.02),(.050,.088),(.049,.14),(.041,.17),(0,.17)],
            (0,0,0), "antique_bronze", g, segs=20)
    s.lathe("leather_grip", [(0,.86),(.039,.86),(.043,.90),(.042,1.13),(.036,1.18),(0,1.18)],
            (0,0,0), "saddle_leather", g, segs=20)
    helix = [(0.043*cos(2*pi*i/14),0.043*sin(2*pi*i/14),.89+.28*i/70) for i in range(71)]
    s.tube("spiral_binding", helix, .0033, "old_gold", g, uv=False)
    for i, z in enumerate([.21,.28,.81,1.20,1.57,1.65,1.72]):
        s.lathe(f"bronze_collar_{i}", [(0,-.015),(.040,-.015),(.050,-.009),(.050,.009),(.040,.015),(0,.015)],
                (0,0,z), "burnished_brass" if i % 2 else "old_gold", g, segs=20)
    s.lathe("crown_socket", [(0,1.67),(.050,1.67),(.050,1.72),(.088,1.79),(.105,1.83),(.090,1.87),(0,1.87)],
            (0,0,0), "peacock_enamel", "Staff/Armature", segs=16)
    for i, angle in enumerate([0, 120, 240]):
        expression = f"torus(.170,.011) | rot(79,0,0) | rot(0,0,{angle}) | move(0,0,2.012)"
        s.put(f"armillary_band_{i}", expression, "old_gold" if i == 0 else "burnished_brass", "Staff/Armature/Rings")
    for i, angle in enumerate([0,120,240]):
        a = angle*pi/180
        points = [(.05*cos(a),.05*sin(a),1.77),(.23*cos(a),.23*sin(a),1.87),(.25*cos(a),.25*sin(a),2.08),(.15*cos(a),.15*sin(a),2.13)]
        s.tube(f"crown_claw_{i}", points, .014, "antique_bronze", "Staff/Armature", curve=True)
    s.lathe("faceted_crystal", [(0,-.148),(.073,-.056),(.089,.017),(.057,.104),(0,.159)],
            (0,0,2.012), "lagoon_crystal", "Staff/Core", segs=7)
    s.lathe("high_finial", [(0,-.03),(.024,-.03),(.037,0),(.015,.07),(0,.11)], (0,0,2.188), "old_gold","Staff/Armature", segs=9)
    for i in range(4):
        a = i*pi/2
        s.put(f"haffstone_{i}", f"sphere(.019) | scale(1,1,1.8) | move{tuple3(.044*cos(a),.044*sin(a),1.64)}", "agate", "Staff/Haft", uv=False)
    return s.finish()


def hammer(lod=None):
    s = Scene("The Observatory Maul. Stylized fictional game prop with embossed astronomical ornament.")
    s.lathe("ash_haft", [(0,.05),(.052,.05),(.050,.12),(.045,.42),(.042,.95),(.065,1.17),(.077,1.27),(0,1.27)],
            (0,0,0), "walnut", "Hammer/Haft", segs=18)
    s.lathe("leather_wrap", [(0,.17),(.055,.17),(.054,.22),(.050,.49),(0,.49)], (0,0,0), "saddle_leather", "Hammer/Haft", segs=18)
    for i in range(8):
        s.put(f"wire_wrap_{i}", f"torus(.052,.0038) | move(0,0,{number(.184+.04*i)})", "burnished_brass", "Hammer/Haft", uv=False)
    s.lathe("pommel", [(0,0),(.046,0),(.065,.048),(.062,.09),(.052,.123),(0,.123)], (0,0,0), "gunmetal","Hammer/Haft", segs=12)
    s.box("chamfered_central_block", (.56,.32,.35), (0,0,1.26), "gunmetal", "Hammer/Head", bevel=.058)
    for side, d in [("left",-1),("right",1)]:
        collar = [(0,-.125),(.125,-.125),(.125,-.075),(.182,-.022),(.197,.025),(.195,.085),(.166,.126),(0,.126)]
        s.lathe(f"{side}_octagonal_face", collar, (d*.347,0,1.26), "inset_steel", "Hammer/Head", segs=8, rotation=(0,d*90,0))
        s.lathe(f"{side}_reposed_bezel", [(0,-.018),(.179,-.018),(.192,-.010),(.192,.01),(.179,.018),(0,.018)],
                (d*.404,0,1.26), "antique_bronze", "Hammer/Head/Bezel", segs=8, rotation=(0,d*90,0))
        s.lathe(f"{side}_face_enamel", [(0,-.014),(.105,-.014),(.12,0),(.084,.014),(0,.014)],
                (d*.472,0,1.26), "violet_enamel", "Hammer/Head/Bezel", segs=8, rotation=(0,d*90,0))
    for i, y in enumerate([-.171,.171]):
        s.panel(f"crest_plaque_{i}", star(4,.170,.106,phase=pi/4), .026, (0,y,1.26),"antique_bronze","Hammer/Head/Crests")
        s.panel(f"windrose_{i}", star(8,.142,.055), .021, (0,y*1.13,1.26),"old_gold","Hammer/Head/Crests")
        s.put(f"crest_jewel_{i}", f"sphere(.045) | scale(1,.54,1) | move{tuple3(0,y*1.25,1.26)}", "agate","Hammer/Head/Crests", uv=False)
        for j in range(4):
            a = pi/4+j*pi/2
            s.put(f"crest_stud_{i}_{j}", f"sphere(.017) | scale(1,.55,1) | move{tuple3(.146*cos(a),y*1.08,1.26+.146*sin(a))}",
                  "pale_steel","Hammer/Head/Crests", uv=False)
    s.lathe("upper_sun_pin", [(0,-.02),(.07,-.02),(.067,.015),(.043,.039),(0,.044)],
            (0,0,1.43), "old_gold","Hammer/Head/Crests",segs=12)
    source=s.finish()
    if lod=="authored":
        # Tiny decorative parts account for most triangles at stock segment counts.
        source=source.replace("torus(.052,.0038)","torus(.052,.0038,segs=14)")
        source=source.replace("sphere(.017)","sphere(.017,segs=7)")
        source=source.replace("sphere(.045)","sphere(.045,segs=10)")
    if lod=="qem":
        source=source.replace("torus(.052,.0038)","torus(.052,.0038) | decimate(.34)")
        source=source.replace("sphere(.017)","sphere(.017) | decimate(.23)")
        source=source.replace("sphere(.045)","sphere(.045) | decimate(.32)")
    return source


def gothic_arch():
    s = Scene("Limestone Lantern Gate. Radius 2.40 m, spring line 1.90 m, tunnel depth .75 m.")
    span, spring, inner, outer, gap = 1.2, 1.9, 2.4, 2.76, .004
    s.lines.append("# Model Z-up. The opening faces negative Y. Rings have separate closed masonry leaves.")
    for side, sign in [("west",-1),("east",1)]:
        g = f"Gate/Jambs/{side}"
        s.box(f"{side}_plinth", (.56,.91,.19), (sign*1.477,0,.095), "limestone_dark",g,bevel=.024)
        for i in range(5):
            s.box(f"{side}_jamb_course_{i}",(.36,.75,.322),(sign*1.38,0,.357+i*.330),
                  ["limestone","limestone_lit","limestone","limestone_dark","limestone_lit"][i],g,bevel=.009)
        s.box(f"{side}_impost",(.47,.82,.078),(sign*1.401,0,1.872), "dressed_stone",g,bevel=.012)
        # Interpolate the angle separately on the two radii so the outer leaves meet
        # at the crown along the symmetry plane instead of overlapping.
        for i in range(7):
            outline=[]
            for r, intervals in [(outer,range(5)),(inner,range(4,-1,-1))]:
                full=acos(span/r)
                for j in intervals:
                    a = (i+(j/4))*(full/7)
                    if j==0 and i:
                        a+=gap
                    if j==4:
                        a-=gap
                    outline.append((sign*(r*cos(a)-span),spring+r*sin(a)))
            s.panel(f"{side}_voussoir_{i}",outline,.75,(0,0,0),
                    ["limestone","limestone_lit","limestone","limestone_lit","limestone_dark","limestone","limestone_lit"][i],
                    f"Gate/Voussoirs/{side}")
        for i, radius in enumerate([2.455,2.53]):
            angle_max=acos(span/radius)-.017
            points=[(sign*(radius*cos(a*angle_max/28)-span),-.39-i*.022,spring+radius*sin(a*angle_max/28)) for a in range(29)]
            s.tube(f"{side}_archivolt_{i}",points,.022+i*.005,"dressed_stone","Gate/Carving",uv=False)
            s.lathe(f"{side}_column_{i}",[(0,.17),(.06,.17),(.065,.20),(.037,.24),(.035,1.76),(.065,1.81),(.056,1.86),(0,1.86)],
                    (sign*(1.27+i*.087),-.39-i*.022,0),"dressed_stone","Gate/Carving",segs=12)
    s.panel("crown_keystone",[(0,4.44),(.116,4.265),(.085,4.04),(0,4.00),(-.085,4.04),(-.116,4.265)],
            .13,(0,-.425,0),"dressed_stone","Gate/Carving")
    s.panel("crown_badge",star(4,.077,.028),.020,(0,-.498,4.24),"antique_bronze","Gate/Carving")
    return s.finish()


def workstation():
    s = Scene("Lanternwright's workbench. Tableware and apparatus are separate pickup-ready groups.")
    g="Workbench/Furniture"
    s.box("tabletop",(2.24,.99,.09),(0,0,.936),"endgrain",g,bevel=.045)
    s.box("lower_shelf",(1.92,.73,.055),(0,.015,.33),"walnut",g,bevel=.019)
    for i,(x,y) in enumerate([(-.95,-.36),(-.95,.36),(.95,-.36),(.95,.36)]):
        s.box(f"tapered_leg_{i}",(.134,.14,.91),(x,y,.45),"walnut",g,bevel=.018)
        s.box(f"shoe_{i}",(.154,.155,.048),(x,y,.046),"antique_bronze",g,bevel=.015)
    for i,y in enumerate([-.40,.40]):
        s.box(f"apron_{i}",(2.03,.08,.19),(0,y,.816),"walnut",g,bevel=.016)
    s.box("drawer_front",(.62,.039,.135),(.27,-.457,.815),"endgrain","Workbench/Drawer",bevel=.009)
    s.put("drawer_pull","torus(.052,.009) | rot(90,0,0) | move(.27,-.487,.819)","old_gold","Workbench/Drawer")
    g="Workbench/Still"
    s.lathe("ceramic_burner",[(0,0),(.18,0),(.176,.037),(.147,.11),(.133,.138),(.091,.138),(.092,.06),(0,.06)],
            (-.60,.123,.981),"gunmetal",g,segs=28)
    s.lathe("copper_still_body",[(0,0),(.13,0),(.176,.044),(.202,.151),(.184,.23),(.128,.274),(.064,.316),(.051,.348),(0,.348)],
            (-.60,.123,1.089),"antique_bronze",g,segs=36)
    for i,z in enumerate([1.147,1.286]):
        s.put(f"still_seam_{i}",f"torus(.174,.009) | move(-.60,.123,{z})","old_gold",g)
    s.tube("gooseneck", [(-.60,.123,1.419),(-.52,.123,1.67),(-.23,.123,1.63),(-.15,.125,1.39)],
           .025,"burnished_brass",g,curve=True)
    s.lathe("condenser",[(0,0),(.077,0),(.082,.028),(.079,.245),(.08,.257),(0,.257)],
            (-.15,.125,1.126),"peacock_enamel",g,segs=24)
    s.tube("condenser_spout",[(-.155,.11,1.16),(-.07,.06,1.135),(-.024,-.051,1.13)],.012,"old_gold",g,curve=False)
    for i,(x,y,scale,material) in enumerate([(.01,-.085,.73,"deep_aqua"),(.63,.20,1.14,"tincture"),(.83,.17,.77,"deep_aqua"),(.43,.25,.70,"lagoon_crystal")]):
        g=f"Workbench/Glasswork/Flask_{i}"
        profile=[(0,0),(.052,0),(.102,.047),(.090,.101),(.031,.146),(.024,.178),(.029,.186),(.017,.186),(.015,.15),(.020,.137),(.077,.092),(.080,.053),(.045,.01),(0,.01)]
        s.lathe(f"flask_shell_{i}",[(r*scale,z*scale) for r,z in profile],(x,y,.981),"glass",g,segs=26)
        s.lathe(f"liquid_fill_{i}",[(r*scale,z*scale) for r,z in [(0,.012),(.044,.012),(.074,.052),(.060,.082),(0,.082)]],
                (x,y,.981),material,g,segs=24,uv=False)
        if i:
            s.lathe(f"stopper_{i}",[(0,0),(.019,0),(.021,.03),(.028,.038),(0,.038)], (x,y,.981+.169*scale),
                    "endgrain",g,segs=12)
    s.lathe("mortar_skirt",[(0,0),(.08,0),(.11,.052),(.122,.088),(.096,.093),(.075,.051),(.04,.028),(0,.028)],
            (.49,-.183,.981),"limestone","Workbench/Tools",segs=28)
    s.segment("pestle",(.45,-.196,1.03),(.354,-.172,1.16),.025,"basalt","Workbench/Tools",segs=16)
    s.box("book_cover",(.27,.22,.042),(-.285,-.26,1.002),"redwax","Workbench/Notebook",bevel=.013,rotation=(0,0,-8))
    s.box("gilt_pages",(.238,.20,.026),(-.262,-.265,1.01),"linen","Workbench/Notebook",bevel=.005,rotation=(0,0,-8))
    s.lathe("lamp_base",[(0,0),(.07,0),(.075,.019),(.042,.059),(.032,.193),(.065,.205),(0,.205)],
            (.93,-.244,.981),"burnished_brass","Workbench/Lamp",segs=16)
    s.box("steady_lantern",(.079,.079,.135),(.93,-.244,1.263),"lantern","Workbench/Lamp",bevel=.015)
    s.lathe("lamp_cap",[(0,0),(.073,0),(.069,.026),(.026,.059),(0,.059)],(.93,-.244,1.33),"antique_bronze","Workbench/Lamp",segs=10)
    for i,(x,y) in enumerate([(-.28,-.008),(-.32,.033),(-.21,-.051)]):
        s.lathe(f"sample_dish_{i}",[(0,0),(.026,0),(.034,.01),(.026,.012),(.02,.005),(0,.005)],(x,y,.981),
                "glazed_cream","Workbench/Tools",segs=16)
    return s.finish()
