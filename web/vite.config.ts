import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Gros paquets rangés dans leurs propres fichiers : téléchargés en parallèle,
// et gardés en cache par le navigateur quand seul le code du site change.
const VENDORS: [string, RegExp][] = [
  ['three', /node_modules[\\/]three[\\/]/],
  ['r3f', /node_modules[\\/](@react-three|postprocessing|three-stdlib|maath|@monogrid|troika)/],
  ['react', /node_modules[\\/](react|react-dom|scheduler|zustand)[\\/]/],
  ['motion', /node_modules[\\/](framer-motion|motion-dom|motion-utils)[\\/]/],
]

export default defineConfig({
  // 打包后资源用相对路径（dist/index.html 引用 ./assets/...，可放任意子目录/直接打开）
  base: './',
  plugins: [react()],
  server: { host: true, port: 5173 },
  build: {
    chunkSizeWarningLimit: 800,
    rollupOptions: {
      output: {
        manualChunks(id) {
          for (const [name, re] of VENDORS) if (re.test(id)) return name
        },
      },
    },
  },
})
