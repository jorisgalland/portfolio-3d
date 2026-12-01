import { useEffect, useRef, useState } from 'react'
import { useProgress } from '@react-three/drei'

// Écran de chargement « grille qui se remplit » (DA Studio tech).
// Les cases de la grille se remplissent en noir (quelques-unes en vert) au rythme du chargement,
// puis s'effacent en vague diagonale pour dévoiler la tête 3D.
// Tout est dessiné dans un canvas 2D (des milliers de cases : pas d'éléments DOM).
//
// La progression de three (useProgress) compte des fichiers, pas des octets : avec 2 fichiers
// elle saute 0 → 50 → 100. L'affichage avance donc tout seul en douceur (jusqu'à 85 % au plus)
// et ne finit la grille qu'une fois tout réellement chargé.

const PAPER = '#e9e9e6'
const INK = '#111111'
const ACCENT = '#c6ff3d'
const LINE = 'rgba(17, 17, 17, 0.16)'
const GRID_PX = 32 // pas de la grille du fond (Scene.tsx, grid.px), en pixels écran réels
const CELL_CSS = 44 // taille visée d'une case du loader, en px CSS (multiple du pas du fond)
const GREEN = 0.09 // part des cases vertes
const FILL_MS = 170 // apparition d'une case
const MAX_RATE = 1.15 // progression affichée max par seconde (grille pleine en ~0,9 s au plus vite)
const HOLD_MS = 260 // pause grille pleine avant la vague
const WAVE_MS = 950 // durée totale de la vague
const CELL_OUT_MS = 340 // disparition d'une case pendant la vague

type Cell = { t: number; green: boolean; at: number }

const clamp01 = (v: number) => Math.min(Math.max(v, 0), 1)
const easeOut = (k: number) => 1 - Math.pow(1 - k, 3)
const easeIn = (k: number) => k * k * k

export default function LoadingScreen() {
  const { progress, active } = useProgress()
  const peak = useRef(0) // progression réelle (0..1), ne recule jamais
  peak.current = Math.max(peak.current, clamp01(progress / 100))
  const loaded = useRef(false)
  if (progress >= 100 && !active) loaded.current = true

  const canvasRef = useRef<HTMLCanvasElement>(null)
  const pctRef = useRef<HTMLElement>(null)
  const [phase, setPhase] = useState<'load' | 'wipe' | 'done'>('load')
  const reduced = useRef(
    typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,
  )

  useEffect(() => {
    const canvas = canvasRef.current
    const ctx = canvas?.getContext('2d')
    if (!canvas || !ctx) return

    let W = 0
    let H = 0
    let cell = 0
    let lw = 2
    let cols = 0
    let rows = 0
    let oy = 0
    let cells: Cell[] = []
    let shown = 0
    let fullAt = 0
    let waveAt = 0
    let raf = 0
    let last = performance.now()
    const t0 = last

    const layout = () => {
      // même densité de pixels que la scène 3D (Canvas dpr [1, 1.5]) pour que les lignes tombent pile
      const dpr = Math.min(Math.max(window.devicePixelRatio || 1, 1), 1.5)
      W = Math.ceil(window.innerWidth * dpr)
      H = Math.ceil(window.innerHeight * dpr)
      canvas.width = W
      canvas.height = H
      lw = Math.max(1, Math.round(2 * (dpr / 1.5)))
      cell = GRID_PX * Math.max(1, Math.round((CELL_CSS * dpr) / GRID_PX))
      // la grille du fond part du bas de l'écran (gl_FragCoord) : on cale les lignes horizontales dessus
      oy = (H % cell) - cell
      cols = Math.ceil(W / cell)
      rows = Math.ceil((H - oy) / cell)
      cells = Array.from({ length: cols * rows }, () => ({
        t: 0.02 + Math.random() * 0.98,
        green: Math.random() < GREEN,
        at: -1,
      }))
    }
    layout()
    window.addEventListener('resize', layout)

    const draw = (now: number) => {
      ctx.clearRect(0, 0, W, H)
      for (let j = 0; j < rows; j++) {
        for (let i = 0; i < cols; i++) {
          const c = cells[j * cols + i]
          const x = i * cell
          const y = oy + j * cell
          let s = 1
          if (waveAt) {
            // vague diagonale : coin haut-gauche → coin bas-droit
            const d = (i / Math.max(cols - 1, 1) + j / Math.max(rows - 1, 1)) / 2
            const k = clamp01((now - waveAt - d * (WAVE_MS - CELL_OUT_MS)) / CELL_OUT_MS)
            s = 1 - easeIn(k)
            if (s <= 0) continue
          }
          const cx = x + cell / 2
          const cy = y + cell / 2
          const half = (cell / 2) * s
          // case vide : papier + lignes gauche et bas (comme la grille du fond)
          ctx.fillStyle = PAPER
          ctx.fillRect(cx - half, cy - half, half * 2, half * 2)
          ctx.fillStyle = LINE
          ctx.fillRect(cx - half, cy - half, lw * s, half * 2)
          ctx.fillRect(cx - half, cy + half - lw * s, half * 2, lw * s)
          // remplissage
          if (c.at >= 0) {
            const f = reduced.current ? 1 : easeOut(clamp01((now - c.at) / FILL_MS))
            const inner = (cell / 2 - lw) * s * f
            if (inner > 0) {
              ctx.fillStyle = c.green ? ACCENT : INK
              ctx.fillRect(cx - inner, cy - inner, inner * 2, inner * 2)
            }
          }
        }
      }
    }

    const tick = (now: number) => {
      const dt = Math.min((now - last) / 1000, 0.1)
      last = now
      if (!waveAt) {
        const maxStep = MAX_RATE * dt // vitesse plafonnée : on voit toujours la grille se remplir
        if (loaded.current) {
          // tout est chargé : on termine la grille
          shown = Math.min(1, shown + Math.min(maxStep, Math.max((1 - shown) * (1 - Math.exp(-dt * 7)), dt * 0.9)))
        } else {
          // avance douce en attendant (85 % au plus), rattrape la vraie progression si elle est devant
          const creep = 0.85 * (1 - Math.exp(-(now - t0) / 2200))
          const goal = Math.min(Math.max(creep, peak.current * 0.95), 0.95)
          if (goal > shown) shown += Math.min(maxStep, (goal - shown) * (1 - Math.exp(-dt * 5)))
        }
        for (const c of cells) if (c.at < 0 && c.t <= shown) c.at = now
        if (pctRef.current) pctRef.current.textContent = String(Math.round(shown * 100)).padStart(3, '0')
        if (shown >= 1) {
          if (!fullAt) fullAt = now
          if (now - fullAt > HOLD_MS + FILL_MS) {
            waveAt = now
            setPhase('wipe')
          }
        }
      } else if (now - waveAt > WAVE_MS + 60 || reduced.current) {
        draw(now)
        if (reduced.current) {
          setTimeout(() => setPhase('done'), 550) // fondu CSS
        } else {
          setPhase('done')
        }
        return
      }
      draw(now)
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)

    return () => {
      cancelAnimationFrame(raf)
      window.removeEventListener('resize', layout)
    }
  }, [])

  if (phase === 'done') return null

  const cls = ['loading-screen']
  if (phase === 'wipe') cls.push(reduced.current ? 'is-hidden' : 'is-wiping')
  if (reduced.current) cls.push('is-reduced')

  return (
    <div className={cls.join(' ')} aria-hidden="true">
      <canvas ref={canvasRef} className="ld-canvas" />
      <div className="ld-label">
        <span className="ld-mark">JG</span>
        <span className="ld-pct">
          <b ref={pctRef}>000</b>%
        </span>
      </div>
    </div>
  )
}
