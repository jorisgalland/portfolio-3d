"""Étape 5 : pilosité faciale en châtain + cheveux comblés à l'arrière de la tête.

Travaille sur la texture de couleur de `joris`, à partir d'une copie de l'original
(`tex_joris_orig.png`, créée au premier passage) : le script peut donc être relancé.
Une carte de position 3D par pixel est « bakée » pour savoir où se trouve chaque pixel sur la tête.

blender -b blender/joris/joris.blend --python blender/joris/05_poils.py
(puis 04_rebuild_export.py pour exporter me.glb)
"""
import os
import numpy as np
import bpy

HERE = os.path.dirname(bpy.data.filepath)   # dossier de joris.blend (marche aussi via le MCP)
ORIG = os.path.join(HERE, "tex_joris_orig.png")
PREVIEW = os.environ.get("POILS_PREVIEW")          # dossier : n'écrit que des aperçus, ne modifie rien

CHATAIN = np.array([0.40, 0.255, 0.15])             # sRGB, châtain moyen
FACE_MIX = 0.5                                      # 0 = couleur d'origine, 1 = châtain plein (Joris : juste milieu)
FILL_NUQUE = False                                  # cheveux courts en dégradé sous les mèches (retirés à la demande de Joris)
FACE_ZMAX = 0.765                                   # au-dessus : frange / cheveux
FACE_YMAX = -0.05                                   # devant les oreilles (pattes exclues)

scene = bpy.context.scene
scene.frame_set(0)
j = bpy.data.objects["joris"]
mat = j.data.materials[0]
base = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"
            and any(l.to_socket.name == "Base Color" for o in n.outputs for l in o.links))
img = base.image
W, H = img.size

# --- texture d'origine
if not os.path.exists(ORIG):
    o = bpy.data.images.new("orig_copy", W, H)
    o.pixels[:] = img.pixels[:]
    o.filepath_raw = ORIG; o.file_format = "PNG"; o.save()
    bpy.data.images.remove(o)
src_img = bpy.data.images.load(ORIG)
T = np.array(src_img.pixels[:], dtype=np.float32).reshape(H, W, 4)
bpy.data.images.remove(src_img)
rgb = T[:, :, :3].copy()

# --- carte de position 3D par pixel
pos = bpy.data.images.new("posmap", W, H, float_buffer=True, alpha=True)
pos.generated_color = (-9, -9, -9, 0)
tmp = bpy.data.materials.new("tmp_bake"); tmp.use_nodes = True
nt = tmp.node_tree; nt.nodes.clear()
geo = nt.nodes.new("ShaderNodeNewGeometry"); em = nt.nodes.new("ShaderNodeEmission")
out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(geo.outputs["Position"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = pos; nt.nodes.active = tn
j.data.materials[0] = tmp
for ob in bpy.context.view_layer.objects:
    ob.select_set(False)
j.select_set(True); bpy.context.view_layer.objects.active = j
engine = scene.render.engine
scene.render.engine = "CYCLES"; scene.cycles.samples = 1; scene.cycles.device = "CPU"
# marge large : les bordures des îlots UV reçoivent aussi une position, donc sont repeintes
# (sinon l'ancienne couleur y reste et « bave » en liseré une fois la texture réduite)
bpy.ops.object.bake(type="EMIT", margin=16, margin_type="EXTEND", use_clear=True)
scene.render.engine = engine
j.data.materials[0] = mat
bpy.data.materials.remove(tmp)
P = np.array(pos.pixels[:], dtype=np.float32).reshape(H, W, 4)
bpy.data.images.remove(pos)
cov = P[:, :, 3] > 0.5
x, y, z = P[..., 0], P[..., 1], P[..., 2]

# --- masque « poils » par la couleur (teinte orangée, saturée)
mx = rgb.max(2); mn = rgb.min(2); d = mx - mn
sat = np.where(mx > 1e-4, d / np.maximum(mx, 1e-4), 0)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
hue = np.zeros_like(mx); m = d > 1e-4
hr = (mx == r) & m; hg = (mx == g) & m & ~hr; hb = m & ~hr & ~hg
hue[hr] = ((g - b)[hr] / d[hr]) % 6; hue[hg] = (b - r)[hg] / d[hg] + 2; hue[hb] = (r - g)[hb] / d[hb] + 4
hue *= 60
hair = cov & (hue > 22) & (hue < 50) & (sat > 0.42) & (mx > 0.30)

def box(a, k):
    """flou boîte (somme cumulée), k = rayon en pixels"""
    a = a.astype(np.float32)
    c = np.cumsum(np.cumsum(np.pad(a, ((k + 1, k), (k + 1, k))), 0), 1)
    s = c[2 * k + 1:, 2 * k + 1:] - c[:-2 * k - 1, 2 * k + 1:] - c[2 * k + 1:, :-2 * k - 1] + c[:-2 * k - 1, :-2 * k - 1]
    return s / float((2 * k + 1) ** 2)

# --- 1) pilosité faciale -> châtain (on ignore les petits points isolés sur la peau)
ax = np.abs(x)
face_zone = cov & (z < FACE_ZMAX) & (y < FACE_YMAX) & (
    ((z > 0.64) & (y < -0.125))                       # sourcils (les mèches des tempes sont plus en arrière)
    | ((z <= 0.64) & (z > 0.555) & (ax < 0.085))      # moustache (pas les pattes près des oreilles)
    | ((z <= 0.555) & (ax < 0.115)))                  # bouc et barbe du menton
dense = box(hair, 4) > 0.45
fh = hair & face_zone & dense
w = np.clip(box(fh, 2) * 1.6, 0, 1) * face_zone * FACE_MIX   # bord adouci
ref = mx[fh].mean() if fh.any() else 1.0
lum = np.clip(mx / ref, 0.35, 1.6)[..., None]
brown = np.clip(CHATAIN * lum, 0, 1)
new = rgb * (1 - w[..., None]) + brown * w[..., None]
print("pilosité faciale : %d pixels" % int(fh.sum()))

# --- 2) cheveux comblés à l'arrière, jusqu'à une ligne de nuque naturelle
zline = 0.505 + 5.0 * x ** 2
# au centre, la touffe qui pendait est retirée (06_nuque.py) : la ligne y remonte
zcut = 0.538 + 3.0 * x ** 2
win = np.clip((x + 0.075) / 0.015, 0, 1) * np.clip((0.115 - x) / 0.015, 0, 1)
zline = zline * (1 - win) + np.maximum(zline, zcut) * win
back_zone = cov & (y > 0.035) & (np.abs(x) < 0.125) & (z < 0.75)
fill = back_zone & ~hair & (z > zline)
# peau à la place des cheveux sous la ligne, dans la zone de la touffe
near_hair = box(hair, 7) > 0.01
rm = cov & (y > -0.01) & (z > 0.45) & (win > 0) & (z < zline) & near_hair
# couleur de peau locale : moyenne des pixels de peau voisins (loin des cheveux)
skinlike = (r > 0.45) & (r > g) & (g > b) & (sat < 0.42) & (sat > 0.12)
clean_b = cov & ~near_hair & skinlike & (y > 0.0) & (z > 0.44) & (z < 0.60) & (np.abs(x) < 0.13)
skin_col = np.median(rgb[clean_b], axis=0)
clean = clean_b.astype(np.float32)
num = np.stack([box(rgb[..., k] * clean, 40) for k in range(3)], -1)
den = box(clean, 40)[..., None]
loc = num / np.maximum(den, 1e-3)
a = np.clip(den / 0.25, 0, 1)                      # peu de voisins fiables -> teinte médiane
skin = loc * a + skin_col[None, None, :] * (1 - a)
# toute la bande sous la ligne (efface aussi l'ombre dessinée autour de l'ancienne touffe)
band = cov & (y > -0.01) & (win > 0) & (z < zline) & (z > 0.478)
low = np.clip((z - 0.478) / 0.014, 0, 1)             # fondu vers le bas
rmw = np.clip(box(band | rm, 4) * 1.3, 0, 1) * win * low
new = new * (1 - rmw[..., None]) + skin * rmw[..., None]
print("touffe repeinte en peau : %d pixels" % int(rm.sum()))
if FILL_NUQUE:
    # teinte des cheveux courts : médiane des mèches de l'arrière, un peu plus sombre (sous les mèches)
    back_hair = hair & (y > 0.0) & (z > 0.55) & (mx > np.percentile(mx[hair], 35))
    base_col = np.median(rgb[back_hair], axis=0) * 0.88
    # fines stries verticales (cheveux courts) : bruit par colonne de 1,2 mm, légèrement ondulé
    col_id = np.floor((x + 0.0015 * np.sin(z * 900)) / 0.0012)
    streak = (np.modf(np.sin(col_id * 12.9898) * 43758.5453)[0] % 1.0) - 0.5
    rng = np.random.default_rng(7)
    fr, fc = np.nonzero(fill)
    t = np.clip((z[fr, fc] - zline[fr, fc]) / 0.016 + rng.normal(0, 0.08, len(fr)), 0, 1)
    t = t * t * (3 - 2 * t)                                  # dégradé vers la peau
    col = base_col[None, :] * (1 + 0.10 * streak[fr, fc])[:, None]
    new[fr, fc] = rgb[fr, fc] * (1 - t[:, None]) + col * t[:, None]
    # raccord doux avec le bas des mèches existantes
    edge = (box(fill, 3) > 0) & hair & back_zone & (z > zline)
    new[edge] = new[edge] * 0.6 + base_col * 0.4
    print("cheveux comblés : %d pixels" % len(fr))

# --- 3) bord des yeux : restes blancs / bleus de l'œil peint d'origine -> couleur de paupière
EYES = [np.array([0.0635, -0.1235, 0.6664]), np.array([-0.0635, -0.1235, 0.6664])]
eye_ring = np.zeros((H, W), bool); lid_ref = np.zeros((H, W), bool)
for ec in EYES:
    dd = np.sqrt((x - ec[0]) ** 2 + (y - ec[1]) ** 2 + (z - ec[2]) ** 2)
    eye_ring |= cov & (dd < 0.050) & (y < -0.10)
    lid_ref |= cov & (dd > 0.048) & (dd < 0.060) & (y < -0.10)
skinlike_e = (r > g) & (g > b) & (sat > 0.12) & (sat < 0.45) & (mx > 0.35)
lid_col = np.median(rgb[lid_ref & skinlike_e], axis=0)
remnant = eye_ring & ((sat < 0.16) & (mx > 0.45) | (b > r * 0.95))      # blanc de l'œil ou iris bleu
rw = np.clip(box(remnant, 2) * 1.5, 0, 1) * box(eye_ring, 2)
new = new * (1 - rw[..., None]) + lid_col * rw[..., None]
print("bord des yeux nettoyé : %d pixels" % int(remnant.sum()))

# --- 4) cou plus lisse : on adoucit la couleur (plis peints)
neck = cov & (z > 0.38) & (z < 0.53) & (np.sqrt(x ** 2 + y ** 2) < 0.085) & ~hair
nw = np.clip(box(neck, 6) , 0, 1) * np.clip((0.53 - z) / 0.02, 0, 1)
blur = np.stack([box(new[..., k] * neck, 7) for k in range(3)], -1) / np.maximum(box(neck, 7), 1e-3)[..., None]
new = new * (1 - 0.75 * nw[..., None]) + blur * 0.75 * nw[..., None]
print("cou adouci : %d pixels" % int(neck.sum()))

if PREVIEW:
    np.save(os.path.join(PREVIEW, "poils_new.npy"), new.astype(np.float32))
    np.save(os.path.join(PREVIEW, "poils_pos.npy"), P[..., :3].astype(np.float32))
    print("APERÇU écrit dans", PREVIEW)
else:
    T[:, :, :3] = new
    img.pixels[:] = T.ravel()
    img.update()
    img.pack()
    # relief (normal map) aplati là où la touffe a été retirée, sinon le dessin des mèches reste visible
    nimg = next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"
                and any(l.to_node.type == "NORMAL_MAP" for o in n.outputs for l in o.links))
    NORIG = os.path.join(HERE, "tex_joris_normal_orig.png")
    if not os.path.exists(NORIG):
        o = bpy.data.images.new("norig_copy", W, H)
        o.colorspace_settings.name = "Non-Color"
        o.pixels[:] = nimg.pixels[:]
        o.filepath_raw = NORIG; o.file_format = "PNG"; o.save()
        bpy.data.images.remove(o)
    so = bpy.data.images.load(NORIG); so.colorspace_settings.name = "Non-Color"
    N = np.array(so.pixels[:], dtype=np.float32).reshape(H, W, 4)
    bpy.data.images.remove(so)
    band2 = cov & (y > -0.01) & (win > 0) & (z < zline + 0.006) & (z > 0.478)
    k = np.clip(box(band2, 4) * 1.3, 0, 1) * win * low
    k = np.maximum(k, 0.8 * nw)                         # cou : relief adouci aussi
    N[:, :, :3] = N[:, :, :3] * (1 - k[..., None]) + np.array([0.5, 0.5, 1.0]) * k[..., None]
    nimg.pixels[:] = N.ravel()
    nimg.update()
    nimg.pack()
    print("relief aplati : %d pixels" % int((k > 0.5).sum()))
    bpy.ops.wm.save_mainfile()
    print("TEXTURE MODIFIÉE ET ENREGISTRÉE")
