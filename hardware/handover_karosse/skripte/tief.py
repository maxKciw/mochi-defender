import sys, os, numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
P = sys.argv[1]; OUT = sys.argv[2]
sys.path.insert(0, P); import assemble as a; g = a.g
parts = a.build()
COL = {"chassis": ((150,150,155), "Chassis"), "getriebe": ((240,200,60), "Getriebe mit Motor (2x)"),
       "getriebe_halter": ((235,120,30), "Keil mit 2 Schrauben"), "felgen": ((225,225,230), "Felgen"),
       "reifen": ((55,55,60), "Reifen"), "achsschenkel": ((60,130,230), "Achsschenkel"),
       "spurstange": ((220,50,50), "Spurstange"), "lenkservo": ((60,180,90), "Lenkservo (180 Grad)")}
rng = np.random.default_rng(1)
pts = {}
for k in COL:
    t = g.to_trimesh(parts[k][0]); n = int(t.area * 14)
    p, _ = trimesh.sample.sample_surface(t, n, seed=1); pts[k] = p.astype(np.float32)
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26); fb = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 34)
def render(name, title, keys, az, el, px, xr=None, flip=False):
    P_, C_ = [], []
    for k in keys:
        p = pts[k]
        if xr: p = p[(p[:,0] >= xr[0]) & (p[:,0] <= xr[1])]
        P_.append(p); C_.append(np.tile(np.array(COL[k][0], np.float32), (len(p), 1)))
    Pp = np.vstack(P_).copy(); C = np.vstack(C_)
    if flip: Pp[:,2] *= -1; Pp[:,1] *= -1          # Auto auf dem Ruecken
    A, B = np.radians(az), np.radians(el)
    x = Pp[:,0]*np.cos(A) + Pp[:,1]*np.sin(A); y = -Pp[:,0]*np.sin(A) + Pp[:,1]*np.cos(A)
    u = x; w = Pp[:,2]*np.cos(B) + y*np.sin(B); d = -y*np.cos(B) + Pp[:,2]*np.sin(B)
    u -= u.min(); w -= w.min(); W = int(u.max()*px) + 8; H = int(w.max()*px) + 8
    ix = np.clip((u*px).astype(int), 0, W-1); iy = np.clip((H-1-w*px).astype(int), 0, H-1)
    dep = np.full((H, W), -1e9, np.float32); col = np.zeros((H, W, 3), np.float32)
    offs = [(i, j) for i in range(-2, 3) for j in range(-2, 3)]
    for i, j in offs:
        np.maximum.at(dep, (np.clip(iy + i, 0, H-1), np.clip(ix + j, 0, W-1)), d)
    for i, j in offs:
        yy, xx = np.clip(iy + i, 0, H-1), np.clip(ix + j, 0, W-1); m = d >= dep[yy, xx] - 1e-5
        col[yy[m], xx[m]] = C[m]
    hit = dep > -1e8; idx = ndi.distance_transform_edt(~hit, return_distances=False, return_indices=True)
    h = ndi.gaussian_filter(dep[idx[0], idx[1]], 1.6); col = col[idx[0], idx[1]]
    gy, gx = np.gradient(h*px); n = np.dstack([-gx, -gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-0.45, -0.55, 0.7]); L /= np.linalg.norm(L); s = np.clip(n@L, 0, 1)*0.75 + 0.3
    mask = hit
    img = np.where(mask[..., None], np.clip(col*s[..., None], 0, 255), 250).astype(np.uint8)
    lh = 40; top = 60; legend = len(keys)*lh + 20
    canvas = Image.new("RGB", (max(W, 900) + 40, H + top + legend + 20), (250, 250, 250)); canvas.paste(Image.fromarray(img), (20, top))
    dr = ImageDraw.Draw(canvas); dr.text((20, 12), title, fill=(20, 20, 20), font=fb)
    for i, k in enumerate(keys):
        y0 = top + H + 20 + i*lh; dr.rectangle([20, y0, 50, y0 + 28], fill=COL[k][0], outline=(0, 0, 0)); dr.text((64, y0), COL[k][1], fill=(20, 20, 20), font=font)
    canvas.save(os.path.join(OUT, name)); print(name, canvas.size)

def add(key, m, col, label):
    COL[key] = (col, label); t = g.to_trimesh(m); p, _ = trimesh.sample.sample_surface(t, int(t.area * 14), seed=1); pts[key] = p.astype(np.float32)
mot = g.union([g.cyl(24.5, 7.75, "x", (g.X_REAR + g.GB_FRONT, y, g.AXLE_Z)) for y in (36.95, 2 * g.YC - 36.95)])
print("Motoren/Chassis", (mot ^ parts["chassis"][0]).volume(), "Motoren/iPhone", (mot ^ parts["iphone"][0]).volume())
add("platte", g.chassis_platte(), (150, 150, 155), "Platte (ein Stück, überarbeitet)")
add("alt", g.chassis_einteilig(), (150, 150, 155), "Platte wie gedruckt")
add("deck", g.tech_deck(), (170, 90, 200), "Technikdeck (2 Schrauben)")
add("akku", parts["akku"][0], (250, 215, 40), "Akku")
add("platine", parts["platine"][0], (60, 180, 90), "Platine (Core + Shield)")
add("schalter", parts["schalter"][0], (220, 50, 50), "Schalter")
add("iphone", parts["iphone"][0], (70, 70, 80), "iPhone 6s")
add("motor", mot, (240, 200, 60), "Getriebe mit Motor")
add("karosse", parts["karosse"][0], (122, 138, 92), "Karosse")
pts["motor"] = np.vstack([pts["motor"], pts["getriebe"]])
COL["achsschenkel"] = ((40, 90, 170), "Achsschenkel"); COL["lenkservo"] = ((30, 120, 60), "Lenkservo"); COL["spurstange"] = ((160, 30, 30), "Spurstange")
kk = ["karosse", "felgen", "reifen", "platte", "motor", "achsschenkel"]
render("karosse_tief_seite.png", "Karosse bis auf die Platte gezogen, von der Seite", kk, 0, 0, 7)
render("karosse_tief_vorne.png", "Schraeg von vorne", kk, 55, 12, 7)
render("karosse_tief_hinten.png", "Schraeg von hinten", kk, -125, 12, 7)
