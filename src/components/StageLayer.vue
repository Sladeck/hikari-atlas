<script setup>
// The live stage, held by the shell beside the rail: on the front page it is the page itself.
// Choosing a board row sends the same cloud of light to that chapter's scene; the arrows, the keys and
// a swipe step through every scene (station.js, STOPS); opening a chapter shows it, and the stage
// waits out of sight (drawing nothing) until the visitor comes back.
// Without WebGL it crossfades between the chapters' stills.
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import gsap from 'gsap'
import Icon from './Icon.vue'
import ParticleStage from './ParticleStage.vue'
import { SECTIONS } from '../sections.js'
import { sections, subjects, t } from '../i18n.js'
import { STOPS, scene, selected, reduce, touched, select, step, move, paused, togglePause, auto, lap, DWELL } from '../station.js'

const route = useRoute()
const base = import.meta.env.BASE_URL
const home = computed(() => route.path === '/')
const shown = home
const s = computed(() => sections.value[selected.value])
// a stop's scene in the current language: the chapter's own, or one of its `more`
function sceneOf(i) {
  const st = STOPS[i], ch = sections.value[st.ci]
  return st.k ? ch.more[st.k - 1] : ch.scene
}
// the tour's control follows the stage at once: the subject, which of its scenes, and where the arrows lead
const g = computed(() => subjects.value.find((x) => x.id === s.value.subject))
const gStops = computed(() => STOPS.flatMap((x, i) => (SECTIONS[x.ci].subject === g.value.id ? [i] : [])))
const n = STOPS.length
const prevT = computed(() => sceneOf((scene.value + n - 1) % n).title)
const nextT = computed(() => sceneOf((scene.value + 1) % n).title)
function arrows(e) {
  if (!home.value || e.repeat || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return
  if (e.target.closest?.('input, textarea, select, [contenteditable], .index')) return   // .index: the header's open menu
  if (e.key === 'ArrowRight') { step(1); e.preventDefault() }
  else if (e.key === 'ArrowLeft') { step(-1); e.preventDefault() }
}
onMounted(() => addEventListener('keydown', arrows))
// phones: the subjects as a row of chips under the stage, so the first screen shows there is more;
// the chosen one slides into view as the tour moves on
const chips = ref(null)
watch(() => g.value.id, async () => {
  const row = chips.value, on = row?.querySelector('[aria-pressed="true"]')
  if (!row || !on || row.scrollWidth <= row.clientWidth) return
  await Promise.resolve()
  row.scrollTo({ left: on.offsetLeft - 16, behavior: reduce ? 'auto' : 'smooth' })
}, { flush: 'post' })
onBeforeUnmount(() => removeEventListener('keydown', arrows))
const scenes = STOPS
const webgl = ref(true)
const armed = ref(shown.value)                        // the stage loads the first time it is needed
watch(shown, (v) => { if (v) armed.value = true })

// the interface wears the light of whatever the stage shows, and the chapter's own once it falls back
function tint(sec) {
  if (sec) gsap.to(document.documentElement, { '--accent': sec.accent, duration: reduce ? 0 : 0.8, ease: 'power2.out' })
}
watch([selected, shown], () => tint(shown.value ? s.value : route.meta.section), { immediate: true })

// the caption trails the stage by its fade. Its elements stay and only their words change, at the
// fade's darkest point: a new element each turn would count as a new, later LCP every 7 s
const cs = ref(scene.value)
const c = computed(() => sections.value[STOPS[cs.value].ci])
const cScene = computed(() => sceneOf(cs.value))
const cap = ref(null)
let capTl
watch(scene, (i) => {
  capTl?.kill()
  if (reduce || !cap.value) { cs.value = i; return }
  capTl = gsap.timeline()
    .to(cap.value, { opacity: 0, filter: 'blur(4px)', duration: 0.3, ease: 'none' })
    .call(() => { cs.value = i })
    .fromTo(cap.value, { y: 10, filter: 'blur(6px)' }, { opacity: 1, y: 0, filter: 'blur(0px)', duration: 0.7, ease: 'expo.out', clearProps: 'filter,transform' }, '+=0.35')
})

function noWebGL() { webgl.value = false; window.hikariLoader?.done() }
// on touch the stage is also swiped through the scenes, sideways; the board's rows open the chapters
let swipe = null
function poke(e) {
  if (!home.value) return
  touched()
  // a swipe starts on the light, not on a control or the chips (which scroll sideways themselves)
  const onControl = e?.target?.closest?.('button, a, .chips')
  swipe = e?.pointerType && e.pointerType !== 'mouse' && !onControl ? { x: e.clientX, y: e.clientY } : null
}
function lift(e) {
  if (!swipe) return
  const dx = e.clientX - swipe.x, dy = e.clientY - swipe.y
  swipe = null
  if (Math.abs(dx) < 40 || Math.abs(dx) < 1.5 * Math.abs(dy)) return
  step(dx < 0 ? 1 : -1)
}
function cancel() { swipe = null }
</script>

<template>
  <section class="layer" :class="{ shown, home }" :inert="!shown" :aria-hidden="!shown" :aria-label="t('preview')"
           :style="{ '--tone': s.accent }" @pointerdown="poke" @pointerup="lift" @pointercancel="cancel" @keydown="poke()">
    <ParticleStage v-if="webgl && armed" :scenes="scenes" :index="scene" :move="move" :active="shown" @unsupported="noWebGL" />
    <template v-else-if="!webgl">
      <Transition name="still">
        <picture :key="s.still" class="still">
          <source media="(max-width: 860px)" :srcset="`${base}wallpapers/feature/${s.still}_p.webp`" />
          <img :src="`${base}wallpapers/feature/${s.still}_d.webp`" alt="" width="2560" height="1440" />
        </picture>
      </Transition>
    </template>
    <!-- wide screens: a line across the top fills while the tour waits for the next scene -->
    <div v-if="auto && !reduce" :key="lap" class="timer" :style="{ '--lc': g.accent, animationDuration: DWELL + 's' }" aria-hidden="true"></div>
    <div class="veil" aria-hidden="true"></div>
    <!-- on phones the words sit under the stage, never on the light; the slot keeps its height between scenes -->
    <div class="cap-slot">
      <div ref="chips" class="chips" role="group" :aria-label="t('chapters')">
        <button v-for="x in subjects" :key="x.id" type="button" class="chip" :style="{ '--lc': x.accent }"
                :aria-pressed="x.id === g.id" @click="x.id !== g.id && select(x.start)">
          <span class="chip-badge mono" aria-hidden="true">{{ x.code }}</span>{{ x.name }}
        </button>
      </div>
      <!-- the tour: back and on through the scenes (and on into the next subject), and a pause -->
      <div class="tour" :style="{ '--lc': g.accent }">
        <button type="button" class="tbtn" :aria-label="t('prevScene', prevT)" :title="t('prevScene', prevT)" @click="step(-1)"><Icon name="prev" /></button>
        <span class="where">
          <span class="pips" aria-hidden="true"><i v-for="i in gStops" :key="i" :class="{ on: i === scene }"></i></span>
          <span class="where-name">{{ g.name }}</span>
          <span class="where-n mono">{{ gStops.indexOf(scene) + 1 }} / {{ gStops.length }}</span>
        </span>
        <button type="button" class="tbtn" :aria-label="t('nextScene', nextT)" :title="t('nextScene', nextT)" @click="step(1)"><Icon name="next" /></button>
        <!-- one label; pressed means paused -->
        <button type="button" class="tbtn" :aria-label="t('pauseTour')" :title="paused ? t('playTour') : t('pauseTour')"
                :aria-pressed="paused" @click="togglePause"><Icon :name="paused ? 'play' : 'pause'" /></button>
      </div>
      <div ref="cap" class="caption" :aria-live="shown ? 'polite' : 'off'">
        <p class="cap-title"><span class="cap-badge mono" aria-hidden="true">{{ c.code }}</span>{{ cScene.title }}</p>
        <p class="cap-line">{{ cScene.line }}</p>
        <p class="cap-act">
          <router-link :to="`/${c.id}`" class="cap-go"><span class="cap-go-t">{{ t('open', c.title) }}</span> <Icon name="arrow" /></router-link>
          <span class="cap-count">{{ t('count', c.wallpapers.length * 2) }}</span>
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* where it sits is the shell's business (App.vue); here only what it shows and how it comes and goes */
.layer { overflow: hidden; background: #000; height: 100vh; height: 100svh; min-height: 520px; touch-action: pan-y;
  transition: opacity .45s var(--ease-out), visibility 0s; }
.layer:not(.shown) { opacity: 0; visibility: hidden; pointer-events: none; transition: opacity .35s ease, visibility 0s linear .35s; }
.still { position: absolute; inset: 0; }
.timer { position: absolute; top: 0; left: 0; right: 0; z-index: 3; height: 2px; pointer-events: none;
  background: var(--lc); transform-origin: left; animation: timer linear both; opacity: .85; }
@keyframes timer { from { transform: scaleX(0); } to { transform: scaleX(1); } }
.still img { width: 100%; height: 100%; object-fit: cover; }
.still-enter-active, .still-leave-active { transition: opacity 1.2s var(--ease-out); }
.still-enter-from, .still-leave-to { opacity: 0; }
/* wide screens: the words at the bottom left, the tour at the bottom right; when the stage is too
   narrow for both on one line, the tour moves up a line rather than squeeze the words */
@media (min-width: 861px) {
  .cap-slot { position: absolute; left: clamp(20px, 3vw, 48px); right: clamp(20px, 3vw, 48px); bottom: clamp(20px, 4vh, 44px);
    display: flex; flex-wrap: wrap-reverse; align-items: flex-end; gap: 18px 40px; }
  .cap-slot .caption { position: static; flex: 1 1 440px; max-width: 760px; }
  .cap-slot .tour { position: static; order: 2; margin-left: auto; }
}
/* a floor of darkness where the words sit, so text never fights the light */
.veil { position: absolute; inset: auto 0 0 0; height: 42%; pointer-events: none;
  background: linear-gradient(to top, rgba(0, 0, 0, .92), rgba(0, 0, 0, .55) 45%, transparent); }
.caption { position: absolute; left: clamp(20px, 3vw, 48px); right: clamp(20px, 3vw, 48px); bottom: clamp(20px, 4vh, 44px);
  display: grid; gap: 10px; max-width: 760px; }
.cap-title { margin: 0; font-weight: 300; font-size: clamp(24px, 2.6vw, 40px); line-height: 1.1; text-wrap: balance; text-shadow: 0 0 20px #000; }
/* the chosen row's line badge, carried onto the stage */
.cap-badge { display: inline-grid; place-items: center; min-width: 2.6em; height: 1.6em; padding: 0 .45em; margin-right: .6em;
  vertical-align: .35em; border-radius: 6px; background: var(--tone); color: #000; font-size: .42em; letter-spacing: .06em; }
.cap-line { margin: 0; font-weight: 300; color: var(--fg); opacity: .78; max-width: 58ch; text-shadow: 0 0 14px #000; }
.cap-act { margin: 4px 0 0; display: flex; align-items: center; flex-wrap: wrap; gap: 8px 22px; }
.cap-go { display: inline-flex; align-items: center; gap: 12px; min-height: 44px; padding: 0 18px; border: 1px solid var(--tone);
  color: var(--tone); text-decoration: none; background: #000; transition: background-color .3s, color .3s; }
.cap-go:hover { background: var(--tone); color: #000; }
.cap-go svg { width: 18px; height: 18px; transition: transform .5s var(--ease-out); }
.cap-go:hover svg { transform: translateX(5px); }
.cap-count { font-size: 14px; color: var(--dim); }

/* the subjects as chips: phones only, since wide screens have the board beside the stage */
.chips { display: none; }
.chip { flex: none; display: inline-flex; align-items: center; gap: 8px; min-height: 44px; padding: 0 14px 0 10px; background: #000;
  border: 1px solid var(--edge); color: var(--dim); font-size: 14px; white-space: nowrap; cursor: pointer; transition: border-color .25s, color .25s, background-color .25s; }
.chip-badge { display: inline-grid; place-items: center; min-width: 30px; height: 22px; padding: 0 4px; border: 1.5px solid var(--lc); border-radius: 5px;
  color: var(--lc); font-size: 11px; letter-spacing: .04em; }
.chip[aria-pressed="true"] { border-color: var(--lc); color: var(--fg); background: color-mix(in srgb, var(--lc) 10%, #000); }
.chip[aria-pressed="true"] .chip-badge { background: var(--lc); color: #000; }
.chip:focus-visible { outline: 2px solid var(--lc); outline-offset: 2px; }

/* the tour control: bottom right on wide screens, a row of its own above the words on phones */
.tour { position: relative; z-index: 2; display: flex; align-items: center; gap: 8px; }
.tbtn { flex: none; display: grid; place-items: center; width: 44px; height: 44px; padding: 0; background: #000; border: 1px solid var(--edge);
  color: var(--fg); cursor: pointer; transition: border-color .2s, color .2s; }
.tbtn:hover { border-color: var(--lc); color: var(--lc); }
.tbtn:focus-visible { outline: 2px solid var(--lc); outline-offset: 3px; }
.tbtn svg { width: 18px; height: 18px; }
.where { display: flex; align-items: center; justify-content: center; gap: 10px; width: 280px; padding: 0 8px; font-size: 13px; color: var(--dim); white-space: nowrap; text-shadow: 0 0 14px #000; }
.pips { display: flex; gap: 6px; }
.pips i { display: block; width: 16px; height: 2px; background: color-mix(in srgb, var(--lc) 35%, #000); transition: width .4s var(--ease-out), background-color .4s; }
.pips i.on { width: 30px; background: var(--lc); }
.where-name { color: var(--fg); }
/* a fixed width, so the arrows stay put while the subject's name changes under them */
.where-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; }

/* ---------- phones: the front page is one screen, no scrolling: the subjects on top, the stage
   filling what is left, the tour and the words at the bottom, in reach of the thumb ---------- */
@media (max-width: 860px) {
  .timer { display: none; }
  /* at least the screen under the header, the stage taking what the rows leave; a screen too short
     for a 160 px stage (a phone on its side) scrolls rather than squash it */
  .layer { height: auto; min-height: calc(100vh - var(--hdr, 69px)); min-height: calc(100svh - var(--hdr, 69px));
    display: grid; grid-template-rows: auto minmax(160px, 1fr) auto auto; grid-template-columns: minmax(0, 1fr); }
  .layer:not(.home) { display: none; }
  .cap-slot { display: contents; }                     /* its chips, tour and words become rows of the screen */
  /* both stills of a crossfade share the one cell */
  .layer :deep(.particle-stage), .still { position: relative; inset: auto; grid-area: 2 / 1; width: 100%; height: 100%; min-height: 0; }
  .veil { display: none; }
  .chips { grid-row: 1; }
  .tour { grid-row: 3; position: static; margin: 0; padding: 8px 16px 12px; }
  .caption { grid-row: 4; padding: 0 20px 18px; }
  .chips { display: flex; gap: 8px; padding: 12px 20px; overflow-x: auto; scrollbar-width: none; touch-action: pan-x; }
  .chips::-webkit-scrollbar { display: none; }
  .where { flex: 1; width: auto; min-width: 0; padding: 0; }
  .where-name { display: none; }                       /* the chips above already name the subject */
  /* every caption takes the same room, so the board under it holds still as the tour moves on:
     the title two lines, the line two */
  .cap-title { min-height: 2.2em; }
  .cap-line { min-height: calc(2 * 1.65em); }
  /* the link on a line of its own and the count under it, so a long chapter name never wraps the row */
  .cap-act { flex-direction: column; align-items: flex-start; gap: 6px; }
  .cap-go { max-width: 100%; white-space: nowrap; }
  .cap-go-t { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
  .caption { grid-template-columns: minmax(0, 1fr); }
  .cap-go svg { flex: none; }
  .caption { position: static; gap: 6px; max-width: none; }
  .cap-line { font-size: 14px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
}
@media (prefers-reduced-motion: reduce) {
  .still-enter-active, .still-leave-active { transition: none; }
}
</style>
