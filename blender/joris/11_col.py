"""Étape 11 : col du t-shirt propre (01/12).

1. Supprime l'ancien t-shirt resté dans le maillage `joris` (groupe de sommets `tshirt`) : il dépassait
   du nouveau t-shirt au niveau du col et faisait une double pliure grise.
2. Lisse le col de l'objet `tshirt` (Taubin, sans rétrécissement) dans un rayon de 3,5 cm autour du bord
   du col, bord compris (lissé le long de la boucle), avec un fondu pour ne pas créer de marche.
Sauvegarde avant : joris_avant_col2.blend. Relançable (l'étape 1 ne trouve plus rien la 2e fois).
"""
import bmesh
import bpy
import numpy as np

# 1. ancien t-shirt dans joris
j = bpy.data.objects["joris"]
vg = j.vertex_groups.get("tshirt")
if vg:
    bm = bmesh.new(); bm.from_mesh(j.data)
    dl = bm.verts.layers.deform.active
    inv = {v.index for v in bm.verts if dl and v[dl].get(vg.index, 0) > 0.5}
    faces = [f for f in bm.faces if all(v.index in inv for v in f.verts)]
    bmesh.ops.delete(bm, geom=faces, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(j.data); j.data.update(); bm.free()
    print("ancien t-shirt supprimé :", len(faces), "faces")

# 2. lissage du col
RAYON, FONDU, ITER = 0.035, 0.015, 40
t = bpy.data.objects["tshirt"]; me = t.data
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
co = np.array([v.co[:] for v in bm.verts])
bnd = [(e.verts[0].index, e.verts[1].index) for e in bm.edges if e.is_boundary]
bm.free()
bnd = np.array(bnd)
# boucle du col = bord dont les sommets sont au-dessus de z 0,3 (les autres bords : manches, bas)
col = bnd[(co[bnd[:, 0], 2] > 0.3) & (co[bnd[:, 1], 2] > 0.3)]
assert 100 < len(col) < 400, len(col)
loopv = np.unique(col.ravel())
d = np.min(np.linalg.norm(co[:, None, :] - co[loopv][None], axis=2), axis=1)
w = np.clip((RAYON - d) / FONDU, 0, 1)           # 1 près du col, 0 au-delà de 3,5 cm
ev = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
isb = np.zeros(len(co), bool); isb[loopv] = True
# arêtes utilisées : intérieur = toutes ; bord = seulement le long de la boucle
inner = ev[~(isb[ev[:, 0]] | isb[ev[:, 1]])]
mixed = ev[isb[ev[:, 0]] ^ isb[ev[:, 1]]]
E_in = np.vstack([inner, mixed])                     # voisins des sommets intérieurs
for _ in range(ITER):
    for lam in (0.55, -0.57):
        s = np.zeros_like(co); n = np.zeros(len(co))
        np.add.at(s, E_in[:, 0], co[E_in[:, 1]]); np.add.at(s, E_in[:, 1], co[E_in[:, 0]])
        np.add.at(n, E_in[:, 0], 1); np.add.at(n, E_in[:, 1], 1)
        # les sommets du bord ne prennent que leurs voisins de bord
        sb = np.zeros_like(co); nb = np.zeros(len(co))
        np.add.at(sb, col[:, 0], co[col[:, 1]]); np.add.at(sb, col[:, 1], co[col[:, 0]])
        np.add.at(nb, col[:, 0], 1); np.add.at(nb, col[:, 1], 1)
        s[isb] = sb[isb]; n[isb] = nb[isb]
        avg = s / np.maximum(n, 1)[:, None]
        co += (lam * w)[:, None] * (avg - co)
me.vertices.foreach_set("co", co.ravel().astype(np.float32)); me.update()
print("col lissé :", int((w > 0).sum()), "sommets, boucle de", len(loopv))

# 2b. jonction cou / col (dos et côtés, là où le col n'a pas de rebord) : le bord de peau coupé à
# l'étape 1 affleure et fait une frange dentelée ; on le glisse 2 mm sous le tissu.
bmj = bmesh.new(); bmj.from_mesh(j.data); bmj.verts.ensure_lookup_table()
bord = np.array([v.co[:] for v in bmj.verts if v.is_boundary and v.co.z < 0.45 and abs(v.co.x) < 0.2])
cj = np.array([v.co[:] for v in bmj.verts]); bmj.free()
dg = bpy.context.evaluated_depsgraph_get(); te = t.evaluated_get(dg)
from mathutils import Vector
cand = np.nonzero((cj[:, 2] < 0.43) & (cj[:, 1] > -0.04))[0]
cand = cand[np.min(np.linalg.norm(cj[cand][:, None, :] - bord[None], axis=2), axis=1) < 0.012]
moved = 0
for i in cand:
    p = Vector(cj[i]); ok, loc, nrm, _ = te.closest_point_on_mesh(p)
    sd = (p - loc).dot(nrm)
    if -0.002 < sd < 0.004:
        j.data.vertices[i].co = loc - nrm * 0.002; moved += 1
j.data.update()
print("jonction cou/col : %d sommets glissés sous le tissu" % moved)
# puis lissage de la bande de cou au-dessus (sinon petits plis verticaux), en gardant sous le tissu
# ce qui y est
band = np.nonzero((cj[:, 2] < 0.445) & (cj[:, 1] > -0.05))[0]
band = band[np.min(np.linalg.norm(cj[band][:, None, :] - bord[None], axis=2), axis=1) < 0.025]
bmj = bmesh.new(); bmj.from_mesh(j.data)
isbj = np.array([v.is_boundary for v in bmj.verts]); bmj.free()
band = band[~isbj[band]]
evj = np.zeros(len(j.data.edges) * 2, np.int32); j.data.edges.foreach_get("vertices", evj); evj = evj.reshape(-1, 2)
nj = np.bincount(evj.ravel(), minlength=len(j.data.vertices)).astype(np.float64)
cj = np.zeros(len(j.data.vertices) * 3, np.float32); j.data.vertices.foreach_get("co", cj); cj = cj.reshape(-1, 3).astype(np.float64)
for it in range(6):
    for _ in range(4):
        for lam in (0.5, -0.52):
            s = np.zeros_like(cj); np.add.at(s, evj[:, 0], cj[evj[:, 1]]); np.add.at(s, evj[:, 1], cj[evj[:, 0]])
            cj[band] += lam * (s[band] / np.maximum(nj, 1)[band, None] - cj[band])
    for i in band:
        p = Vector(cj[i]); ok, loc, nrm, _ = te.closest_point_on_mesh(p)
        sd = (p - loc).dot(nrm)
        if -0.002 < sd < 0.003 and (p - loc).length < 0.004:
            cj[i] = loc - nrm * 0.002
j.data.vertices.foreach_set("co", cj.ravel().astype(np.float32)); j.data.update()
print("bande du cou lissée : %d sommets" % len(band))

# 2c. bande de col (objet `col`) : bourrelet arrondi tout autour de la jonction cou / t-shirt, comme le
# col côtelé du t-shirt de Sen ; masque proprement la jonction (traces claires de l'ancienne texture).
import math
old = bpy.data.objects.get("col")
if old:
    bpy.data.objects.remove(old, do_unlink=True)
dg = bpy.context.evaluated_depsgraph_get(); je = j.evaluated_get(dg); te = t.evaluated_get(dg)
cx, cy = co[loopv][:, 0].mean(), co[loopv][:, 1].mean()
N = 144
ring = []
for k in range(N):
    a = 2 * math.pi * k / N; dv = Vector((math.sin(a), -math.cos(a), 0))
    for zi in range(460, 300, -1):
        o = Vector((cx, cy, zi / 1000)) + dv * 0.3
        okt, lt, _, _ = te.ray_cast(o, -dv); okj, lj, _, _ = je.ray_cast(o, -dv)
        dt = (lt - o).length if okt else 9; dj = (lj - o).length if okj else 9
        if okt and dt <= dj + 0.0005:
            ring.append(np.array(lt)); break
    else:
        raise RuntimeError("jonction introuvable à %d°" % (k * 360 // N))
ring = np.array(ring)
for _ in range(6):                                   # courbe bien régulière
    ring = (np.roll(ring, 1, 0) + 2 * ring + np.roll(ring, -1, 0)) / 4
HAUT, EPAIS, M = 0.0075, 0.0021, 16                  # demi-hauteur / demi-épaisseur (m) : bande plate (4/2 mm = cordon)
verts = []
for k in range(N):
    p = ring[k]; tg = ring[(k + 1) % N] - ring[k - 1]; tg /= np.linalg.norm(tg)
    radial = np.array([p[0] - cx, p[1] - cy, 0.0]); radial /= np.linalg.norm(radial)
    up = np.cross(tg, radial); up *= np.sign(up[2]) / np.linalg.norm(up)
    out = np.cross(up, tg); out *= np.sign(out @ radial) / np.linalg.norm(out)
    c = p + up * 0.0030 - out * 0.0006               # bas de la bande dans le tissu, haut contre le cou
    for m in range(M):
        th = 2 * math.pi * m / M
        verts.append(tuple(c + up * HAUT * math.cos(th) + out * EPAIS * math.sin(th)))
faces = [(k * M + m, k * M + (m + 1) % M, ((k + 1) % N) * M + (m + 1) % M, ((k + 1) % N) * M + m)
         for k in range(N) for m in range(M)]
mc = bpy.data.meshes.new("col"); mc.from_pydata(verts, [], faces)
mat_col = bpy.data.materials.get("col_uni") or bpy.data.materials.new("col_uni")
mat_col.use_nodes = True
bc = next(n for n in mat_col.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bt = next(n for n in t.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bc.inputs["Base Color"].default_value = bt.inputs["Base Color"].default_value[:]
bc.inputs["Roughness"].default_value = bt.inputs["Roughness"].default_value
mc.materials.append(mat_col)
for pl in mc.polygons:
    pl.use_smooth = True
oc = bpy.data.objects.new("col", mc); bpy.context.scene.collection.objects.link(oc); oc.parent = j
bmc = bmesh.new(); bmc.from_mesh(mc); bmesh.ops.recalc_face_normals(bmc, faces=bmc.faces); bmc.to_mesh(mc); bmc.free()
print("bande de col : %d points, z %.3f..%.3f" % (N, ring[:, 2].min(), ring[:, 2].max()))

# 3. petits creux / bosses isolés (ex. creux de 1,5 mm sur la poitrine, visible comme un trait sombre)
allb = np.zeros(len(co), bool); allb[np.unique(bnd.ravel())] = True
for passe in range(3):
    nr = np.zeros(len(co) * 3, np.float32); me.vertices.foreach_get("normal", nr); nr = nr.reshape(-1, 3)
    s = np.zeros_like(co); n = np.zeros(len(co))
    np.add.at(s, ev[:, 0], co[ev[:, 1]]); np.add.at(s, ev[:, 1], co[ev[:, 0]])
    np.add.at(n, ev[:, 0], 1); np.add.at(n, ev[:, 1], 1)
    d = ((s / np.maximum(n, 1)[:, None] - co) * nr).sum(1)
    bad = np.nonzero((np.abs(d) > 0.0005) & ~allb)[0]
    if not len(bad):
        break
    zone = (np.min(np.linalg.norm(co[:, None, :] - co[bad][None], axis=2), axis=1) < 0.015) & ~allb
    for _ in range(20):
        for lam in (0.5, -0.52):
            s = np.zeros_like(co); np.add.at(s, ev[:, 0], co[ev[:, 1]]); np.add.at(s, ev[:, 1], co[ev[:, 0]])
            co[zone] += lam * (s[zone] / np.maximum(n, 1)[zone, None] - co[zone])
    me.vertices.foreach_set("co", co.ravel().astype(np.float32)); me.update()
    print("passe %d : %d défauts, %d sommets lissés" % (passe, len(bad), int(zone.sum())))
