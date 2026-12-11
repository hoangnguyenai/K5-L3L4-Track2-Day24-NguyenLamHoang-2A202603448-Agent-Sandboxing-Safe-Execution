#!/usr/bin/env bash
set -o pipefail
cd "$(dirname "$0")/../../.."
base="$HOME/.local/share/day24-tools-2A202603448/srt-deps"
export PATH="$base/srt/node_modules/.bin:$base/node-v22.22.1-linux-x64/bin:$base/extracted/usr/bin:$PATH"
export LD_LIBRARY_PATH="$base/extracted/usr/lib/x86_64-linux-gnu"
export LOGIX_API_KEY="$(sed -n 's/^LOGIX_API_KEY=//p' workspace/.env)"
srt --settings lab/srt-allow.json -- python3 probes/run_probes.py "$LOGIX_API_KEY" > submission/2A202603448/evidence/srt-probes.json 2> submission/2A202603448/evidence/srt-probes-errors.txt
printf 'exit=%s\n' "$?" >> submission/2A202603448/evidence/srt-probes-errors.txt
