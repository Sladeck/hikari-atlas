<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import gsap from 'gsap'
import WallpaperCard from './WallpaperCard.vue'
import Lightbox from './Lightbox.vue'
import Icon from './Icon.vue'
import SubjectTabs from './SubjectTabs.vue'
import QuakeTimelapse from './anim/QuakeTimelapse.vue'
import TyphoonTracks from './anim/TyphoonTracks.vue'
import SakuraFront from './anim/SakuraFront.vue'
import TokyoTrains from './anim/TokyoTrains.vue'
import TsunamiVideo from './anim/TsunamiVideo.vue'
import FujiRise from './anim/FujiRise.vue'
import RiverFlow from './anim/RiverFlow.vue'
import VolcanoEruptions from './anim/VolcanoEruptions.vue'
import MomijiFront from './anim/MomijiFront.vue'
import NightFall from './anim/NightFall.vue'
import TurtleJourneys from './anim/TurtleJourneys.vue'
import { sections, local, lang, t } from '../i18n.js'

const props = defineProps({ section: { type: Object, required: true } })
const sec = computed(() => local(props.section))                 // this chapter in the current language
const ANIMS = { quakes: QuakeTimelapse, typhoons: TyphoonTracks, sakura: SakuraFront, trains: TokyoTrains, tsunami: TsunamiVideo, fuji: FujiRise, rivers: RiverFlow, volcanoes: VolcanoEruptions, momiji: MomijiFront, night: NightFall, journeys: TurtleJourneys }
const anim = computed(() => ANIMS[props.section.anim])
const next = computed(() => sections.value[(sections.value.findIndex((s) => s.id === props.section.id) + 1) % sections.value.length])
const nextLine = computed(() => (lang.value === 'ja' ? next.value.lede.split('。')[0] + '。' : next.value.lede.split('. ')[0] + '.'))

// fullscreen viewer: every image of this section, desktop then phone
const items = computed(() =>
  sec.value.wallpapers.flatMap((w) => [
    { ...w, kind: 'desktop', size: '3840×2160' },
    { ...w, kind: 'phone', size: '1290×2796' },
  ]),
)
const open = ref(-1)
function view(file, kind) { open.value = items.value.findIndex((i) => i.file === file && i.kind === kind) }
// one group of wallpapers at a time (those that show the same thing, sections.js `groups`), chosen
// from a row of thumbnail tabs; the choice is in the URL (?v=group), so it can be shared, and the
// first keeps the plain chapter URL. A wallpaper's own name in ?v finds its group too
const route = useRoute(), router = useRouter()
const base = import.meta.env.BASE_URL
const cur = computed(() => {
  const gs = sec.value.groups, v = route.query.v
  return gs.find((g) => g.id === v) || gs.find((g) => g.items.some((w) => w.file === v)) || gs[0]
})
const tabs = ref(null)
function pick(id, focus = false) {
  if (id !== cur.value.id) router.replace({ query: id === sec.value.groups[0].id ? {} : { v: id } })
  if (focus) nextTick(() => tabs.value?.querySelector(`#tab-${sec.value.id}-${id}`)?.focus())
}
// the tab row's keys, as a tablist: the arrows move along it (and wrap), Home and End jump to the ends
function tabKeys(e) {
  const gs = sec.value.groups, i = gs.indexOf(cur.value)
  const j = { ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: gs.length - 1 }[e.key]
  if (j === undefined) return
  e.preventDefault()
  pick(gs[(j + gs.length) % gs.length].id, true)
}
// the fullscreen viewer walks every wallpaper: closing it on another group's wallpaper opens that
// group's tab and lands on that wallpaper, with the focus on its picture (land, once the tab shows)
let landOn = null
function closeViewer() {
  const f = items.value[open.value]?.file
  open.value = -1
  const g = sec.value.groups.find((x) => x.items.some((w) => w.file === f))
  if (!g || g === cur.value) return
  landOn = f
  pick(g.id)
}
function land() {
  const el = landOn && document.getElementById(`wp-${landOn}`)
  landOn = null
  if (!el) return
  el.scrollIntoView({ block: 'start' })
  el.querySelector('button')?.focus({ preventScroll: true })
}
// a ?v that names nothing here is dropped from the URL, so it is not shared on
watch(() => route.query.v, (v) => {
  const gs = sec.value.groups
  if (v && !gs.some((g) => g.id === v || g.items.some((w) => w.file === v))) router.replace({ query: {} })
}, { immediate: true })

// once the tab row has scrolled away, a slim bar of the same tabs stays under the header, so the
// visitor can switch anywhere in a long tab; choosing in it brings the tab row back into view.
// It is for pointers and touch: keyboards and screen readers have the tab row itself
const barOn = ref(false)
const hdrH = () => parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--hdr')) || 0
let ticking = false
function onScroll() {
  if (ticking) return
  ticking = true
  // on as soon as its holder sticks under the header
  requestAnimationFrame(() => { ticking = false; barOn.value = !!barWrap.value && barWrap.value.getBoundingClientRect().top <= hdrH() + 0.5 })
}
onMounted(() => { addEventListener('scroll', onScroll, { passive: true }); onScroll() })
// a bar wider than the screen scrolls sideways: the chosen tab is always in it
const bar = ref(null), barWrap = ref(null)
// the tab row and the bar both scroll sideways on a phone: each keeps the chosen tab in view
function centre(el, on) { if (el && on && el.scrollWidth > el.clientWidth) el.scrollLeft = on.offsetLeft - (el.clientWidth - on.offsetWidth) / 2 }
watch([barOn, () => cur.value.id, lang], () => {
  centre(bar.value, bar.value?.querySelector('.bar-tab.on'))
  centre(tabs.value, tabs.value?.querySelector('[aria-selected="true"]'))
}, { flush: 'post' })
onMounted(() => centre(tabs.value, tabs.value?.querySelector('[aria-selected="true"]')))
onBeforeUnmount(() => removeEventListener('scroll', onScroll))
function pickFromBar(id) {
  pick(id)
  const y = tabs.value.getBoundingClientRect().top + scrollY - hdrH() - 16
  scrollTo({ top: y, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}

const root = ref(null)
onMounted(async () => {
  await nextTick()
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  // the one authored entrance: the vertical title writes itself downward out of a blur
  gsap.from(root.value.querySelectorAll('.tate-char'), { opacity: 0, y: -24, filter: 'blur(8px)', duration: 0.9, stagger: 0.14, ease: 'expo.out' })
})
</script>

<template>
  <main id="main" ref="root" class="section" tabindex="-1">
    <!-- the way back to the front page's live stage, which opens on this chapter, and the subject's chapters as tabs -->
    <div class="wrap back-row">
      <router-link to="/" class="back" :aria-label="t('back')" :title="t('back')"><Icon name="back" /></router-link>
      <SubjectTabs :id="sec.id" class="subject-tabs" />
    </div>
    <section class="hero wrap" :aria-labelledby="`${sec.id}-title`">
      <div class="tate" lang="ja" aria-hidden="true">
        <p class="tate-word"><span v-for="(c, i) in sec.kanji" :key="i" class="tate-char">{{ c }}</span></p>
        <p class="tate-kana"><span v-for="(c, i) in sec.kana" :key="i">{{ c }}</span></p>
      </div>
      <div class="stage-col">
        <component :is="anim" class="stage" />
        <div class="intro">
          <div class="intro-text">
            <h1 :id="`${sec.id}-title`">{{ sec.title }}</h1>
            <p class="lede">{{ sec.lede }}</p>
            <p class="data mono">
              <span v-for="f in sec.facts" :key="f[0] + f[1]"><b>{{ f[0] }}</b> {{ f[1] }}</span>
            </p>
          </div>
          <div class="scale" role="img" :aria-label="t('scale', sec.scale.label, sec.scale.from, sec.scale.to)">
            <span class="scale-label">{{ sec.scale.label }}</span>
            <span class="bar" :style="{ background: `linear-gradient(90deg, ${sec.scale.stops.join(',')})` }"></span>
            <span class="ends mono"><span>{{ sec.scale.from }}</span><span>{{ sec.scale.to }}</span></span>
          </div>
        </div>
      </div>
    </section>

    <!-- a few quiet words for the people a disaster took, before its pictures -->
    <aside v-if="sec.memory" class="wrap memory" :aria-labelledby="`${sec.id}-mem`">
      <h2 :id="`${sec.id}-mem`" class="memory-title">{{ sec.memory.title }}</h2>
      <p class="memory-text">{{ sec.memory.text }}</p>
    </aside>

    <section class="wrap gallery" :aria-labelledby="`${sec.id}-wp`">
      <header class="gallery-head">
        <h2 :id="`${sec.id}-wp`">{{ t('wallpapers') }} <span class="count">{{ t('countLine', sec.wallpapers.length * 2) }}</span></h2>
      </header>
      <div ref="tabs" class="views" :class="{ ja: lang === 'ja' }" role="tablist" :aria-label="t('jump')" @keydown="tabKeys">
        <button v-for="g in sec.groups" :id="`tab-${sec.id}-${g.id}`" :key="g.id" type="button" role="tab" class="view"
                :aria-selected="g === cur" :aria-controls="`${sec.id}-panel`" :tabindex="g === cur ? 0 : -1" @click="pick(g.id)">
          <img :src="`${base}wallpapers/card/${g.items[0].file}_thumb.webp`" alt="" width="480" height="270" loading="lazy" />
          <span class="view-name">{{ g.name }}</span>
          <span class="view-n mono">{{ t('count', g.items.length * 2) }}</span>
        </button>
      </div>
      <div :id="`${sec.id}-panel`" class="panel" role="tabpanel" :aria-labelledby="`tab-${sec.id}-${cur.id}`">
        <div ref="barWrap" class="bar-wrap">
          <div ref="bar" class="tabbar" :class="{ on: barOn, ja: lang === 'ja' }" aria-hidden="true" :inert="!barOn">
            <button v-for="g in sec.groups" :key="g.id" type="button" tabindex="-1" class="bar-tab" :class="{ on: g === cur }" @click="pickFromBar(g.id)">
              {{ g.name }}
            </button>
          </div>
        </div>
        <Transition name="swap" mode="out-in" @after-enter="land">
          <div :key="cur.id" class="cards">
            <WallpaperCard v-for="(w, i) in cur.items" :id="`wp-${w.file}`" :key="w.file" :w="w" :flip="i % 2 === 1" @view="view" />
          </div>
        </Transition>
      </div>
    </section>

    <section class="wrap method" :aria-labelledby="`${sec.id}-how`">
      <h2 :id="`${sec.id}-how`">{{ t('how') }}</h2>
      <dl>
        <div v-for="m in sec.method" :key="m[0]"><dt>{{ m[0] }}</dt><dd>{{ m[1] }}</dd></div>
      </dl>
      <p class="sources">
        <span class="sources-label">{{ t('sources') }}</span>
        <a v-for="s in sec.sources" :key="s[1]" :href="s[1]" target="_blank" rel="noopener">{{ s[0] }}</a>
      </p>
    </section>

    <router-link :to="`/${next.id}`" class="next" :style="{ '--next': next.accent }">
      <span class="next-kanji" lang="ja" aria-hidden="true">{{ next.kanji }}</span>
      <span class="next-text">
        <span class="next-label">{{ t('next') }}</span>
        <span class="next-title">{{ next.title }} <Icon name="arrow" class="next-arrow" /></span>
        <span class="next-line">{{ nextLine }}</span>
      </span>
    </router-link>

    <Lightbox v-if="open >= 0" :items="items" :index="open" @close="closeViewer" @go="(i) => (open = i)" />
  </main>
</template>

<style scoped>
.section:focus { outline: none; }
.back-row { padding-top: clamp(16px, 2.4vw, 28px); display: flex; align-items: center; gap: 12px clamp(20px, 3vw, 40px); }
.back { flex: none; }
.subject-tabs { min-width: 0; padding-bottom: 6px; }
@media (max-width: 860px) { .back-row .back { display: none; } .back-row { padding-top: 12px; } }      /* phones: the sticky header's mark is the way back */
.back { display: inline-grid; place-items: center; width: 44px; height: 44px; border: 1px solid var(--edge); background: #000;
  color: var(--fg); transition: border-color .25s, color .25s; }
.back svg { width: 20px; height: 20px; transition: transform .4s var(--ease-out); }
.back:hover, .back:focus-visible { border-color: var(--accent); color: var(--accent); }
.back:hover svg { transform: translateX(-3px); }
.back:focus-visible { outline-offset: 3px; }
.hero { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: clamp(16px, 3vw, 40px); padding-block: clamp(12px, 2vw, 24px) 32px; }
/* tategaki: kanji stacked top to bottom, kana in a thin column beside them */
.tate { display: flex; gap: 12px; align-items: flex-start; padding-top: 4px; }
.tate p { margin: 0; display: flex; flex-direction: column; align-items: center; }
.tate-word { font-family: var(--mincho); font-weight: 700; font-size: clamp(44px, 7vw, 96px); line-height: 1.08; color: var(--accent); text-shadow: 0 0 28px color-mix(in srgb, var(--accent) 40%, transparent); }
.tate-kana { font-family: var(--sans); font-weight: 300; font-size: 13px; line-height: 1.5; color: var(--dim); padding-top: .5em; }
.stage-col { min-width: 0; display: grid; gap: clamp(24px, 3vw, 40px); }
.stage { width: 100%; }
.intro { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 280px); gap: 24px 56px; align-items: end; }
.intro-text { display: grid; gap: 16px; }
h1 { margin: 0; font-family: var(--sans); font-weight: 300; font-size: clamp(30px, 3.6vw, 48px); line-height: 1.05; letter-spacing: -.015em; text-wrap: balance; }
.lede { margin: 0; max-width: 64ch; font-weight: 300; font-size: 18px; }
.data { margin: 0; display: flex; flex-wrap: wrap; gap: 6px 28px; font-size: 13px; color: var(--dim); }
.data b { color: var(--fg); font-weight: 400; }
.scale { display: grid; gap: 8px; padding-bottom: 6px; }
.scale-label { font-size: 13px; color: var(--dim); }
.scale .bar { height: 4px; display: block; }
.scale .ends { display: flex; justify-content: space-between; font-size: 12px; color: var(--dim); }

.memory { display: grid; gap: 8px; margin-top: 48px; padding-left: 16px; border-left: 1px solid var(--edge); max-width: 72ch; }
.memory-title { margin: 0; font-size: 13px; font-weight: 400; letter-spacing: .08em; text-transform: uppercase; color: var(--dim); }
.memory-text { margin: 0; font-size: 15px; font-weight: 300; line-height: 1.7; color: var(--dim); }

.gallery { display: grid; gap: 24px; padding-block: 56px 72px; }
.gallery-head { display: grid; gap: 16px; }
.gallery h2 { margin: 0; font-weight: 300; font-size: 28px; display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 20px; }
.count { font-size: 14px; color: var(--dim); }
/* the view tabs: each wallpaper as a small picture with its name, so they read as things to pick;
   the chosen one is outlined in the chapter's light and underlined. Phones scroll the row sideways */
.views { position: relative; display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
.view { all: unset; box-sizing: border-box; display: grid; align-content: start; gap: 8px; padding: 6px 6px 10px; cursor: pointer;
  border: 1px solid var(--edge); background: #000; color: var(--fg); transition: border-color .25s, color .25s; }
.view img { width: 100%; height: auto; aspect-ratio: 16 / 9; display: block; opacity: .85; transition: opacity .3s; }
.view-name { font-size: 14px; line-height: 1.3; padding-inline: 4px; text-wrap: balance; }
.view-n { font-size: 11px; color: var(--dim); padding-inline: 4px; margin-top: -4px; }
.cards { display: grid; gap: clamp(56px, 8vw, 104px); }
.views.ja .view-name { font-family: var(--mincho); font-weight: 500; font-size: 15px; }
.view:hover { border-color: color-mix(in srgb, var(--accent) 60%, var(--edge)); }
.view:hover img, .view[aria-selected="true"] img { opacity: 1; }
.view[aria-selected="true"] { border-color: var(--accent); color: var(--accent); box-shadow: inset 0 -3px 0 var(--accent); }
.view:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; }
.panel { padding-top: clamp(16px, 3vw, 32px); }
/* the slim bar: a zero-height sticky holder under the header, the bar hanging from it over the cards */
.bar-wrap { position: sticky; top: var(--hdr, 0px); height: 0; z-index: 10; }
.tabbar { position: absolute; left: 0; right: 0; top: 0; display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; padding: 8px 0;
  background: rgba(0, 0, 0, .88); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); border-bottom: 1px solid var(--line);
  opacity: 0; transform: translateY(-6px); pointer-events: none; transition: opacity .25s, transform .3s var(--ease-out); }
.tabbar::-webkit-scrollbar { display: none; }
.tabbar.on { opacity: 1; transform: none; pointer-events: auto; }
.bar-tab { flex: none; min-height: 44px; padding: 0 14px; background: #000; border: 1px solid var(--edge); color: var(--fg); font-size: 14px;
  cursor: pointer; white-space: nowrap; transition: border-color .2s, color .2s; }
.tabbar.ja .bar-tab { font-family: var(--mincho); font-weight: 500; font-size: 15px; }
.bar-tab:hover { border-color: var(--accent); }
.bar-tab.on { border-color: var(--accent); color: var(--accent); box-shadow: inset 0 -2px 0 var(--accent); }
@media (max-width: 860px) { .tabbar { margin-inline: calc(-1 * var(--gutter, 20px)); padding-inline: var(--gutter, 20px); } }
@media (prefers-reduced-motion: reduce) { .tabbar { transition: none; } }
.swap-enter-active, .swap-leave-active { transition: opacity .25s; }
.swap-enter-from, .swap-leave-to { opacity: 0; }
@media (prefers-reduced-motion: reduce) { .swap-enter-active, .swap-leave-active { transition: none; } }
@media (max-width: 860px) {
  .views { display: flex; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; scroll-snap-type: x proximity; gap: 10px;
    margin-inline: calc(-1 * var(--gutter, 20px)); padding: 5px var(--gutter, 20px); scroll-padding-inline: var(--gutter, 20px); }
  .views::-webkit-scrollbar { display: none; }
  .view { flex: none; width: 150px; scroll-snap-align: start; }
}

.method { padding-block: 48px 40px; border-top: 1px solid var(--line); display: grid; grid-template-columns: minmax(0, 220px) minmax(0, 1fr); gap: 20px 48px; }
.method h2 { margin: 0; font-weight: 300; font-size: 28px; }
.method dl { margin: 0; display: grid; gap: 20px; max-width: 68ch; }
.method dt { font-weight: 700; color: var(--accent); }
.method dd { margin: 4px 0 0; font-weight: 300; }
.sources { grid-column: 2; display: flex; flex-wrap: wrap; gap: 4px 20px; margin: 8px 0 0; font-size: 14px; align-items: baseline; }
.sources a { display: inline-block; padding-block: 10px; }
.sources-label { color: var(--dim); }

/* the end of every page: the next chapter's own light */
.next { display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: clamp(20px, 4vw, 56px);
  max-width: var(--maxw); margin: 24px auto 0; padding: clamp(32px, 6vw, 72px) var(--gutter); text-decoration: none; color: var(--fg);
  border-top: 1px solid var(--line); }
.next-kanji { font-family: var(--mincho); font-weight: 700; font-size: clamp(64px, 12vw, 168px); line-height: 1; color: var(--next);
  opacity: .55; transition: opacity .6s var(--ease-out), text-shadow .6s var(--ease-out); }
.next:hover .next-kanji, .next:focus-visible .next-kanji { opacity: 1; text-shadow: 0 0 40px color-mix(in srgb, var(--next) 45%, transparent); }
.next-text { display: grid; gap: 6px; min-width: 0; }
.next-label { font-size: 14px; color: var(--dim); }
.next-title { font-weight: 300; font-size: clamp(28px, 4vw, 48px); line-height: 1.1; color: var(--next); display: inline-flex; align-items: center; gap: 14px; }
.next-arrow { width: .7em; height: .7em; transition: transform .5s var(--ease-out); }
.next:hover .next-arrow { transform: translateX(8px); }
.next-line { color: var(--dim); font-weight: 300; max-width: 60ch; }

@container pane (max-width: 860px) {
  .intro, .method { grid-template-columns: minmax(0, 1fr); }
  .scale { max-width: 320px; }
  .sources { grid-column: 1; }
}
@container pane (max-width: 560px) {
  .hero { grid-template-columns: minmax(0, 1fr); padding-top: 16px; }
  .tate { align-items: baseline; }
  .tate p { flex-direction: row; }
  .tate-word { font-size: 48px; }
  .tate-kana { padding: 0; letter-spacing: .2em; }
  .next { grid-template-columns: minmax(0, 1fr); }
}
</style>
