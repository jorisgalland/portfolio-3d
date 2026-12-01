# Joris Galland · Portfolio 3D

Mon portfolio : une tête 3D en pâte à modeler couverte des stickers de mon parcours. La caméra se déplace avec le défilement et s'arrête sur chaque étape.

## Lancer le site en local

```bash
cd web
npm install
npm run dev
```

## Où modifier quoi

| Contenu | Fichier |
| --- | --- |
| Texte d'accueil | `web/src/App.tsx` (`COPY`) |
| Parcours | `web/src/ui/Resume.tsx` |
| Projets (liste) | `web/src/data/works.ts` |
| Détail d'un projet | `web/src/content/works/<slug>.md` |
| Couvertures des projets | `web/public/works/covers/` |
| Modèle 3D, caméra, stickers | `blender/joris/` (scripts `02_camera.py`, `03_stickers.py`), export dans `web/public/models/me.glb` |

## Crédits

Le code de la scène 3D vient du projet open source [sen-3d-resume](https://github.com/dayinji/sen-3d-resume) de Sen Zheng, sous licence MIT (voir `LICENSE`). Le contenu personnel (nom, modèle 3D, parcours, projets, logos) appartient à Joris Galland : voir `NOTICE`.
