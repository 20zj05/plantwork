#!/usr/bin/env bash
# 在租用的 Linux GPU 实例上执行（SAM2 需编译 CUDA 扩展，原生 Windows 建议 WSL）。
# 国内用 hf-mirror。项目自包含（论文先导）。
set -e
export HF_ENDPOINT=https://hf-mirror.com

pip install -r requirements.txt
mkdir -p models data outputs

# VLM 模型
huggingface-cli download Qwen/Qwen2.5-VL-3B-Instruct --local-dir models/Qwen2.5-VL-3B-Instruct
huggingface-cli download Qwen/Qwen2.5-VL-7B-Instruct --local-dir models/Qwen2.5-VL-7B-Instruct

# SAM2：用已下好的本地仓库安装（需 python>=3.10, torch>=2.5.1, nvcc 匹配 CUDA）
pip install -e ./sam2-main
# 只下 small 一个权重即可（脚本默认下全部 4 个，较大）：
wget https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt -P models/
# 或跑官方全量脚本： bash sam2-main/checkpoints/download_ckpts.sh

echo "==== 数据（公开，见 docs/03）===="
echo "PlantSeg 图像(Zenodo): https://doi.org/10.5281/zenodo.17719108 -> PlantSeg-main/data/"
echo "PlantVillage: https://github.com/spMohanty/PlantVillage-Dataset"
echo "PlantDoc:     https://github.com/ai-agriculture-circuits-and-systems/plant_doc_detection"
echo "流程: plantseg_adapter.py -> build_probes.py -> run_eval.py -> metrics.py"