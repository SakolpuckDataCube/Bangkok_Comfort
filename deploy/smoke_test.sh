#!/bin/sh
# Usage: sh deploy/smoke_test.sh https://xxxx.awsapprunner.com
set -eu
URL="${1:?give a URL, e.g. https://xxxx.awsapprunner.com}"
URL="${URL%/}"
fail=0
check() {
  body=$(curl -fsS --max-time 20 "$URL$1") || { echo "FAIL $1 (curl)"; fail=1; return; }
  if printf '%s' "$body" | python3 -c 'import sys,json;json.load(sys.stdin)' 2>/dev/null; then
    echo "OK   $1"
  else
    echo "FAIL $1 (not JSON)"; fail=1
  fi
}
check /api/pack
check "/api/routes?hour=14"
if [ "$fail" = 0 ]; then echo "ALL PASS"; else echo "FAILED"; exit 1; fi
