"""
Setzt alle Teile im Fahrzeugsystem zusammen, prüft Kollisionen und schreibt
hardware/previews/zusammenbau.glb (für die Vorschaubilder).

    python3 hardware/parts/assemble.py
"""
import os, sys
import numpy as np
import trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as g

ROOT = os.path.normpath(os.path.join(g.HERE, "..", ".."))

def place_wheel(m, x, right):
    if right:
        return m.rotate([90, 0, 0]).translate([x, g.Y_RIGHT + g.TIRE_W / 2, g.AXLE_Z])
    return m.rotate([-90, 0, 0]).translate([x, g.Y_LEFT - g.TIRE_W / 2, g.AXLE_Z])

def tire():
    return g.cyl(g.TIRE_W, g.R) - g.cyl(g.TIRE_W + 1, g.RIM_SEAT / 2, at=(0, 0, -0.5))

def place_spare(m):
    return m.rotate([0, 0, -90]).rotate([0, -90, 0]).translate([g.SPARE["body_x"] - g.SPARE["gap"], g.SPARE["y"], g.SPARE["z"]])

def build():
    body = g.from_trimesh(trimesh.load(os.path.join(ROOT, "hardware", "stl", "karosse_defender110_1-24.stl")))
    parts = {"karosse": (body, (122, 138, 92))}
    parts["chassis"] = (g.chassis(), (60, 60, 64))
    parts["achsschenkel"] = (g.union([g.knuckle(False), g.knuckle(True)]), (60, 60, 64))
    rims = []; tires = []
    for x in (g.X_REAR, g.X_FRONT):
        front = x == g.X_FRONT
        for right in (True, False):
            rims.append(place_wheel(g.wheel(front), x, right))
            tires.append(place_wheel(tire(), x, right))
    parts["felgen"] = (g.union(rims), (200, 200, 205))
    parts["reifen"] = (g.union(tires), (30, 30, 32))
    sp = g.union([g.spare_drum(), g.spare_plate(), g.spare_rotor().translate([0, 0, g.PLATE_T]),
                  g.spare_coupling().translate([0, 0, -(g.SPARE["boss_depth"] + g.SPARE["gap"] + 0.2)]),
                  g.spare_cap().translate([0, 0, g.SP_DEPTH - 2.6])])
    parts["spender"] = (place_spare(sp), (30, 30, 32))
    parts["dachtraeger"] = (g.roof_rack(), (25, 25, 25))
    parts["leiter"] = (g.ladder(), (25, 25, 25))
    b, lid = g.roof_box()
    parts["dachbox"] = (g.union([b, lid.mirror([0, 0, 1]).translate([0, 0, 13.0 + 1.4])]).translate([25, 18, g.RACK_Z + 3.4]), (176, 140, 90))
    # iPhone 6s: 138.3 x 67.1 x 7.1, Ecken R 9 (Draufsicht), Kanten rund R 3.5
    rr, er = 9.0, 3.5
    pts = []
    for cx in (37.0 + rr, 175.3 - rr):
        for cy in (g.YC - 33.55 + rr, g.YC + 33.55 - rr):
            pts.append(g.Manifold.sphere(er, 24).scale([rr / er, rr / er, 1]).translate([cx, cy, 38.0 + er]))
    phone = g.Manifold.batch_hull(pts)
    parts["iphone"] = (phone, (40, 40, 45))
    return parts

def collisions(parts):
    body = parts["karosse"][0]
    print("Kollisionen mit der Karosse (Volumen in mm3, < 5 ist Berührung):")
    for name, (m, _) in parts.items():
        if name == "karosse": continue
        v = (body ^ m).volume()
        print(f"  {name:14s} {v:8.1f}")
    v = (parts["chassis"][0] ^ parts["reifen"][0]).volume()
    print(f"  chassis/reifen {v:8.1f}")
    v = (parts["chassis"][0] ^ parts["iphone"][0]).volume()
    print(f"  chassis/iphone {v:8.1f}")

if __name__ == "__main__":
    parts = build()
    collisions(parts)
    scene = trimesh.Scene()
    for name, (m, col) in parts.items():
        t = g.to_trimesh(m)
        t.visual.face_colors = list(col) + [255]
        scene.add_geometry(t, node_name=name)
    out = os.path.join(ROOT, "hardware", "previews", "zusammenbau.glb")
    scene.export(out)
    print("geschrieben:", out)
