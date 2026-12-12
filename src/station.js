// What the board and the stage share: what the stage shows, and the board turning over by itself.
// The board lives in the rail on every page; it only turns over while the front page is up.
// The stage plays stops: every chapter's scene, then any more it has (sections.js, `more`), in
// subject order, so the tour plays a subject's scenes one after the other, then moves on to the next
// subject. `move` tells the stage how to get there: the direction (1 forward, -1 back) and whether
// it crosses into another subject.
import { ref, computed } from 'vue'
import { SECTIONS } from './sections.js'

export const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
export const DWELL = 7                                // seconds per scene when the board runs by itself
const REST = 25                                       // seconds the board waits after the visitor's last touch

// ci: the chapter's index in SECTIONS; k: which of its scenes (0 = its own)
export const STOPS = SECTIONS.flatMap((c, ci) => [c.scene, ...(c.more || [])].map((scene, k) => ({ ci, k, file: scene.file, threeD: !!scene.threeD })))
const first = (ci) => STOPS.findIndex((s) => s.ci === ci)

export const scene = ref(0)                           // the stop the stage shows, an index in STOPS
// the chosen chapter; setting it (a chapter page, the board) shows that chapter's first scene
export const selected = computed({
  get: () => STOPS[scene.value].ci,
  set: (ci) => { if (STOPS[scene.value].ci !== ci) scene.value = first(ci) },
})
export const auto = ref(false)                        // the tour is running (and the stage's timer line showing)
export const lap = ref(0)                             // counts each wait for the next scene: the timer line restarts with it
export const paused = ref(reduce)                     // the visitor stopped the tour with the pause button
export const move = ref({ dir: 1, far: false })
let timer = 0, resumeAt = 0, running = false

const subject = (i) => SECTIONS[STOPS[i].ci].subject
function go(i, dir) {
  const n = STOPS.length
  i = (i + n) % n
  if (i === scene.value) return
  move.value = { dir: dir ?? (i > scene.value ? 1 : -1), far: subject(i) !== subject(scene.value) }
  scene.value = i
}
function schedule() {
  clearTimeout(timer)
  auto.value = running && !paused.value && performance.now() >= resumeAt
  if (!running || paused.value) return
  if (auto.value) lap.value++
  timer = setTimeout(() => {
    if (document.visibilityState === 'visible' && performance.now() >= resumeAt) go(scene.value + 1, 1)
    schedule()
  }, Math.max(DWELL * 1000, resumeAt - performance.now()))
}
export function start() { running = true; schedule() }
export function stop() { running = false; auto.value = false; clearTimeout(timer) }
export function touched() { resumeAt = performance.now() + REST * 1000; schedule() }
// the board: a chapter (its first scene, unless the stage already shows one of its scenes)
export function select(ci) { touched(); if (STOPS[scene.value].ci !== ci) go(first(ci)) }
// the stage's arrows and swipes: one scene on, or back, across chapters and subjects
export function step(d) { touched(); go(scene.value + d, d) }
export function togglePause() { paused.value = !paused.value; resumeAt = 0; schedule() }
