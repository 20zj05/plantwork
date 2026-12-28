# 复试 PPT 大纲（3–5 分钟中文 + 1 分钟英文）

> 配套 docs/12 技术报告。原则：诚实叙事（正面+负面+边界条件），用真实数字，突出研究成熟度。
> 建议 10 页，约 4 分钟。每页给要点+讲稿+时长。

## Slide 1 封面（10s）
- 标题：分割接地的视觉语言模型植物病害诊断可靠性研究
- 副标题：毕业论文先导研究 · 番茄病害
- 姓名 / 报考方向
- 讲稿："各位老师好，我汇报的题目是分割接地的 VLM 植物病害诊断可靠性研究，这是我毕业论文的先导工作。"

## Slide 2 背景与问题（30s）
- 要点：VLM 可做病害诊断解释，但存在幻觉（编造症状）与严重度估计偏差；农业误判后果严重；现有评测多通用场景，农业定量可靠性不足。
- 图：一张健康叶被 VLM 误判病害的例子（幻觉示意）。
- 讲稿："VLM 能用自然语言解释病害，但会'看错说错'。在农业里误判会误导施药决策，所以可靠性必须先评测清楚。"

## Slide 3 研究问题与贡献（25s）
- RQ1 可靠性如何？RQ2 分割接地能否改善？RQ3 接地的边界条件？
- 贡献：评测协议 + 分割接地消融 + 揭示证据可靠性边界。
- 讲稿："我围绕三个问题：可靠性现状、分割接地是否有效、以及它什么时候有效什么时候有害。"

## Slide 4 方法：评测协议与数据（30s）
- 四类探针：分类 / 病斑存在性 / 严重度估计 / 幻觉。
- 数据：PlantSeg（专家 GT 掩码，val74+train400）、PlantDoc（田间746，63健康）；番茄。
- 模型：Qwen2.5-VL-3B/7B。
- 讲稿："我构造四类探针，用 PlantSeg 专家分割掩码作可靠 ground truth，PlantDoc 田间图像测幻觉，评测 3B 和 7B 两个模型。"

## Slide 5 方法：分割证据接地（30s）
- 视觉接地：overlay 填充 / contour 轮廓 / bbox 框 / crop 裁剪。
- 文本接地：ratio_text 病斑面积比例。
- 组合：combo_contour（轮廓+比例）。
- 图：同一叶片四种接地可视化对比。
- 讲稿："接地分视觉和文本两类：视觉上画病斑轮廓或框，文本上把分割算出的面积比例作为证据喂给模型。"

## Slide 6 结果：接地消融（40s）★
- 表（val）：base 分类0.541/严重度MAE27.4；ratio_text MAE3.1；combo_contour MAE2.8/检出F1.0/分类0.473；bbox 分类0.514。
- 要点：定量证据校准严重度（27→2-3）；填充伤分类、轮廓/bbox 缓解；combo_contour 最佳权衡。
- 讲稿："定量证据把严重度误差从 27 降到 3 以内；但填充叠加会遮挡病害特征拉低分类，轮廓和框能缓解。combo_contour 是最佳权衡。"

## Slide 7 结果：跨模型与扩样本（25s）
- 7B combo MAE0.03/Pearson1.0；train400 combo MAE3.45（base27.6）。
- 要点：严重度校准跨模型、跨样本稳健。
- 讲稿："这个校准在 7B 和更大的 train 样本上都成立，说明结论稳健。"

## Slide 8 核心发现：证据可靠性边界（40s）★★
- PlantDoc 幻觉率：baseline0.16 → SAM自动证据接地0.44-0.56（反升！）。
- 原因：SAM 启发式在健康叶误检病斑→假证据→放大幻觉。
- 结论：证据接地是双刃剑，可靠性取决于证据源质量。
- 讲稿："这是我最重要的发现：用 SAM 自动分割做接地，幻觉反而从 16% 升到 44%。因为自动分割在健康叶上误检病斑，喂了假证据。所以接地的关键是证据源可靠——专家标注有效，噪声自动证据有害。"

## Slide 9 局限与诚实说明（25s）
- ratio_text 含工具读数成分（7B 近乎复述）；视觉接地严重度收益有限；val 样本偏小；单作物；严重度代理口径。
- 讲稿："我如实说明局限：文本接地本质是工具增强读数，不是自主视觉提升；样本和作物规模有限。这些是后续要改进的。"

## Slide 10 论文衔接 + 未来 + 总结（25s）
- 论文先导：数据+SAM+评测流水线复用；论文延伸 U-Net 基线/SAM 提示对比/田间难例。
- 未来：改进 SAM 可靠证据、DPO/RLVR 训练式缓解、扩作物。
- 一句话总结：定量证据校准严重度，证据可靠性决定接地成败。
- 讲稿："这套流水线直接服务于我的毕业论文。未来我会改进自动分割可靠性、引入训练式缓解。总结一句：分割证据能校准 VLM 严重度估计，但证据源可靠性决定接地成败。谢谢各位老师。"

---

## 英文 1 分钟版
"My project studies the reliability of vision-language models for plant disease diagnosis, as a pilot for my thesis. I built an evaluation protocol covering disease classification, lesion existence, severity estimation and hallucination, on PlantSeg with expert masks and PlantDoc field images, testing Qwen2.5-VL 3B and 7B. I proposed segmentation-grounded evidence. I found quantitative segmentation evidence calibrates severity estimation, reducing MAE from 27 to about 3, robust across models and samples. Importantly, I found a boundary condition: unreliable automatic segmentation evidence amplifies hallucination on healthy leaves, from 16% to 44%, because false lesions are injected as evidence. So the key is evidence-source reliability. This pipeline directly supports my thesis on plant disease segmentation."

---

## 追问演练要点（详见 docs/04，用真实数字答）
1. 和调 API 区别？→ 自建评测协议+分割接地消融+跨模型+证据可靠性边界发现。
2. 严重度提升是不是泄题？→ 是，ratio_text 给比例，7B 近乎复述；所以我消融分离视觉/文本，纯视觉仅微弱帮助，诚实定位为工具增强。
3. 为什么 SAM 接地反而更糟？→ 自动启发式健康叶误检病斑→假证据→放大幻觉；揭示证据可靠性边界。
4. 分类为什么降？→ 填充遮挡病害特征；轮廓/bbox 缓解（bbox0.514≈base0.541）。
5. 样本量？→ val74 偏小，train400 加固；缺图已剔除；后续扩作物扩样本。
6. 和论文关系？→ 先导，流水线复用，论文延伸分割基线/提示对比。
7. 未来怎么真正降幻觉？→ 可靠证据+训练式 DPO/RLVR（可验证奖励）。
8. 基础功：注意力 O(n²d)、LayerNorm、RoPE、IoU/Dice、SAM 原理。

## 制作提示
- 图表用 docs/12 的表；Slide5/8 配可视化（接地对比图、幻觉率柱状图）。
- 配色简洁，每页≤6 行；数字加粗。
- 可用 python-pptx 生成初稿（需要时告知）。