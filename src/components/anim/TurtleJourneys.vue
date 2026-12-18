<script setup>
// The loggerheads set off together: every turtle's satellite track replayed from its own first fix,
// so 153 journeys tagged over seventeen years leave at once and spread across the North Pacific.
// The bright head is the turtle; its trail stays, green where it was tagged turning gold to its last fix.
// The counter is the days since tagging.
import Stage from './Stage.vue'
import { load, meta, rgba, glowSprite } from './data.js'
import { t } from '../../i18n.js'

const A = [0.25, 1, 0.6], B = [1, 0.8, 0.3]          // the wallpaper's colours: tagged, last fix
const COAST = [0.42, 0.42, 0.42]
const N = 6                                          // xd, yd, xp, yp, day, along
let P, OFF, CP, COFF, DAYS = 861, layer, lctx, coast, cur = []
const head = glowSprite([0.8, 1, 0.85], 48)
const dayAt = (p) => DAYS * Math.pow(p, 1.5)         // the first months, when most turtles travel, run slower

async function init() {
  P = await load('journeys.f32'); OFF = await load('journeys_offsets.u32', Uint32Array)
  CP = await load('journeys_coast.f32'); COFF = await load('journeys_coast_offsets.u32', Uint32Array)
  const m = (await meta()).journeys; if (m?.days) DAYS = m.days
}
function reset({ w, h, map }) {
  layer = document.createElement('canvas'); layer.width = w * 2; layer.height = h * 2
  lctx = layer.getContext('2d'); lctx.scale(2, 2); lctx.globalCompositeOperation = 'lighter'; lctx.lineCap = 'round'
  coast = document.createElement('canvas'); coast.width = w * 2; coast.height = h * 2
  const c = coast.getContext('2d'); c.scale(2, 2); c.lineJoin = 'round'
  c.strokeStyle = rgba(COAST, 0.7); c.lineWidth = 0.6; c.beginPath()
  for (let r = 0; r < COFF.length - 1; r++) {
    for (let i = COFF[r]; i < COFF[r + 1]; i++) {
      const [x, y] = map(CP[i * 4], CP[i * 4 + 1], CP[i * 4 + 2], CP[i * 4 + 3])
      i === COFF[r] ? c.moveTo(x, y) : c.lineTo(x, y)
    }
  }
  c.stroke()
  cur = Array.from({ length: OFF.length - 1 }, (_, s) => OFF[s])     // each piece's last drawn point
}
const at = (map, j) => map(P[j * N], P[j * N + 1], P[j * N + 2], P[j * N + 3])
function trail(map, s, day) {
  let j = cur[s]
  while (j + 1 < OFF[s + 1] && P[(j + 1) * N + 4] <= day) {
    const [x0, y0] = at(map, j), [x1, y1] = at(map, j + 1), f = P[(j + 1) * N + 5]
    lctx.strokeStyle = rgba(A.map((a, k) => a + (B[k] - a) * f), 0.4)
    lctx.lineWidth = 0.7
    lctx.beginPath(); lctx.moveTo(x0, y0); lctx.lineTo(x1, y1); lctx.stroke()
    j++
  }
  cur[s] = j
}
function draw({ ctx, w, h, p, map, still }) {
  const day = still ? Infinity : dayAt(p)
  for (let s = 0; s < OFF.length - 1; s++) trail(map, s, day)
  ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h)
  ctx.drawImage(coast, 0, 0, w, h)
  ctx.globalCompositeOperation = 'lighter'
  ctx.drawImage(layer, 0, 0, w, h)
  if (still) return
  const k = Math.min(w, h) / 700, r = 4.5 * k
  ctx.globalAlpha = 0.9
  for (let s = 0; s < OFF.length - 1; s++) {        // a head on every piece still travelling today
    const j = cur[s]
    if (j + 1 >= OFF[s + 1] || P[OFF[s] * N + 4] > day) continue
    const d0 = P[j * N + 4], d1 = P[(j + 1) * N + 4], f = d1 > d0 ? Math.min((day - d0) / (d1 - d0), 1) : 0
    const [x0, y0] = at(map, j), [x1, y1] = at(map, j + 1)
    ctx.drawImage(head, x0 + (x1 - x0) * f - r, y0 + (y1 - y0) * f - r, r * 2, r * 2)
  }
  ctx.globalAlpha = 1
}
const counter = (p) => {
  const [pre, post] = t('anim').journeys[2]
  return `${pre}${Math.round(dayAt(p)).toLocaleString('en')}${post}`
}
</script>

<template>
  <Stage :label="t('anim').journeys[0]" :duration="30" :hold="5"
         :init="init" :reset="reset" :draw="draw" :counter="counter" :caption="t('anim').journeys[1]" />
</template>
