#!/usr/bin/env bash
# 预装镜像版 setup（PyTorch2.5.1 + CUDA12.4 + Python3.12 已就绪）。
# 不重建 conda，直接用预装环境；模型/数据放数据盘。
# 用法：cd 复试项目 && bash scripts/setup_server.sh
# 可覆盖数据盘：DATA_DIR=/root/autodl-tmp bash scripts/setup_server.sh
set -e

echo "==== 0) GPU 信息（无卡模式下无 GPU 属正常）===="
if nvidia-smi >/dev/null 2>&1; then nvidia-smi; else echo "[i] 当前无 GPU（无卡模式）——装环境/下载照常，跑评测时再切 GPU 模式。"; fi

echo "==== 1) 数据盘探测（系统盘小，模型放数据盘）===="
if [ -n "$DATA_DIR" ]; then
  :
elif [ -d /root/autodl-tmp ]; then
  DATA_DIR=/root/autodl-tmp
else
  DATA_DIR="$(pwd)/data_disk"   # 非 autodl：用当前目录下 data_disk，或手动指定 DATA_DIR
fi
mkdir -p "$DATA_DIR/models" "$DATA_DIR/outputs"
echo "DATA_DIR=$DATA_DIR"
# 项目内 models/outputs 软链到数据盘
ln -sfn "$DATA_DIR/models" models
ln -sfn "$DATA_DIR/outputs" outputs
export HF_HOME="$DATA_DIR/hf_cache"
mkdir -p "$HF_HOME"

echo "==== 2) 校验预装 torch（无卡模式 cuda_available=False 正常）===="
python -c "import torch;print('torch',torch.__version__,'cuda_available',torch.cuda.is_available())"

echo "==== 3) 项目依赖（保留预装 torch，不重装）===="
pip install -r requirements.txt
pip install -U "huggingface_hub[cli]"

echo "==== 4) 本地安装 SAM2（nvcc 缺失则扩展编译跳过，多数功能不受影响）===="
pip install -e ./sam2-main || echo "[warn] SAM2 安装异常，检查 nvcc/CUDA toolkit"

echo "==== 5) 下载模型到数据盘 ===="
export HF_ENDPOINT=https://hf-mirror.com
huggingface-cli download Qwen/Qwen2.5-VL-3B-Instruct --local-dir "$DATA_DIR/models/Qwen2.5-VL-3B-Instruct"
wget https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt -P "$DATA_DIR/models/"

echo "==== 完成 ===="
echo "PlantSeg 图像手动从 Zenodo 下到 PlantSeg-main/data/：https://doi.org/10.5281/zenodo.17719108"
echo "PlantDoc 图像上传 PlantDoc-Dataset-master/ 即可（已本地下载）。"
echo "下一步：python src/data/plantdoc_adapter.py"
echo "       python src/data/build_probes.py --manifest data/manifest_plantdoc.jsonl --out outputs/probes_plantdoc.jsonl"
echo "       python src/eval/run_eval.py --model qwen2.5-vl-3b --probes outputs/probes_plantdoc.jsonl"