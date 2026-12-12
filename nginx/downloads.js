// Decides whether a download click is logged (nginx.conf, location = /dl), and with which visitor code.
// The code is the first 16 hex characters of an HMAC of the UTC day and the visitor's network, keyed
// with a secret made at each container start in memory only (nginx/download-secret.sh): the same all
// day, different the next, and the address itself is never stored. A visitor is logged once per
// wallpaper and day (a shared memory list, so a script repeating clicks cannot fill the disk). A
// restart makes a new secret, so a visitor who clicks again after one counts again that day: the
// price of a secret that never touches the disk.
// The network is Cloudflare's CF-Connecting-IP, trusted only while the origin answers Cloudflare alone
// (DEPLOY.md): an IPv4 address, or an IPv6 /64, the block one home or phone gets, so a machine cannot
// make itself new visitors by picking new addresses inside its own /64. Without the header (a local
// test) the connection's own address is used.
const crypto = require('crypto')
const fs = require('fs')
const SECRET = '/dev/shm/hikari-download-secret'

// "2001:db8:a:b:1:2:3:4" or "2001:db8:a:b::1" -> "2001:db8:a:b::/64"; "::ffff:1.2.3.4" -> "1.2.3.4"
function network(address) {
  if (address.includes('.')) return address.slice(address.lastIndexOf(':') + 1)
  if (!address.includes(':')) return address
  const halves = address.split('::')
  const head = halves[0] ? halves[0].split(':') : []
  const tail = halves.length > 1 && halves[1] ? halves[1].split(':') : []
  const groups = head.concat(new Array(Math.max(0, 8 - head.length - tail.length)).fill('0'), tail)
  return groups.slice(0, 4).map((g) => parseInt(g, 16).toString(16)).join(':') + '::/64'
}

// js_set $download_new: "1" to log this request, "" not to; sets $download_visitor for the log line
function count(r) {
  if (r.variables.count_download !== '1') return ''          // the id and method check, in nginx.conf
  let code = '-'                                             // logged and counted as is if the secret is gone
  try {
    const secret = fs.readFileSync(SECRET, 'utf8').trim()
    const address = r.headersIn['CF-Connecting-IP'] || r.remoteAddress
    const day = new Date().toISOString().slice(0, 10)
    code = crypto.createHmac('sha256', secret).update(`${day} ${network(address)}`).digest('hex').slice(0, 16)
    // $arg_f, the value nginx.conf checked and the log writes (r.args would decode it, and turn it
    // into a list when f is given twice)
    if (!ngx.shared.downloads.add(`${day} ${r.variables.arg_f} ${code}`, '1')) return ''
  } catch (e) {
    r.error(`download count without a visitor code: ${e.message}`)
  }
  r.variables.download_visitor = code
  return '1'
}

export default { count, network }
