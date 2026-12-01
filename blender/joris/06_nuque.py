"""Étape 6 : retire la touffe de mèches qui pend au centre de la nuque (géométrie).

Les sommets « cheveux » de la touffe, sous la ligne NUQUE_CUT, sont lissés vers la surface
du cou (Laplacien, bord fixé). La texture est repeinte ensuite par 05_poils.py (même ligne).
Opération destructive : sauvegarde `joris_avant_nuque.blend` faite avant le premier passage.
"""
import os
import numpy as np
import bpy

HERE = os.path.dirname(bpy.data.filepath)   # dossier de joris.blend (marche aussi via le MCP)
ORIG = os.path.join(HERE, "tex_joris_orig.png")

def nuque_cut(x):
    """ligne de coupe de la touffe (m) et poids de la fenêtre en x (0 hors zone)"""
    win = np.clip((x + 0.075) / 0.015, 0, 1) * np.clip((0.115 - x) / 0.015, 0, 1)
    return 0.538 + 3.0 * x ** 2, win

if __name__ == "__main__" or True:
    j = bpy.data.objects["joris"]
    me = j.data
    src = bpy.data.images.load(ORIG); W, H = src.size
    T = np.array(src.pixels[:], dtype=np.float32).reshape(H, W, 4)[:, :, :3]
    bpy.data.images.remove(src)
    nl = len(me.loops); nv = len(me.vertices)
    uv = np.zeros(nl * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    lv = np.zeros(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
    co = np.zeros(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    mw = np.array(j.matrix_world); wco = co @ mw[:3, :3].T + mw[:3, 3]
    px = np.clip((uv[:, 0] * W).astype(int), 0, W - 1); py = np.clip((uv[:, 1] * H).astype(int), 0, H - 1)
    c = T[py, px]; mx = c.max(1); mn = c.min(1); sat = (mx - mn) / np.maximum(mx, 1e-4)
    hl = (sat > 0.42) & (mx > 0.3) & (c[:, 0] > c[:, 2] * 1.4)
    hv = np.zeros(nv); np.add.at(hv, lv, hl); cnt = np.bincount(lv, minlength=nv)
    hairv = hv / np.maximum(cnt, 1) > 0.3
    x, y, z = wco[:, 0], wco[:, 1], wco[:, 2]
    zc, win = nuque_cut(x)
    region = hairv & (y > 0.0) & (z > 0.45) & (z < zc) & (win > 0.5)
    # arêtes
    ev = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
    # dilatation d'un anneau (flancs des mèches plus sombres)
    for _ in range(2):
        grow = region.copy()
        grow[ev[region[ev[:, 0]], 1]] = True; grow[ev[region[ev[:, 1]], 0]] = True
        region = grow & (y > -0.01) & (z < zc + 0.004)
    print("sommets lissés :", int(region.sum()))
    deg = np.bincount(ev.ravel(), minlength=nv).astype(np.float32)
    p = co.copy()
    for it in range(120):
        s = np.zeros_like(p)
        np.add.at(s, ev[:, 0], p[ev[:, 1]]); np.add.at(s, ev[:, 1], p[ev[:, 0]])
        avg = s / np.maximum(deg, 1)[:, None]
        p[region] = p[region] * 0.4 + avg[region] * 0.6
    me.vertices.foreach_set("co", p.ravel())
    me.update()
    print("déplacement max %.4f m" % np.abs(p - co).max())
