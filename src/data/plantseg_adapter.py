"""PlantSeg 适配（Zenodo 官方布局，用官方 GT 掩码）。
布局：
  <root>/images/<split>/<name>.jpg       图像
  <root>/annotations/<split>/<name>.png  官方语义掩码（L 模式，0=背景，非0=病害类别ID）
  COCO 标注（plantseg_ann_dir）用于取 file_name 列表与筛选作物。
输出：二值病斑掩码(0/255) + 面积比例(image_proxy) + 统一 manifest。

用法:
  python src/data/plantseg_adapter.py --split val --limit 300 --data-root plantseg
"""
import argparse, json, os
import numpy as np
from PIL import Image
import yaml


def load_cfg(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_label(file_name):
    stem = os.path.splitext(file_name)[0]
    toks = stem.split("_")
    while toks and (toks[-1].isdigit() or toks[-1].lower() == "google"):
        toks.pop()
    crop = toks[0] if toks else "unknown"
    disease = " ".join(toks[1:]) if len(toks) > 1 else "unknown"
    return crop, disease


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--split", default=None, help="train|val|test")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--data-root", default="plantseg", help="Zenodo 解压根目录（含 images/ annotations/）")
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    split = args.split or cfg["plantseg"]["split"]
    crop = cfg["crop"].lower()
    root = args.data_root
    ann_path = os.path.join(cfg["paths"]["plantseg_ann_dir"], f"annotation_{split}.json")
    img_dir = os.path.join(root, "images", split)
    mask_src_dir = os.path.join(root, "annotations", split)
    mask_out = cfg["paths"]["plantseg_mask_dir"]
    os.makedirs(mask_out, exist_ok=True)

    coco = json.load(open(ann_path, encoding="utf-8"))
    rows, miss_img, miss_mask = [], 0, 0
    for im in coco["images"]:
        fn = im["file_name"]
        c, disease = parse_label(fn)
        if c.lower() != crop:
            continue
        stem = os.path.splitext(fn)[0]
        img_path = os.path.join(img_dir, fn)
        mask_src = os.path.join(mask_src_dir, stem + ".png")
        if not os.path.exists(img_path):
            miss_img += 1
            continue
        if not os.path.exists(mask_src):
            miss_mask += 1
            continue
        m = np.asarray(Image.open(mask_src).convert("L"))
        lesion = (m != 0).astype(np.uint8)          # 非0类别ID = 病斑
        lesion_px = int(lesion.sum())
        H, W = lesion.shape
        ratio = lesion_px / (H * W) if H * W else 0.0
        mpath = os.path.join(mask_out, stem + "_lesion.png")
        Image.fromarray((lesion * 255).astype(np.uint8)).save(mpath)
        rows.append({
            "image": img_path, "crop": c, "disease": disease,
            "split": "field", "ps_split": split,
            "mask": mpath, "lesion_ratio": round(ratio, 4),
            "lesion_px": lesion_px, "image_area": H * W,
            "leaf_area_method": "image_proxy", "healthy": lesion_px == 0,
            "source": f"plantseg_{split}",
        })
        if args.limit and len(rows) >= args.limit:
            break

    out = args.out or cfg["paths"]["manifest"]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"作物={crop} split={split}：写入 {len(rows)} 条 -> {out}")
    if miss_img:
        print(f"[warn] {miss_img} 张图像缺失（{img_dir}）")
    if miss_mask:
        print(f"[warn] {miss_mask} 张掩码缺失（{mask_src_dir}）")


if __name__ == "__main__":
    main()