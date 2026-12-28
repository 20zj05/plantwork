"""SAM2 病斑分割（PlantDoc / 通用 manifest）。
auto 模式：SAM2 自动掩码 → 面积+颜色启发式筛选病斑候选 → 并集为病斑掩码。
叶片面积用 green_threshold；lesion_ratio = 病斑像素 / 叶片像素。

局限（务必人工抽检）：auto 病斑筛选是启发式（排除过大=叶片/背景、过绿=叶片），
健康叶应自然得 ratio≈0；若 SAM 把病斑漏检/误检，需调阈值或改点/框提示。
保留 manifest 原 healthy（文件夹标签，评测 gold），另存 sam_healthy（SAM 判定）。

用法:
  python -m src.seg.run_sam --manifest data/manifest_plantdoc.jsonl \
      --out data/manifest_plantdoc_sam.jsonl --limit 300
前置: pip install -e ./sam2-main + models/sam2.1_hiera_small.pt
"""
import argparse, json, os
import numpy as np
from PIL import Image
import yaml


def load_cfg(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def green_mask(image_np):
    import cv2
    hsv = cv2.cvtColor(image_np, cv2.COLOR_RGB2HSV)
    m = cv2.inRange(hsv, np.array([25, 40, 40]), np.array([95, 255, 255]))
    return (m > 0).astype(np.uint8)


def select_lesion(anns, img, green, min_frac=0.0005, max_frac=0.4, green_thresh=0.6):
    """面积适中 + 非绿 的掩码视为病斑候选。"""
    H, W = img.shape[:2]; total = H * W
    sel = []
    for a in anns:
        m = a["segmentation"].astype(np.uint8)
        area = int(m.sum()); frac = area / total
        if frac < min_frac or frac > max_frac:
            continue
        gf = green[m > 0].mean() if area else 1.0
        if gf > green_thresh:      # 太绿 → 叶片，不是病斑
            continue
        sel.append(m)
    return sel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max-frac", type=float, default=0.4)
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    seg = cfg["seg"]
    man_path = args.manifest or cfg["paths"]["manifest"]
    out_path = args.out or man_path
    rows = [json.loads(l) for l in open(man_path, encoding="utf-8")]
    if args.limit:
        rows = rows[: args.limit]
    mask_dir = seg["mask_dir"]
    os.makedirs(mask_dir, exist_ok=True)

    from sam2.build_sam import build_sam2
    from sam2.automatic_mask_generator import SAM2AutomaticMaskGenerator
    auto = SAM2AutomaticMaskGenerator(
        build_sam2(seg["sam2_config"], cfg["paths"]["sam_checkpoint"]))

    ratios = []
    for i, r in enumerate(rows):
        img = np.asarray(Image.open(r["image"]).convert("RGB"))
        green = green_mask(img)
        anns = auto.generate(img)
        cands = select_lesion(anns, img, green, max_frac=args.max_frac)
        lesion = np.zeros(img.shape[:2], np.uint8)
        for m in cands:
            lesion |= m
        if lesion.sum() < seg["min_mask_area"]:
            lesion[:] = 0
        leaf_area = int(green.sum()) or (img.shape[0] * img.shape[1])
        ratio = int(lesion.sum()) / leaf_area
        base = os.path.splitext(os.path.basename(r["image"]))[0]
        mpath = os.path.join(mask_dir, base + "_sam_lesion.png")
        Image.fromarray((lesion * 255).astype(np.uint8)).save(mpath)
        r["mask"] = mpath
        r["lesion_ratio"] = round(ratio, 4)
        r["leaf_area_method"] = "green_threshold"
        r["sam_healthy"] = bool(lesion.sum() == 0)
        ratios.append(ratio)
        if (i + 1) % 50 == 0:
            print(f"{i+1}/{len(rows)}")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_zero = sum(x == 0 for x in ratios)
    mean = sum(ratios) / len(ratios) if ratios else 0
    print(f"完成 {len(rows)} 张 -> {out_path}")
    print(f"SAM 判定无病斑 {n_zero} 张；ratio 均值 {mean:.3f}（抽检掩码质量！）")


if __name__ == "__main__":
    main()