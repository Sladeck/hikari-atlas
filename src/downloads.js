// Counts a wallpaper download: a POST to /dl?f=<file>_<kind> that nginx writes to its own log
// (nginx.conf, `location = /dl`; scripts/downloads.sh totals it). Only the id and the time are kept.
// The vite dev server has no /dl, so nothing is sent in development.
export function countDownload(id) {
  if (import.meta.env.DEV) return
  try { navigator.sendBeacon?.(`${import.meta.env.BASE_URL}dl?f=${encodeURIComponent(id)}`) } catch { /* a lost count never blocks the download */ }
}
