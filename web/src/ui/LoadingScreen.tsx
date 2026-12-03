import { useEffect } from 'react'
import { useStore } from '../store'

// Fin du chargement. L'écran lui-même est dans index.html (visible avant même le JavaScript) et n'utilise que
// des transformations CSS : il reste fluide pendant que le navigateur prépare la 3D.
// Quand la scène est prête et fluide (store.entered), la ligne verte se termine, puis le nom se coupe en deux.
const SAFETY_MS = 25000 // ouvre quand même si la 3D ne répond pas

export default function LoadingScreen() {
  const entered = useStore((s) => s.entered)

  useEffect(() => {
    const t = setTimeout(() => useStore.getState().enter(), SAFETY_MS)
    return () => clearTimeout(t)
  }, [])

  useEffect(() => {
    const el = document.getElementById('loader')
    if (!entered || !el) return
    const line = el.querySelector<HTMLElement>('.ld-line')
    if (line) {
      line.style.transform = getComputedStyle(line).transform // repart d'où en est la ligne
      line.style.animation = 'none'
      void line.offsetWidth
      line.style.transition = 'transform 0.45s cubic-bezier(0.65, 0, 0.35, 1)'
      line.style.transform = 'scaleX(1)'
    }
    const t1 = setTimeout(() => {
      el.classList.add('ouvre')
      document.documentElement.classList.add('pret') // lance l'entrée du titre d'accueil
    }, 520)
    const t2 = setTimeout(() => el.remove(), 1900)
    return () => {
      clearTimeout(t1)
      clearTimeout(t2)
    }
  }, [entered])

  return null
}
