"""植物病害 VLM 评测指标。
- classification: accuracy / macro-F1
- existence / hallucination: PRF（positive=yes=有病斑/症状）
- severity: MAE / RMSE / Pearson（预测百分比 vs 分割定量 ground truth）
按 split(lab/field) 分组报告，体现田间退化。
用法: python src/eval/metrics.py --results outputs/eval_3b.jsonl
"""
import argparse, json, collections, math


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def macro_f1(pairs):
    labels = sorted({g for g, _ in pairs} | {p for _, p in pairs})
    f1s = []
    for c in labels:
        tp = sum(1 for g, p in pairs if g == c and p == c)
        fp = sum(1 for g, p in pairs if g != c and p == c)
        fn = sum(1 for g, p in pairs if g == c and p != c)
        _, _, f = prf(tp, fp, fn)
        f1s.append(f)
    return sum(f1s) / len(f1s) if f1s else 0.0


def pearson(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    vy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return cov / (vx * vy) if vx * vy else 0.0


def compute(rows):
    splits = sorted({r.get("split", "all") for r in rows})
    report = {}
    for sp in splits + ["all"]:
        rs = rows if sp == "all" else [r for r in rows if r.get("split") == sp]
        cls = [(str(r["answer"]), str(r["pred"])) for r in rs if r["type"] == "classification"]
        ex = [r for r in rs if r["type"] in ("existence", "hallucination")]
        sev = [r for r in rs if r["type"] == "severity"
               and isinstance(r.get("pred_num"), (int, float))]
        tp = fp = fn = tn = 0
        for r in ex:
            g, p = r["answer"], r["pred"]
            if g == "yes" and p == "yes": tp += 1
            elif g == "no" and p == "yes": fp += 1
            elif g == "yes" and p == "no": fn += 1
            else: tn += 1
        p_, r_, f_ = prf(tp, fp, fn)
        entry = {
            "n": len(rs),
            "cls_acc": round(sum(g == p for g, p in cls) / len(cls), 4) if cls else None,
            "cls_macro_f1": round(macro_f1(cls), 4) if cls else None,
            "existence_f1": round(f_, 4) if ex else None,
            "existence_precision": round(p_, 4) if ex else None,
            "hallucination_rate": round(fp / (fp + tn), 4) if (fp + tn) else None,
        }
        if sev:
            errs = [r["pred_num"] - float(r["answer"]) for r in sev]
            entry["severity_mae"] = round(sum(abs(e) for e in errs) / len(errs), 3)
            entry["severity_rmse"] = round(math.sqrt(sum(e * e for e in errs) / len(errs)), 3)
            entry["severity_pearson"] = round(pearson(
                [float(r["answer"]) for r in sev], [r["pred_num"] for r in sev]), 3)
        report[sp] = entry
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(args.results, encoding="utf-8")]
    print(json.dumps(compute(rows), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()