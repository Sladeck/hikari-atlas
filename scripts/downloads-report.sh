#!/bin/sh
# Emails last month's download counts (scripts/downloads.sh) through Resend. In the server's crontab,
# on the 2nd of each month: any hour of the 2nd, in any server timezone, is already past the end of
# the month in UTC (the log's time), so "last month" is always the month that just ended:
#   0 8 2 * *  /path/to/hikari-atlas/scripts/downloads-report.sh >> $HOME/downloads-report.log 2>&1
# Reads RESEND_API_KEY, REPORT_FROM and REPORT_TO from .env.report at the repo root (kept out of git
# and out of the image). REPORT_FROM must be an address on a domain verified in Resend.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
# KEY=value lines, read as text (not run as shell), so REPORT_FROM=Hikari Atlas <stats@...> needs no quotes
RESEND_API_KEY='' REPORT_FROM='' REPORT_TO='' cr=$(printf '\r')
while IFS='=' read -r k v || [ -n "$k" ]; do
  v=${v%"$cr"}; v=${v%"${v##*[! ]}"}                   # a Windows line end, trailing spaces
  case $v in \"*\") v=${v#\"}; v=${v%\"} ;; \'*\') v=${v#\'}; v=${v%\'} ;; esac
  case $k in
    RESEND_API_KEY) RESEND_API_KEY=$v ;;
    REPORT_FROM) REPORT_FROM=$v ;;
    REPORT_TO) REPORT_TO=$v ;;
  esac
done < "$root/.env.report"
: "${RESEND_API_KEY:?missing in .env.report}" "${REPORT_FROM:?missing in .env.report}" "${REPORT_TO:?missing in .env.report}"

report=$(sh "$root/scripts/downloads.sh" last-month)
subject="Hikari Atlas: $(printf '%s\n' "$report" | head -n 1)"

# Every value goes into the JSON as it is, so none may hold a quote or a backslash. The report cannot
# (nginx logs only ids of letters, digits and _); the addresses are checked here.
for v in "$REPORT_FROM" "$REPORT_TO" "$subject" "$report"; do
  case $v in *[\"\\]*) echo "a quote or a backslash in a report value" >&2; exit 1 ;; esac
done
text=$(printf '%s\n' "$report" | awk 'BEGIN { ORS = "" } { if (NR > 1) print "\\n"; print }')

body=$(mktemp); trap 'rm -f "$body"' EXIT
printf '{"from":"%s","to":"%s","subject":"%s","text":"%s"}' "$REPORT_FROM" "$REPORT_TO" "$subject" "$text" > "$body"
# the key reaches curl on stdin, never on its command line. Resend's answer is kept: on a refusal
# (unverified sender, key without sending access) its reason goes to stderr, the cron log above
answer=$(mktemp); trap 'rm -f "$body" "$answer"' EXIT
status=$(printf 'Authorization: Bearer %s\n' "$RESEND_API_KEY" |
  curl -sS --max-time 30 -o "$answer" -w '%{http_code}' https://api.resend.com/emails -H @- \
    -H 'Content-Type: application/json' --data-binary @"$body")
case $status in
  2??) echo "$(date -u +%FT%TZ) sent: $subject" ;;
  *) echo "$(date -u +%FT%TZ) Resend answered $status: $(cat "$answer")" >&2; exit 1 ;;
esac
