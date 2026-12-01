import { motion } from 'framer-motion'
import { SOCIAL_ICONS } from './SocialIcons'
import { FOCUS_POINTS } from '../data/focusPoints'

export const CONTACT_LINKS = [
  { id: 'linkedin', label: 'LinkedIn', href: 'https://www.linkedin.com/in/joris-galland/' },
  { id: 'mail', label: 'E-mail', href: 'mailto:joris.galland@outlook.fr' },
]

// Données du parcours. L'ordre des étapes doit suivre les points focus-1…5 du modèle 3D
// (chaque étape correspond à un sticker sur la tête).
interface ResumeGroup {
  heading?: string
  sub?: string
  link?: string
  items?: string[]
  links?: { id: string; label: string; href: string }[]
}
interface ResumeEntry {
  period: string
  place: string
  role?: string
  logo?: { src: string; alt: string }
  points?: string[]
  groups?: ResumeGroup[]
}
const RESUME: Record<'fr', { title: string; entries: ResumeEntry[] }> = {
  fr: {
    title: 'Parcours',
    entries: [
      {
        period: '2023 – 2025',
        place: 'Intermarché · Issy-les-Moulineaux',
        role: 'Hôte de caisse (job étudiant) + stage community manager',
        points: [
          'Stage community manager de février à avril 2025 : posts Instagram et supports print pour le magasin',
          'Campagne marketing sur une sélection de 5 000 produits',
          'Plus de 2 ans en job étudiant le week-end : accueil client, encaissements, gestion des pics d’affluence',
        ],
      },
      {
        period: 'En cours',
        place: 'ESD · École Supérieure du Digital, Paris',
        role: 'Bachelor Chef de projet digital, en alternance',
        points: ['Stratégie digitale · social media · SEO / SEA · design graphique · gestion de projet web'],
      },
      {
        period: 'Février – septembre 2025',
        place: 'Idooall',
        role: 'Auto-entrepreneur en design graphique',
        points: [
          'Créations visuelles sur mesure pour des fast-foods, pensées pour les réseaux sociaux',
          'Conseil et gestion des réseaux sociaux',
        ],
      },
      {
        period: 'Avril – juillet 2026',
        place: 'Wedooall · Espagne',
        role: 'Stage',
        points: [
          'Automatisation IA · e-commerce · graphisme · marketing',
          'Branding, recherche produit, SEO, publicités Meta / Google Ads et vidéos promotionnelles',
        ],
      },
      {
        period: 'Depuis septembre 2026',
        place: 'Sainleau · Bonneuil-sur-Marne',
        role: 'Alternance communication & marketing',
        points: [
          'Fournisseur B2B en hygiène, entretien et équipement pour les établissements médico-sociaux',
          'Page LinkedIn de l’entreprise : ligne éditoriale, rédaction et visuels',
          'Gestion du site e-commerce sur PrestaShop',
          'Création de logiciels sur mesure pour automatiser certaines tâches de l’entreprise',
          'Automatisation des tâches avec Claude pour produire plus vite et mieux',
        ],
        groups: [{ heading: 'Travaillons ensemble', links: CONTACT_LINKS }],
      },
    ],
  },
}

const POINT_ORDER = FOCUS_POINTS

const EASE = [0.22, 1, 0.36, 1]
const containerV = {
  hidden: {},
  show: { transition: { staggerChildren: 0.09, delayChildren: 0.04 } },
}
const itemV = {
  hidden: { opacity: 0, y: 26 },
  show: { opacity: 1, y: 0, transition: { duration: 0.75, ease: EASE } },
}

function Group({ group }: { group: ResumeGroup }) {
  const heading = group.link ? (
    <a className="about-link" href={group.link} target="_blank" rel="noopener noreferrer">
      {group.heading}
    </a>
  ) : (
    <span>{group.heading}</span>
  )

  return (
    <motion.div className="tl-group" variants={itemV}>
      <div className="tl-group-head">
        {heading}
        {group.sub && <span className="tl-group-sub">{group.sub}</span>}
      </div>
      {group.items && (
        <ul className="tl-points">
          {group.items.map((it, i) => (
            <li key={i}>{it}</li>
          ))}
        </ul>
      )}
      {group.links && (
        <div className="tl-logos">
          {group.links.map((l) => {
            const Icon = SOCIAL_ICONS[l.id as keyof typeof SOCIAL_ICONS]
            const external = !l.href.startsWith('mailto:')
            return (
              <a
                key={l.id}
                className="tl-logo"
                href={l.href}
                target={external ? '_blank' : undefined}
                rel={external ? 'noopener noreferrer' : undefined}
                aria-label={l.label}
                title={l.label}
              >
                <Icon />
              </a>
            )
          })}
        </div>
      )}
    </motion.div>
  )
}

function Entry({ entry, index }: { entry: ResumeEntry; index: number }) {
  return (
    <motion.div
      className="tl-entry"
      data-point={POINT_ORDER[index]}
      variants={containerV}
      initial="hidden"
      whileInView="show"
      viewport={{ once: true, margin: '-12% 0px -12% 0px' }}
    >
      <motion.span className="tl-dot" variants={itemV} aria-hidden="true" />
      <div className="tl-body">
        <motion.div className="tl-period" variants={itemV}>
          {entry.period}
        </motion.div>
        <motion.div className="tl-head" variants={itemV}>
          {entry.logo && (
            <span className="tl-logo-chip">
              <img src={entry.logo.src} alt={entry.logo.alt} loading="lazy" />
            </span>
          )}
          <h3 className="tl-place">{entry.place}</h3>
        </motion.div>
        {entry.role && (
          <motion.div className="tl-role" variants={itemV}>
            {entry.role}
          </motion.div>
        )}
        {entry.points && (
          <motion.ul className="tl-points" variants={itemV}>
            {entry.points.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </motion.ul>
        )}
        {entry.groups && entry.groups.map((g, i) => <Group key={i} group={g} />)}
      </div>
    </motion.div>
  )
}

export default function Resume({ lang }: { lang: 'fr' }) {
  const data = RESUME[lang]
  return (
    <section className="resume" lang={lang}>
      <motion.h2
        className="resume-title"
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: '-10% 0px' }}
        transition={{ duration: 0.7, ease: EASE }}
      >
        {data.title}
      </motion.h2>
      <div className="timeline">
        {data.entries.map((e, i) => (
          <Entry key={i} entry={e} index={i} />
        ))}
      </div>
    </section>
  )
}
