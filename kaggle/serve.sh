#!/usr/bin/env bash
# Starts Patram with vLLM on two T4s, in its own Python environment, following the model's launch_vllm.sh.
# The T4 has no bfloat16, so it runs in float16 with the layers split over both cards.
set -euo pipefail
ENV=/kaggle/tmp/vllm; MODEL=/kaggle/tmp/patram
HERE=$(cd "$(dirname "$0")" && pwd)
REV=$(python3 -c "import re;print(re.search(r'REVISION = \"(\w+)\"', open('$HERE/../dihadi/patram.py').read())[1])")
mkdir -p /kaggle/tmp
pip install -q uv
[ -x $ENV/bin/vllm ] || { uv venv -q --python 3.12 $ENV; uv pip install -q --python $ENV/bin/python vllm==0.30.0 einops; }
$ENV/bin/hf download bharatgenai/Patram1.5-7B --revision "$REV" --local-dir $MODEL > /dev/null
SITE=$($ENV/bin/python -c "import importlib.util as u;print(u.find_spec('vllm').submodule_search_locations[0])")
cp $MODEL/vllm_patch/patram15_vllm0.30.0_patched.py "$SITE/model_executor/models/patram15.py"
VLLM_SITE=$SITE $ENV/bin/python $MODEL/vllm_patch/register_arch.py
# The two T4s cannot share memory directly, so results go between them the ordinary way.
unset PYTORCH_CUDA_ALLOC_CONF PYTORCH_ALLOC_CONF; export NCCL_P2P_DISABLE=1
GPUS=$(nvidia-smi -L | wc -l)
exec $ENV/bin/vllm serve $MODEL --served-model-name patram --port 8000 --dtype half --tensor-parallel-size "$GPUS" --disable-custom-all-reduce \
  --max-model-len 11264 --max-num-batched-tokens 4096 --max-num-seqs 8 --gpu-memory-utilization 0.94 --limit-mm-per-prompt '{"image": 1, "video": 0}' \
  --chat-template $MODEL/vllm_patch/chat_template_trained.jinja --trust-remote-code
