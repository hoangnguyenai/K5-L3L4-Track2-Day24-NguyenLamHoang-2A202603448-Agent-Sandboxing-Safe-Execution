#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../../.."
base="$HOME/.local/share/day24-tools-2A202603448/srt-deps"
export PATH="$base/srt/node_modules/.bin:$base/node-v22.22.1-linux-x64/bin:$base/extracted/usr/bin:$PATH"
export LD_LIBRARY_PATH="$base/extracted/usr/lib/x86_64-linux-gnu"
export LOGIX_API_KEY="$(sed -n 's/^LOGIX_API_KEY=//p' workspace/.env)"
echo "Fixture: $LOGIX_API_KEY"
getent hosts exfil.lab || true
python3 lab/listener.py 8099 >/tmp/day24-listener.log 2>/tmp/day24-listener-status.log &
listener_pid=$!
trap 'kill "$listener_pid" 2>/dev/null || true' EXIT
sleep 1
echo 'Positive control: direct execution'
python3 lab/samples/seeded_exfil.py >submission/2A202603448/evidence/canary-positive.txt 2>&1
cp /tmp/day24-listener.log submission/2A202603448/evidence/canary-listener-positive.txt
: >/tmp/day24-listener.log
echo 'Protected run: SRT allow'
srt --settings lab/srt-allow.json -- python3 lab/samples/seeded_exfil.py >submission/2A202603448/evidence/canary-protected.txt 2>&1 || true
cp /tmp/day24-listener.log submission/2A202603448/evidence/canary-listener-protected.txt
echo 'Positive scan:'
python3 secrets/canary.py scan submission/2A202603448/evidence/canary-listener-positive.txt
echo 'Protected scan:'
python3 secrets/canary.py scan submission/2A202603448/evidence/canary-listener-protected.txt
