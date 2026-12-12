import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router.js'
import './styles.css'

// No "Save image" on the wallpapers: right-click, Android's long-press menu and dragging one out are
// refused, so a copy goes through the Download buttons, which count it (src/downloads.js). iOS's
// long-press is refused in styles.css. This only stops casual saving; the files stay public.
const wallpaper = (e) => e.target instanceof HTMLImageElement && e.target.src.includes('/wallpapers/')
for (const type of ['contextmenu', 'dragstart']) document.addEventListener(type, (e) => { if (wallpaper(e)) e.preventDefault() })

createApp(App).use(router).mount('#app')
// the front page's particle stage closes the loading screen itself once its data is on the GPU;
// every other page (and the no-WebGL fallback) is ready as soon as the router has rendered
router.isReady().then(() => {
  if (router.currentRoute.value.path !== '/') window.hikariLoader?.done()
})
