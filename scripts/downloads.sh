#!/bin/sh
# Wallpaper downloads counted by nginx (nginx.conf, location = /dl), most downloaded first.
#   scripts/downloads.sh              all time
#   scripts/downloads.sh 2026-12      one month
#   scripts/downloads.sh last-month   the month before this one
# Months are UTC, like the log. Reads logs/downloads.log at the repo root; LOG=<path> reads another.
# Counts only ids that are real wallpapers (a PNG in public/wallpapers/full), each once per visitor and
# UTC day (the visitor code nginx logs, nginx/downloads.js). nginx already logs a visitor once a day,
# so this is a second check, for a log written by an older nginx.conf. What is left out is shown.
set -eu
root=$(dirname "$0")/..
log=${LOG:-"$root/logs/downloads.log"}
ids=$(cd "$root/public/wallpapers/full" && ls -- *.png | sed 's/\.png$//' | tr '\n' ' ')

case "${1:-}" in
  '') month=''; label='all time' ;;
  last-month)
    ym=$(date -u +%Y-%m); y=${ym%-*}; m=${ym#*-}; m=${m#0}
    if [ "$m" -eq 1 ]; then y=$((y - 1)); m=12; else m=$((m - 1)); fi
    month=$(printf '%04d-%02d' "$y" "$m"); label=$month ;;
  [0-9][0-9][0-9][0-9]-[01][0-9]) month=$1; label=$1 ;;
  *) echo "usage: $0 [YYYY-MM | last-month]" >&2; exit 2 ;;
esac
[ -r "$log" ] || { echo "no log at $log" >&2; exit 1; }

echo "Wallpaper downloads, $label (UTC)"
echo
# one line a wallpaper: phone and desktop downloads, and both together
awk -v m="$month" -v ids="$ids" '
  BEGIN { k = split(ids, a, " "); for (i = 1; i <= k; i++) real[a[i]] = 1 }
  !(m == "" || substr($1, 1, length(m)) == m) { next }
  !($2 in real) { other++; next }
  $3 == "-" { nocode++ }
  NF >= 3 && $3 != "-" && seen[$2 SUBSEP substr($1, 1, 10) SUBSEP $3]++ { again++; next }
  {
    w = $2; sub(/_(phone|desktop)$/, "", w)
    if ($2 ~ /_phone$/) p[w]++; else d[w]++
    n[w]++; tp += ($2 ~ /_phone$/); t++
  }
  END {
    printf "%7s %7s %7s  %s\n", "total", "phone", "desktop", "wallpaper"
    s = "sort -k1,1nr -k4"
    for (w in n) printf "%7d %7d %7d  %s\n", n[w], p[w], d[w], w | s
    close(s)
    printf "%7d %7d %7d  all\n", t, tp, t - tp
    if (again || other || nocode) print ""
    if (again) printf "%d repeat clicks left out: same visitor, wallpaper and day\n", again
    if (other) printf "%d other requests left out: not a wallpaper id\n", other
    if (nocode) printf "%d clicks had no visitor code, so each counted: see the container log\n", nocode
  }' "$log"
