<script setup>
// Every wallpaper on one page, pictures only: no title, notes or method on screen, just the tabs.
// Desktop or phone, one at a time (the two shapes do not share a grid), the choice kept in the URL
// (?k=phone) so it can be shared; with none, phones open on phone wallpapers. A picture opens the
// fullscreen viewer, which walks every wallpaper of that kind and holds the download; closing it
// lands on the last wallpaper shown.
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Lightbox from './Lightbox.vue'
import { sections, t } from '../i18n.js'

const route = useRoute(), router = useRouter()
const base = import.meta.env.BASE_URL
const KINDS = ['desktop', 'phone']
// with no choice in the URL, the screen decides, and follows it when it is resized or turned
const narrow = window.matchMedia('(max-width: 860px)')
const isNarrow = ref(narrow.matches)
const follow = (e) => { isNarrow.value = e.matches }
narrow.addEventListener('change', follow)
onBeforeUnmount(() => narrow.removeEventListener('change', follow))
const kind = computed(() => (KINDS.includes(route.query.k) ? route.query.k : isNarrow.value ? 'phone' : 'desktop'))
// a ?k that names nothing is dropped from the URL, so it is not shared on
watch(() => route.query.k, (k) => { if (k !== undefined && !KINDS.includes(k)) router.replace({ query: {} }) }, { immediate: true })
const tabs = ref(null)
function pick(k, focus = false) {
  router.replace({ query: { k } })
  if (focus) nextTick(() => tabs.value?.querySelector(`#gal-${k}`)?.focus())
}
// a tablist's keys: the arrows move to the other tab (and wrap), Home and End jump to the ends
function tabKeys(e) {
  const i = KINDS.indexOf(kind.value)
  const j = { ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: KINDS.length - 1 }[e.key]
  if (j === undefined) return
  e.preventDefault()
  pick(KINDS[(j + KINDS.length) % KINDS.length], true)
}

// every chapter's wallpapers in board order, each with its chapter's light for the focus ring
const items = computed(() => sections.value.flatMap((s) => s.wallpapers.map((w) => ({
  ...w, accent: s.accent, kind: kind.value, size: kind.value === 'desktop' ? '3840×2160' : '1290×2796',
}))))
const open = ref(-1)
// closing the viewer lands on the wallpaper it last showed, with the focus on its picture (after the
// viewer has handed the focus back to the one that opened it)
function closeViewer() {
  const f = items.value[open.value]?.file
  open.value = -1
  nextTick(() => {
    const b = f && document.querySelector(`#gal-${CSS.escape(f)} button`)
    if (!b) return
    b.scrollIntoView({ block: 'nearest' })
    b.focus({ preventScroll: true })
  })
}
</script>

<template>
  <main id="main" class="gallery wrap" tabindex="-1">
    <header class="head">
      <h1 class="visually-hidden">{{ t('gallery') }}</h1>
      <div ref="tabs" class="kinds" role="tablist" :aria-label="t('gallery')" @keydown="tabKeys">
        <button v-for="k in KINDS" :id="`gal-${k}`" :key="k" type="button" role="tab" class="kind"
                :aria-selected="k === kind" aria-controls="gal-grid" :tabindex="k === kind ? 0 : -1" @click="pick(k)">
          {{ t(k) }}
        </button>
      </div>
    </header>
    <div id="gal-grid" role="tabpanel" :aria-labelledby="`gal-${kind}`">
    <ul class="grid" :class="kind">
      <li v-for="(w, i) in items" :id="`gal-${w.file}`" :key="w.file" :style="{ '--tone': w.accent }">
        <button type="button" class="shot" :aria-label="t('viewFull', w.name, t(kind))" :title="w.name" @click="open = i">
          <img v-if="kind === 'desktop'" :src="`${base}wallpapers/card/${w.file}_d640.webp`"
               :srcset="`${base}wallpapers/card/${w.file}_d640.webp 640w, ${base}wallpapers/card/${w.file}_d960.webp 960w`"
               sizes="(max-width: 860px) 100vw, 33vw" :alt="t('alt', w.name, t('desktop'))" width="640" height="360" loading="lazy" />
          <img v-else :src="`${base}wallpapers/card/${w.file}_p258.webp`"
               :srcset="`${base}wallpapers/card/${w.file}_p258.webp 258w, ${base}wallpapers/card/${w.file}_p516.webp 516w`"
               sizes="(max-width: 860px) 33vw, 15vw" :alt="t('alt', w.name, t('phone'))" width="258" height="559" loading="lazy" />
        </button>
      </li>
    </ul>
    </div>
    <Lightbox v-if="open >= 0" :items="items" :index="open" @close="closeViewer" @go="(i) => (open = i)" />
  </main>
</template>

<style scoped>
.gallery { padding-block: clamp(20px, 3vw, 40px) 24px; }
.gallery:focus { outline: none; }
.head { display: flex; margin-bottom: clamp(16px, 2.4vw, 28px); }
.kinds { display: flex; gap: 8px; }
.kind { min-height: 44px; padding: 0 16px; background: #000; border: 1px solid var(--edge); color: var(--fg); font-size: 14px; cursor: pointer;
  transition: border-color .2s, color .2s; }
.kind:hover { border-color: var(--accent); }
.kind[aria-selected="true"] { border-color: var(--accent); color: var(--accent); box-shadow: inset 0 -2px 0 var(--accent); }
.kind:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; }
/* the pictures on the black page, no frames: desktop three or four across, phone six or more */
.grid { list-style: none; margin: 0; padding: 0; display: grid; gap: clamp(10px, 1.4vw, 20px); }
.grid.desktop { grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr)); }
.grid.phone { grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); }
.shot { all: unset; display: block; cursor: zoom-in; }
.shot img { display: block; width: 100%; height: auto; transition: transform .8s var(--ease-out); }
.desktop .shot img { aspect-ratio: 16 / 9; }
.phone .shot img { aspect-ratio: 1290 / 2796; border-radius: 9% / 4.2%; }
.shot:hover img, .shot:focus-visible img { transform: scale(1.03); }
.shot:focus-visible { outline: 2px solid var(--tone); outline-offset: 4px; }
@container pane (max-width: 560px) { .grid.phone { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (prefers-reduced-motion: reduce) { .shot img { transition: none; } }
</style>
