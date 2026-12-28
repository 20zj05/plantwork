# 备份与 GitHub 指南

## 一、autodl 保留期限（务必及时备份）
- 保存镜像：约 15 天有效。
- 数据盘 /root/autodl-tmp：关机保留，但长期不用也有回收期限。
- 结论：成果及时转存本地 + GitHub，别只放 autodl。

## 二、备份清单
### 必背（小而珍贵，丢了无法复现）
- 代码：src/ configs/ docs/ scripts/ requirements.txt README.md .gitignore
- 实验结果：outputs/eval_*.jsonl、outputs/probes_*.jsonl
- 数据清单：data/manifest*.jsonl
### 可不背（大，可重下）
- models/（Qwen2.5-VL-3B/7B ~22GB、SAM2.1 权重）
- 数据集：plantseg/（图像）、PlantDoc-Dataset-master/、PlantSeg-main/（标注可重 clone）
- 各代码仓库：sam2-main/、segment-anything-main/

## 三、本地备份方法
```bash
# 服务器上打包小文件（排除大资源）
cd /root/autodl-tmp/复试项目
tar --exclude='models' --exclude='plantseg' --exclude='PlantSeg-main' \
    --exclude='PlantDoc-Dataset-master' --exclude='sam2-main' \
    --exclude='segment-anything-main' --exclude='*.zip' \
    --exclude='outputs/masks_*' -czf ~/backup_复试项目.tar.gz .
# 下载到本地（autodl 网盘 / scp / JupyterLab 下载）
```

## 四、GitHub 仓库
```bash
cd /root/autodl-tmp/复试项目
git init
git add .                      # .gitignore 已排除大文件
git commit -m "VLM plant disease reliability: evaluation + segmentation grounding"
git branch -M main
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main
```
- .gitignore 已备好：排除模型/数据集/仓库/掩码，保留代码+结果+manifest。
- README 需含：项目简介、核心结果表、复现步骤（数据/模型下载指引）、目录结构。
- 大文件用 README 写下载链接，不入库。
- 结果 jsonl 若超 GitHub 单文件 100MB 限制，用 Git LFS 或只放汇总指标。

## 五、毕业论文复用
- 本项目 = 论文先导（pilot）：数据流水线 + SAM 分割 + VLM 评测可直接复用。
- 论文延伸：U-Net 分割基线、SAM 提示系统对比、更多作物、田间难例、严重度口径精化。
- 结果与代码（GitHub）可作为论文支撑材料 / 附录。

## 六、春招价值
- GitHub 仓库 = 简历项目链接，展示完整工程（评测流水线+消融+文档）。
- 量化条目见 docs/10；Gradio demo 录屏可放 README。