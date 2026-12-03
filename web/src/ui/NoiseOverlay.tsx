import { useEffect, useRef } from 'react'

// Grain plein écran (motif repris de Sen). Dessiné une fois par seconde en WebGL simple.
// Avant : mix-blend-mode multiply, qui oblige le navigateur à recomposer toute la page à chaque image.
// Maintenant : transparence normale ; l'alpha et la couleur sont calculés pour donner le même résultat
// qu'un « multiply » à 50 % sur un fond de luminosité uDst (clair partout, sombre dans les projets).
const OPACITY = 0.5

const VERT = `attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }`
const FRAG = `
  precision highp float;
  uniform float uTime;
  uniform float uH;
  uniform float uDst;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
  float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    float a = hash(i);
    float b = hash(i + vec2(1.0, 0.0));
    return mix(a, b, u.x) + (hash(i + vec2(0.0, 1.0)) - a) * u.y * (1.0 - u.x) + (hash(i + vec2(1.0, 1.0)) - b) * u.x * u.y;
  }
  void main() {
    vec2 q = gl_FragCoord.xy / uH;
    float n1 = noise(q * 30.0 + 1000.0 * hash(vec2(uTime * 0.1))) * 0.2;
    float mask = smoothstep(0.005, 0.03, n1);
    float b = clamp(n1 + noise(q * 60.0 + 1000.0 * hash(vec2(uTime * 0.2))) * 0.5, 0.0, 1.0);
    vec3 c = mix(vec3(0.2, 0.4, 0.45), vec3(1.0, 1.4, 1.3), smoothstep(0.1, 0.12, b)) + vec3(mask);
    c = clamp(c * hash(q * 200.0 + 1000.0 * hash(vec2(uTime * 0.3))) * 4.0, 0.0, 1.0);
    vec3 m = 1.0 - ${OPACITY.toFixed(2)} * (1.0 - c); // facteur du multiply
    float lo = min(m.r, min(m.g, m.b));
    gl_FragColor = vec4(uDst * (m - lo), 1.0 - lo); // alpha prémultiplié
  }
`

export default function NoiseOverlay() {
  const ref = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = ref.current
    const gl = canvas?.getContext('webgl', { alpha: true, antialias: false, depth: false, premultipliedAlpha: true })
    if (!canvas || !gl) return
    const prog = gl.createProgram()!
    for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]] as const) {
      const sh = gl.createShader(type)!
      gl.shaderSource(sh, src)
      gl.compileShader(sh)
      gl.attachShader(prog, sh)
    }
    gl.linkProgram(prog)
    gl.useProgram(prog)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
    const loc = gl.getAttribLocation(prog, 'p')
    gl.enableVertexAttribArray(loc)
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0)
    const u = (n: string) => gl.getUniformLocation(prog, n)
    const [uTime, uH, uDst] = [u('uTime'), u('uH'), u('uDst')]

    let dark = false
    const draw = () => {
      if (document.hidden) return
      gl.uniform1f(uTime, (performance.now() / 1000) % 10000)
      gl.uniform1f(uH, window.innerHeight)
      gl.uniform1f(uDst, dark ? 0.08 : 0.88)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    }
    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2)
      canvas.width = Math.round(window.innerWidth * dpr)
      canvas.height = Math.round(window.innerHeight * dpr)
      gl.viewport(0, 0, canvas.width, canvas.height)
      draw()
    }
    resize()
    window.addEventListener('resize', resize)
    const timer = setInterval(draw, 1000)
    // section projets (fond noir) : le grain coloré ne doit pas briller
    const works = document.querySelector('.works')
    const io = new IntersectionObserver(([e]) => {
      dark = e.isIntersecting
      draw()
    }, { rootMargin: '0px 0px -50% 0px' })
    if (works) io.observe(works)
    return () => {
      clearInterval(timer)
      io.disconnect()
      window.removeEventListener('resize', resize)
    }
  }, [])

  return (
    <canvas
      ref={ref}
      aria-hidden="true"
      data-three-noise-overlay
      style={{ position: 'fixed', inset: 0, width: '100%', height: '100%', pointerEvents: 'none', zIndex: 100 }}
    />
  )
}
