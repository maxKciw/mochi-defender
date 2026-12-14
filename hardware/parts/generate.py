"""
Mochi Defender – parametrischer Generator für alle Druckteile außer der Karosse.

    python3 hardware/parts/generate.py

Schreibt STL-Dateien nach hardware/stl/. Alle Maße in mm.
Koordinaten im Fahrzeugsystem (wie die Karosse): X von hinten (0) nach vorne,
Y von der rechten (0) zur linken Fahrzeugseite, Z nach oben, Boden = 0.
Exportiert wird jedes Teil in Druckorientierung.

Werte mit "PRUEFEN" sind Annahmen über Kit-Teile. Erst fit_test.stl drucken,
messen, hier anpassen, neu generieren.
"""
import math, os
import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "stl"))

# ---------------------------------------------------------------- Parameter
TIRE_OD, TIRE_W = 30.0, 13.85          # Gummireifen: Aussen-Ø gemessen 30 mm (Datenblatt sagt 33,7); Breite PRUEFEN
RIM_SEAT = 27.0                         # Felgenbett-Ø (gemessen ca. 27 mm, mit fit_test bestaetigen)
SPLINE_D = 4.8                          # PRUEFEN: Servo-Abtrieb (Verzahnung) Ø
SERVO_L, SERVO_W, SERVO_H = 23.0, 10.0, 26.0   # 9g-Servo Körper: 23 x 10 gemessen, Höhe ohne Knubbel ca. 26 (Foto)
SERVO_TAB_L, SERVO_TAB_FROM_TOP, SERVO_HOLES = 30.0, 6.0, 26.5   # Laschen gemessen 30 mm; Löcher als Langloch 25-28 mm
SERVO_SHAFT_FROM_END = 5.9
MAG_D, MAG_H = 4.4, 2.4                 # Tasche für Kit-Magnet 4 x 2 mm
CLR = 0.25                              # allgemeines Spiel

R = TIRE_OD / 2
AXLE_Z = R                              # Achshöhe = Reifenradius
X_REAR, X_FRONT = 37.1, 162.1           # Radmitten (aus der Karosse)
Y_RIGHT, Y_LEFT = 9.24, 78.64
YC = (Y_RIGHT + Y_LEFT) / 2
BODY_BOTTOM = 13.7
CHASSIS_MAGNETS = [(65.0, 13.6), (65.0, 74.3), (130.0, 12.8), (130.0, 75.1)]
ROOF_MAGNETS = [(23.6, 19.7, 77.9), (23.6, 67.7, 77.9), (101.6, 19.7, 77.4), (101.6, 67.7, 77.4)]
ROOF_FOOT_LIFT = [0.9, 0.9, 0.6, 0.8]   # Dach ist gewoelbt: Fuesse etwas hoeher
LADDER = dict(y=69.7, z=(40.0, 62.0), body_x=(4.5, 5.7))   # Anlage der Pads (Heck ist gewoelbt)
SPARE = dict(y=43.74, z=47.0, body_x=3.4, mag_dy=11.0, boss_depth=6.0, gap=3.7)  # gap: Abstand Rad-Rueckseite zur Heckklappe (Stossstange)

# ---------------------------------------------------------------- Helfer
def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def cyl(h, r, axis="z", at=(0, 0, 0), r2=None, seg=64):
    c = Manifold.cylinder(h, r, r if r2 is None else r2, seg)
    if axis == "x": c = c.rotate([0, 90, 0])
    if axis == "y": c = c.rotate([-90, 0, 0])
    return c.translate(list(at))

def union(parts):
    return Manifold.batch_boolean(parts, manifold3d_op("Add"))

def manifold3d_op(name):
    import manifold3d
    return getattr(manifold3d.OpType, name)

def from_trimesh(t):
    return Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32),
                         tri_verts=np.asarray(t.faces, np.uint32)))

def to_trimesh(m):
    me = m.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)

def export(m, name, to_bed=True):
    t = to_trimesh(m)
    if to_bed:
        t.apply_translation([-t.bounds[0][0], -t.bounds[0][1], -t.bounds[0][2]])
    path = os.path.join(OUT, name)
    t.export(path)
    e = t.extents
    print(f"{name:34s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:6.1f} mm   {t.volume/1000:6.1f} cm3   dicht={t.is_watertight}")
    return t

def magnet_pocket(at, axis="z", direction=1):
    """Tasche Ø MAG_D, Tiefe MAG_H, offen in Richtung -direction entlang axis ab Punkt at (Oberfläche)."""
    x, y, z = at
    h = MAG_H + 0.2
    if axis == "z":
        return cyl(h, MAG_D / 2, "z", (x, y, z - h if direction > 0 else z - 0.2))
    if axis == "x":
        return cyl(h, MAG_D / 2, "x", (x - h if direction > 0 else x - 0.2, y, z))

# ---------------------------------------------------------------- Felgen
RIM_FACE_D = 25.9                       # Felgenstern aus dem Originalmodell (1:24)

def rim_face(diameter=None):
    t = trimesh.load(os.path.join(HERE, "data", "rim_face.stl"))
    m = from_trimesh(t)              # Ø 25.9, Dicke 3.44, Außenseite oben (z max)
    if diameter:
        k = diameter / RIM_FACE_D
        m = m.scale([k, k, 1.0])
    return m

def wheel(front: bool):
    face = rim_face(RIM_SEAT + 1.0)                                    # Stern deckt den Reifenwulst ab
    fz = face.bounding_box()
    face_h = fz[5] - fz[2]
    body = cyl(TIRE_W, RIM_SEAT / 2)                                   # Felgenbett (massiv, Infill)
    flange_in = cyl(0.9, RIM_SEAT / 2 + 0.9)                           # Innenhorn
    face = face.translate([0, 0, TIRE_W + 0.5 - face_h])               # Felgenstern 0.5 mm über Reifen
    w = union([body, flange_in, face])
    if front:
        w = w - cyl(TIRE_W + 2, 2.15 + 0.1, at=(0, 0, -0.5))            # Lager für Achsstummel Ø4
        w = w - cyl(2.2, 3.2, at=(0, 0, TIRE_W + 0.5 - 2.0))           # Senkung Schraube M2.5 + Scheibe
    else:
        w = w - cyl(3.6, SPLINE_D / 2 + 0.05, at=(0, 0, -0.1))          # Servo-Verzahnung (Presssitz)
        w = w - cyl(TIRE_W + 2, 1.15, at=(0, 0, -0.5))                 # Servo-Schraube M2
        w = w - cyl(2.2, 2.4, at=(0, 0, TIRE_W + 0.5 - 2.0))           # Senkung Schraubenkopf
    return w

# ---------------------------------------------------------------- iPhone-Klemmen
PHONE_W, PHONE_L, PHONE_T = 67.1, 138.3, 7.1           # iPhone 6s
PHONE_CLR = 0.3                                         # Spiel seitlich je Seite
CLIP_T, CLIP_LIP = 1.2, 0.7                             # Armstaerke, Rastnase

def phone_clip(x, side, z0, length=8.0):
    """Federnder Klemmarm an einer Handyseite (side=-1 rechts, +1 links), Rastnase ueber der runden Kante."""
    yi = YC + side * (PHONE_W / 2 + PHONE_CLR)          # Innenseite des Arms
    yo = yi + side * CLIP_T
    ya, yb = sorted((yi, yo))
    arm = box(x - length / 2, x + length / 2, ya, yb, z0 - 1.6, z0 + PHONE_T - 0.4)
    zl = z0 + PHONE_T - 1.6                              # Nase sitzt ueber der oberen Rundung
    lip = Manifold.batch_hull([
        box(x - length / 2, x + length / 2, *sorted((yi, yi - side * CLIP_LIP)), zl - 0.3, zl),
        box(x - length / 2, x + length / 2, *sorted((yi, yi - side * 0.05)), z0 + PHONE_T - 0.6, z0 + PHONE_T - 0.4),
    ])
    return union([arm, lip])

# ---------------------------------------------------------------- Chassis
def servo_wall(y_tab, side):
    """Halteplatte für ein Antriebsservo. side=-1: Abtrieb zeigt nach -Y."""
    body_x0 = X_REAR - SERVO_SHAFT_FROM_END
    x_mid = body_x0 + SERVO_L / 2
    if side < 0:
        wy0, wy1 = y_tab, y_tab + 2.5
    else:
        wy0, wy1 = y_tab - 2.5, y_tab
    wall = box(x_mid - SERVO_TAB_L / 2 - 3, x_mid + SERVO_TAB_L / 2 + 3, wy0, wy1, 10.5, AXLE_Z + SERVO_W / 2 + 4)
    win = box(body_x0 - CLR, body_x0 + SERVO_L + CLR, wy0 - 1, wy1 + 1,
              AXLE_Z - SERVO_W / 2 - CLR, AXLE_Z + SERVO_W / 2 + CLR)
    holes = [Manifold.batch_hull([cyl(5, 0.95, "y", (x_mid + s * d / 2, wy0 - 1, AXLE_Z)) for d in (25.0, 28.0)]) for s in (-1, 1)]
    return wall - win - union(holes)

def chassis():
    deck = union([
        box(10, 185, 19, YC * 2 - 19, 10.5, 12.5),
        box(58, 137, 8.0, 80.0, 10.5, 12.5),
    ])
    # Aussparungen für die Antriebsservos
    bx0 = X_REAR - SERVO_SHAFT_FROM_END
    top_r = Y_RIGHT + TIRE_W / 2 + 0.8          # Servo-Oberseite rechts (Abtrieb -Y)
    top_l = Y_LEFT - TIRE_W / 2 - 0.8
    deck = deck - box(bx0 - 0.5, bx0 + SERVO_L + 0.5, top_r - 1, top_r + SERVO_H + 0.5, 9, 14)
    deck = deck - box(bx0 - 0.5, bx0 + SERVO_L + 0.5, top_l - SERVO_H - 0.5, top_l + 1, 9, 14)
    parts = [deck]
    parts.append(servo_wall(top_r + SERVO_TAB_FROM_TOP, -1))
    parts.append(servo_wall(top_l - SERVO_TAB_FROM_TOP, +1))
    # Magnet-Pads zur Karosse
    for (x, y) in CHASSIS_MAGNETS:
        parts.append(cyl(BODY_BOTTOM - 0.1 - 10.5, 4.5, at=(x, y, 10.5)))
    # Lenkpunkte der vorderen Nachlaufräder
    for y in (20.0, YC * 2 - 20.0):
        parts.append(cyl(3.0, 3.6, at=(168.0, y, 10.5)))
    # Stützen für das iPhone-Tablett
    for x in (64.0, 140.0):
        for y in (22.0, YC * 2 - 22.0):
            parts.append(box(x - 3, x + 3, y - 3, y + 3, 12.0, 36.5))
    # iPhone-Tablett (Bildschirm nach unten, Kamera-Ende vorne)
    tray = box(35, 177, YC - 34.0, YC + 34.0, 36.4, 38.0)
    for x0, x1 in ((48, 58), (70, 132), (146, 170)):
        tray = tray - box(x0, x1, YC - 16, YC + 16, 35, 39)
    for x0, x1 in ((33.5, 51.0), (150.5, 173.0)):                       # Freigang Radhaeuser
        for y0, y1 in ((0, 26.6), (YC * 2 - 26.6, 90)):
            tray = tray - box(x0, x1, y0, y1, 35, 39)
    clips = [phone_clip(x, sd, 38.0) for x in (62.0, 112.0) for sd in (-1, 1)]   # Klemmen seitlich
    tray = union([tray] + clips + [box(35, 36.8, YC - 17, YC + 17, 38.0, 41.5),          # Anschlag hinten
                  box(175.6, 177, YC - 30, YC - 22, 38.0, 39.6),              # Anschlaege vorne
                  box(175.6, 177, YC + 22, YC + 30, 38.0, 39.6)])
    parts.append(tray)
    # Akku-Wanne (Kit-Akku 14500 2S, Maße PRUEFEN) mit Ösen für die Nylonschnur
    cradle = box(70, 126, YC - 17, YC + 17, 12.5, 16.0) - box(72, 124, YC - 15, YC + 15, 12.0, 17.0)
    parts.append(cradle)
    # Turm für das Spender-Servo (Abtrieb nach hinten durch die Heckwand)
    top_x = SPARE["body_x"] + SPARE["boss_depth"] + 0.2      # Servo-Oberseite
    tab_x = top_x + SERVO_TAB_FROM_TOP
    sz0 = SPARE["z"] - SERVO_SHAFT_FROM_END
    tower = box(tab_x, tab_x + 2.5, SPARE["y"] - 9.5, SPARE["y"] + 9.5, 12.0, sz0 + SERVO_L + 6)
    tower = tower - box(tab_x - 1, tab_x + 4, SPARE["y"] - SERVO_W / 2 - CLR, SPARE["y"] + SERVO_W / 2 + CLR,
                        sz0 - CLR, sz0 + SERVO_L + CLR)
    zmid = sz0 + SERVO_L / 2
    tower = tower - union([Manifold.batch_hull([cyl(5, 0.95, "x", (tab_x - 1, SPARE["y"], zmid + s * d / 2)) for d in (25.0, 28.0)]) for s in (-1, 1)])
    gussets = [box(tab_x + 2.5, 30.0, SPARE["y"] + s * 8.5 - 1, SPARE["y"] + s * 8.5 + 1, 12.0, 36.0) for s in (-1, 1)]
    parts += [tower] + gussets + [box(10, tab_x + 2.5, SPARE["y"] - 9.5, SPARE["y"] + 9.5, 10.5, 12.5)]
    c = union(parts)
    # Bohrungen: Magnettaschen, Lenkzapfen, Akkuschnur
    cuts = [magnet_pocket((x, y, BODY_BOTTOM - 0.1)) for (x, y) in CHASSIS_MAGNETS]
    cuts += [cyl(5, 1.6 + 0.15, at=(168.0, y, 9.5)) for y in (20.0, YC * 2 - 20.0)]
    cuts += [box(x - 2, x + 2, y - 1, y + 1, 9, 14) for x in (80, 116) for y in (YC - 19.5, YC + 19.5)]
    return c - union(cuts)

def knuckle(left: bool):
    """Nachlauf-Achsschenkel vorne: Zapfen Ø3 nach unten, Achsstummel Ø4 nach außen."""
    py = 20.0
    stub_len = 13.6
    parts = [
        cyl(3.0, 1.5, at=(168.0, py, 10.6)),                            # Zapfen (im Chassis-Lager)
        box(164.5, 171.5, py - 3.5, py + 3.5, 13.6, 19.5),              # Gelenkblock
        box(159.0, 168.0, 16.9, py + 1.5, 13.6, 20.2),                  # Arm zur Achse
        cyl(stub_len, 2.0, "y", (X_FRONT, 16.9 - stub_len, AXLE_Z)),    # Achsstummel
        cyl(1.0, 3.4, "y", (X_FRONT, 16.9 - 0.6, AXLE_Z)),              # Anlaufscheibe
    ]
    k = union(parts)
    k = k - cyl(6, 1.05, at=(168.0, py, 9.0))                           # Bohrung für M2.5 von unten
    k = k - cyl(6, 1.05, "y", (X_FRONT, 16.9 - stub_len - 0.5, AXLE_Z)) # Bohrung für M2.5 im Stummel
    if left:
        k = k.mirror([0, 1, 0]).translate([0, 2 * YC, 0])
    return k

# ---------------------------------------------------------------- Reserverad-Spender
SP_DEPTH, SP_ID = TIRE_W, TIRE_OD - 3.5
PLATE_T, ROTOR_T, RES_LEDGE = 3.0, 3.4, 0.6
POCKET_R, POCKET_D = SP_ID / 2 - 3.6, 3.8

def spare_drum():
    """Reserverad: Reifenschale + Felgenstern, hinten offen. Lokale Achse z, Rückseite z=0."""
    outer = cyl(SP_DEPTH - 2.0, R, at=(0, 0, 1.0))
    outer = union([outer, cyl(1.0, R - 1.0, at=(0, 0, 0), r2=R), cyl(1.0, R, at=(0, 0, SP_DEPTH - 1.0), r2=R - 1.0)])
    # Profil: 24 Querrillen
    grooves = [box(-0.5, 0.5, R - 0.6, R + 1, 1.5, SP_DEPTH - 1.5).rotate([0, 0, i * 15]) for i in range(24)]
    d = outer - union(grooves)
    face = rim_face(TIRE_OD - 2.4); fb = face.bounding_box(); fh = fb[5] - fb[2]
    d = d - cyl(SP_DEPTH - fh + 0.01, SP_ID / 2, at=(0, 0, -0.01))                # Hohlraum
    d = union([d, face.translate([0, 0, SP_DEPTH + 0.3 - fh])])
    # Anschlag für den Rotor
    z_ledge = PLATE_T + ROTOR_T + 0.3
    d = union([d, cyl(RES_LEDGE, SP_ID / 2 + 0.2, at=(0, 0, z_ledge)) - cyl(RES_LEDGE + 1, SP_ID / 2 - 2.2, at=(0, 0, z_ledge - 0.5))])
    d = d - cyl(SP_DEPTH + 2, 5.0 + CLR / 2, at=(0, 0, 0))                          # Einfüllöffnung (Radkappe)
    d = d - box(-2.2, 2.2, -R - 1, -SP_ID / 2 + 0.5, -0.1, PLATE_T)                # Auslass-Schlitz unten
    return d

def spare_plate():
    """Rueckplatte (sitzt hinten im Reserverad). z=0 ist die Seite zur Heckklappe."""
    gap = SPARE["gap"]
    p = cyl(PLATE_T, SP_ID / 2 - 0.15)
    p = union([p, box(-2.1, 2.1, -R + 0.2, -SP_ID / 2 + 0.5, 0, PLATE_T)])          # Nase im Auslass-Schlitz
    p = union([p] + [cyl(gap, 4.0, at=(s * SPARE["mag_dy"], 0, -gap)) for s in (-1, 1)])   # Abstandshalter
    cuts = [cyl(PLATE_T + gap + 1, 3.1, at=(0, 0, -gap - 0.5))]                      # Kupplung
    cuts += [cyl(PLATE_T - 0.6 + 0.01, POCKET_D / 2 + 0.1, at=(0, -POCKET_R, 0.6))]   # Auslass (6 Uhr) bis in den Kanal
    cuts += [box(-2.1, 2.1, -R, -POCKET_R, 0.6, 2.4)]                                # innenliegender Kanal nach unten
    cuts += [magnet_pocket((s * SPARE["mag_dy"], 0, -gap), "z", -1) for s in (-1, 1)]  # Magnete zur Heckklappe
    return p - union(cuts)

def spare_rotor():
    r = cyl(ROTOR_T, SP_ID / 2 - 0.4)
    pockets = [cyl(ROTOR_T + 1, POCKET_D / 2, at=(POCKET_R * math.cos(math.radians(a)),
                                                  POCKET_R * math.sin(math.radians(a)), -0.5))
               for a in (45, 135, 225, 315)]
    dbore = cyl(ROTOR_T + 1, 2.5 + 0.1, at=(0, 0, -0.5)) - box(2.0 + 0.1, 4, -4, 4, -1, ROTOR_T + 2)
    return r - union(pockets) - dbore

def spare_coupling():
    cup_len = SPARE["boss_depth"] + SPARE["gap"] + PLATE_T + 0.2
    c = union([cyl(cup_len, 3.0),
               cyl(ROTOR_T, 2.5, at=(0, 0, cup_len)) - box(2.0, 4, -4, 4, cup_len - 1, cup_len + ROTOR_T + 1)])
    c = c - cyl(3.6, SPLINE_D / 2 + 0.05, at=(0, 0, -0.1))                           # auf Servo-Verzahnung
    c = c - cyl(cup_len + ROTOR_T + 2, 1.15, at=(0, 0, -0.5))                        # Servo-Schraube M2 durchstecken
    return c

def spare_cap():
    plug = cyl(3.0, 5.0 - 0.1)
    cap = cyl(1.4, 6.2, at=(0, 0, 3.0)) + Manifold.sphere(4.0, 48).scale([1, 1, 0.35]).translate([0, 0, 4.4])
    c = union([plug, cap]) - cyl(2.4, 3.8, at=(0, 0, -0.01))                         # hohler Stopfen
    c = c - box(-0.6, 0.6, 5.0, 7, 2.9, 5)                                           # Fingernagel-Kerbe
    return c

def funnel():
    f = cyl(14, 15, r2=4.6) - cyl(14.02, 14.0, r2=3.6, at=(0, 0, -0.01))
    spout = cyl(6, 4.6) - cyl(6.02, 3.6, at=(0, 0, -0.01))
    return union([spout, f.translate([0, 0, 6])])

# ---------------------------------------------------------------- Dachträger, Leiter, Box
RACK_Z = 83.0
def roof_rack():
    x0, x1, y0, y1 = 10.0, 118.0, 12.0, 76.0
    t, h = 2.6, 2.2
    bars = [box(x0, x1, y0, y0 + t, RACK_Z, RACK_Z + h), box(x0, x1, y1 - t, y1, RACK_Z, RACK_Z + h),
            box(x0, x0 + t, y0, y1, RACK_Z, RACK_Z + h), box(x1 - t, x1, y0, y1, RACK_Z, RACK_Z + h)]
    for x in (23.6, 30, 48, 66, 84, 101.6):
        bars.append(box(x - 1.2, x + 1.2, y0, y1, RACK_Z, RACK_Z + h))
    for y in (19.7, 67.7):
        bars.append(box(x0, x1, y - 1.2, y + 1.2, RACK_Z, RACK_Z + h))
    for y in (y0 + t / 2, y1 - t / 2):                                              # Reling
        bars.append(box(x0 + 4, x1 - 4, y - 1.0, y + 1.0, RACK_Z + h, RACK_Z + h + 2.6))
        for x in np.linspace(x0 + 6, x1 - 6, 6):
            bars.append(cyl(2.6, 0.9, at=(x, y, RACK_Z + h)))
    feet = [cyl(RACK_Z - z - l + 0.01, 4.0, at=(x, y, z + l)) for (x, y, z), l in zip(ROOF_MAGNETS, ROOF_FOOT_LIFT)]
    pads = [cyl(3.4, 4.0, at=(x, y, RACK_Z)) for x in (30.0, 66.0, 102.0) for y in (30.0, 58.0)]
    for y in (30.0, 58.0):
        bars.append(box(x0, x1, y - 1.2, y + 1.2, RACK_Z, RACK_Z + h))
    r = union(bars + feet + pads)
    cuts = [magnet_pocket((x, y, z + l), "z", -1) for (x, y, z), l in zip(ROOF_MAGNETS, ROOF_FOOT_LIFT)]
    cuts += [magnet_pocket((x, y, RACK_Z + 3.4), "z", +1) for x in (30.0, 66.0, 102.0) for y in (30.0, 58.0)]
    return r - union(cuts)

def ladder():
    y0, y1 = LADDER["y"] - 4.7, LADDER["y"] + 4.7
    zb, zt = 37.0, RACK_Z + 2.2
    rails = [box(1.8, 3.8, y - 1.0, y + 1.0, zb, zt + 2.0) for y in (y0, y1)]
    rungs = [cyl(y1 - y0, 0.8, "y", (2.8, y0, z)) for z in np.arange(zb + 3, zt - 1, 5.0)]
    pads = [cyl(bx - 0.1 - 3.8, 3.6, "x", (3.8, LADDER["y"], z)) for z, bx in zip(LADDER["z"], LADDER["body_x"])] + [box(3.0, 4.0, y0, y1, z - 3, z + 3) for z in LADDER["z"]]
    hook = [box(1.8, 13.8, y0 - 1, y1 + 1, zt, zt + 2.0), box(12.0, 13.8, y0 - 1, y1 + 1, RACK_Z + 0.4, zt)]
    l = union(rails + rungs + pads + hook)
    cuts = [magnet_pocket((bx - 0.1, LADDER["y"], z), "x", +1) for z, bx in zip(LADDER["z"], LADDER["body_x"])]
    return l - union(cuts)

def roof_box():
    L, W, H, wt = 46.0, 24.0, 13.0, 1.2
    b = box(0, L, 0, W, 0, H) - box(wt, L - wt, wt, W - wt, wt + 1.6, H + 1)
    b = b - union([magnet_pocket((L / 2 + s * 18.0, W / 2, 0.0), "z", -1) for s in (-1, 1)])
    ribs = [box(x, x + 0.8, -0.4, W + 0.4, 3, H - 2) for x in np.linspace(6, L - 7, 5)]
    b = union([b] + ribs)
    lid = union([box(0, L, 0, W, 0, 1.4), box(wt + CLR, L - wt - CLR, wt + CLR, W - wt - CLR, 1.4, 3.2)
                 - box(wt + 1.2, L - wt - 1.2, wt + 1.2, W - wt - 1.2, 1.3, 3.5)])
    return b, lid

# ---------------------------------------------------------------- Passtest
def fit_test():
    base = box(0, 180, 0, 44, 0, 2.0)
    parts = [base]
    cuts = []
    for i, d in enumerate((26.0, 26.5, 27.0, 27.5, 28.0, 28.5)):                    # Felgenbett-Ringe
        parts.append(cyl(6.0, d / 2, at=(15 + i * 30, 16, 2.0)) - cyl(7, d / 2 - 1.6, at=(15 + i * 30, 16, 1.5)))
    for i, d in enumerate((4.6, 4.7, 4.8, 4.9, 5.0)):                               # Servo-Verzahnung
        parts.append(cyl(4.0, 4.0, at=(8 + i * 10, 38, 2.0)))
        cuts.append(cyl(5.0, d / 2, at=(8 + i * 10, 38, 2.5)))
    for i, d in enumerate((4.2, 4.4, 4.6)):                                          # Magnettaschen
        cuts.append(cyl(MAG_H + 0.1, d / 2, at=(70 + i * 8, 38, 2.0 - MAG_H - 0.05)))
        win = box(30, 30 + SERVO_L + 2 * CLR, -1, 1, 0, 0)                               # Platzhalter
    t = union(parts) - union(cuts)
    # Servo-Fenster als Rahmen
    frame = box(0, SERVO_TAB_L + 8, 0, SERVO_W + 8, 0, 2.5) - box(4 - CLR, 4 + SERVO_L + CLR, 4 - CLR, 4 + SERVO_W + CLR, -1, 4)
    frame = frame - union([Manifold.batch_hull([cyl(4, 0.95, at=(4 + SERVO_L / 2 + s * d / 2, 4 + SERVO_W / 2, -1)) for d in (25.0, 28.0)]) for s in (-1, 1)])
    return union([t, frame.translate([100, 33, 0])])

def phone_clip_test():
    """Kurzes Stueck Tablett mit zwei Klemmen: iPhone muss hoerbar einrasten und fest sitzen."""
    plate = box(0, 12, YC - 36.5, YC + 36.5, 36.4, 38.0)
    t = union([plate, phone_clip(6.0, -1, 38.0, 10.0), phone_clip(6.0, 1, 38.0, 10.0)])
    return t

# ---------------------------------------------------------------- main
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    export(fit_test(), "00_passtest.stl")
    export(phone_clip_test(), "01_passtest_iphone_klemme.stl")
    export(wheel(front=False), "felge_hinten_servo_x2.stl")
    export(wheel(front=True), "felge_vorne_x2.stl")
    export(chassis(), "chassis.stl")
    export(knuckle(False), "achsschenkel_rechts.stl")
    export(knuckle(True), "achsschenkel_links.stl")
    export(spare_drum(), "spender_reserverad.stl")
    export(spare_plate(), "spender_rueckplatte.stl")
    export(spare_rotor(), "spender_rotor.stl")
    export(spare_coupling(), "spender_kupplung.stl")
    export(spare_cap(), "spender_radkappe.stl")
    export(funnel(), "spender_trichter.stl")
    export(roof_rack().mirror([0, 0, 1]), "dachtraeger.stl")
    export(ladder(), "leiter.stl")
    b, lid = roof_box()
    export(b, "dachbox.stl")
    export(lid, "dachbox_deckel.stl")
