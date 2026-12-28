"""从 PlantVillage 目录结构生成统一 manifest（项目起点）。
PlantVillage 结构: PlantVillage/<Crop___Disease>/<image>.JPG
  例: Tomato___Early_blight/xxx.JPG ；healthy 类名含 "healthy"。
可选 --field-dir 追加田间图像（split=field，病害标签可后续人工/PlantDoc 补）。
TODO: PlantDoc(检测格式)/PlantSeg(分割格式) 的标签适配，按实际仓库补。

用法:
  python src/data/make_manifest.py --config configs/default.yaml \
      --plantvillage data/PlantVillage --crop Tomato --limit 600
"""
import argparse, json, os, glob
import yaml


def load_cfg(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--plantvillage", default=None)
    ap.add_argument("--crop", default=None, help="作物前缀，如 Tomato；不填则全部")
    ap.add_argument("--field-dir", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    pv = args.plantvillage or cfg["paths"]["plantvillage"]
    crop = args.crop or cfg.get("crop")
    rows = []
    for cls_dir in sorted(glob.glob(os.path.join(pv, "*"))):
        if not os.path.isdir(cls_dir):
            continue
        name = os.path.basename(cls_dir)
        if "___" not in name:
            continue
        c, disease = name.split("___", 1)
        if crop and c.lower() != crop.lower():
            continue
        healthy = "healthy" in disease.lower()
        for img in glob.glob(os.path.join(cls_dir, "*")):
            if not img.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            rows.append({"image": img, "crop": c, "disease": disease,
                         "split": "lab", "healthy": healthy})
    if args.field_dir:
        for img in glob.glob(os.path.join(args.field_dir, "**", "*"), recursive=True):
            if img.lower().endswith((".jpg", ".jpeg", ".png")):
                rows.append({"image": img, "crop": crop or "unknown",
                             "disease": "unknown", "split": "field", "healthy": False})
    if args.limit:
        rows = rows[: args.limit]
    out = args.out or cfg["paths"]["manifest"]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"写入 {len(rows)} 条 manifest -> {out}")


if __name__ == "__main__":
    main()