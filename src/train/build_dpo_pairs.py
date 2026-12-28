"""由评测错误构造 DPO 偏好对（可选 M3）。
输入: run_eval.py 的结果 JSONL（含 answer/gold, pred, raw, image, question）。
输出: TRL DPOTrainer 可用的偏好对 JSONL。
思路: 模型答错的题 -> rejected=错误回答, chosen=正确答案模板。
注意: 这是弱监督自动构造，正式实验建议人工抽检 chosen/rejected 质量。
"""
import argparse, json, os


def correct_text(answer):
    return "Yes." if answer == "yes" else "No."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", default="outputs/dpo_pairs.jsonl")
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(args.results, encoding="utf-8")]
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    n = 0
    with open(args.out, "w", encoding="utf-8") as f:
        for r in rows:
            if r.get("pred") == r.get("answer") or r.get("pred") == "unknown":
                continue
            pair = {
                "image": r["image"],
                "prompt": r["question"],
                "chosen": correct_text(r["answer"]),
                "rejected": r.get("raw", correct_text(r["pred"])),
            }
            f.write(json.dumps(pair, ensure_ascii=False) + "\n")
            n += 1
    print(f"构造 {n} 条偏好对 -> {args.out}")


if __name__ == "__main__":
    main()
