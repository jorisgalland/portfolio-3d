"""Étape 9 : peau en trop aux coins des yeux.

Un rabat de paupière traverse l'ouverture au coin extérieur et coupe le blanc de l'œil en deux.
Détection : depuis plusieurs angles (caméra temporaire), une face de peau vue avec du globe des
deux côtés à l'écran (gauche/droite ou haut/bas) est un « pont ».
Correction : les sommets de ces faces sont repoussés juste derrière la surface du globe
(rien n'est supprimé, le contour de l'ouverture reste propre).
Relancer jusqu'à ce que « ponts restants : 0 ».
NB : ne pas ajouter de relâchement du contour ni de passe fine à 7 cm : essayé le 30/11, ça abîme
la paupière du bas (dents de scie). Les petites pointes sont gérées par la paroi (10_fond_yeux.py).
"""
import bpy
import mathutils
import numpy as np
from mathutils.geometry import barycentric_transform

R_EYE = 0.037
scn = bpy.context.scene
j = bpy.data.objects["joris"]; me = j.data

cd = bpy.data.cameras.new("_tmp_cam"); cd.lens = 50; cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36
cam = bpy.data.objects.new("_tmp_cam", cd); scn.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
K = (cd.sensor_width / 2) / cd.lens

def detect(dist=0.12, N=140, k=4, fine=False):
    """fine=True : caméra rapprochée (7 cm) et grille fine, pour les petites pointes de paupière"""
    found = set()
    dg = bpy.context.evaluated_depsgraph_get()
    for eye_name, sx in (("eye_L", -1), ("eye_R", 1)):
        c = bpy.data.objects[eye_name].matrix_world.translation.copy()
        tgt = c + mathutils.Vector((0, -0.03, 0)) if fine else c
        for dv in [(0, -1, 0.05), (sx * 0.2, -1, 0.05), (sx * 0.45, -0.9, 0), (sx * 0.4, -0.65, -0.6),
                   (0, -0.8, -0.6), (-sx * 0.3, -0.9, -0.3), (0, -0.85, 0.5), (sx * 0.7, -0.7, 0.1)]:
            d = mathutils.Vector(dv).normalized()
            cam.location = tgt + d * dist
            cam.rotation_quaternion = (tgt - cam.location).to_track_quat("-Z", "Y")
            bpy.context.view_layer.update()
            mwc = cam.matrix_world; o = mwc.translation.copy(); rot = mwc.to_3x3()
            grid = np.zeros((N, N), np.int8); fid = np.full((N, N), -1)
            for iy in range(N):
                for ix in range(N):
                    xn = (ix + 0.5) / N * 2 - 1; yn = 1 - (iy + 0.5) / N * 2
                    rd = rot @ mathutils.Vector((xn * K, yn * K, -1)); rd.normalize()
                    hit, loc, nrm, fi, ob, _ = scn.ray_cast(dg, o, rd)
                    if hit and ob.name == eye_name:
                        grid[iy, ix] = 1
                    elif hit and ob.name == "joris":
                        fid[iy, ix] = fi
            for iy in range(k, N - k):
                for ix in range(k, N - k):
                    if fid[iy, ix] < 0:
                        continue
                    h = grid[iy, ix - k:ix].any() and grid[iy, ix + 1:ix + k + 1].any()
                    v = grid[iy - k:iy, ix].any() and grid[iy + 1:iy + k + 1, ix].any()
                    if h or v:
                        found.add(int(fid[iy, ix]))
    return found

def push_back(faces):
    moved = 0
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    vids = sorted({v for f in faces for v in me.polygons[f].vertices})
    for eye_name in ("eye_L", "eye_R"):
        c = np.array(bpy.data.objects[eye_name].matrix_world.translation)
        for vi in vids:
            p = co[vi]
            r2 = (p[0] - c[0]) ** 2 + (p[2] - c[2]) ** 2
            if r2 >= (R_EYE * 0.995) ** 2 or np.linalg.norm(p - c) > 0.06:
                continue
            ys = c[1] - np.sqrt(R_EYE ** 2 - r2)          # surface avant du globe à ce (x, z)
            if p[1] < ys + 0.002:
                co[vi, 1] = ys + 0.002; moved += 1
    me.vertices.foreach_set("co", co.ravel()); me.update()
    return moved

for passe in range(3):
    ponts = detect()
    print("passe %d : ponts restants : %d" % (passe, len(ponts)))
    if not ponts:
        break
    print("  sommets repoussés derrière le globe :", push_back(ponts))
else:
    print("ponts restants après correction :", len(detect()))
bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)

# lissage du coin extérieur : le repoussage laisse un contour en dents de scie
ev = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
deg = np.bincount(ev.ravel(), minlength=len(me.vertices)).astype(np.float32)
co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
for eye_name in ("eye_L", "eye_R"):
    c = np.array(bpy.data.objects[eye_name].matrix_world.translation)
    side = np.sign(c[0])
    # pointe extérieure = sommet le plus excentré parmi ceux proches du globe et devant lui
    near = (np.linalg.norm(co - c, axis=1) < 0.05) & (co[:, 1] < c[1] - 0.01)
    tip = co[near][np.argmax(co[near][:, 0] * side)]
    region = (np.linalg.norm(co - tip, axis=1) < 0.016) & (co[:, 1] < c[1])
    for it in range(12):
        s = np.zeros_like(co)
        np.add.at(s, ev[:, 0], co[ev[:, 1]]); np.add.at(s, ev[:, 1], co[ev[:, 0]])
        avg = s / np.maximum(deg, 1)[:, None]
        co[region] += 0.5 * (avg[region] - co[region])
        # contrainte : rien devant le globe dans sa silhouette, sauf la paupière déjà devant (bord)
        r2 = (co[:, 0] - c[0]) ** 2 + (co[:, 2] - c[2]) ** 2
        ys = c[1] - np.sqrt(np.maximum(R_EYE ** 2 - r2, 0))
        hide = region & (r2 < (R_EYE * 0.995) ** 2) & (co[:, 1] > ys - 0.001) & (co[:, 1] < ys + 0.002)
        co[hide, 1] = ys[hide] + 0.002
    print("%s : coin extérieur lissé (%d sommets)" % (eye_name, int(region.sum())))
me.vertices.foreach_set("co", co.ravel()); me.update()
