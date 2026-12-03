// Niveaux de qualité 3D. Un bon PC garde le rendu complet ; un PC faible perd des effets, pas des images par seconde.
// Niveau de départ deviné d'après la carte graphique, puis ajusté en mesurant la fluidité (QualityMonitor, Scene.tsx).
// Pour tester : ajouter ?q=0 (complet) … ?q=4 (secours) à l'adresse ; le niveau est alors bloqué.
export interface Quality {
  dpr: number // densité de pixels maximale
  dof: number // hauteur du flou de profondeur (0 = désactivé)
  bloom: boolean
  fps?: number // cadence limitée (mode secours) : laisse du temps au défilement de la page
  smaa: boolean // sinon FXAA, moins cher (incompatible avec le flou de profondeur : il l'écrase)
}

export const QUALITY: Quality[] = [
  { dpr: 1.5, dof: 480, bloom: true, smaa: true },
  { dpr: 1, dof: 240, bloom: true, smaa: true },
  { dpr: 1, dof: 0, bloom: false, smaa: false },
  { dpr: 0.7, dof: 0, bloom: false, smaa: false },
  { dpr: 0.4, dof: 0, bloom: false, smaa: false, fps: 12 }, // secours : PC sans carte graphique
]
export const LOWEST = QUALITY.length - 1

const forced = new URLSearchParams(window.location.search).get('q')
export const QUALITY_LOCKED = forced !== null && /^[0-4]$/.test(forced)

function guess(): number {
  if (QUALITY_LOCKED) return Number(forced)
  try {
    const gl = document.createElement('canvas').getContext('webgl2')
    if (!gl) return LOWEST
    const ext = gl.getExtension('WEBGL_debug_renderer_info')
    const gpu = String(gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER))
    gl.getExtension('WEBGL_lose_context')?.loseContext()
    // pas de vraie carte graphique (accélération désactivée, machine virtuelle)
    if (/swiftshader|basic render|llvmpipe|software/i.test(gpu)) return LOWEST
    // puces intégrées des PC portables et de bureau
    if (/intel(?!.*\barc\b)|radeon(\(tm\))? graphics|vega \d+ graphics/i.test(gpu)) return 2
    return 0
  } catch {
    return 1
  }
}

export const INITIAL_QUALITY = guess()

// les styles allègent aussi les flous CSS (voir html[data-q] dans styles.css)
export const applyQualityToPage = (q: number) => document.documentElement.setAttribute('data-q', String(q))
applyQualityToPage(INITIAL_QUALITY)
