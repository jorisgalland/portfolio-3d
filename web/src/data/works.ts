// Données des projets. Chaque bloc = une carte de la galerie horizontale ; un clic sur un
// projet ouvre son détail (src/content/works/<slug>.md).
//
// Champs d'un bloc :
//   id        identifiant unique
//   no        numéro '01'…
//   title     titre du bloc
//   tagline   phrase courte à droite du titre
//   items[]   projets : { name, meta?, tags?, link?, slug? }
//   groups[]  projets groupés (à la place de items) : { heading, items: string[] }
//   awards[]  distinctions (optionnel)
//   footer    ligne de bas de carte (optionnel)

export interface WorkListItem {
  name: string
  meta?: string
  tags?: string[]
  link?: string
  slug?: string
}

export interface WorkGroup {
  heading: string
  items: string[]
}

export interface WorkSection {
  id: string
  no: string
  title: string
  tagline: string
  items?: WorkListItem[]
  groups?: WorkGroup[]
  awards?: string[]
  footer?: string
}

export interface WorksLang {
  title: string
  closeLabel: string
  openLabel: string
  hint: string
  awardsLabel: string
  visitLabel: string
  detailPlaceholder: string
  phImageLabel: string
  phButtonLabel: string
  countLabel: (n: number) => string
  sections: WorkSection[]
}

export const WORKS: Record<'fr', WorksLang> = {
  fr: {
    title: 'Projets',
    closeLabel: 'Retour',
    openLabel: 'Voir les projets',
    hint: 'Continue de défiler',
    awardsLabel: 'Distinctions',
    visitLabel: 'Voir le projet',
    detailPlaceholder: 'Description à venir.',
    phImageLabel: 'Image / vidéo',
    phButtonLabel: 'Lien',
    countLabel: (n) => `${n} projet${n > 1 ? 's' : ''}`,
    sections: [
      {
        id: 'branding',
        no: '01',
        title: 'Branding',
        tagline: 'Identités visuelles',
        items: [
          { name: 'Singope', meta: 'IA & immobilier', slug: 'singope-branding' },
          { name: 'Logo Folio', meta: 'Logos', slug: 'logo-folio' },
        ],
        footer: 'Logo · charte · univers de marque',
      },
      {
        id: 'social',
        no: '02',
        title: 'Social media',
        tagline: 'Contenus & engagement',
        items: [
          { name: 'Posts Instagram · Intermarché', meta: 'Stage CM', slug: 'intermarche-instagram' },
          { name: 'Créa Food', meta: 'Fast-foods', slug: 'crea-food' },
        ],
        footer: 'Visuels · carrousels · food design',
      },
      {
        id: 'print',
        no: '03',
        title: 'Print',
        tagline: 'Supports en magasin',
        items: [{ name: 'Affichage en magasin · Intermarché', meta: 'Print', slug: 'intermarche-print' }],
        footer: 'Mise en page · préparation à l’impression',
      },
      {
        id: 'uiux',
        no: '04',
        title: 'UI / UX',
        tagline: 'Interfaces',
        items: [
          { name: 'Site web Singope', meta: 'Web design', slug: 'singope-web' },
          { name: 'Fibr', meta: 'App mobile · projet école', slug: 'fibr' },
        ],
        footer: 'Figma · parcours utilisateur · maquettes',
      },
      {
        id: 'graphic',
        no: '05',
        title: 'Créations graphiques',
        tagline: 'Expérimentations',
        items: [{ name: 'Projet graphique', meta: 'Montage · composition', slug: 'projet-graphique' }],
        footer: 'Photoshop · Illustrator · IA générative',
      },
      {
        // Bloc qui grandira avec l'alternance (logiciels sur mesure, etc.)
        id: 'sainleau',
        no: '06',
        title: 'Modèles 3D',
        tagline: 'Pour Sainleau',
        items: [{ name: 'Modèles 3D · Sainleau', meta: 'Alternance', slug: 'sainleau-3d' }],
        footer: 'Modélisation 3D · rendu',
      },
    ],
  },
}

// Image de couverture de chaque bloc (à gauche de la carte), dans public/works/covers/.
// Sans image, la carte affiche le grand numéro en dégradé.
export const SECTION_COVERS: Record<string, string> = {
  branding: `${import.meta.env.BASE_URL}works/covers/branding.jpg`,
  social: `${import.meta.env.BASE_URL}works/covers/social.jpg`,
  print: `${import.meta.env.BASE_URL}works/covers/print.jpg`,
  uiux: `${import.meta.env.BASE_URL}works/covers/uiux.jpg`,
  graphic: `${import.meta.env.BASE_URL}works/covers/graphic.jpg`,
  sainleau: `${import.meta.env.BASE_URL}works/covers/sainleau.jpg`,
}

// Nombre de projets d'un bloc (items ou groups)
export function sectionCount(section: WorkSection): number {
  if (section.items) return section.items.length
  if (section.groups) return section.groups.reduce((n, g) => n + g.items.length, 0)
  return 0
}
