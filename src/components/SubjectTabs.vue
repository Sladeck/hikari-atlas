<script setup>
// A chapter's subject and its chapters, as tabs drawn like a station line (路線図): one stop per
// chapter, the current one filled. Each stop is a link to its chapter, so every tab has its own URL,
// and is drawn as a bordered button on the line so it reads as something to press.
import { ref, computed, onMounted } from 'vue'
import Icon from './Icon.vue'
import { lang, t, subjectOf } from '../i18n.js'

const props = defineProps({ id: { type: String, required: true } })      // the current chapter
const g = computed(() => subjectOf(props.id))
// a narrow pane scrolls the stops sideways: bring the current one into view
const line = ref(null)
onMounted(() => {
  const el = line.value, on = el?.querySelector('[aria-current]')
  if (el && on && el.scrollWidth > el.clientWidth) el.scrollLeft = on.parentElement.offsetLeft - 8
})
</script>

<template>
  <nav class="tabs" :class="{ ja: lang === 'ja' }" :style="{ '--lc': g.accent }" :aria-label="t('stops', g.name)">
    <p class="subject"><span class="badge mono" aria-hidden="true">{{ g.code }}</span>{{ g.name }}</p>
    <ol ref="line" class="line">
      <li v-for="c in g.chapters" :key="c.id" :style="{ '--sc': c.accent }">
        <router-link :to="`/${c.id}`" class="stop" :aria-current="c.id === id ? 'page' : undefined">
          <span class="dot" aria-hidden="true"></span>
          <span class="label">
            <span class="name">{{ c.title }}</span>
            <span class="n mono">{{ t('count', c.wallpapers.length * 2) }}</span>
          </span>
          <Icon v-if="c.id !== id" name="arrow" class="go" />
        </router-link>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
.tabs { display: flex; align-items: center; gap: 12px clamp(20px, 3vw, 40px); min-width: 0; }
.subject { margin: 0; display: flex; align-items: center; gap: 10px; font-size: 14px; color: var(--dim); white-space: nowrap; }
.badge { display: inline-grid; place-items: center; width: 34px; height: 24px; border: 1.5px solid var(--lc); border-radius: 6px;
  background: var(--lc); color: #000; font-size: 11px; letter-spacing: .04em; }
.ja .subject { font-family: var(--mincho); font-weight: 700; font-size: 16px; letter-spacing: .06em; }
/* the line runs through the dots, from the first stop to the last */
.line { list-style: none; margin: 0; padding: 0; display: flex; position: relative; min-width: 0; }
.line li { position: relative; flex: none; }
/* the line runs behind the buttons, joining them like stations */
.line { gap: 18px; overflow-x: auto; scrollbar-width: none; padding: 5px; margin: -5px; }   /* room for the focus ring */
.line::-webkit-scrollbar { display: none; }
.line li:not(:last-child)::before { content: ""; position: absolute; left: 50%; width: calc(100% + 18px); top: 50%; height: 2px;
  background: color-mix(in srgb, var(--lc) 45%, #000); }
.stop { position: relative; z-index: 1; display: flex; align-items: center; gap: 10px; min-height: 48px; padding: 6px 16px 6px 12px;
  text-decoration: none; color: var(--fg); background: #000; border: 1px solid var(--edge); transition: color .25s, border-color .25s; }
.dot { flex: none; width: 14px; height: 14px; border: 2px solid var(--lc); border-radius: 50%; background: #000;
  transition: background-color .3s, box-shadow .3s; }
.label { display: grid; gap: 1px; }
.name { font-size: 15px; white-space: nowrap; }
.ja .name { font-family: var(--mincho); font-weight: 500; font-size: 16px; }
.n { font-size: 11px; color: var(--dim); white-space: nowrap; }
.go { width: 16px; height: 16px; color: var(--dim); transition: transform .4s var(--ease-out), color .25s; }
.stop:hover { border-color: var(--sc); color: var(--sc); }
.stop:hover .go { transform: translateX(3px); color: var(--sc); }
.stop:hover .dot { box-shadow: 0 0 10px color-mix(in srgb, var(--lc) 60%, transparent); }
.stop[aria-current] { color: var(--sc); border-color: var(--sc); background: color-mix(in srgb, var(--sc) 12%, #000); }
.stop[aria-current] .dot { background: var(--lc); box-shadow: 0 0 12px color-mix(in srgb, var(--lc) 70%, transparent); }
.stop:focus-visible { outline: 2px solid var(--lc); outline-offset: 3px; }

/* a narrow pane: the subject on its own line, the stops under it, scrolling sideways if they must */
@container pane (max-width: 640px) {
  .tabs { flex-direction: column; align-items: stretch; }
  .line { overflow-x: auto; scrollbar-width: none; margin-inline: calc(-1 * var(--gutter)); padding-inline: var(--gutter); }
  .line::-webkit-scrollbar { display: none; }
}
</style>
