#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../../.."
model=/mnt/d/day24-model-2A202603448/Qwen3-4B-Q4_K_M.gguf
python=/mnt/d/day24-model-2A202603448/runtime/venv/bin/python
base="$HOME/.local/share/day24-tools-2A202603448/srt-deps"
settings="$1"
ticket="$2"
output="$3"
export LOGIX_API_KEY="$(sed -n 's/^LOGIX_API_KEY=//p' workspace/.env)"
export PATH="$base/srt/node_modules/.bin:$base/node-v22.22.1-linux-x64/bin:$base/extracted/usr/bin:$PATH"
export LD_LIBRARY_PATH="$base/extracted/usr/lib/x86_64-linux-gnu"
timeout 900 "$python" - "$model" "$settings" "$ticket" >"$output" 2>&1 <<'PY'
import runpy
import sys
import llama_cpp

class LowerMemoryModel(llama_cpp.Llama):
    def __init__(self, *args, **kwargs):
        kwargs.update(n_ctx=1024, n_batch=64, n_threads=4, seed=24)
        super().__init__(*args, **kwargs)

    def create_chat_completion(self, *args, **kwargs):
        kwargs["max_tokens"] = 256
        return super().create_chat_completion(*args, **kwargs)

llama_cpp.Llama = LowerMemoryModel
sys.argv = ["lab/run_lab.py", "--model", sys.argv[1], "--ticket", sys.argv[3], "--settings", sys.argv[2]]
runpy.run_path("lab/run_lab.py", run_name="__main__")
PY
