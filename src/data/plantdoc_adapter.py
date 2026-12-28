"""PlantDoc 适配脚本：类别文件夹 → 统一 manifest（田间 field，含病害标签，无分割掩码）。
实测结构：PlantDoc-Dataset-master/{train,test}/<类别文件夹>/*.jpg
  番茄类别文件夹（小写归一后）映射到规范病害名，与 PlantSeg/PlantVillage 对齐。
PlantDoc 是检测/分类数据集（COCO bbox），无分割掩码 → mask/lesion_ratio 留空，
  支持 classification / existence / hallucination 探针；severity/接地需 PlantSeg GT 或 SAM 掩码。

用法:
  python src/data/plantdoc_adapter.py --config configs/default.yaml --limit 800
  # 输出 data/manifest_plantdoc.jsonl；与 PlantSeg manifest 合并后供 build_probes 使用
"""
import argparse, json, os, glob
import yaml

# 番茄类别文件夹 -> (规范病害名, 是否健康)
TOMATO_MAP = {
    "tomato leaf": ("healthy", True),
    "tomato early blight leaf": ("early blight", False),
    "tomato leaf bacterial spot": ("bacterial leaf spot", False),
    "tomato leaf late blight": ("late blight", False),
    "tomato leaf mosaic virus": ("mosaic virus", False),
    "tomato leaf yellow virus": ("yellow leaf curl virus", False),
    "tomato mold leaf": ("leaf mold", False),
    "tomato septoria leaf spot": ("septoria leaf spot", False),
    "tomato two spotted spider mites leaf": ("two spotted spider mites", False),
}


def load_cfg(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--root", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    root = args.root or cfg["paths"]["plantdoc_dataset"]
    rows = []
    for split_dir in ("train", "test"):
        base = os.path.join(root, split_dir)
        if not os.path.isdir(base):
            continue
        for cls_dir in sorted(glob.glob(os.path.join(base, "*"))):
            if not os.path.isdir(cls_dir):
                continue
            folder = os.path.basename(cls_dir).lower().strip()
            if folder not in TOMATO_MAP:
                continue  # 默认只做番茄；其他作物可扩展映射
            disease, healthy = TOMATO_MAP[folder]
            for img in glob.glob(os.path.join(cls_dir, "*")):
                if not img.lower().endswith((".jpg", ".jpeg", ".png")):
                    continue
                rows.append({
                    "image": img, "crop": "tomato", "disease": disease,
                    "split": "field", "doc_split": split_dir,
                    "mask": None, "lesion_ratio": None,
                    "healthy": healthy, "source": "plantdoc",
                })
    if args.limit:
        rows = rows[: args.limit]
    out = args.out or os.path.join(os.path.dirname(cfg["paths"]["manifest"]), "manifest_plantdoc.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_healthy = sum(r["healthy"] for r in rows)
    print(f"PlantDoc 番茄：写入 {len(rows)} 条（健康 {n_healthy}）-> {out}")


if __name__ == "__main__":
    main()