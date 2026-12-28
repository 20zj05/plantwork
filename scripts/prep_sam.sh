#!/usr/bin/env bash
# 装 SAM2 + 下权重（无卡模式即可，幂等）。
set -e
cd "$(dirname "$0")/.."
pip install -e ./sam2-main || echo "[warn] SAM2 编译异常，检查 nvcc/CUDA toolkit"
mkdir -p models
[ -f models/sam2.1_hiera_small.pt ] || \
  wget https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt -P models/
python -c "import sam2; print('sam2 import OK')"
echo "SAM2 就绪。可选下 7B：huggingface-cli download Qwen/Qwen2.5-VL-7B-Instruct --local-dir models/Qwen2.5-VL-7B-Instruct"