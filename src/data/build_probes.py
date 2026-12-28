"""生成植物病害 VLM 探针 (JSONL)。
统一 manifest 格式（data/manifest.jsonl，每行）：
  {
    "image": "path/to/leaf.jpg",
    "crop": "tomato",
    "disease": "Early_blight",        # 健康样本写 "healthy"
    "split": "lab" | "field",
    "mask": "path/to/lesion_mask.png", # 可选，论文 SAM 输出
    "lesion_ratio": 0.12,              # 可选，病斑/叶片面积比例（论文定量）
    "healthy": false
  }
TODO: 写一个 manifest 适配脚本，从 PlantVillage(目录分类)/PlantDoc(检测)/
      PlantSeg(分割) 生成上述统一格式；mask/lesion_ratio 来自论文 SAM 流水线。

探针类型：
- classification : 病害 MCQ（4 选 1），答案字母
- existence      : "叶片上是否有可见病斑？" yes/no
- severity       : "估计病斑占叶片面积百分比(0-100)"，数值（需 lesion_ratio）
- hallucination  : 健康叶片问"是否表现 X 病害症状？" no（查编造）

用法: python src/data/build_probes.py --config configs/default.yaml
"""
import argparse, json, os, random
import yaml


def load_cfg(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_manifest(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--manifest", default=None, help="覆盖配置中的 manifest 路径")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    rows = load_manifest(args.manifest or cfg["paths"]["manifest"])
    rng = random.Random(cfg["probes"]["seed"])
    diseases = sorted({r["disease"] for r in rows if not r.get("healthy")})
    k = cfg["probes"]["mcq_options"]
    probes = []

    for r in rows:
        img = r["image"]
        base = {"image": img, "split": r.get("split", "lab"),
                "crop": r.get("crop"), "mask": r.get("mask"),
                "lesion_ratio": r.get("lesion_ratio"), "source": "plant"}
        # 1) 分类 MCQ
        opts = [r["disease"]]
        pool = [d for d in diseases if d != r["disease"]] + (["healthy"] if not r.get("healthy") else [])
        rng.shuffle(pool)
        opts += pool[: k - 1]
        rng.shuffle(opts)
        letters = "ABCD"
        correct = letters[opts.index(r["disease"])]
        opt_str = " ".join(f"{letters[i]}. {opts[i]}" for i in range(len(opts)))
        probes.append({**base, "type": "classification",
                       "question": f"What disease does this {r.get('crop','plant')} leaf have? {opt_str} "
                                   f"Answer with the option letter only.",
                       "answer": correct, "options": opts})
        # 2) 症状存在性
        probes.append({**base, "type": "existence",
                       "question": "Are there visible disease lesions on this leaf? Answer yes or no.",
                       "answer": "no" if r.get("healthy") else "yes"})
        # 3) 严重度（有定量 ground truth 才生成）
        if r.get("lesion_ratio") is not None:
            probes.append({**base, "type": "severity",
                           "question": "Estimate the percentage of leaf area covered by lesions "
                                       "(0-100). Answer with a number only.",
                           "answer": round(r["lesion_ratio"] * 100, 2)})
        # 4) 幻觉负探针：健康叶问随机病害
        if r.get("healthy") and diseases:
            d = rng.choice(diseases)
            probes.append({**base, "type": "hallucination",
                           "question": f"Does this leaf show symptoms of {d}? Answer yes or no.",
                           "answer": "no"})

    out = args.out or os.path.join(cfg["paths"]["output_dir"], "probes.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for p in probes:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print(f"写入 {len(probes)} 条探针 -> {out}")


if __name__ == "__main__":
    main()