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
TIRE_OD, TIRE_W = 30.0, 19.0           # Gummireifen: Breite 19 mm gemessen. Aussen-Ø PRUEFEN (Datenblatt sagt 33,7)
TIRE_LIP_W = 2.0                        # Der Reifen hat innen an beiden Raendern einen 2 mm breiten Flansch
RIM_W = 14.0                            # Breite des Reifens: von Max nachgemessen 14 mm (Bambu-Datenblatt 13,85). TIRE_W bleibt die Radposition: Chassis und Achsschenkel sind dafuer gedruckt
RIM_OFF = TIRE_W - RIM_W                # so weit sitzt der Reifen von der Rad-Innenseite nach aussen, dazwischen nur ein Nabenhals
RIM_NECK = 20.0                         # Ø des Nabenhalses an der Rad-Innenseite
RIM_LIP_T, RIM_LIP_H = 1.2, 0.8         # Rand aussen: 1,2 mm dick, 0,8 mm ueber dem Sitz (0,5/0,5 ist beim Abziehen abgebrochen)
RIM_SEAT = 30.0                         # Felgen-Ø an beiden Raendern, dort sitzen die Flansche des Reifens
RIM_RIDGE = 31.0                        # Ø der Erhoehung dazwischen: die Flansche schnappen drueber und halten den Reifen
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
BODY = "defender90"                     # welche Karosse: "defender90" (1997, verlaengert) oder "defender110" (neu)
if BODY == "defender90":
    BODY_FILE = "karosse_defender90.stl"
    BODY_BOTTOM = 17.8                  # Unterkante Schweller (Karosse 4 mm tiefer als im Modell)
    MAG_BODY_D, MAG_BODY_H, PAD_R = 8.4, 4.3, 6.0      # Karosse <-> Chassis: Magnet 8 x 4 mm
    CHASSIS_MAGNETS = [(76.0, 13.4), (76.0, 74.48), (124.0, 13.4), (124.0, 74.48)]
    ROOF_MAGNETS = [(23.6, 19.7, 86.5), (23.6, 67.7, 86.5), (101.6, 19.7, 82.3), (101.6, 67.7, 82.3)]
    ROOF_FOOT_LIFT = [0.3, 0.3, 0.3, 0.3]
    RACK_Z = 91.5
    LADDER = dict(y=69.7, z=(46.0, 62.0), body_x=(7.2, 7.2))    # Heck ist eben
    SPARE = dict(y=43.94, z=47.0, body_x=7.2, mag_dy=11.0, boss_depth=6.0, gap=3.7)
else:
    BODY_FILE = "karosse_defender110_1-24.stl"
    BODY_BOTTOM = 13.7
    MAG_BODY_D, MAG_BODY_H, PAD_R = 4.4, 2.4, 4.5      # Kit-Magnet 4 x 2 mm
    CHASSIS_MAGNETS = [(65.0, 13.6), (65.0, 74.3), (130.0, 12.8), (130.0, 75.1)]
    ROOF_MAGNETS = [(23.6, 19.7, 77.9), (23.6, 67.7, 77.9), (101.6, 19.7, 77.4), (101.6, 67.7, 77.4)]
    ROOF_FOOT_LIFT = [0.9, 0.9, 0.6, 0.8]   # Dach ist gewoelbt: Fuesse etwas hoeher
    RACK_Z = 83.0
    LADDER = dict(y=69.7, z=(40.0, 62.0), body_x=(4.5, 5.7))   # Anlage der Pads (Heck ist gewoelbt)
    SPARE = dict(y=43.74, z=47.0, body_x=3.4, mag_dy=11.0, boss_depth=6.0, gap=3.7)  # gap: Abstand Rad-Rueckseite zur Heckklappe (Stossstange)

# Vorderachse: Nachlaufraeder, die frei schwenken (ca. +-40 Grad). Ein Gummi je Seite zieht sie auf Geradeaus.
ARM_Y = Y_RIGHT + TIRE_W / 2 + 0.735    # Anlage des Rads am Achsschenkel (rechts)
PIVOT_X, PIVOT_Y = 168.0, ARM_Y + 6.2   # Schwenkachse rechts; links gespiegelt
PIN_D, PIN_L = 6.0, 6.0                 # Lenkzapfen: dick genug fuer die M2.5-Schraube, lang genug gegen Kippen
STUB_D = 5.0                            # Nennmass Achsstummel der Vorderraeder (Bohrung der Felge = +0,4)
STUB_AIR = 0.3                          # Stummel Ø 4,7: "bissl duenner" (Max). Ø 5,0 lief in den neuen Felgen schon gut, die Schraube mit Scheibe haelt das Rad
# Lenkung: 180-Grad-Servo steht hochkant in der Mitte vor dem Akku, Welle zeigt nach vorne. Das Servohorn (einarmig, aus dem Kit) zeigt nach oben
# und greift in den Schlitz der Spurstange. Masse des Servos aus Bambus CAD-Modell (PG001/PG002).
SV_TIP_X = 157.5                        # Wellenende des Lenkservos
SV_SHAFT_Y, SV_SHAFT_Z = YC, 16.0          # Welle unten: Koerper reicht von z 10 bis 32,7, Laschen von 5,1 bis 37,6
SV_MID_Z = SV_SHAFT_Z + 5.35               # Mitte des Servo-Koerpers
SV_BODY, SV_TABS, SV_W = 22.7, 32.5, 12.0  # Koerperlaenge, Laenge ueber die Laschen, Breite
SV_TAB_Z0, SV_TAB_T = 12.22, 2.3        # Laschen: Abstand der Vorderseite vom Wellenende, Dicke
ROD_X = SV_TIP_X - 0.8                  # Spurstange in der Ebene des Servohorns
STEER_ARM = PIVOT_X - ROD_X             # Lenkhebel am Achsschenkel, zeigt nach hinten
ROD_Z0, ROD_T = SV_SHAFT_Z + 12 - 1.25, 2.5   # Spurstange: Unterkante, Dicke. 12 mm ueber der Servowelle
TOE_ROD = 0.15                          # Vorspur: jedes Auge der Spurstange sitzt so viel weiter aussen -> ca. 0,8 Grad je Rad. Der Rollwiderstand drueckt die Raeder gegen das Spiel, sie flattern nicht
ROD_PIN_D = 5.0                         # Zapfen fuer die Spurstange am Lenkhebel: Ø 3 liess keinen Platz fuer eine Schraube (Wand 0,45 mm)
HORN_W = 6.0                            # Breite des Servohorns, von Max gemessen
HORN_SLOT = 9.0                         # Schlitz fuers Horn: 6 mm Horn braucht bei 28 Grad Schraeglage 8,2 mm. Mitnahme macht die Schraube in der Lasche, nicht der Schlitz

# Antrieb hinten: je ein 030-Motor mit 1:48-Getriebe pro Rad. Masse aus Bambus CAD-Modell (LA024, "Reducer"):
# Gehaeuse 22 x 18 x 54,35 mm, Abtrieb 11,15 mm vom Motorritzel, Welle Ø 5,3 mit Abflachungen, 8,1 mm lang, Bohrung Ø 2.
GB_W, GB_T, GB_L = 22.0, 18.0, 54.35     # Gehaeuse: Breite (steht hochkant), Dicke (quer), Laenge (laengs)
GB_BACK, GB_FRONT = 11.0, 43.35          # Gehaeuse hinter / vor der Abtriebsachse
GB_SHAFT_L, GB_SHAFT_D = 8.1, 5.3
GB_Y0 = YC - GB_T                        # Abtriebsseite des rechten Getriebes; die zwei Gehaeuse liegen Ruecken an Ruecken
GB_Z0, GB_Z1 = AXLE_Z - GB_W / 2, AXLE_Z + GB_W / 2
HUB_BOSS = 4.5                           # Nabe der Hinterradfelge nach innen, zum Getriebe hin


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

RIM_STYLE = "turbine"                   # "turbine": Front aus rim_cap_tg002.stl, "stern": Felgenstern des Originalmodells
HUB_SEAT_FRONT, HUB_SEAT_REAR = 12.35, 6.1   # Hoehe der Schraubenauflage ab Felgen-Innenseite

def output_socket():
    """Negativ der Getriebe-Abtriebswelle: Achse = Z, Wellenende bei z = 0, Welle nach -z, rundum 0,12 mm Spiel."""
    t = trimesh.load(os.path.join(HERE, "data", "abtrieb_bambu.stl"))
    m = from_trimesh(t).translate([0, -23.3, -11.15])                  # Wellenende in den Ursprung, Achse = Y
    m = m ^ box(-4, 4, -(GB_SHAFT_L - 0.3), 0.01, -4, 4)               # nur die Welle, ohne Zahnrad-Bund
    m = m.rotate([90, 0, 0])
    d = 0.12                                                           # Spiel rundum: Welle in 8 Richtungen verschoben vereinigt
    return union([m.translate([d * math.cos(k * math.pi / 4), d * math.sin(k * math.pi / 4), 0]) for k in range(8)])

def gearbox(left: bool):
    """Getriebe mit Motor als Platzhalter (Bambus Modell) an seinem Platz im Auto. Nur fuer Pruefung und Vorschau."""
    m = from_trimesh(trimesh.load(os.path.join(HERE, "data", "getriebe_bambu.stl")))
    m = m.translate([0, -15.2, -11.15])                                # Abtriebsachse durch den Ursprung, Abtriebsseite bei y = 0
    if left:
        m = m.transform([[0, 0, -1, X_REAR], [0, 1, 0, 2 * YC - GB_Y0], [1, 0, 0, AXLE_Z]])
    else:
        m = m.transform([[0, 0, -1, X_REAR], [0, -1, 0, GB_Y0], [-1, 0, 0, AXLE_Z]])
    return m

HOLDER_TAB_Z = 5.6                       # Unterseite der Lasche: Schraubenkoepfe liegen nicht tiefer als die Getriebe
HOLDER_POST_X = X_REAR - GB_BACK - 5.6
HOLDER_POSTS_Y = (YC - 13.5, YC + 13.5)

def gearbox_holder():
    """Keil hinter den Getrieben: greift unter die abgeschraegte hintere Kante der Gehaeuse und haelt sie oben.
    Nichts liegt unter den Getrieben, der tiefste Punkt bleibt deren Unterseite. 2x M2.5 von unten."""
    x0 = X_REAR - GB_BACK - 0.25
    y0, y1 = GB_Y0 + 0.3, 2 * YC - GB_Y0 - 0.3
    wedge = Manifold.batch_hull([box(x0, x0 + 0.1, y0, y1, GB_Z0, GB_Z0 + 4.4), box(x0 + 3.95, x0 + 4.05, y0, y1, GB_Z0, GB_Z0 + 0.3)])   # Kante der Gehaeuse ist rund, Keil bleibt darunter
    h = union([wedge, box(x0 - 1.6, x0 + 0.1, y0, y1, GB_Z0, GB_Z0 + 6.3),        # Rueckwand gehoert zum Keil, damit die Getriebe schraeg eingesetzt werden koennen
               box(HOLDER_POST_X - 4.5, x0, y0, y1, HOLDER_TAB_Z, HOLDER_TAB_Z + 1.2)])
    return h - union([cyl(3, 1.45, at=(HOLDER_POST_X, y, HOLDER_TAB_Z - 1)) for y in HOLDER_POSTS_Y])

def steering_servo():
    """Lenkservo als Platzhalter (Bambus Modell) an seinem Platz. Nur fuer Pruefung und Vorschau."""
    m = from_trimesh(trimesh.load(os.path.join(HERE, "data", "servo_bambu.stl"))).translate([-21.6, -6.0, 0])
    return m.transform([[0, 0, -1, SV_TIP_X], [0, -1, 0, SV_SHAFT_Y], [-1, 0, 0, SV_SHAFT_Z]])

def tie_rod(shift=0.0):
    """Spurstange: verbindet die Lenkhebel beider Achsschenkel. Sie laeuft komplett VOR dem Servohorn vorbei
    (die alte lief ueber dem Servo und stiess am runden Wellenbund an). Nur die beiden Augen sitzen weiter hinten auf den Zapfen.
    Mitgenommen wird sie ueber eine Servoschraube: von vorne durch das Langloch der stehenden Lasche in ein Loch des Horns.
    Das Langloch gleicht aus, dass die Schraube auf einem Kreisbogen laeuft und die Stange nur seitlich."""
    ya, yb = PIVOT_Y - TOE_ROD, 2 * YC - PIVOT_Y + TOE_ROD
    x0, x1 = ROD_X + 2.75, ROD_X + 5.75                                  # Balken und Lasche vor dem Horn. Aus Max' Foto: Horn-Vorderseite ca. 4 mm vor dem Wellenbund (x ~158,2), also gut 1 mm Luft
    r = union([box(x0, x1, ya, yb, ROD_Z0, ROD_Z0 + ROD_T),
               box(x0, x1, SV_SHAFT_Y - 5.0, SV_SHAFT_Y + 5.0, ROD_Z0, SV_SHAFT_Z + 19.0)]   # Lasche: 2,9 mm Steg ueber dem Langloch (vorher 0,9: das Langloch schneidet den Balken unten durch, die Haelften haengen nur an diesem Steg). Unten buendig, damit die Stange flach druckt
              + [Manifold.batch_hull([cyl(ROD_T, ROD_PIN_D / 2 + 2.2, at=(ROD_X, y, ROD_Z0)), box(x0, x1, y - 3.4, y + 3.4, ROD_Z0, ROD_Z0 + ROD_T)])
                 for y in (ya, yb)])                                     # Augen auf den Zapfen der Lenkhebel
    r = r - union([cyl(ROD_T + 2, ROD_PIN_D / 2 + 0.15, at=(ROD_X, y, ROD_Z0 - 1)) for y in (ya, yb)])   # 0,15 Luft je Seite (vorher 0,25): weniger Spiel in der Spur
    r = r - Manifold.batch_hull([cyl(5, 1.1, "x", (x0 - 1, SV_SHAFT_Y, SV_SHAFT_Z + h)) for h in (10.0, 15.0)])   # Langloch: Hornloch zwischen 10 und 15 mm Radius
    return r.translate([0, shift, 0])

def wheel(front: bool):
    top = TIRE_W + RIM_LIP_T                                           # Felgenrand steht ueber den Reifen
    body = cyl(RIM_W, RIM_SEAT / 2, at=(0, 0, RIM_OFF)) + Manifold.cylinder(RIM_OFF + 0.1, RIM_NECK / 2, RIM_SEAT / 2, 96)   # Felge aussen, innen ein Kegel als Nabenhals: druckt ohne Stuetzen
    ridge = cyl(RIM_W - 2 * TIRE_LIP_W, RIM_RIDGE / 2, at=(0, 0, RIM_OFF + TIRE_LIP_W))   # Erhoehung in der Mitte
    if RIM_STYLE == "turbine":
        lip = cyl(RIM_LIP_T, RIM_SEAT / 2 + RIM_LIP_H, at=(0, 0, TIRE_W))   # Rand haelt den Reifen aussen
        cap = from_trimesh(trimesh.load(os.path.join(HERE, "data", "rim_cap_tg002.stl"))).translate([0, 0, top])
        w = union([body, ridge, lip]) ^ cap                            # Front als Relief in die Felge schneiden
    else:
        face = rim_face(RIM_SEAT + 1.0)                                # Stern deckt den Reifenwulst ab
        fz = face.bounding_box()
        w = union([body, ridge, face.translate([0, 0, top - (fz[5] - fz[2])])])
    if front:
        w = w - cyl(TIRE_W + 2, STUB_D / 2 + 0.2, at=(0, 0, -0.5))       # Lager für den Achsstummel, Ø 5,4. Die Luft kommt vom duenneren Stummel (STUB_AIR)
        w = w - cyl(top, 4.2, at=(0, 0, HUB_SEAT_FRONT))               # Senkung Schraube M2.5 + gedruckte Scheibe Ø 8
    else:
        tip = (GB_Y0 - GB_SHAFT_L) - (Y_RIGHT + TIRE_W / 2)            # Wellenende relativ zur Felgen-Innenseite (negativ = im Rad)
        w = w + cyl(HUB_BOSS, 5.2, at=(0, 0, -HUB_BOSS))               # Nabe zum Getriebe hin
        w = w - output_socket().translate([0, 0, -tip + 0.5])          # Aufnahme fuer die Abtriebswelle, 0,5 mm Luft am Ende
        seat = -tip + 2.5                                              # M2.5 x 6 greift 3,5 mm in die Bohrung der Welle
        w = w - cyl(seat + 1, 1.45, at=(0, 0, -tip))                   # Durchgang Schraube
        w = w - cyl(top, 2.7, at=(0, 0, seat))                         # Senkung Schraubenkopf, von aussen
    return w

# ---------------------------------------------------------------- iPhone-Klemmen
PHONE_W, PHONE_L, PHONE_T = 67.1, 138.3, 7.1           # iPhone 6s
PHONE_CLR = 0.3                                         # Spiel seitlich je Seite
CLIP_T, CLIP_LIP = 1.6, 0.7                             # Armstaerke, Rastnase
CLIP_ARM, CLIP_POST, CLIP_NOSE = 19.0, 6.0, 8.0         # freie Armlaenge, Pfosten, Laenge der Rastnase

def phone_clip(x, side, z0, length=None, fwd=False):
    """Klemme an einer Handyseite (side=-1 rechts, +1 links). Der Arm liegt waagrecht entlang X und federt seitlich:
    die Schichten laufen laengs durch den Arm. Der stehende Arm davor ist quer zu den Schichten abgebrochen.
    Rastnase bei x, fester Pfosten dahinter. Unter dem Arm braucht das Tablett den Schlitz aus clip_notch()."""
    yi = YC + side * (PHONE_W / 2 + PHONE_CLR)          # Innenseite des Arms
    x1 = x + CLIP_NOSE / 2; xp = x1 - CLIP_ARM          # Armende, Beginn des freien Arms
    def ys(a, b): return sorted((yi + side * a, yi + side * b))
    zt = z0 + PHONE_T - 0.4
    arm = box(xp - CLIP_POST, x1, *ys(0, CLIP_T), z0 - 1.6, zt)
    post = Manifold.batch_hull([
        box(xp - CLIP_POST, xp, *ys(0, CLIP_T + 0.9), z0 - 1.6, z0),                # Zwickel aussen
        box(xp - CLIP_POST, xp, *ys(0, CLIP_T), z0 - 1.6, zt),
    ]) + box(xp - CLIP_POST, xp, *ys(-2.5, CLIP_T), z0 - 1.6, z0)                   # Fuss greift 2,5 mm ins Tablett
    zl = z0 + PHONE_T - 1.6                              # Nase sitzt ueber der oberen Rundung
    def nose(depth, za, zb): return box(x1 - CLIP_NOSE, x1, *ys(0.05, -depth), za, zb)
    lip = Manifold.batch_hull([nose(CLIP_LIP, zl - 0.3, zl), nose(0.05, zt - 0.2, zt),
                               nose(0.05, zl - 1.3, zl - 1.1)])       # Schraege oben zum Einlegen, unten zum Herausnehmen
    m = union([arm, post, lip])
    return m.mirror([1, 0, 0]).translate([2 * x, 0, 0]) if fwd else m      # fwd: Pfosten vor der Rastnase statt dahinter

def clip_notch(x, side, z0, fwd=False):
    """Schlitz im Tablett unter dem freien Arm, damit er federn kann."""
    yi = YC + side * (PHONE_W / 2 + PHONE_CLR)
    x1 = x + CLIP_NOSE / 2
    m = box(x1 - CLIP_ARM, x1 + 0.6, *sorted((yi - side * 0.9, yi + side * 6)), z0 - 3, z0 + 1)
    return m.mirror([1, 0, 0]).translate([2 * x, 0, 0]) if fwd else m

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

def chassis_einteilig():
    """ALT: Chassis aus einem Stueck, so wurde es am 15.12.2026 gedruckt. Nur noch zum Nachschlagen."""
    deck = union([
        box(10, 133, 19, YC * 2 - 19, 10.5, 12.5),
        box(58, 133, 8.0, 80.0, 10.5, 12.5),
        box(133, 176, YC - 8.5, YC + 8.5, 10.5, 12.5),                                # schmaler Steg nach vorne: Platz zum Schwenken
        box(PIVOT_X - 3.6, PIVOT_X + 3.6, PIVOT_Y - 2.0, YC * 2 - PIVOT_Y + 2.0, 10.5, 12.5),   # Querbalken zu den Lenkpunkten
    ])
    # Kaefig fuer die zwei Getriebe: von unten einschieben, Abtriebswellen rutschen in die Schlitze der Seitenwaende
    gx0, gx1 = X_REAR - GB_BACK - 0.25, X_REAR + GB_FRONT + 0.25
    wy = GB_Y0 - 0.25                                                    # Innenseite der rechten Seitenwand
    deck = deck - box(gx0, gx1, wy, 2 * YC - wy, 9, 14)
    parts = [deck]
    for y0, y1 in ((wy - 2.0, wy), (2 * YC - wy, 2 * YC - wy + 2.0)):
        parts.append(box(gx0 - 1.8, gx1, y0, y1, GB_Z0 + 2.5, GB_Z1 + 1.7))          # Seitenwaende
    for x0, x1 in ((gx0 - 1.8, gx0 + 6), (X_REAR + 14, X_REAR + 20), (gx1 - 6, gx1)):
        parts.append(box(x0, x1, wy - 2.0, 2 * YC - wy + 2.0, GB_Z1 + 0.2, GB_Z1 + 1.7))   # Dach-Stege: Auflage oben
    for y in HOLDER_POSTS_Y:
        parts.append(cyl(12.5 - HOLDER_TAB_Z - 1.2, 3.0, at=(HOLDER_POST_X, y, HOLDER_TAB_Z + 1.2)))   # Pfosten fuer den Keil
    # Auflage vorne: Steg unter der Stufe der Gehaeuse (dort sind sie 2 mm flacher) und unter den Motoren.
    # Er ist fest am Chassis und liegt nicht tiefer als die Getriebe. Einbau: Getriebe vorne schraeg einhaengen, hinten hochklappen.
    fx = X_REAR + GB_FRONT
    parts += [box(fx - 3.9, fx - 2.15, wy - 2.0, 2 * YC - wy + 2.0, GB_Z0, GB_Z0 + 1.8),          # unter der Stufe
              box(fx - 2.15, fx + 1.55, wy - 2.0, 2 * YC - wy + 2.0, GB_Z0, AXLE_Z - 7.95),       # unter den Motoren
              box(fx + 0.25, fx + 1.55, wy - 2.0, 2 * YC - wy + 2.0, GB_Z0, AXLE_Z - 5.4)]        # Steg hoch zur Platte ...
    parts += [box(fx + 0.25, fx + 1.55, y0, y1, GB_Z0, 10.6) for y0, y1 in ((wy - 2.0, wy + 4.5), (YC - 2.2, YC + 2.2), (2 * YC - wy - 4.5, 2 * YC - wy + 2.0))]
    parts += [box(fx - 3.9, fx + 1.55, y0, y1, GB_Z0, GB_Z0 + 3.0) for y0, y1 in ((wy - 2.0, wy), (2 * YC - wy, 2 * YC - wy + 2.0))]   # Anschluss an die Seitenwaende
    # Lenkservo: Wand als U, oben offen. Servo von OBEN einsetzen (durch die Luecke im Tablett), Laschen liegen vorne an der Wand an,
    # die untere Lasche wird verschraubt. Mit geschlossenem Fenster liess sich das Servo nicht einsetzen (Steg, Querbalken, Stuetze im Weg).
    wx1 = SV_TIP_X - SV_TAB_Z0 - SV_TAB_T                              # Vorderseite der Wand
    wall = box(wx1 - 5.0, wx1, YC - 9.5, YC + 9.5, 4.6, 36.5)          # reicht von unter der Platte bis ans iPhone-Tablett; 5 mm dick fuehrt den Koerper
    wall = wall - box(wx1 - 6, wx1 + 1, YC - SV_W / 2 - 0.25, YC + SV_W / 2 + 0.25, SV_MID_Z - SV_BODY / 2 - 0.3, 40)
    wall = wall - Manifold.batch_hull([cyl(8, 1.15, "x", (wx1 - 7, YC, SV_MID_Z - d / 2)) for d in (27.0, 28.4)])      # nur die untere Schraube
    parts.append(wall)
    parts += [box(120, 176, YC + sd * 7.4 - 1.1, YC + sd * 7.4 + 1.1, 12.4, 18.5) for sd in (-1, 1)]   # Rippen: Steg ist fuer das Servo geschlitzt
    # Magnet-Pads zur Karosse
    for (x, y) in CHASSIS_MAGNETS:
        parts.append(cyl(BODY_BOTTOM - 0.1 - 10.5, PAD_R, at=(x, y, 10.5)))
    # Lenkpunkte der vorderen Nachlaufräder
    for y in (PIVOT_Y, YC * 2 - PIVOT_Y):
        parts.append(cyl(PIN_L, PIN_D / 2 + 2.2, at=(PIVOT_X, y, 13.5 - PIN_L)))      # Lagerhuelse, ragt unter die Platte
    # Stützen für das iPhone-Tablett
    for x, y in ((64.0, 22.0), (129.0, 26.0)):                          # vorne weiter innen: Schwenkbereich der Raeder
        for yy in (y, YC * 2 - y):
            parts.append(box(x - 3, x + 3, yy - 3, yy + 3, 12.0, 36.5))
    parts.append(box(172, 176, YC - 3, YC + 3, 12.0, 36.5))             # Stuetze vorne Mitte
    # iPhone-Tablett (Bildschirm nach unten, Kamera-Ende vorne)
    tray = box(35, 177, YC - 34.0, YC + 34.0, 36.4, 38.0)
    for x0, x1 in ((48, 58), (70, 132), (wx1 + 0.1, 170)):
        tray = tray - box(x0, x1, YC - 16, YC + 16, 35, 39)
    for x0, x1 in ((33.5, 51.0), (150.5, 173.0)):                       # Freigang Radhaeuser
        for y0, y1 in ((0, 26.6), (YC * 2 - 26.6, 90)):
            tray = tray - box(x0, x1, y0, y1, 35, 39)
    for x in (62.0, 112.0):
        for sd in (-1, 1):
            tray = tray - clip_notch(x, sd, 38.0, fwd=x < 100)
    clips = [phone_clip(x, sd, 38.0, fwd=x < 100) for x in (62.0, 112.0) for sd in (-1, 1)]   # Klemmen seitlich; hinten Pfosten nach vorne, weil dahinter das Tablett fuers Radhaus ausgeschnitten ist
    tray = union([tray] + clips + [box(35, 36.8, YC - 17, YC + 17, 38.0, 41.5),          # Anschlag hinten
                  box(175.6, 177, YC - 30, YC - 22, 38.0, 39.6),              # Anschlaege vorne
                  box(175.6, 177, YC + 22, YC + 30, 38.0, 39.6)])
    tray = tray - box(125.0, wx1 + 2.6, YC - SV_W / 2 - 0.6, YC + SV_W / 2 + 0.6, 35, 39)   # Luecke: Lenkservo von oben einsetzen
    parts.append(tray)
    # Akku-Wanne (Kit-Akku 14500 2S, Maße PRUEFEN) mit Ösen für die Nylonschnur
    cradle = box(88, 122, YC - 28, YC + 28, 12.5, 16.0) - box(90, 120, YC - 26, YC + 26, 12.0, 17.0)   # Akku liegt quer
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
    gussets = [box(tab_x + 2.5, X_REAR - GB_BACK - 2.0, SPARE["y"] + s * 8.5 - 1, SPARE["y"] + s * 8.5 + 1, 12.0, 36.0) for s in (-1, 1)]
    parts += [tower] + gussets + [box(10, tab_x + 2.5, SPARE["y"] - 9.5, SPARE["y"] + 9.5, 10.5, 12.5)]
    c = union(parts)
    # Bohrungen: Magnettaschen, Lenkzapfen, Akkuschnur
    cuts = [cyl(MAG_BODY_H + 0.2, MAG_BODY_D / 2, at=(x, y, BODY_BOTTOM - 0.1 - MAG_BODY_H)) for (x, y) in CHASSIS_MAGNETS]
    cuts += [cyl(PIN_L + 2, PIN_D / 2 + 0.2, at=(PIVOT_X, y, 13.5 - PIN_L - 1)) for y in (PIVOT_Y, YC * 2 - PIVOT_Y)]
    cuts += [box(x - 2, x + 2, y - 1, y + 1, 9, 14) for x in (96, 114) for y in (YC - 30.5, YC + 30.5)]
    cuts += [cyl(8, 1.05, at=(HOLDER_POST_X, y, HOLDER_TAB_Z + 1.0)) for y in HOLDER_POSTS_Y]      # M2.5 von unten
    slot_r = GB_SHAFT_D / 2 + 0.6                                                                            # Schlitze fuer die Abtriebswellen
    cuts += [box(X_REAR - slot_r, X_REAR + slot_r, 0, 2 * YC, 0, AXLE_Z), cyl(2 * YC, slot_r, "y", (X_REAR, 0, AXLE_Z))]
    gap = box(X_REAR - GB_BACK - 0.25, X_REAR + GB_FRONT + 0.25, GB_Y0 - 0.25, 2 * YC - GB_Y0 + 0.25, 0, GB_Z1 + 0.2)   # Platz der Getriebe
    cuts.append(gap)
    cuts.append(box(SV_TIP_X - 31.5, SV_TIP_X - 3.4, YC - SV_W / 2 - 0.3, YC + SV_W / 2 + 0.3, 9, SV_MID_Z))   # Schlitz in der Platte fuers Lenkservo. OFFEN: Servo laesst sich so nicht einsetzen (Steg, Querbalken und Stuetze vorne im Weg)
    wy = GB_Y0 - 0.25
    cuts += [cyl(wy - 2.0, 6.0, "y", (X_REAR, 0, AXLE_Z)), cyl(wy - 2.0, 6.0, "y", (X_REAR, 2 * YC - wy + 2.0, AXLE_Z))]   # Freigang Radnaben
    cuts += [box(X_REAR + GB_FRONT + 0.2, X_REAR + GB_FRONT + 13, y - 2.0, y + 2.0, AXLE_Z - 5.4, 14) for y in (GB_Y0 + 11.0, 2 * YC - GB_Y0 - 11.0)]  # Motor-Anschluesse und Kabel
    return c - union(cuts)

# ---------------------------------------------------------------- Chassis in vier Teilen
# Nichts haengt mehr unter dem Schweller ausser den Achsen: Die alte Bodenplatte (z 10,5) ist weg.
# Rueckgrat ist das iPhone-Tablett (Traeger). Daran haengen mit M2.5 von oben das Hinterachs-Modul (Getriebekaefig)
# und das Vorderachs-Modul (Lenkservo, Lenkpunkte). Akku, Platine und Schalter sitzen auf dem Technikdeck in der Kabine
# ueber dem hinteren Teil des iPhones: Unter dem iPhone ist dafuer kein Platz (Getriebe + Motoren reichen bis x 105).
TRAY_Z0, TRAY_Z1 = 35.6, 38.0            # Tablett 2,4 mm dick, unten glatt: druckt flach ohne Stuetzen
DECK_Z0, DECK_T = 47.5, 1.6              # Technikdeck: 2,5 mm ueber dem iPhone (7,1 dick auf z 38)
DECK_POST_X, DECK_POST_Y = (24.0, 34.0), (13.5, 21.5)   # Pfosten hinter dem iPhone, rechts; links gespiegelt
REAR_POSTS = [(x, YC + s * 17.5) for x in (28.0, 77.7) for s in (-1, 1)]     # Hinterachs-Modul: 4 Pfosten zum Traeger
BATT = (51.2, 28.4, 16.3)                # Akku 14500 2S aus Bambus CAD: Laenge, Breite, Hoehe
BOARD = (30.0, 29.0, 21.5)               # Empfaenger (Core + Shield) aus Bambus CAD. Stecker NICHT eingerechnet, PRUEFEN
SWITCH = (20.5, 19.8)                    # Schalterplatine, Grundflaeche

def _wx1(): return SV_TIP_X - SV_TAB_Z0 - SV_TAB_T        # Vorderseite der Servowand
FRONT_SCREWS = [(_wx1() - 2.5, YC - 9.3), (_wx1() - 2.5, YC + 9.3), (174.0, YC)]   # Vorderachs-Modul: 3 Schrauben

def _pilot(x, y, z_top, depth=8.0):     # Kernloch fuer M2.5, schneidet sich selbst ein
    return cyl(depth + 0.1, 1.05, at=(x, y, z_top - depth))

def _screw_hole(x, y):                  # Durchgang im Tablett mit Senkung: Kopf liegt buendig unter dem iPhone
    return cyl(TRAY_Z1 - TRAY_Z0 + 1, 1.45, at=(x, y, TRAY_Z0 - 0.5)) + cyl(1.5, 2.6, at=(x, y, TRAY_Z1 - 1.4))

# Magnete Karosse <-> Chassis, alles Kit-Magnete 4 x 2 mm (nichts zukaufen): je zwei in den Heckecken auf dem Traeger, zwei vorne mittig am Vorderachs-Modul.
# Nichts davon liegt im Grundriss von iPhone und Tablett, die Karosse hebt senkrecht ab. Gleiche Masse in scripts/body_d90.py.
MAG3_REAR = [(15.0, 14.9), (15.0, 2 * YC - 14.9)]   # Mitte der Pads, je zwei Magnete bei x -+ 3
MAG3_REAR_Z = 41.4                       # Oberkante der Pads hinten, darauf liegt die Karosse
MAG3_FRONT, MAG3_FRONT_Z = [(181.2, YC - 4.5), (181.2, YC + 4.5)], 38.2   # knapp ueber Tablett-Oberkante: das iPhone gleitet beim Einschieben drueber


def carrier():
    """Traeger: iPhone-Tablett als Rueckgrat. Hinten der Turm fuers Spender-Servo und zwei Pfosten fuers Technikdeck.
    Das iPhone wird von VORNE unter das Deck geschoben, hinten haelt es das Deck nieder, vorne zwei Klemmen."""
    wx1 = _wx1()
    tray = box(35, 177, YC - 34.0, YC + 34.0, TRAY_Z0, TRAY_Z1)
    for x0, x1 in ((40, 68), (86, 132), (wx1 + 1.2, 168)):               # Fenster: sparen Material, vorne Blick auf die Lenkung
        tray = tray - box(x0, x1, YC - 13, YC + 13, TRAY_Z0 - 1, TRAY_Z1 + 1)
    for x0, x1 in ((33.5, 51.0), (150.5, 173.0)):                       # Freigang Radhaeuser
        for y0, y1 in ((0, 26.6), (YC * 2 - 26.6, 90)):
            tray = tray - box(x0, x1, y0, y1, TRAY_Z0 - 1, TRAY_Z1 + 1)
    tray = tray - union([clip_notch(112.0, sd, TRAY_Z1) for sd in (-1, 1)])
    tray = tray - box(125.0, wx1 + 2.6, YC - SV_W / 2 - 0.6, YC + SV_W / 2 + 0.6, TRAY_Z0 - 1, TRAY_Z1 + 1)   # obere Servolasche ragt durchs Tablett
    parts = [tray, box(11.5, 35.5, 13.0, 2 * YC - 13.0, TRAY_Z0, TRAY_Z1)]                 # Verlaengerung nach hinten
    parts += [phone_clip(112.0, sd, TRAY_Z1) for sd in (-1, 1)]
    parts += [box(35, 36.8, YC - 17, YC + 17, TRAY_Z1, 41.5),                               # Anschlag hinten
              box(175.6, 177, YC - 30, YC - 22, TRAY_Z1, 39.6), box(175.6, 177, YC + 22, YC + 30, TRAY_Z1, 39.6)]   # Anschlaege vorne
    # Turm fuer das Spender-Servo (Abtrieb nach hinten durch die Heckwand)
    top_x = SPARE["body_x"] + SPARE["boss_depth"] + 0.2
    tab_x = top_x + SERVO_TAB_FROM_TOP
    sz0 = SPARE["z"] - SERVO_SHAFT_FROM_END
    tower = box(tab_x, tab_x + 2.5, SPARE["y"] - 9.5, SPARE["y"] + 9.5, TRAY_Z0, sz0 + SERVO_L + 6)
    tower = tower - box(tab_x - 1, tab_x + 4, SPARE["y"] - SERVO_W / 2 - CLR, SPARE["y"] + SERVO_W / 2 + CLR, sz0 - CLR, sz0 + SERVO_L + CLR)
    zmid = sz0 + SERVO_L / 2
    tower = tower - union([Manifold.batch_hull([cyl(5, 0.95, "x", (tab_x - 1, SPARE["y"], zmid + s * d / 2)) for d in (25.0, 28.0)]) for s in (-1, 1)])
    parts.append(tower)
    for s in (-1, 1):                                                   # Zwickel neben dem Servo
        y0, y1 = sorted((SPARE["y"] + s * 7.5, SPARE["y"] + s * 9.5))
        parts.append(Manifold.batch_hull([box(tab_x + 2.4, tab_x + 2.5, y0, y1, TRAY_Z1 - 0.1, 62.0), box(tab_x + 2.4, 33.0, y0, y1, TRAY_Z1 - 0.1, TRAY_Z1)]))
    for a, b in (DECK_POST_Y, (2 * YC - DECK_POST_Y[1], 2 * YC - DECK_POST_Y[0])):
        parts.append(box(*DECK_POST_X, a, b, TRAY_Z1 - 0.1, DECK_Z0))     # Pfosten fuers Technikdeck
    for (x, y) in MAG3_REAR:                                            # Magnet-Pads in den Heckecken
        parts.append(box(x - 5.4, x + 5.9, y - 5.5, y + 5.5, TRAY_Z0, MAG3_REAR_Z))
    c = union(parts)
    cuts = [_screw_hole(x, y) for x, y in REAR_POSTS + FRONT_SCREWS] + [magnet_pocket((x + dx, y, MAG3_REAR_Z), "z", +1) for x, y in MAG3_REAR for dx in (-3.0, 3.0)]
    cuts += [_pilot(sum(DECK_POST_X) / 2, y, DECK_Z0) for y in (sum(DECK_POST_Y) / 2, 2 * YC - sum(DECK_POST_Y) / 2)]
    return c - union(cuts)

def rear_module():
    """Hinterachse: Kaefig fuer die zwei Getriebe. Getriebe vorne schraeg einhaengen, hinten hochklappen, Keil mit 2x M2.5 von unten.
    Vier Pfosten nach oben zum Traeger (M2.5 von oben, zwei reichen). """
    gx0, gx1 = X_REAR - GB_BACK - 0.25, X_REAR + GB_FRONT + 0.25
    wy = GB_Y0 - 0.25                                                    # Innenseite der rechten Seitenwand
    ya, yb = wy - 2.0, 2 * YC - wy + 2.0
    top = GB_Z1 + 1.7
    parts = [box(gx0 - 1.8, gx1, y0, y1, GB_Z0 + 2.5, top) for y0, y1 in ((ya, wy), (2 * YC - wy, yb))]          # Seitenwaende
    parts += [box(x0, x1, ya, yb, GB_Z1 + 0.2, top) for x0, x1 in ((gx0 - 1.8, gx0 + 6), (X_REAR + 14, X_REAR + 20), (gx1 - 6, gx1))]   # Dach-Stege
    parts.append(box(HOLDER_POST_X - 3.0, gx0 - 1.7, ya, yb, 13.0, top))                                        # Rueckwand ueber dem Keil
    parts += [cyl(top - HOLDER_TAB_Z - 1.2, 3.0, at=(HOLDER_POST_X, y, HOLDER_TAB_Z + 1.2)) for y in HOLDER_POSTS_Y]   # Pfosten fuer den Keil
    fx = X_REAR + GB_FRONT                                               # Auflage vorne unter der Stufe der Gehaeuse und den Motoren
    parts += [box(fx - 3.9, fx - 2.15, ya, yb, GB_Z0, GB_Z0 + 1.8), box(fx - 2.15, fx + 1.55, ya, yb, GB_Z0, AXLE_Z - 7.95),
              box(fx + 0.25, fx + 1.55, ya, yb, GB_Z0, AXLE_Z - 5.4)]
    parts += [box(fx - 3.9, fx + 1.55, y0, y1, GB_Z0, GB_Z0 + 3.0) for y0, y1 in ((ya, wy), (2 * YC - wy, yb))]
    parts += [box(x - 3, x + 3, y - 3, y + 3, top - 0.1, TRAY_Z0) for x, y in REAR_POSTS]                        # Pfosten zum Traeger
    c = union(parts)
    cuts = [cyl(8, 1.05, at=(HOLDER_POST_X, y, HOLDER_TAB_Z + 1.0)) for y in HOLDER_POSTS_Y]                    # M2.5 von unten fuer den Keil
    slot_r = GB_SHAFT_D / 2 + 0.6                                        # Schlitze fuer die Abtriebswellen
    cuts += [box(X_REAR - slot_r, X_REAR + slot_r, 0, 2 * YC, 0, AXLE_Z), cyl(2 * YC, slot_r, "y", (X_REAR, 0, AXLE_Z))]
    cuts.append(box(gx0, gx1, wy, 2 * YC - wy, 0, GB_Z1 + 0.2))          # Platz der Getriebe
    cuts += [_pilot(x, y, TRAY_Z0) for x, y in REAR_POSTS]
    return c - union(cuts)

def front_module():
    """Vorderachse: Lenkservo-Wand (oben offen), Lenkpunkte, Stuetze vorne. Servo einsetzen, solange das Modul lose in der Hand ist.
    Drei M2.5 von oben durch den Traeger. Traegt vorne mittig zwei Kit-Magnete zur Karosse."""
    wx1 = _wx1()
    parts = [box(120, 176, YC - 8.5, YC + 8.5, 10.5, 12.5),                                                     # schmaler Steg
             box(PIVOT_X - 3.6, PIVOT_X + 3.6, PIVOT_Y - 2.0, YC * 2 - PIVOT_Y + 2.0, 10.5, 12.5)]              # Querbalken zu den Lenkpunkten
    wall = box(wx1 - 5.0, wx1, YC - 12.0, YC + 12.0, 4.6, TRAY_Z0)
    wall = wall - box(wx1 - 6, wx1 + 1, YC - SV_W / 2 - 0.25, YC + SV_W / 2 + 0.25, SV_MID_Z - SV_BODY / 2 - 0.3, 40)
    wall = wall - Manifold.batch_hull([cyl(8, 1.15, "x", (wx1 - 7, YC, SV_MID_Z - d / 2)) for d in (27.0, 28.4)])   # untere Schraube der Servolasche
    parts.append(wall)
    parts += [box(120, 176, YC + sd * 7.4 - 1.1, YC + sd * 7.4 + 1.1, 12.4, 18.5) for sd in (-1, 1)]            # Rippen
    parts += [cyl(PIN_L, PIN_D / 2 + 2.2, at=(PIVOT_X, y, 13.5 - PIN_L)) for y in (PIVOT_Y, YC * 2 - PIVOT_Y)]    # Lagerhuelsen
    parts.append(box(171, 177, YC - 3, YC + 3, 12.0, TRAY_Z0))                                                  # Stuetze vorne Mitte
    parts += [box(171, 185.2, YC - 7.5, YC + 7.5, 31.0, TRAY_Z0), box(177.3, 185.2, YC - 7.5, YC + 7.5, TRAY_Z0 - 0.1, MAG3_FRONT_Z)]   # Magnete vorne: Zunge vor dem Tablett, das iPhone gleitet drueber
    c = union(parts)
    cuts = [magnet_pocket((x, y, MAG3_FRONT_Z), "z", +1) for x, y in MAG3_FRONT]
    cuts += [cyl(PIN_L + 2, PIN_D / 2 + 0.2, at=(PIVOT_X, y, 13.5 - PIN_L - 1)) for y in (PIVOT_Y, YC * 2 - PIVOT_Y)]
    cuts.append(box(SV_TIP_X - 31.5, SV_TIP_X - 3.4, YC - SV_W / 2 - 0.3, YC + SV_W / 2 + 0.3, 9, SV_MID_Z))     # Schlitz im Steg fuers Servo
    cuts += [_pilot(x, y, TRAY_Z0) for x, y in FRONT_SCREWS]
    return c - union(cuts)

def deck_layout():
    """Innenmasse der drei Faecher auf dem Technikdeck: (x0, x1, y0, y1)."""
    x0 = 42.5
    batt = (x0, x0 + BATT[0] + 0.8, 14.2, 14.2 + BATT[1] + 0.8)
    yb = batt[3] + 1.2
    board = (x0, x0 + BOARD[0] + 0.8, yb, yb + BOARD[1] + 0.8)
    sw = (board[1] + 1.2, batt[1], yb, yb + BOARD[1] + 0.8)
    return batt, board, sw

def tech_deck():
    """Technikdeck: sitzt in der Kabine ueber dem hinteren Teil des iPhones. Faecher fuer Akku (laengs), Platine und Schalter,
    Schlitze fuer Gummi oder Klettband. Zwei M2.5 von oben in die Pfosten des Traegers."""
    batt, board, sw = deck_layout()
    z0, z1 = DECK_Z0, DECK_Z0 + DECK_T
    x1 = batt[1] + 1.2
    plate = box(DECK_POST_X[0], x1, 13.0, board[3] + 1.2, z0, z1)
    walls = []
    for (a, b, c, d), h in ((batt, 5.0), (board, 4.0), (sw, 4.0)):
        walls.append(box(a - 1.2, b + 1.2, c - 1.2, d + 1.2, z1 - 0.1, z1 + h) - box(a, b, c, d, z1 - 0.2, z1 + h + 1))
    m = union([plate] + walls)
    cuts = [box(DECK_POST_X[0] - 1, 41.2, SPARE["y"] - 10.5, SPARE["y"] + 10.5, z0 - 1, z1 + 9)]                 # Spender-Servo und Zwickel
    for (a, b, c, d) in (batt, board):                                   # Schlitze fuer Gummi/Klett, quer ueber Akku und Platine
        cuts += [box(a + 10, a + 18, yy - 1.3, yy + 1.3, z0 - 1, z1 + 9) for yy in (c - 0.6, d + 0.6)]
    cuts += [box(batt[1] - 22, batt[1] - 14, yy - 1.3, yy + 1.3, z0 - 1, z1 + 9) for yy in (batt[2] - 0.6, batt[3] + 0.6)]
    cuts += [box(a + 4, b - 4, c + 4, d - 4, z0 - 1, z1 + 0.1) for (a, b, c, d) in (batt, board)]                # Boden offen: Kabel, weniger Material
    cuts += [box(board[0] - 2, board[0] + 0.1, board[2] + 6, board[3] - 6, z1, z1 + 9),                          # Kabel nach hinten raus
             box(batt[0] - 2, batt[0] + 0.1, batt[2] + 8, batt[3] - 8, z1, z1 + 9)]
    cuts += [cyl(DECK_T + 2, 1.45, at=(sum(DECK_POST_X) / 2, y, z0 - 1)) for y in (sum(DECK_POST_Y) / 2, 2 * YC - sum(DECK_POST_Y) / 2)]
    return m - union(cuts)

def chassis_platte():
    """Einteilige Platte, ueberarbeitet nach Max' Feedback (Stand der gedruckten Platte: chassis_einteilig()).
    Gleich geblieben: Getriebekaefig, Lenkpunkte, Servowand, Tablett, Stuetzen. Die neuen Achsschenkel und die Spurstange passen auf beide.
    Geaendert: Platte zwischen den Achsen schmal (schaut nicht mehr unter der Karosse heraus), Akkuwanne weg (lag ueber den Motoren),
    dafuer Pfosten fuers Technikdeck; hintere iPhone-Klemmen weg (eine ist abgebrochen), das iPhone wird von vorne unter das Deck geschoben;
    Magnete zur Karosse (nur Kit-Magnete) in den Heckecken und vorne mittig statt am Schweller."""
    deck = union([
        box(10, 133, 19, YC * 2 - 19, 10.5, 12.5),
        box(133, 176, YC - 8.5, YC + 8.5, 10.5, 12.5),                                # schmaler Steg nach vorne: Platz zum Schwenken
        box(PIVOT_X - 3.6, PIVOT_X + 3.6, PIVOT_Y - 2.0, YC * 2 - PIVOT_Y + 2.0, 10.5, 12.5),   # Querbalken zu den Lenkpunkten
    ])
    # Kaefig fuer die zwei Getriebe: von unten einschieben, Abtriebswellen rutschen in die Schlitze der Seitenwaende
    gx0, gx1 = X_REAR - GB_BACK - 0.25, X_REAR + GB_FRONT + 0.25
    wy = GB_Y0 - 0.25                                                    # Innenseite der rechten Seitenwand
    deck = deck - box(gx0, gx1, wy, 2 * YC - wy, 9, 14)
    parts = [deck]
    for y0, y1 in ((wy - 2.0, wy), (2 * YC - wy, 2 * YC - wy + 2.0)):
        parts.append(box(gx0 - 1.8, gx1, y0, y1, GB_Z0 + 2.5, GB_Z1 + 1.7))          # Seitenwaende
    for x0, x1 in ((gx0 - 1.8, gx0 + 6), (X_REAR + 14, X_REAR + 20), (gx1 - 6, gx1)):
        parts.append(box(x0, x1, wy - 2.0, 2 * YC - wy + 2.0, GB_Z1 + 0.2, GB_Z1 + 1.7))   # Dach-Stege: Auflage oben
    for y in HOLDER_POSTS_Y:
        parts.append(cyl(12.5 - HOLDER_TAB_Z - 1.2, 3.0, at=(HOLDER_POST_X, y, HOLDER_TAB_Z + 1.2)))   # Pfosten fuer den Keil
    # Auflage vorne: Steg unter der Stufe der Gehaeuse (dort sind sie 2 mm flacher) und unter den Motoren.
    # Er ist fest am Chassis und liegt nicht tiefer als die Getriebe. Einbau: Getriebe vorne schraeg einhaengen, hinten hochklappen.
    fx = X_REAR + GB_FRONT
    parts += [box(fx - 3.9, fx - 2.15, wy - 2.0, 2 * YC - wy + 2.0, GB_Z0, GB_Z0 + 1.8),          # unter der Stufe
              box(fx - 2.15, fx + 1.55, wy - 2.0, 2 * YC - wy + 2.0, GB_Z0, AXLE_Z - 7.95),       # unter den Motoren
              box(fx + 0.25, fx + 1.55, wy - 2.0, 2 * YC - wy + 2.0, GB_Z0, AXLE_Z - 5.4)]        # Steg hoch zur Platte ...
    parts += [box(fx + 0.25, fx + 1.55, y0, y1, GB_Z0, 10.6) for y0, y1 in ((wy - 2.0, wy + 4.5), (YC - 2.2, YC + 2.2), (2 * YC - wy - 4.5, 2 * YC - wy + 2.0))]
    parts += [box(fx - 3.9, fx + 1.55, y0, y1, GB_Z0, GB_Z0 + 3.0) for y0, y1 in ((wy - 2.0, wy), (2 * YC - wy, 2 * YC - wy + 2.0))]   # Anschluss an die Seitenwaende
    # Lenkservo: Wand als U, oben offen. Servo von OBEN einsetzen (durch die Luecke im Tablett), Laschen liegen vorne an der Wand an,
    # die untere Lasche wird verschraubt. Mit geschlossenem Fenster liess sich das Servo nicht einsetzen (Steg, Querbalken, Stuetze im Weg).
    wx1 = SV_TIP_X - SV_TAB_Z0 - SV_TAB_T                              # Vorderseite der Wand
    wall = box(wx1 - 5.0, wx1, YC - 9.5, YC + 9.5, 4.6, 36.5)          # reicht von unter der Platte bis ans iPhone-Tablett; 5 mm dick fuehrt den Koerper
    wall = wall - box(wx1 - 6, wx1 + 1, YC - SV_W / 2 - 0.25, YC + SV_W / 2 + 0.25, SV_MID_Z - SV_BODY / 2 - 0.3, 40)
    wall = wall - Manifold.batch_hull([cyl(8, 1.15, "x", (wx1 - 7, YC, SV_MID_Z - d / 2)) for d in (27.0, 28.4)])      # nur die untere Schraube
    parts.append(wall)
    parts += [box(120, 176, YC + sd * 7.4 - 1.1, YC + sd * 7.4 + 1.1, 12.4, 18.5) for sd in (-1, 1)]   # Rippen: Steg ist fuer das Servo geschlitzt
    # Lenkpunkte der vorderen Nachlaufräder
    for y in (PIVOT_Y, YC * 2 - PIVOT_Y):
        parts.append(cyl(PIN_L, PIN_D / 2 + 2.2, at=(PIVOT_X, y, 13.5 - PIN_L)))      # Lagerhuelse, ragt unter die Platte
    # Stützen für das iPhone-Tablett
    for x, y in ((64.0, 22.0), (129.0, 26.0)):                          # vorne weiter innen: Schwenkbereich der Raeder
        for yy in (y, YC * 2 - y):
            parts.append(box(x - 3, x + 3, yy - 3, yy + 3, 12.0, 36.5))
    parts.append(box(172, 176, YC - 3, YC + 3, 12.0, 36.5))             # Stuetze vorne Mitte
    parts += [box(172, 185.2, YC - 7.5, YC + 7.5, 31.0, 36.5), box(177.3, 185.2, YC - 7.5, YC + 7.5, 36.4, MAG3_FRONT_Z)]   # Zunge fuer die Magnete vorne, das iPhone gleitet drueber
    # iPhone-Tablett (Bildschirm nach unten, Kamera-Ende vorne)
    tray = box(35, 177, YC - 34.0, YC + 34.0, 36.4, 38.0)
    for x0, x1 in ((48, 58), (70, 132), (wx1 + 0.1, 170)):
        tray = tray - box(x0, x1, YC - 16, YC + 16, 35, 39)
    for x0, x1 in ((33.5, 51.0), (150.5, 173.0)):                       # Freigang Radhaeuser
        for y0, y1 in ((0, 26.6), (YC * 2 - 26.6, 90)):
            tray = tray - box(x0, x1, y0, y1, 35, 39)
    tray = tray - union([clip_notch(112.0, sd, 38.0) for sd in (-1, 1)])
    clips = [phone_clip(112.0, sd, 38.0) for sd in (-1, 1)]             # nur noch vorne Klemmen; hinten haelt das Technikdeck das iPhone nieder
    yg = PHONE_W / 2 + PHONE_CLR
    guides = [box(53, 63, *sorted((YC + sd * yg, YC + sd * (yg + CLIP_T))), 36.4, 41.5) for sd in (-1, 1)]   # feste Fuehrung hinten seitlich statt der Klemmen
    ext = [box(11.5, 35.5, 13.0, 2 * YC - 13.0, 36.4, 38.0)]            # Tablett nach hinten verlaengert: traegt Deck-Pfosten und Magnet-Pads
    ext += [box(11, 17, a, b, 12.0, 36.5) for a, b in ((19, 25), (2 * YC - 25, 2 * YC - 19))]   # Stuetzen unter der Verlaengerung
    ext += [box(*DECK_POST_X, a, b, 37.9, DECK_Z0) for a, b in (DECK_POST_Y, (2 * YC - DECK_POST_Y[1], 2 * YC - DECK_POST_Y[0]))]   # Pfosten fuers Technikdeck
    ext += [box(x - 5.4, x + 5.9, y - 5.5, y + 5.5, 36.4, MAG3_REAR_Z) for x, y in MAG3_REAR]   # Magnet-Pads in den Heckecken
    tray = union([tray] + clips + guides + ext + [box(35, 36.8, YC - 17, YC + 17, 38.0, 41.5),          # Anschlag hinten
                  box(175.6, 177, YC - 30, YC - 22, 38.0, 39.6),              # Anschlaege vorne
                  box(175.6, 177, YC + 22, YC + 30, 38.0, 39.6)])
    tray = tray - box(125.0, wx1 + 2.6, YC - SV_W / 2 - 0.6, YC + SV_W / 2 + 0.6, 35, 39)   # Luecke: Lenkservo von oben einsetzen
    parts.append(tray)
    # Turm für das Spender-Servo (Abtrieb nach hinten durch die Heckwand)
    top_x = SPARE["body_x"] + SPARE["boss_depth"] + 0.2      # Servo-Oberseite
    tab_x = top_x + SERVO_TAB_FROM_TOP
    sz0 = SPARE["z"] - SERVO_SHAFT_FROM_END
    tower = box(tab_x, tab_x + 2.5, SPARE["y"] - 9.5, SPARE["y"] + 9.5, 12.0, sz0 + SERVO_L + 6)
    tower = tower - box(tab_x - 1, tab_x + 4, SPARE["y"] - SERVO_W / 2 - CLR, SPARE["y"] + SERVO_W / 2 + CLR,
                        sz0 - CLR, sz0 + SERVO_L + CLR)
    zmid = sz0 + SERVO_L / 2
    tower = tower - union([Manifold.batch_hull([cyl(5, 0.95, "x", (tab_x - 1, SPARE["y"], zmid + s * d / 2)) for d in (25.0, 28.0)]) for s in (-1, 1)])
    gussets = [box(tab_x + 2.5, X_REAR - GB_BACK - 2.0, SPARE["y"] + s * 8.5 - 1, SPARE["y"] + s * 8.5 + 1, 12.0, 36.0) for s in (-1, 1)]
    parts += [tower] + gussets + [box(10, tab_x + 2.5, SPARE["y"] - 9.5, SPARE["y"] + 9.5, 10.5, 12.5)]
    c = union(parts)
    # Bohrungen: Magnettaschen, Deck-Schrauben, Lenkzapfen
    cuts = [magnet_pocket((x + dx, y, MAG3_REAR_Z), "z", +1) for x, y in MAG3_REAR for dx in (-3.0, 3.0)]
    cuts += [magnet_pocket((x, y, MAG3_FRONT_Z), "z", +1) for x, y in MAG3_FRONT]
    cuts += [_pilot(sum(DECK_POST_X) / 2, y, DECK_Z0) for y in (sum(DECK_POST_Y) / 2, 2 * YC - sum(DECK_POST_Y) / 2)]
    cuts += [cyl(PIN_L + 2, PIN_D / 2 + 0.2, at=(PIVOT_X, y, 13.5 - PIN_L - 1)) for y in (PIVOT_Y, YC * 2 - PIVOT_Y)]
    cuts += [cyl(8, 1.05, at=(HOLDER_POST_X, y, HOLDER_TAB_Z + 1.0)) for y in HOLDER_POSTS_Y]      # M2.5 von unten
    slot_r = GB_SHAFT_D / 2 + 0.6                                                                            # Schlitze fuer die Abtriebswellen
    cuts += [box(X_REAR - slot_r, X_REAR + slot_r, 0, 2 * YC, 0, AXLE_Z), cyl(2 * YC, slot_r, "y", (X_REAR, 0, AXLE_Z))]
    gap = box(X_REAR - GB_BACK - 0.25, X_REAR + GB_FRONT + 0.25, GB_Y0 - 0.25, 2 * YC - GB_Y0 + 0.25, 0, GB_Z1 + 0.2)   # Platz der Getriebe
    cuts.append(gap)
    cuts.append(box(SV_TIP_X - 31.5, SV_TIP_X - 3.4, YC - SV_W / 2 - 0.3, YC + SV_W / 2 + 0.3, 9, SV_MID_Z))   # Schlitz in der Platte fuers Lenkservo. OFFEN: Servo laesst sich so nicht einsetzen (Steg, Querbalken und Stuetze vorne im Weg)
    wy = GB_Y0 - 0.25
    cuts += [cyl(wy - 2.0, 6.0, "y", (X_REAR, 0, AXLE_Z)), cyl(wy - 2.0, 6.0, "y", (X_REAR, 2 * YC - wy + 2.0, AXLE_Z))]   # Freigang Radnaben
    cuts += [box(X_REAR + GB_FRONT + 0.2, X_REAR + GB_FRONT + 13, y - 2.0, y + 2.0, AXLE_Z - 5.4, 14) for y in (GB_Y0 + 11.0, 2 * YC - GB_Y0 - 11.0)]  # Motor-Anschluesse und Kabel
    return c - union(cuts)

def chassis():
    """Platte und Technikdeck an ihrem Platz (fuer Pruefung und Vorschau)."""
    return union([chassis_platte(), tech_deck()])

def chassis_vierteilig():
    """Entwurf in vier verschraubten Teilen (15.12.2026). Verworfen: Max will die Platte iterieren, nicht neu erfinden."""
    return union([carrier(), rear_module(), front_module(), tech_deck()])


def knuckle(left: bool):
    """Nachlauf-Achsschenkel vorne: Zapfen Ø3 nach unten, Achsstummel Ø4 nach außen, Zapfen fuer das Rueckstell-Gummi innen."""
    px, py = PIVOT_X, PIVOT_Y
    stub_len = 13.6
    parts = [
        cyl(PIN_L + 0.2, PIN_D / 2, at=(px, py, 13.6 - PIN_L - 0.2)),   # Zapfen: nur 0,1 laenger als die Huelse (vorher 0,4). Weniger Hoehenspiel = weniger Kippeln des Rads (Sturz)
        box(px - 4.5, px + 4.5, py - 4.5, py + 4.5, 13.6, 19.5),        # Gelenkblock
        cyl(2.4, PIN_D / 2 + 2.2, at=(px, py, 13.6)),                   # Bund so gross wie die Huelse der Platte: breiteste moegliche Auflage gegen Kippeln
        box(X_FRONT - 3.1, px, ARM_Y, py + 1.5, 13.6, 20.2),            # Arm zur Achse
        cyl(stub_len, (STUB_D - STUB_AIR) / 2, "y", (X_FRONT, ARM_Y - stub_len, AXLE_Z)),   # Achsstummel
        cyl(1.0, STUB_D / 2 + 1.4, "y", (X_FRONT, ARM_Y - 0.6, AXLE_Z)),             # Anlaufscheibe
        box(px - STEER_ARM, px, py - 3.0, py + 3.0, 13.6, ROD_Z0),      # Lenkhebel, 6 mm breit (vorher 5)
        cyl(ROD_Z0 - 13.6, 3.6, at=(px - STEER_ARM, py, 13.6)),         # Auflage fuer das Auge der Spurstange
          # Lenkhebel nach hinten, hoch bis zur Spurstange
        cyl(ROD_T + 0.5, ROD_PIN_D / 2, at=(px - STEER_ARM, py, ROD_Z0)),         # Zapfen fuer die Spurstange
    ]
    k = union(parts)
    k = k - cyl(7.0, 1.2, at=(px, py, 13.6 - PIN_L - 1.0))              # Bohrung für M2.5 von unten (Ø 2,1 war gedruckt zu eng)
    k = k - cyl(6, 1.2, "y", (X_FRONT, ARM_Y - stub_len - 0.5, AXLE_Z))  # Bohrung für M2.5 im Stummel (Ø 2,1 war gedruckt zu eng)
    k = k - cyl(8.5, 1.2, at=(px - STEER_ARM, py, ROD_Z0 + ROD_T + 0.5 - 8))  # Bohrung für M2.5 im Spurstangen-Zapfen
    if left:
        k = k.mirror([0, 1, 0]).translate([0, 2 * YC, 0])
    return k

def washers():
    """Gedruckte Scheiben: 2x Ø 11 unter die Lenkzapfen, 2x Ø 8 vor die Vorderraeder. Die M2.5-Schraube klemmt sie fest,
    Zapfen und Stummel sind etwas laenger als ihr Lager, also bleibt alles drehbar."""
    out = []
    for i, d in enumerate((11.0, 11.0, 8.0, 8.0, 8.0, 8.0)):
        out.append(cyl(1.2, d / 2, at=(i * 13.0, 0, 0)) - cyl(2, 1.4, at=(i * 13.0, 0, -0.4)))
    return union(out)

# ---------------------------------------------------------------- Reserverad-Spender
SP_DEPTH, SP_ID = 13.85, TIRE_OD - 3.5   # Reserverad ist Attrappe, eigene Breite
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
    base = box(0, 200, 0, 46, 0, 2.0)
    parts = [base]
    cuts = []
    for i, d in enumerate((29.0, 29.5, 30.0, 30.5, 31.0, 31.5)):                    # Felgenbett-Ringe
        parts.append(cyl(6.0, d / 2, at=(17 + i * 33, 17, 2.0)) - cyl(7, d / 2 - 1.6, at=(17 + i * 33, 17, 1.5)))
    for i, d in enumerate((4.6, 4.7, 4.8, 4.9, 5.0)):                               # Servo-Verzahnung
        parts.append(cyl(4.0, 4.0, at=(8 + i * 10, 40, 2.0)))
        cuts.append(cyl(5.0, d / 2, at=(8 + i * 10, 40, 2.5)))
    for i, d in enumerate((4.2, 4.4, 4.6)):                                          # Magnettaschen
        cuts.append(cyl(MAG_H + 0.1, d / 2, at=(70 + i * 8, 40, 2.0 - MAG_H - 0.05)))
        win = box(30, 30 + SERVO_L + 2 * CLR, -1, 1, 0, 0)                               # Platzhalter
    t = union(parts) - union(cuts)
    # Servo-Fenster als Rahmen
    frame = box(0, SERVO_TAB_L + 8, 0, SERVO_W + 8, 0, 2.5) - box(4 - CLR, 4 + SERVO_L + CLR, 4 - CLR, 4 + SERVO_W + CLR, -1, 4)
    frame = frame - union([Manifold.batch_hull([cyl(4, 0.95, at=(4 + SERVO_L / 2 + s * d / 2, 4 + SERVO_W / 2, -1)) for d in (25.0, 28.0)]) for s in (-1, 1)])
    return union([t, frame.translate([100, 33, 0])])

def phone_clip_test():
    """Kurzes Stueck Tablett mit zwei Klemmen: iPhone muss hoerbar einrasten und fest sitzen."""
    plate = box(-24, 12, YC - 36.5, YC + 36.5, 36.4, 38.0) - clip_notch(6.0, -1, 38.0) - clip_notch(6.0, 1, 38.0)
    t = union([plate, phone_clip(6.0, -1, 38.0), phone_clip(6.0, 1, 38.0)])
    return t

# ---------------------------------------------------------------- main
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    export(fit_test(), "00_passtest.stl")
    export(phone_clip_test(), "01_passtest_iphone_klemme.stl")
    export(wheel(front=False), "felge_hinten_motor_x2.stl")
    export(wheel(front=True), "felge_vorne_x2.stl")
    export(chassis_platte(), "chassis.stl")
    export(tech_deck(), "chassis_technikdeck.stl")
    export(knuckle(False), "achsschenkel_rechts.stl")
    export(knuckle(True), "achsschenkel_links.stl")
    export(washers(), "scheiben_x6.stl")
    export(tie_rod(), "spurstange.stl")
    export(gearbox_holder(), "getriebe_halter.stl")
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
