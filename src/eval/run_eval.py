"""跑植物病害 VLM 评测。需 transformers>=4.49 + qwen-vl-utils。
支持 baseline 与分割接地（--grounding overlay|crop|ratio_text|combo）。
用法:
  python src/eval/run_eval.py --config configs/default.yaml --model qwen2.5-vl-3b
  python src/eval/run_eval.py --config configs/default.yaml --grounding combo
注意: 脚手架，模型加载/处理细节请在租用 GPU 上按实际 transformers 版本校验。
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import yaml
import torch
from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
from qwen_vl_utils import process_vision_info
from src.mitigate.prompt_strategies import build_messages
from src.mitigate.segmentation_grounding import build_grounded_messages


def load_cfg(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_pred(text, ptype):
    t = text.strip()
    if ptype == "classification":
        m = re.search(r"\b([A-D])\b", t.upper())
        return m.group(1) if m else "unknown"
    if ptype in ("existence", "hallucination"):
        low = t.lower()
        if re.search(r"\byes\b", low): return "yes"
        if re.search(r"\bno\b", low): return "no"
        return "unknown"
    if ptype == "severity":
        m = re.search(r"(\d+(?:\.\d+)?)", t)
        return float(m.group(1)) if m else None
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--model", default="qwen2.5-vl-3b")
    ap.add_argument("--probes", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--strategy", default=None)
    ap.add_argument("--grounding", default=None)
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    mcfg = cfg["models"][args.model]
    model_path = mcfg["local"] if os.path.exists(mcfg["local"]) else mcfg["name"]
    strategy = args.strategy or cfg["eval"]["prompt_strategy"]
    grounding = args.grounding or cfg["eval"]["grounding"]

    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        model_path, torch_dtype="auto", device_map="auto")
    processor = AutoProcessor.from_pretrained(model_path)

    probes_path = args.probes or os.path.join(cfg["paths"]["output_dir"], "probes.jsonl")
    probes = [json.loads(l) for l in open(probes_path, encoding="utf-8")]
    if mcfg.get("role") == "comparison_subset":
        probes = probes[: cfg["eval"]["subset_for_7b"]]

    tag = f"{args.model}_{grounding}"
    out = args.out or os.path.join(cfg["paths"]["output_dir"], f"eval_{tag}.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    n = 0
    with open(out, "w", encoding="utf-8") as fout:
        for p in probes:
            if grounding != "none" and p.get("mask"):
                messages = build_grounded_messages(
                    p["image"], p["question"], grounding,
                    mask_path=p.get("mask"), lesion_ratio=p.get("lesion_ratio"))
            else:
                messages = build_messages(p["image"], p["question"], strategy)
            text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            imgs, vids = process_vision_info(messages)
            inputs = processor(text=[text], images=imgs, videos=vids,
                               padding=True, return_tensors="pt").to(model.device)
            with torch.no_grad():
                gen = model.generate(**inputs, max_new_tokens=cfg["eval"]["max_new_tokens"])
            trimmed = gen[:, inputs.input_ids.shape[1]:]
            resp = processor.batch_decode(trimmed, skip_special_tokens=True)[0]
            rec = dict(p)
            pred = parse_pred(resp, p["type"])
            rec["pred"] = pred if pred is not None else "unknown"
            if p["type"] == "severity":
                rec["pred_num"] = pred
            rec["raw"] = resp
            rec["strategy"] = strategy
            rec["grounding"] = grounding
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
            if n % 50 == 0:
                print(f"{n}/{len(probes)}")
    print(f"完成 {n} 条 -> {out}")


if __name__ == "__main__":
    main()