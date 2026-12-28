# 分割接地的植物病害 VLM 诊断可靠性研究

> Segmentation-Grounded Reliability of Vision-Language Models for Plant Disease Diagnosis
>
> 评测 VLM 在植物病害诊断中的幻觉与严重度估计可靠性，提出分割证据接地，并揭示**证据源可靠性**这一关键边界条件。毕业论文（叶片病害分类 + SAM 分割）的先导研究。

## 核心发现
1. **分割定量证据校准严重度估计**：病斑面积比例作为文本证据，将 VLM 严重度 MAE 从 27 降至 2–3，跨模型（3B/7B）、跨样本（val/train）稳健。
2. **证据接地是双刃剑**：可靠专家 GT 证据有效；不可靠的自动分割证据（SAM 启发式）在健康叶误检病斑，反而**放大幻觉**（0.16 → 0.44–0.56）。
3. **视觉接地有分类代价**：填充叠加遮挡病害特征致分类下降；轮廓/bbox 部分缓解，bbox 最接近无接地基线。
4. **纯提示策略不能可靠缓解幻觉**（observe-then-answer 反升、CoT 微弱）。

## 关键结果（Qwen2.5-VL，番茄）
### PlantSeg val 接地消融（74 图，官方 GT 掩码）
| 接地模式 | 分类 Acc | 检出 F1 | 严重度 MAE | Pearson |
|---|---|---|---|---|
| 无（base） | 0.541 | 0.853 | 27.43 | 0.261 |
| overlay 填充 | 0.473 | 0.816 | 27.85 | 0.347 |
| contour 轮廓 | 0.500 | 0.887 | 24.93 | 0.370 |
| bbox 框 | 0.514 | 0.853 | 20.88 | 0.345 |
| ratio_text 文本证据 | 0.527 | 0.993 | 3.14 | 0.731 |
| combo_contour | 0.473 | 1.000 | 2.79 | 0.825 |

### 跨模型 / 扩样本
| 设置 | 分类 Acc | 严重度 MAE | Pearson |
|---|---|---|---|
| 7B base | 0.581 | 26.92 | 0.295 |
| 7B combo_contour | 0.460 | 0.03 | 1.000 |
| train400 base | 0.478 | 27.60 | 0.319 |
| train400 combo_contour | 0.423 | 3.45 | 0.716 |

### PlantDoc 田间幻觉率（746 图，63 健康）
| 设置 | 幻觉率 |
|---|---|
| baseline | 0.159 |
| CoT | 0.151 |
| SAM ratio_text（不可靠证据） | 0.444 ↑ |
| SAM combo_contour | 0.556 ↑ |

## 目录结构
```
src/data/        数据适配（PlantSeg 官方掩码 / PlantDoc）+ 探针生成
src/seg/         SAM2 病斑分割
src/eval/        VLM 评测 + 指标（分类/检出/严重度/幻觉）
src/mitigate/    分割接地（overlay/contour/bbox/crop/ratio_text/combo）+ 提示策略 + VCD
configs/         配置
scripts/         环境/拉取/批量评测脚本
docs/            方案/计划/结果/复试材料/备份指南
outputs/         实验结果与探针（*.jsonl）
data/            数据清单（manifest*.jsonl）
```

## 复现
### 环境
```bash
pip install -r requirements.txt        # torch>=2.5.1,<2.6, transformers>=4.49,<5, torchvision==0.20.1
pip install -e ./sam2-main             # SAM2（需先 clone，见下）
```
### 数据与模型（不入库，自行下载）
- PlantSeg 图像：https://doi.org/10.5281/zenodo.17719108 → `plantseg/`
- PlantSeg 标注/代码：https://github.com/tqwei05/PlantSeg → `PlantSeg-main/`
- PlantDoc：https://github.com/pratikkayal/PlantDoc-Dataset → `PlantDoc-Dataset-master/`
- SAM2：https://github.com/facebookresearch/sam2 → `sam2-main/`，权重 `sam2.1_hiera_small.pt`
- Qwen2.5-VL-3B/7B-Instruct（HuggingFace）→ `models/`
### 运行
```bash
python src/data/plantseg_adapter.py --split val --data-root plantseg
python src/data/build_probes.py --out outputs/probes_plantseg.jsonl
python -m src.eval.run_eval --model qwen2.5-vl-3b --probes outputs/probes_plantseg.jsonl --out outputs/eval_base.jsonl
python -m src.eval.run_eval --model qwen2.5-vl-3b --grounding combo_contour --probes outputs/probes_plantseg.jsonl --out outputs/eval_combo.jsonl
python -m src.eval.metrics --results outputs/eval_combo.jsonl
# 批量：bash scripts/run_next_batch.sh
```

## 说明补充（局限）
- `ratio_text` 将分割面积比例写入 prompt，严重度"校准"含工具增强读数成分（7B 近乎完美复述）；纯视觉接地对严重度仅微弱帮助。
- 视觉接地有轻微分类代价；val 样本偏小（74）；SAM 自动掩码需抽检；PlantSeg 发布包缺 23 val + 128 train 图。
- 严重度口径为病斑/整图或病斑/绿色叶片代理，非严格病斑/叶片。

## 关联
- 毕业论文先导：数据流水线 + SAM 分割 + VLM 评测可复用于论文。
- 详细结果与叙事见 `docs/10_完整结果与叙事.md`。
