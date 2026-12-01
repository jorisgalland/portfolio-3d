"""Étape 7 : retouches de géométrie (destructif, sauvegarde `joris_avant_retouches.blend`).

- bord des yeux : le contour des trous (en dents de scie) est relâché le long de la boucle ;
- cou : lissage de Taubin (sans rétrécir) pour adoucir les plis.
Lancer ensuite 05_poils.py (texture) puis 04_rebuild_export.py.
"""
import os
import shutil
import numpy as np
import bpy

HERE = os.path.dirname(bpy.data.filepath)
BACKUP = os.path.join(HERE, "joris_avant_retouches.blend")
if not os.path.exists(BACKUP):
    shutil.copy2(bpy.data.filepath, BACKUP)

j = bpy.data.objects["joris"]
me = j.data
nv = len(me.vertices)
co = np.zeros(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
mw = np.array(j.matrix_world); w = co @ mw[:3, :3].T + mw[:3, 3]
x, y, z = w[:, 0], w[:, 1], w[:, 2]
ev = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)

# arêtes de bord (une seule face) = contour des trous des yeux
ef = np.zeros(len(me.edges), np.int32)
fe = [e for p in me.polygons for e in p.edge_keys]
key_idx = {tuple(sorted(e)): i for i, e in enumerate(map(tuple, ev))}
for k in fe:
    ef[key_idx[tuple(sorted(k))]] += 1
bnd = ev[ef == 1]
# seulement les contours des yeux (le maillage a aussi un bord coupé sous le t-shirt)
EYES = np.array([[0.0635, -0.1235, 0.6664], [-0.0635, -0.1235, 0.6664]])
near_eye = np.min(np.linalg.norm(w[:, None, :] - EYES[None], axis=2), axis=1) < 0.055
bnd = bnd[near_eye[bnd[:, 0]] & near_eye[bnd[:, 1]]]
print("arêtes de bord des yeux :", len(bnd))
assert len(bnd) < 400, "trop d'arêtes de bord : vérifier le maillage avant de continuer"

def laplace(p, region, edges, iters, lam, mu=None):
    deg = np.bincount(edges.ravel(), minlength=nv).astype(np.float32)
    for _ in range(iters):
        for f in ((lam,) if mu is None else (lam, mu)):
            s = np.zeros_like(p)
            np.add.at(s, edges[:, 0], p[edges[:, 1]]); np.add.at(s, edges[:, 1], p[edges[:, 0]])
            avg = s / np.maximum(deg, 1)[:, None]
            p[region] += f * (avg[region] - p[region])
    return p

p = co.copy()
# 1) contour des yeux : relâché le long de la boucle (voisins sur le bord uniquement)
bv = np.zeros(nv, bool); bv[bnd.ravel()] = True
p = laplace(p, bv, bnd, 12, 0.5)
# + premier anneau intérieur, plus doucement (raccord)
ring = np.zeros(nv, bool)
m = bv[ev[:, 0]] | bv[ev[:, 1]]; ring[ev[m].ravel()] = True; ring &= ~bv
p = laplace(p, ring, ev, 4, 0.3)

# 2) cou : Taubin (lambda/mu) pour enlever les plis sans dégonfler
rr = np.sqrt(x ** 2 + y ** 2)
neck = (z > 0.39) & (z < 0.525) & (rr < 0.10)
p = laplace(p, neck, ev, 45, 0.55, -0.58)

me.vertices.foreach_set("co", p.ravel())
me.update()
d = np.linalg.norm(p - co, axis=1)
print("yeux : %d sommets, déplacement max %.4f | cou : %d sommets, max %.4f"
      % (int(bv.sum()), d[bv].max(), int(neck.sum()), d[neck].max() if neck.any() else 0))
