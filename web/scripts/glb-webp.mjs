// Réencode les textures d'un GLB en WebP (EXT_texture_webp) avec l'encodeur de Chrome headless.
// Géométrie, matériaux et animation restent identiques : seules les images changent.
//
//   node scripts/glb-webp.mjs public/models/me.glb public/models/me.glb
//
// Qualités : stickers 0.86, textures de couleur 0.84, cartes de données (normales, rugosité) 0.92.
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const [, , IN, OUT] = process.argv
const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const Q = { sticker: 0.86, couleur: 0.84, donnees: 0.92 }

const raw = readFileSync(IN)
const jlen = raw.readUInt32LE(12)
const gltf = JSON.parse(raw.subarray(20, 20 + jlen).toString('utf8'))
const bin = raw.subarray(20 + jlen + 8, 20 + jlen + 8 + raw.readUInt32LE(20 + jlen))
const views = gltf.bufferViews.map((bv) => bin.subarray(bv.byteOffset || 0, (bv.byteOffset || 0) + bv.byteLength))

// rôle de chaque image : données (normal / metallicRoughness) ou couleur
const role = {}
const src = (t) => gltf.textures[t].source
for (const m of gltf.materials) {
  const p = m.pbrMetallicRoughness || {}
  if (m.normalTexture) role[src(m.normalTexture.index)] = 'donnees'
  if (p.metallicRoughnessTexture) role[src(p.metallicRoughnessTexture.index)] = 'donnees'
  if (p.baseColorTexture) role[src(p.baseColorTexture.index)] ??= m.name.startsWith('sticker_') ? 'sticker' : 'couleur'
}

const jobs = gltf.images.map((im, i) => ({
  i,
  q: Q[role[i] || 'couleur'],
  url: `data:${im.mimeType};base64,${Buffer.from(views[im.bufferView]).toString('base64')}`,
}))

// code exécuté dans Chrome : renvoie { index: base64 du WebP }
const code = `(async () => {
  const jobs = ${JSON.stringify(jobs)};
  const res = {};
  for (const j of jobs) {
    const blob = await (await fetch(j.url)).blob();
    const bmp = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const c = new OffscreenCanvas(bmp.width, bmp.height);
    c.getContext('2d').drawImage(bmp, 0, 0);
    const out = await c.convertToBlob({ type: 'image/webp', quality: j.q });
    const buf = new Uint8Array(await out.arrayBuffer());
    let s = ''; for (let k = 0; k < buf.length; k += 0x8000) s += String.fromCharCode.apply(null, buf.subarray(k, k + 0x8000));
    res[j.i] = btoa(s);
  }
  return JSON.stringify(res);
})()`

// Chrome headless piloté par le protocole DevTools (attend vraiment la fin de l'encodage)
const PORT = 9333
const profil = mkdtempSync(join(tmpdir(), 'glbwebp-'))
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profil}`, 'about:blank'], { stdio: 'ignore' })
let cible
for (let k = 0; k < 50 && !cible; k++) {
  await new Promise((r) => setTimeout(r, 200))
  try {
    cible = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === 'page')
  } catch {}
}
if (!cible) throw new Error('Chrome headless injoignable')
const ws = new WebSocket(cible.webSocketDebuggerUrl)
await new Promise((r) => ws.addEventListener('open', r, { once: true }))
const reponse = await new Promise((r) => {
  ws.addEventListener('message', (e) => {
    const msg = JSON.parse(e.data)
    if (msg.id === 1) r(msg)
  })
  ws.send(JSON.stringify({ id: 1, method: 'Runtime.evaluate', params: { expression: code, awaitPromise: true, returnByValue: true } }))
})
ws.close()
chrome.kill()
if (reponse.result?.exceptionDetails) throw new Error(JSON.stringify(reponse.result.exceptionDetails).slice(0, 500))
const res = JSON.parse(reponse.result.result.value)

let avant = 0
let apres = 0
gltf.images.forEach((im, i) => {
  const neuf = Buffer.from(res[i], 'base64')
  const ancien = views[im.bufferView]
  avant += ancien.length
  apres += neuf.length
  console.log(`${(im.name || i).toString().padEnd(20)} ${String(ancien.length >> 10).padStart(5)} KB -> ${String(neuf.length >> 10).padStart(5)} KB  (${role[i] || 'couleur'})`)
  views[im.bufferView] = neuf
  im.mimeType = 'image/webp'
})
for (const t of gltf.textures) {
  if (t.source === undefined) continue
  t.extensions = { ...(t.extensions || {}), EXT_texture_webp: { source: t.source } }
  delete t.source
}
for (const k of ['extensionsUsed', 'extensionsRequired']) {
  gltf[k] = gltf[k] || []
  if (!gltf[k].includes('EXT_texture_webp')) gltf[k].push('EXT_texture_webp')
}

// buffer reconstruit, chaque bufferView aligné sur 4 octets
const parts = []
let off = 0
gltf.bufferViews.forEach((bv, k) => {
  const pad = (4 - (off % 4)) % 4
  if (pad) parts.push(Buffer.alloc(pad))
  off += pad
  bv.byteOffset = off
  bv.byteLength = views[k].length
  parts.push(views[k])
  off += views[k].length
})
const tail = (4 - (off % 4)) % 4
if (tail) parts.push(Buffer.alloc(tail))
const body = Buffer.concat(parts)
gltf.buffers[0].byteLength = body.length

let js = Buffer.from(JSON.stringify(gltf), 'utf8')
js = Buffer.concat([js, Buffer.alloc((4 - (js.length % 4)) % 4, 0x20)])
const head = Buffer.alloc(12)
head.writeUInt32LE(0x46546c67, 0)
head.writeUInt32LE(2, 4)
head.writeUInt32LE(12 + 8 + js.length + 8 + body.length, 8)
const chunk = (len, type) => {
  const b = Buffer.alloc(8)
  b.writeUInt32LE(len, 0)
  b.writeUInt32LE(type, 4)
  return b
}
const glb = Buffer.concat([head, chunk(js.length, 0x4e4f534a), js, chunk(body.length, 0x004e4942), body])
writeFileSync(OUT, glb)
console.log(`textures ${avant >> 10} KB -> ${apres >> 10} KB ; GLB ${raw.length >> 10} KB -> ${glb.length >> 10} KB`)
