#!/usr/bin/env python3
"""Validates results and builds the data files used by the public site.

  python scripts/build.py          # validate + write docs/data/*.json
  python scripts/build.py --check  # validate + fail if docs/data is out of date (used by CI)

Inputs : vectors/vectors.json, results/YYYY-MM.json, evidence/...
Outputs: docs/data/vectors.json, docs/data/results.json, docs/data/demo.json
"""
import json
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
VALID_SCORES = (0, 1, 2, None)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def summarize(wallet, vectors, categories):
    scores = wallet.get("scores", {})
    by_vec = {x["id"]: x for x in vectors}
    tested = {vid: s["score"] for vid, s in scores.items() if s.get("score") is not None}

    def pct(ids):
        got = [tested[i] for i in ids if i in tested]
        return (round(100 * sum(got) / (2 * len(got))) if got else None), len(got), len(ids)

    all_ids = [x["id"] for x in vectors]
    overall, n_tested, n_total = pct(all_ids)
    by_cat = {}
    for c in categories:
        ids = [x["id"] for x in vectors if x["category"] == c["id"]]
        p, t, total = pct(ids)
        by_cat[c["id"]] = {"pct": p, "tested": t, "total": total}
    critical = [i for i in tested if by_vec[i]["critical"] and tested[i] == 0]
    return {
        "overall": overall, "tested": n_tested, "total": n_total,
        "coverage": round(100 * n_tested / n_total),
        "critical_misses": len(critical), "critical_miss_ids": sorted(critical),
        "by_category": by_cat,
    }


def validate_month(path, month, vectors):
    errors = []
    ids = {x["id"] for x in vectors}
    if not MONTH_RE.match(month.get("month", "")):
        errors.append(f"{path.name}: 'month' must look like 2026-12")
    if path.stem != month.get("month"):
        errors.append(f"{path.name}: file name must match 'month'")
    seen = set()
    for w in month.get("wallets", []):
        wid = w.get("id")
        if not wid or wid in seen:
            errors.append(f"{path.name}: missing or duplicate wallet id {wid!r}")
        seen.add(wid)
        for vid, s in w.get("scores", {}).items():
            where = f"{path.name}:{wid}:{vid}"
            if vid not in ids:
                errors.append(f"{where}: unknown vector id")
            if s.get("score") not in VALID_SCORES:
                errors.append(f"{where}: score must be 0, 1, 2 or null")
            if s.get("score") is not None:
                if not w.get("version") or not w.get("tested_on"):
                    errors.append(f"{where}: scored wallets need 'version' and 'tested_on'")
                ev = s.get("evidence")
                if not ev:
                    errors.append(f"{where}: scored results need an 'evidence' path")
                elif not (ROOT / ev).exists():
                    errors.append(f"{where}: evidence file not found: {ev}")
    return errors


def make_demo(vectors, categories, wallets):
    rng = random.Random(2026)
    bias = [0.8, 0.7, 0.55, 0.45, 0.35, 0.6, 0.5, 0.4]
    out_wallets = []
    for i, w in enumerate(wallets):
        scores = {}
        for x in vectors:
            hard = 0.25 if x["critical"] else 0.0
            p = max(0.05, bias[i % len(bias)] - hard)
            r = rng.random()
            scores[x["id"]] = {"score": 2 if r < p else (1 if r < p + 0.25 else 0), "evidence": "demo", "note": ""}
        w2 = dict(w, version="demo", tested_on="2026-12-01", scores=scores)
        out_wallets.append(w2)
    return {"month": "2026-12", "demo": True, "wallets": out_wallets}


def main(check=False):
    vec_file = load(ROOT / "vectors" / "vectors.json")
    vectors, categories = vec_file["vectors"], vec_file["categories"]
    months, errors = [], []
    for path in sorted((ROOT / "results").glob("*.json")):
        m = load(path)
        errors += validate_month(path, m, vectors)
        months.append(m)
    if errors:
        print("Validation failed:\n  " + "\n  ".join(errors))
        sys.exit(1)

    def enrich(m):
        wallets = []
        for w in m["wallets"]:
            w = dict(w)
            w["summary"] = summarize(w, vectors, categories)
            wallets.append(w)
        return dict(m, wallets=wallets)

    results = {"vector_count": len(vectors), "months": [enrich(m) for m in sorted(months, key=lambda m: m["month"])]}
    base_wallets = [{k: w[k] for k in ("id", "name", "platform")} for w in months[-1]["wallets"]] if months else []
    demo = enrich(make_demo(vectors, categories, base_wallets))
    outputs = {
        "vectors.json": vec_file,
        "results.json": results,
        "demo.json": {"vector_count": len(vectors), "months": [demo]},
    }
    stale = []
    for name, obj in outputs.items():
        text = json.dumps(obj, indent=1, ensure_ascii=False) + "\n"
        target = DATA / name
        if check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            DATA.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            print(f"wrote docs/data/{name}")
    if stale:
        print("docs/data is out of date: " + ", ".join(stale) + "\nRun: python scripts/build.py")
        sys.exit(1)
    print("OK: validation passed" + (" and docs/data is up to date" if check else ""))


if __name__ == "__main__":
    main(check="--check" in sys.argv)
