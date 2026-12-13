<script setup>
// The header's index (目次): one button that drops the departure board down under the header,
// so every chapter is one tap away from any page without a bar of ten tabs.
// A disclosure, not a modal: it closes on Escape, a click outside, or any navigation.
import { ref, computed, watch, onBeforeUnmount, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import DepartureBoard from './DepartureBoard.vue'
import Icon from './Icon.vue'
import { lang, t, sections } from '../i18n.js'
import { selected } from '../station.js'

const route = useRoute()
// a chapter page's own chapter; on the front page, the one the stage shows
const here = computed(() => (route.path === '/' ? selected.value : sections.value.findIndex((s) => s.id === route.meta.section?.id)))
const home = computed(() => route.path === '/')
const open = ref(false)
const root = ref(null), button = ref(null)

function close(focus = false) { open.value = false; if (focus) button.value?.focus() }
function key(e) { if (e.key === 'Escape') close(true) }
function outside(e) { if (root.value && !root.value.contains(e.target)) close() }
watch(open, async (v) => {
  if (v) {
    addEventListener('keydown', key); addEventListener('pointerdown', outside)
    await nextTick()
    const r = root.value; (r?.querySelector('.stop.router-link-active') || r?.querySelector('.stop.on') || r?.querySelector('.row'))?.focus({ preventScroll: true })
  } else { removeEventListener('keydown', key); removeEventListener('pointerdown', outside) }
})
watch(() => route.fullPath, () => close())
onBeforeUnmount(() => { removeEventListener('keydown', key); removeEventListener('pointerdown', outside) })
</script>

<template>
  <div ref="root" class="index">
    <button ref="button" type="button" class="index-btn" :aria-expanded="open" aria-controls="index-panel" @click="open = !open">
      <span :class="{ jp: lang === 'ja' }">{{ t('chapters') }}</span>
      <svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>
    </button>
    <Transition name="drop">
      <div v-show="open" id="index-panel" class="panel">
        <DepartureBoard :selected="here" compact />
        <div class="more"><router-link to="/gallery" class="ctl"><Icon name="grid" />{{ t('gallery') }}</router-link></div>
        <!-- the front page has no footer on phones: its lines come with the index -->
        <div v-if="home" class="foot-lines">
          <p>{{ t('foot1')[0] }}<span class="mono">#000000</span>{{ t('foot1')[1] }}</p>
          <p>{{ t('foot2') }}</p>
          <p class="foot-tip">{{ t('foot3')[0] }}<a href="https://ko-fi.com/X6R328MF6B" target="_blank" rel="noopener">{{ t('foot3')[1] }}</a>{{ t('foot3')[2] }}</p>
          <p class="foot-tip">{{ t('by')[0] }}<a href="https://gmmoulin.com" target="_blank" rel="noopener">{{ t('by')[1] }}</a></p>
        </div>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.index-btn { display: inline-flex; align-items: center; gap: 10px; min-height: 44px; padding: 0 14px; background: #000;
  border: 1px solid var(--edge); color: var(--fg); font-size: 14px; cursor: pointer; transition: border-color .25s, color .25s; }
.index-btn:hover, .index-btn[aria-expanded="true"] { border-color: var(--accent); color: var(--accent); }
.jp { font-family: var(--mincho); font-size: 17px; }
.chev { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round;
  transition: transform .35s var(--ease-out); }
[aria-expanded="true"] .chev { transform: rotate(180deg); }
/* the board drops down under the header, flush with the page's right gutter */
.panel { position: absolute; right: var(--gutter); top: calc(100% + 1px); width: min(560px, calc(100vw - 2 * var(--gutter)));
  max-height: calc(100vh - var(--hdr, 72px) - 24px); max-height: calc(100svh - var(--hdr, 72px) - 24px); overflow-y: auto;
  background: #000; border: 1px solid var(--faint); border-top: 0; box-shadow: 0 24px 48px -16px rgba(0, 0, 0, .9); }
.drop-enter-active, .drop-leave-active { transition: opacity .3s var(--ease-out), transform .4s var(--ease-out), clip-path .45s var(--ease-out); }
.drop-enter-from, .drop-leave-to { opacity: 0; transform: translateY(-6px); clip-path: inset(0 0 100% 0); }
@media (max-width: 520px) { .panel { right: 0; width: 100vw; border-inline: 0; } }
.more { padding: 14px var(--gutter); border-top: 1px solid var(--line); }
.more .ctl { width: 100%; min-height: 44px; }
.more .ctl svg { width: 16px; height: 16px; }
.more .router-link-active { border-color: var(--accent); color: var(--accent); }
.foot-lines { display: grid; gap: 10px; padding: 20px var(--gutter) 28px; border-top: 1px solid var(--line); color: var(--dim); font-size: 14px; font-weight: 300; }
.foot-lines p { margin: 0; }
</style>
