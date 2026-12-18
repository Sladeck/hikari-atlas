// The site's two languages. One is shown at a time, chosen with the switch in the rail (or the
// header on phones), remembered per browser, and first guessed from the browser's own language.
// Interface strings live here; chapter text in English is in sections.js, in Japanese in sections.ja.js.
import { ref, watch, computed } from 'vue'
import { SECTIONS, SUBJECTS } from './sections.js'
import { JA } from './sections.ja.js'

const KEY = 'hikari-lang'
function first() {
  try { const v = localStorage.getItem(KEY); if (v === 'en' || v === 'ja') return v } catch { /* storage blocked */ }
  return /^ja\b/i.test(navigator.language || '') ? 'ja' : 'en'
}
export const lang = ref(first())
watch(lang, (v) => {
  try { localStorage.setItem(KEY, v) } catch { /* storage blocked */ }
  document.documentElement.lang = v
}, { immediate: true })

const UI = {
  en: {
    name: 'Hikari Atlas',
    language: 'Language',
    skip: 'Skip to content',
    home: 'Hikari Atlas, front page',
    back: 'Back to the front page',
    homeTitle: 'Hikari Atlas: Japan drawn only with light',
    thesis: 'Japan drawn only with light, from real data. Every chapter ends in free OLED wallpapers.',
    foot1: ['Japan drawn as light on pure black, from public scientific data. Every unlit pixel is exactly ', ', so OLED screens switch it off. Wallpapers are free for non-commercial use, with credit (CC BY-NC 4.0).'],
    foot2: 'Rendered in Python with NumPy, SciPy and Pillow. Animations run on the same data in the browser, with Vue and GSAP.',
    tip: 'Buy me a coffee',
    notFound: { title: 'Nothing lit here', text: 'This address leads nowhere on the atlas. The link may be old or mistyped.', home: 'Back to the front page', chapters: 'Chapters', tab: 'Page not found' },
    by: ['Made by ', 'Moulin Guillaume'],
    foot3: ['Free and without ads, made in my spare time. If you enjoy it, you can ', 'buy me a coffee on Ko-fi', '.'],
    chapters: 'Chapters',
    allChapters: 'All chapters',
    gallery: 'All wallpapers',
    galleryLine: 'Every Hikari Atlas wallpaper on one page, desktop and phone, free for OLED screens.',
    heads: ['Type', 'Destination', 'Record'],
    prevScene: (title) => `Previous: ${title}`,
    nextScene: (title) => `Next: ${title}`,
    pauseTour: 'Pause the slideshow',
    playTour: 'Play the slideshow',
    stops: (subject) => `${subject}: chapters`,
    preview: 'Chapter preview',
    open: (t) => `Open ${t}`,
    count: (n) => `${n} wallpapers`,
    wallpapers: 'Wallpapers',
    countLine: (n) => `${n} PNG · desktop 3840×2160 · phone 1290×2796`,
    jump: 'The wallpapers',
    how: "How it's made",
    sources: 'Sources',
    next: 'Next',
    scale: (label, from, to) => `${label} colour scale from ${from} to ${to}`,
    phone: 'Phone',
    desktop: 'Desktop',
    viewFull: (name, kind) => `View ${name} ${kind} wallpaper fullscreen`,
    alt: (name, kind) => `${name}, ${kind} wallpaper`,
    loadingFull: 'Loading full resolution…',
    failedFull: 'The full-size file did not load; this is the preview.',
    prevImage: 'Previous image',
    nextImage: 'Next image',
    download: 'Download',
    close: 'Close',
    play: 'Play',
    pause: 'Pause',
    playAnim: 'Play animation',
    pauseAnim: 'Pause animation',
    replay: 'Replay',
    replayAnim: 'Replay animation from the start',
    replayFuji: 'Replay the sunrise reveal',
    loadingData: 'Loading data…',
    failedData: 'The animation data could not load. The wallpapers below still work.',
    gathering: 'Gathering light',
    lighting: 'Lighting',
    anim: {
      quakes: ['Animation: earthquakes around Japan appearing year by year from 1973 to 2026', 'M4.5+ · USGS'],
      typhoons: ['Animation: every Northwest Pacific typhoon from 1951 to 2025 drawing its track, season by season', 'JMA best track · bright = below 930 hPa'],
      sakura: ['Animation: the cherry blossom front sweeping from Okinawa in January to Hokkaido in May, 1953 to 2018', 'First bloom · 102 cities · 1953 white → 2018 pink'],
      trains: ['Animation: trains moving along every railway line in central Tokyo, in official line colours', 'Central Tokyo · trains illustrative, not timetable'],
      tsunami: ['Animation: the 2011 Tōhoku tsunami striking the coast of Japan over its first three hours, simulated', 'Simulated · hours after 11 March 2011, 14:46 JST', 'Simulated tsunami striking the coast of Japan'],
      // the video's labels (public/data/tsunami_marks.json); a place shows when the simulated wave reaches it
      tsunamiMarks: { japan: 'Japan', epicentre: 'Epicentre · M9.0', at: (place, m) => `${place} · ${m} min`,
        miyako: 'Miyako', sendai: 'Sendai', fukushima: 'Fukushima Daiichi', tokyo: 'Tokyo Bay', kushiro: 'Kushiro', kochi: 'Kōchi', amami: 'Amami' },
      fuji: ['Animation: Mount Fuji contour lines appearing from the summit downwards like sunrise', 'Red Fuji · contours every 10 m'],
      rivers: ['Animation: every river in Japan flowing from its springs down to the sea', 'Distance from the farthest spring · HydroRIVERS'],
      volcanoes: ['Animation: every confirmed eruption in Japan since 1600, year by year', 'Confirmed eruptions since 1600 · Smithsonian GVP'],
      momiji: ['Animation: the autumn leaf front sweeping from Hokkaido in October to Kyushu in December, 1953 to 2025', 'First red maple · 90 cities · 1953 gold → 2025 crimson'],
      night: ['Animation: nightfall across Japan on the autumn equinox, the lights coming on as the sun sets', 'Nightfall on 23 September 2025 · NASA Black Marble 2016'],
      // the counter: the days since each turtle was tagged, before and after the number
      journeys: ['Animation: 153 loggerhead turtles setting off together, each replaying its own satellite track from the day it was tagged', 'Days since tagging · NOAA NMFS Turtle Tracking', ['Day ', '']],
    },
  },
  ja: {
    name: '光の地図',
    language: '言語',
    skip: '本文へ移動',
    home: '光の地図、トップページ',
    back: 'トップページに戻る',
    homeTitle: '光の地図：光だけで描いた日本',
    thesis: '本物のデータから、光だけで描いた日本。どの章の最後にも、有機EL向けの無料の壁紙があります。',
    foot1: ['公開されている科学データから、日本を純粋な黒の上の光として描いています。光っていないピクセルはすべて正確に ', ' なので、有機ELの画面ではその部分が消灯します。壁紙は、クレジットを表示すれば非営利の目的で自由に使えます（CC BY-NC 4.0）。'],
    foot2: '描画はPythonとNumPy、SciPy、Pillowで。ブラウザのアニメーションも同じデータを、VueとGSAPで動かしています。',
    tip: 'コーヒーで応援',
    notFound: { title: 'ここには何も灯っていません', text: 'このアドレスは光の地図のどこにもつながっていません。リンクが古いか、入力に誤りがあるのかもしれません。', home: 'トップページに戻る', chapters: '章の一覧', tab: 'ページが見つかりません' },
    by: ['制作：', 'Moulin Guillaume'],
    foot3: ['無料・広告なしで、空いた時間に作っています。気に入っていただけたら、', 'Ko-fiでコーヒー一杯分の応援', 'をいただけると嬉しいです。'],
    chapters: '目次',
    allChapters: 'すべての章',
    gallery: 'すべての壁紙',
    galleryLine: '光の地図のすべての壁紙を一つのページに。デスクトップとスマートフォン、有機EL向けに無料で。',
    heads: ['種別', '行先', '記録'],
    prevScene: (title) => `前へ：${title}`,
    nextScene: (title) => `次へ：${title}`,
    pauseTour: 'スライドショーを一時停止',
    playTour: 'スライドショーを再生',
    stops: (subject) => `${subject}の章`,
    preview: '章のプレビュー',
    open: (t) => `${t}を開く`,
    count: (n) => `壁紙 ${n}枚`,
    wallpapers: '壁紙',
    countLine: (n) => `PNG ${n}枚 · デスクトップ 3840×2160 · スマートフォン 1290×2796`,
    jump: '壁紙',
    how: '作り方',
    sources: '出典',
    next: '次の章',
    scale: (label, from, to) => `${label}の色の目盛り、${from}から${to}まで`,
    phone: 'スマートフォン',
    desktop: 'デスクトップ',
    viewFull: (name, kind) => `${name}の${kind}用壁紙を全画面で見る`,
    alt: (name, kind) => `${name}、${kind}用の壁紙`,
    loadingFull: 'フル解像度を読み込み中…',
    failedFull: 'フルサイズのファイルを読み込めませんでした。表示しているのはプレビューです。',
    prevImage: '前の画像',
    nextImage: '次の画像',
    download: 'ダウンロード',
    close: '閉じる',
    play: '再生',
    pause: '一時停止',
    playAnim: 'アニメーションを再生',
    pauseAnim: 'アニメーションを一時停止',
    replay: 'もう一度',
    replayAnim: 'アニメーションを最初から再生',
    replayFuji: '朝焼けの演出をもう一度再生',
    loadingData: 'データを読み込み中…',
    failedData: 'アニメーションのデータを読み込めませんでした。下の壁紙はそのまま使えます。',
    gathering: '光を集めています',
    lighting: '点灯中',
    anim: {
      quakes: ['アニメーション：1973年から2026年まで、日本周辺の地震が1年ずつ現れる', 'M4.5以上 · USGS'],
      typhoons: ['アニメーション：1951年から2025年まで、北西太平洋のすべての台風がシーズンごとに進路を描く', '気象庁ベストトラック · 明るい線は930 hPa未満'],
      sakura: ['アニメーション：1953年から2018年まで、1月の沖縄から5月の北海道へと北上する桜前線', '開花日 · 102都市 · 1953年 白 → 2018年 ピンク'],
      trains: ['アニメーション：都心のすべての鉄道路線を、公式のラインカラーで走る列車', '都心 · 列車の動きはイメージで、時刻表ではありません'],
      tsunami: ['アニメーション：2011年東北地方太平洋沖地震の津波が、最初の3時間で日本の海岸に押し寄せるシミュレーション', 'シミュレーション · 2011年3月11日14時46分からの経過時間', '日本の海岸に押し寄せる津波のシミュレーション'],
      tsunamiMarks: { japan: '日本', epicentre: '震源 · M9.0', at: (place, m) => `${place} · ${m}分後`,
        miyako: '宮古', sendai: '仙台', fukushima: '福島第一', tokyo: '東京湾', kushiro: '釧路', kochi: '高知', amami: '奄美' },
      fuji: ['アニメーション：朝焼けのように、富士山の等高線が山頂から下へ現れる', '赤富士 · 10 mごとの等高線'],
      rivers: ['アニメーション：日本のすべての川が、源流から海へと流れ下る', 'もっとも遠い源流からの距離 · HydroRIVERS'],
      volcanoes: ['アニメーション：1600年以降に日本で確認されたすべての噴火を1年ずつ', '1600年以降に確認された噴火 · Smithsonian GVP'],
      momiji: ['アニメーション：1953年から2025年まで、10月の北海道から12月の九州へと南下する紅葉前線', 'かえでの紅葉日 · 90都市 · 1953年 金 → 2025年 深紅'],
      night: ['アニメーション：秋分の日、日が沈むにつれて灯っていく日本の光', '2025年9月23日の日暮れ · NASAブラックマーブル2016'],
      journeys: ['アニメーション：153匹のアカウミガメがいっせいに旅立ち、それぞれ標識をつけた日からの衛星追跡の道すじをたどる', '標識をつけてからの日数 · NOAA NMFS ウミガメ追跡', ['', '日目']],
    },
  },
}
// the interface string for the current language: t('next'), or t('open', title) for a phrase
export function t(key, ...args) {
  const v = UI[lang.value][key]
  return typeof v === 'function' ? v(...args) : v
}
// the same, outside a component render (the loading screen, the frame loop)
export const ui = (key) => UI[lang.value][key]

// a chapter in the current language: same shape in both, with `name` and `kind` resolved to strings
function inJapanese(s) {
  const j = JA[s.id]
  return {
    ...s, ...j,
    kind: s.kind.jp,
    scene: { ...s.scene, ...j.scene },
    more: (s.more || []).map((m, k) => ({ ...m, ...j.more?.[k] })),
    scale: { ...s.scale, ...j.scale },
    ...grouped(s, s.wallpapers.map((w) => ({ ...w, name: w.jp, note: j.notes[w.file] })), 'jp'),
  }
}
function inEnglish(s) {
  return { ...s, kind: s.kind.en, ...grouped(s, s.wallpapers.map((w) => ({ ...w, name: w.en })), 'en') }
}
// the chapter page's tabs: the chapter's groups (each wallpaper its own, if it has none), and the
// wallpapers in tab order
function grouped(s, wallpapers, key) {
  const by = Object.fromEntries(wallpapers.map((w) => [w.file, w]))
  const groups = (s.groups || s.wallpapers.map((w) => ({ id: w.file, en: w.en, jp: w.jp, files: [w.file] })))
    .map((g) => ({ id: g.id, name: g[key], items: g.files.map((f) => by[f]) }))
  return { groups, wallpapers: groups.flatMap((g) => g.items) }
}
const BOTH = { en: SECTIONS.map(inEnglish), ja: SECTIONS.map(inJapanese) }
export const sections = computed(() => BOTH[lang.value])
export const local = (s) => sections.value.find((x) => x.id === s.id)

// the subjects in the current language, each with its chapters (as `sections` gives them), its light
// and record taken from its first chapter, and `start`, that chapter's index in SECTIONS
export const subjects = computed(() => SUBJECTS.map((g) => {
  const chapters = sections.value.filter((x) => x.subject === g.id)
  return { ...g, name: g.name[lang.value], chapters, accent: chapters[0].accent, record: chapters[0].record,
    start: SECTIONS.findIndex((x) => x.subject === g.id) }
}))
export const subjectOf = (id) => subjects.value.find((g) => g.chapters.some((c) => c.id === id))
