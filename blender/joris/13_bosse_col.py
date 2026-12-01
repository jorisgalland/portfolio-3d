"""Étape 13 : bosse sous le col, à l'avant (01/12).

Mesure : de face, le t-shirt ressortait de ~3 mm entre z 0,300 et 0,315 (reste du repli de l'ancien col).
Correctif : lissage laplacien simple (qui aplatit les reliefs, contrairement à Taubin) dans les 3,5 cm
sous le bord du col, bord fixe, avec fondu. La peau qui dépasse alors du tissu est rentrée dessous
(et non l'inverse : pousser le tissu sur la peau faisait des pincements sombres).
Puis la bande de col (`col`) est recalculée sur la nouvelle jonction (bloc 2c de 11_col.py).
"""
import os
import bmesh
import bpy
import numpy as np
from mathutils import Vector

RAYON, FONDU, ITER, MARGE = 0.05, 0.02, 120, 0.0015   # 3,5 cm laissait un replat de 1 mm à 3 cm du col
j = bpy.data.objects["joris"]; t = bpy.data.objects["tshirt"]; me = t.data
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
co = np.array([v.co[:] for v in bm.verts])
isb = np.array([v.is_boundary for v in bm.verts])
loopv = np.array([v.index for v in bm.verts if v.is_boundary and v.co.z > 0.3]); bm.free()
assert 100 < len(loopv) < 400
d = np.min(np.linalg.norm(co[:, None, :] - co[loopv][None], axis=2), axis=1)
w = np.clip((RAYON - d) / FONDU, 0, 1); w[isb] = 0
zone = np.nonzero(w > 0)[0]
ev = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
n = np.bincount(ev.ravel(), minlength=len(co)).astype(float)
for it in range(ITER):
    s = np.zeros_like(co); np.add.at(s, ev[:, 0], co[ev[:, 1]]); np.add.at(s, ev[:, 1], co[ev[:, 0]])
    co[zone] += (0.5 * w[zone])[:, None] * (s[zone] / n[zone, None] - co[zone])
me.vertices.foreach_set("co", co.ravel().astype(np.float32)); me.update()
print("bosse du col : %d sommets lissés" % len(zone))

# peau qui dépasse du tissu près du col -> 2 mm sous le tissu, puis lissage de cette peau
dg = bpy.context.evaluated_depsgraph_get(); te = t.evaluated_get(dg)
cj = np.zeros(len(j.data.vertices) * 3, np.float32); j.data.vertices.foreach_get("co", cj); cj = cj.reshape(-1, 3).astype(float)
near = np.nonzero(np.min(np.linalg.norm(cj[:, None, :] - co[zone][None], axis=2), axis=1) < 0.012)[0]
bmj = bmesh.new(); bmj.from_mesh(j.data)
isbj = np.array([v.is_boundary for v in bmj.verts]); bmj.free()
evj = np.zeros(len(j.data.edges) * 2, np.int32); j.data.edges.foreach_get("vertices", evj); evj = evj.reshape(-1, 2)
nj = np.bincount(evj.ravel(), minlength=len(cj)).astype(float)

def rentrer(ids):
    k = 0
    for i in ids:
        p = Vector(cj[i]); ok, loc, nrm, _ = te.closest_point_on_mesh(p)
        if (p - loc).length < 0.01 and (p - loc).dot(nrm) > -MARGE:
            cj[i] = np.array(loc - nrm * 0.002); k += 1
    return k

k0 = rentrer(near)
sm = near[~isbj[near]]
for _ in range(4):
    for _ in range(5):
        for lam in (0.5, -0.52):
            s = np.zeros_like(cj); np.add.at(s, evj[:, 0], cj[evj[:, 1]]); np.add.at(s, evj[:, 1], cj[evj[:, 0]])
            cj[sm] += lam * (s[sm] / np.maximum(nj, 1)[sm, None] - cj[sm])
    rentrer(near)
j.data.vertices.foreach_set("co", cj.ravel().astype(np.float32)); j.data.update()
print("peau rentrée sous le tissu : %d sommets" % k0)

# bande de col recalculée
HERE = os.path.dirname(bpy.data.filepath)
src = open(os.path.join(HERE, "11_col.py"), encoding="utf-8").read()
exec(src[src.index("# 2c."):src.index("# 3. petits")])
