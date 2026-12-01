"""Réduit l'environnement HDR du site (il sert seulement à l'éclairage, il n'est pas affiché en fond).

2048x1024 (4 Mo) -> 512x256 (287 Ko) : rendu identique à l'écran (comparé le 01/12).
L'original 2048x1024 est gardé dans web/.optim-avant/env.hdr (hors git).

blender -b --factory-startup --python blender/joris/15_optim_web.py -- <in.hdr> <out.hdr> [largeur=512]

Les textures du modèle (me.glb) se compressent avec web/scripts/glb-webp.mjs
(l'encodeur WebP de Blender ignore la qualité pour les PNG, celui de Chrome non).
"""
import os
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = os.path.abspath(args[0]), os.path.abspath(args[1])
largeur = int(args[2]) if len(args) > 2 else 512

img = bpy.data.images.load(src)
w, h = img.size
img.scale(largeur, largeur * h // w)
img.file_format = "HDR"
img.save(filepath=dst)
print("HDR %dx%d %d Ko -> %dx%d %d Ko" % (w, h, os.path.getsize(src) // 1024,
                                          img.size[0], img.size[1], os.path.getsize(dst) // 1024))
