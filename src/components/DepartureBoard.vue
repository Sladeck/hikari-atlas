<script setup>
// The atlas as a station departure board (発車標), grouped by subject: one row per subject, with a
// line badge in its own colour and its name, and under it the subject's chapters as stops on a line
// (路線図), each with its headline record. The subject row opens its first chapter, a stop opens its
// own. In preview mode (the front page), pointing at a stop selects that chapter and the stage
// follows; pointing at a subject row selects its first chapter unless one of its chapters is already
// showing. Every subject's stops stay open, so the rows never move under the pointer.
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { lang, t, subjects } from '../i18n.js'

const props = defineProps({
  selected: { type: Number, default: -1 },        // the chosen chapter, as an index in SECTIONS
  compact: { type: Boolean, default: false },     // the header's index menu: rows only
  dwell: { type: Number, default: 0 },            // seconds until the board moves on by itself (0 = still)
  tick: { type: Number, default: 0 },             // the stage's scene: the dwell line restarts with each one
  preview: { type: Boolean, default: false },     // rows preview a scene before opening (the live stage)
})
const emit = defineEmits(['select'])

const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
const hover = window.matchMedia('(hover: hover)').matches
const clock = ref('')
let tick = 0

function now() { clock.value = new Date().toLocaleTimeString('en-GB', { timeZone: 'Asia/Tokyo', hour: '2-digit', minute: '2-digit' }) + ' JST' }
onMounted(() => { if (!props.compact) { now(); tick = setInterval(now, 15000) } })      // Japan time, like every board in Japan
onBeforeUnmount(() => clearInterval(tick))

const has = (g, i) => i >= g.start && i < g.start + g.chapters.length
const subjectTarget = (g) => (has(g, props.selected) ? props.selected : g.start)
function point(e, i) { if (hover && e.pointerType === 'mouse' && props.preview) emit('select', i) }
// keyboard focus follows along; a click or tap also focuses the link, and that one only opens it
let pressing = false
function focused(i) { if (!pressing && props.preview) emit('select', i) }
function press(v) { pressing = v }
</script>

<template>
  <nav class="board" :class="{ compact, ja: lang === 'ja' }" :aria-label="compact ? t('allChapters') : t('chapters')">
    <div v-if="!compact" class="board-head" aria-hidden="true">
      <span></span>
      <span>{{ t('heads')[1] }}</span>
      <span>{{ t('heads')[2] }}</span>
      <span class="clock mono">{{ clock }}</span>
    </div>
    <ol class="rows">
      <li v-for="g in subjects" :key="g.id" class="subject" :class="{ on: has(g, selected) }" :style="{ '--lc': g.accent }">
        <router-link :to="`/${g.chapters[0].id}`" class="row"
                     @pointerenter="point($event, subjectTarget(g))" @pointerdown="press(true)" @pointercancel="press(false)"
                     @focus="focused(subjectTarget(g))" @click="press(false)">
          <span class="badge mono" aria-hidden="true">{{ g.code }}</span>
          <span class="dest"><span v-if="lang !== 'ja'" class="emblem" lang="ja" aria-hidden="true">{{ g.kanji }}</span>{{ g.name }}</span>
          <svg class="go" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m0 0l-6-6m6 6l-6 6" /></svg>
        </router-link>
        <ol class="stops" :aria-label="t('stops', g.name)">
          <li v-for="(c, j) in g.chapters" :key="c.id" :style="{ '--sc': c.accent }">
            <router-link :to="`/${c.id}`" class="stop" :class="{ on: g.start + j === selected }"
                         @pointerenter="point($event, g.start + j)" @pointerdown="press(true)" @pointercancel="press(false)"
                         @focus="focused(g.start + j)" @click="press(false)">
              <span class="dot" aria-hidden="true"></span>
              <span class="st">{{ c.title }}</span>
              <span class="st-rec mono">{{ c.record }}</span>
              <span v-if="dwell && g.start + j === selected && !reduce" :key="`dwell-${tick}`" class="dwell"
                    :style="{ animationDuration: dwell + 's' }" aria-hidden="true"></span>
            </router-link>
          </li>
        </ol>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
/* the board sizes itself to its own width (front page column or header panel), not the window's */
.board { container-type: inline-size; overflow-x: clip; --row: 52px; --stop: 36px; --badge: 46px; --pad: 14px; --gap: 16px; }
.row { --cols: var(--badge) minmax(0, 1fr) 18px; }
.board-head { position: relative; display: grid; grid-template-columns: var(--badge) minmax(0, 1fr) auto; column-gap: var(--gap); align-items: end;
  margin-top: 26px; padding: 0 var(--pad) 10px; border-bottom: 1px solid var(--faint); color: var(--dim); font-size: 12px; letter-spacing: .04em; }
/* the board's own clock, in Japan time, on the line above the column names */
.clock { position: absolute; right: var(--pad); bottom: calc(100% + 6px); font-size: 12px; color: var(--fg); white-space: nowrap; }
.rows, .stops { list-style: none; margin: 0; padding: 0; }
.subject { border-bottom: 1px solid var(--line); padding-bottom: 8px; }

.row { position: relative; display: grid; grid-template-columns: var(--cols); column-gap: var(--gap); align-items: center;
  min-height: var(--row); padding: 0 var(--pad); color: var(--dim); text-decoration: none;
  transition: background-color .35s var(--ease-out), color .35s var(--ease-out); }
.row:hover, .on > .row { color: var(--fg); }
.row:hover { background: color-mix(in srgb, var(--lc) 8%, #000); }
.row:focus-visible, .stop:focus-visible { outline: 2px solid var(--lc); outline-offset: -2px; }

/* the line symbol: an outlined square in the subject's colour, filled when it holds the chosen chapter */
.badge { display: grid; place-items: center; width: 40px; height: 30px; border: 1.5px solid var(--lc); border-radius: 6px;
  color: var(--lc); font-size: 13px; font-weight: 400; letter-spacing: .04em; transition: background-color .35s, color .35s; }
.on > .row .badge { background: var(--lc); color: #000; }
.dest { display: flex; align-items: baseline; gap: 10px; min-width: 0; font-size: 17px; line-height: 1.7; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
/* the subject's kanji beside its English name, as its emblem (the Japanese board shows the name alone) */
.emblem { font-family: var(--mincho); font-weight: 700; font-size: 15px; color: var(--lc); opacity: .8; }
/* in Japanese the destination is the subject's name in Mincho, as on the boards it comes from */
.ja .dest { font-family: var(--mincho); font-weight: 700; font-size: 22px; letter-spacing: .06em; }
.on > .row .dest { color: var(--lc); text-shadow: 0 0 18px color-mix(in srgb, var(--lc) 45%, transparent); }
.go { width: 18px; height: 18px; fill: none; stroke: var(--lc); stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round;
  opacity: 0; transform: translateX(-6px); transition: opacity .3s, transform .4s var(--ease-out); }
.row:hover .go { opacity: 1; transform: none; }

/* the stops: the subject's chapters on a line in its colour, under the destination column */
.stops { position: relative; }
.stops::before { content: ""; position: absolute; left: calc(var(--pad) + var(--badge) + var(--gap) + 5px); width: 2px;
  top: calc(var(--stop) / 2); bottom: calc(var(--stop) / 2); background: color-mix(in srgb, var(--lc) 45%, #000); }
.stop { position: relative; display: grid; grid-template-columns: 12px minmax(0, 1fr) auto; column-gap: 14px; align-items: center;
  min-height: var(--stop); padding: 0 var(--pad) 0 calc(var(--pad) + var(--badge) + var(--gap));
  color: var(--dim); text-decoration: none; font-size: 15px; transition: color .3s, background-color .35s var(--ease-out); }
.dot { position: relative; width: 12px; height: 12px; border: 2px solid var(--lc); border-radius: 50%; background: #000;
  transition: background-color .3s, box-shadow .3s; }
.st { min-width: 0; padding-block: 6px; line-height: 1.3; text-wrap: balance; }   /* a long title takes two lines, not an ellipsis */
.ja .st { font-family: var(--mincho); font-weight: 500; font-size: 16px; }
.st-rec { font-size: 12px; color: var(--dim); white-space: nowrap; }
.stop:hover { color: var(--fg); background: color-mix(in srgb, var(--lc) 8%, #000); }
.stop.on, .stop.router-link-active { color: var(--fg); }
.stop.on .dot { background: var(--lc); box-shadow: 0 0 12px color-mix(in srgb, var(--lc) 70%, transparent); }
.stop.on .st { color: var(--sc); }
/* how long until the board moves on by itself */
.dwell { position: absolute; left: calc(var(--pad) + var(--badge) + var(--gap)); right: var(--pad); bottom: 2px; height: 1px;
  background: var(--lc); transform-origin: left; animation: dwell linear both; opacity: .8; }
@keyframes dwell { from { transform: scaleX(0); } to { transform: scaleX(1); } }

.compact { --row: 50px; --pad: 12px; }
@container (max-width: 400px) { .board { --gap: 12px; --pad: 10px; --badge: 42px; } }
@media (hover: none), (any-pointer: coarse), (max-width: 860px) { .board { --stop: 44px; } }   /* a finger's size */
@media (prefers-reduced-motion: reduce) { .dwell { display: none; } }
</style>
