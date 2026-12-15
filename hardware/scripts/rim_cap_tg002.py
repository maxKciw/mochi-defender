# Macht aus dem Felgenmodell "Rim TG002" (OBJ, Turbinen-Look) eine Felgenfront zum Drucken:
# Blick von vorne als Hoehenfeld, Schlitze als 2 mm tiefe Taschen, auf Ø 31 mm skaliert.
# Ergebnis: ein dichter Koerper, oben die Felgenfront (hoechster Punkt z = 0), nach unten massiv.
#   python3 hardware/scripts/rim_cap_tg002.py <_Rim_TG002.obj> hardware/parts/data/rim_cap_tg002.stl
import sys, numpy as np, trimesh
from scipy import ndimage as ndi

OUT_D, PITCH, SLOT_DEPTH, DOWN = 31.0, 0.08, 2.0, 25.0
sc = trimesh.load(sys.argv[1], process=False)
m = max(sc.geometry.values(), key=lambda g: len(g.faces))          # Felge, ohne Aufkleber-Flaeche
lo, hi = m.bounds
c = (lo + hi) / 2
k = OUT_D / (hi[0] - lo[0])
V = (m.vertices - [c[0], c[1], hi[2]]) * k                          # Achse = z, Front oben bei z = 0
v, _ = trimesh.remesh.subdivide_to_size(V, m.faces, max_edge=PITCH * 0.5, max_iter=16)

half = OUT_D / 2 + 0.4
n = int(np.ceil(2 * half / PITCH)) + 1
xs = -half + np.arange(n) * PITCH
H = np.full((n, n), -np.inf)
ix = np.rint((v[:, 0] + half) / PITCH).astype(int); iy = np.rint((v[:, 1] + half) / PITCH).astype(int)
ok = (ix >= 0) & (ix < n) & (iy >= 0) & (iy < n)
np.maximum.at(H, (ix[ok], iy[ok]), v[ok, 2])

X, Y = np.meshgrid(xs, xs, indexing="ij"); r = np.hypot(X, Y)
empty = ~np.isfinite(H)
slots = ndi.binary_opening(empty & (r < OUT_D / 2 - 0.3), iterations=2)   # echte Durchbrueche, keine Pixel-Luecken
near = ndi.distance_transform_edt(empty, return_distances=False, return_indices=True)
filled = H[near[0], near[1]]                                        # Luecken mit dem naechsten Wert fuellen
filled[slots] -= SLOT_DEPTH
filled[r >= OUT_D / 2 - 0.05] = 0.0                                 # ausserhalb: Hoehe des Felgenrands
H = np.minimum(ndi.gaussian_filter(filled, 0.6), 0.0)
print("Raster", n, "Schlitz-Pixel", int(slots.sum()), "tiefster Punkt %.2f mm" % H.min())

idx = np.arange(n * n).reshape(n, n)
top = np.c_[X.ravel(), Y.ravel(), H.ravel()]
a, b, c_, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
faces = [np.c_[a, b, c_], np.c_[a, c_, d]]
ring = np.r_[idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]]    # Rand, einmal herum
bot = top[ring].copy(); bot[:, 2] = -DOWN
nb = len(ring); bi = n * n + np.arange(nb); ci = n * n + nb
r0, r1, b0, b1 = ring, np.roll(ring, -1), bi, np.roll(bi, -1)
faces += [np.c_[r0, b0, r1], np.c_[r1, b0, b1], np.c_[b0, np.full(nb, ci), b1]]
verts = np.r_[top, bot, [[0, 0, -DOWN]]]
t = trimesh.Trimesh(verts, np.vstack(faces), process=False)
trimesh.repair.fix_normals(t)
print("dicht", t.is_watertight, "Volumen > 0", t.volume > 0, "Dreiecke", len(t.faces))
t.export(sys.argv[2])
