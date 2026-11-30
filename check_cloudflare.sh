#!/usr/bin/env bash
# Test a Cloudflare Quick Tunnel on Linux x86_64 (including Colab).
set -euo pipefail
tmp=$(mktemp -d)
server=''
tunnel=''
cleanup() {
  if [[ -n "$tunnel" ]]; then kill "$tunnel" 2>/dev/null || true; fi
  if [[ -n "$server" ]]; then kill "$server" 2>/dev/null || true; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
bin=$(command -v cloudflared || true)
if [[ -z "$bin" ]]; then
  bin="$tmp/cloudflared"
  curl -fsSL --retry 2 https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -o "$bin"
  chmod +x "$bin"
fi
mkdir "$tmp/public"
cat /proc/sys/kernel/random/uuid > "$tmp/public/probe"
python3 -u - "$tmp/public" > "$tmp/port" <<'PY' &
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
handler = partial(SimpleHTTPRequestHandler, directory=sys.argv[1])
with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
    print(server.server_port, flush=True)
    server.serve_forever()
PY
server=$!
for _ in {1..50}; do [[ -s "$tmp/port" ]] && break; sleep 0.1; done
origin="http://127.0.0.1:$(cat "$tmp/port")"
curl -fsS "$origin/probe" | cmp - "$tmp/public/probe"
echo "Local HTTP probe passed. Requesting Cloudflare Quick Tunnel..."
"$bin" tunnel --protocol http2 --url "$origin" > "$tmp/tunnel.log" 2>&1 &
tunnel=$!
deadline=$((SECONDS + 120))
while (( SECONDS < deadline )); do
  if ! kill -0 "$tunnel" 2>/dev/null; then break; fi
  url=$(grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' "$tmp/tunnel.log" | head -1 || true)
  if [[ -n "$url" ]] && curl -fsS --max-time 5 "$url/probe" -o "$tmp/result" 2>/dev/null && cmp -s "$tmp/result" "$tmp/public/probe"; then
    echo "PASS: public HTTPS returned this run's probe. Closing tunnel."
    exit 0
  fi
  sleep 2
done
echo "FAIL: Cloudflare public probe did not succeed." >&2
tail -20 "$tmp/tunnel.log" >&2
exit 1
