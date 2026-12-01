"""Étape 12 : matière du t-shirt façon Sen (01/12).

Analyse du me.glb de Sen (git HEAD) : t-shirt vert-gris foncé (sRGB ~0,25), rugosité ~0,59, métal 0,
plis dans une carte de relief (normal map). Son t-shirt tourne d'un bloc avec la tête (même
mouvement que le nôtre). La lumière du site (clé chaude + contre-jour bleuté) se lit sur ses plis grâce
à la rugosité plus basse et au relief ; notre t-shirt mat (0,85) et presque noir sans relief l'écrasait.

Ce script : dépliage UV de `tshirt`, calcul (bake Cycles) d'une carte de relief à partir de plis doux
procéduraux + grain de coton, puis matière finale exportable en glTF (couleur, rugosité, normal map).
Relançable. Image : tex_tshirt_normal.png (à côté de joris.blend).
"""
import os
import bpy

HERE = os.path.dirname(bpy.data.filepath)
OUT = os.path.join(HERE, "tex_tshirt_normal.png")
RES = 2048
COULEUR = (0.235, 0.245, 0.225)   # sRGB : anthracite légèrement olive
RUGOSITE = 0.6
PLIS = 0.017                       # amplitude des plis (m) : écart des normales ≈ celui de Sen (0,025)
GRAIN = 0.00018                    # grain du tissu (m) ; 0,00035 fait « molleton »
FORCE = 1.0                        # force de la normal map dans la matière finale

def lin(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92

t = bpy.data.objects["tshirt"]; me = t.data
scn = bpy.context.scene

# 1. UV (refaites à chaque fois ; angle 40° : moins d'étirement, sinon le grain fait des rayures)
while me.uv_layers:
    me.uv_layers.remove(me.uv_layers[0])
me.uv_layers.new(name="UVMap")
bpy.ops.object.select_all(action="DESELECT")
t.select_set(True); bpy.context.view_layer.objects.active = t
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=0.70, island_margin=0.004, scale_to_bounds=True)
bpy.ops.object.mode_set(mode="OBJECT")
print("UV créées")

# 2. image cible
img = bpy.data.images.get("tex_tshirt_normal")
if img:
    bpy.data.images.remove(img)
img = bpy.data.images.new("tex_tshirt_normal", RES, RES, float_buffer=False)
img.colorspace_settings.name = "Non-Color"

mat = t.data.materials[0]
nt = mat.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
bsdf.inputs["Base Color"].default_value = (*[lin(c) for c in COULEUR], 1)
bsdf.inputs["Roughness"].default_value = RUGOSITE
bsdf.inputs["Metallic"].default_value = 0.0

# 3. relief procédural (uniquement pour le calcul)
tc = nt.nodes.new("ShaderNodeTexCoord")
mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.45)  # plis allongés vers le bas
nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
plis = nt.nodes.new("ShaderNodeTexNoise")
plis.inputs["Scale"].default_value = 7.0; plis.inputs["Detail"].default_value = 1.5
plis.inputs["Roughness"].default_value = 0.45; plis.inputs["Distortion"].default_value = 0.6
nt.links.new(mp.outputs["Vector"], plis.inputs["Vector"])
grain = nt.nodes.new("ShaderNodeTexNoise")
grain.inputs["Scale"].default_value = 260.0; grain.inputs["Detail"].default_value = 1.0   # >~300 : trop fin pour 2048 px (rayures)
nt.links.new(tc.outputs["Object"], grain.inputs["Vector"])
b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Distance"].default_value = PLIS; b1.inputs["Strength"].default_value = 1.0
nt.links.new(plis.outputs["Fac"], b1.inputs["Height"])
b2 = nt.nodes.new("ShaderNodeBump"); b2.inputs["Distance"].default_value = GRAIN; b2.inputs["Strength"].default_value = 1.0
nt.links.new(grain.outputs["Fac"], b2.inputs["Height"])
nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
nt.nodes.active = tex

# 4. bake
eng = scn.render.engine
scn.render.engine = "CYCLES"
scn.cycles.samples = 4
scn.render.bake.margin = 16
scn.render.bake.normal_space = "TANGENT"
bpy.ops.object.select_all(action="DESELECT")
t.select_set(True); bpy.context.view_layer.objects.active = t
bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", margin=16, use_clear=True)
scn.render.engine = eng
img.filepath_raw = OUT; img.file_format = "PNG"; img.save()
img.pack()
print("carte de relief :", OUT)

# 5. matière finale (exportable) : relief = image
for n in (tc, mp, plis, grain, b1, b2):
    nt.nodes.remove(n)
nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = FORCE
nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
print("matière t-shirt : couleur", COULEUR, "rugosité", RUGOSITE)
