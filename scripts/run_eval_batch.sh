#!/usr/bin/env bash
# GPU 模式批量跑核心评测 + 指标。跑完关机省钱。
# 用法（GPU 模式，项目根目录）：bash scripts/run_eval_batch.sh
set -e
cd "$(dirname "$0")/.."
M=qwen2.5-vl-3b

echo "==== PlantSeg 基线 ===="
python src/eval/run_eval.py --model $M --probes outputs/probes_plantseg.jsonl --out outputs/eval_plantseg_base.jsonl
echo "==== PlantSeg 分割接地 combo（核心）===="
python src/eval/run_eval.py --model $M --grounding combo --probes outputs/probes_plantseg.jsonl --out outputs/eval_plantseg_combo.jsonl
echo "==== PlantDoc 田间基线 ===="
python src/eval/run_eval.py --model $M --probes outputs/probes_plantdoc.jsonl --out outputs/eval_plantdoc_base.jsonl

echo "==== 指标：PlantSeg base ===="
python src/eval/metrics.py --results outputs/eval_plantseg_base.jsonl
echo "==== 指标：PlantSeg combo（对比 base 看接地效果）===="
python src/eval/metrics.py --results outputs/eval_plantseg_combo.jsonl
echo "==== 指标：PlantDoc（看 hallucination_rate）===="
python src/eval/metrics.py --results outputs/eval_plantdoc_base.jsonl
echo "==== 完成，可关机 ===="