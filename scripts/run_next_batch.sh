#!/usr/bin/env bash
# GPU 批量补强（可断点续跑：已存在的输出自动跳过）。前置：prep_sam.sh + 7B 已下。
# 用法（GPU 模式，项目根）：bash scripts/run_next_batch.sh
set -e
cd "$(dirname "$0")/.."
M3=qwen2.5-vl-3b
M7=qwen2.5-vl-7b

ev() {  # ev <out> <model> <probes> [grounding]
  local out="$1" model="$2" probes="$3" g="${4:-none}"
  if [ -f "$out" ]; then echo "[skip] $out 已存在"; return; fi
  if [ "$g" = "none" ]; then
    python -m src.eval.run_eval --model "$model" --probes "$probes" --out "$out"
  else
    python -m src.eval.run_eval --model "$model" --grounding "$g" --probes "$probes" --out "$out"
  fi
}

echo "===== 1) PlantSeg val 轮廓/bbox 接地 ====="
ev outputs/eval_ps_contour.jsonl       $M3 outputs/probes_plantseg.jsonl contour
ev outputs/eval_ps_bbox.jsonl          $M3 outputs/probes_plantseg.jsonl bbox
ev outputs/eval_ps_combo_contour.jsonl $M3 outputs/probes_plantseg.jsonl combo_contour

echo "===== 2) SAM2 PlantDoc 掩码 + 接地缓解幻觉 ====="
if [ ! -f data/manifest_plantdoc_sam.jsonl ]; then
  python -m src.seg.run_sam --manifest data/manifest_plantdoc.jsonl --out data/manifest_plantdoc_sam.jsonl
else echo "[skip] SAM 掩码已生成"; fi
if [ ! -f outputs/probes_plantdoc_sam.jsonl ]; then
  python -m src.data.build_probes --manifest data/manifest_plantdoc_sam.jsonl --out outputs/probes_plantdoc_sam.jsonl
else echo "[skip] PlantDoc SAM 探针已生成"; fi
ev outputs/eval_pd_sam_ratio.jsonl $M3 outputs/probes_plantdoc_sam.jsonl ratio_text
ev outputs/eval_pd_sam_combo.jsonl $M3 outputs/probes_plantdoc_sam.jsonl combo_contour

echo "===== 3) 7B 跨模型 ====="
ev outputs/eval_ps_7b_base.jsonl  $M7 outputs/probes_plantseg.jsonl none
ev outputs/eval_ps_7b_combo.jsonl $M7 outputs/probes_plantseg.jsonl combo_contour

echo "===== 4) 扩样本 train 400 ====="
ev outputs/eval_ps_train_base.jsonl  $M3 outputs/probes_ps_train.jsonl none
ev outputs/eval_ps_train_combo.jsonl $M3 outputs/probes_ps_train.jsonl combo_contour

echo "===== 指标汇总 ====="
for f in eval_ps_contour eval_ps_bbox eval_ps_combo_contour eval_pd_sam_ratio eval_pd_sam_combo eval_ps_7b_base eval_ps_7b_combo eval_ps_train_base eval_ps_train_combo; do
  echo "---- $f ----"
  python -m src.eval.metrics --results outputs/$f.jsonl
done
echo "===== 完成，可关机。指标贴 lead ====="