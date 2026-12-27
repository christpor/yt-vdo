#!/usr/bin/env python3
"""Run deterministic validation + real functional tests for a generated skill package."""
from __future__ import annotations
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

CATEGORIES = ["syntax", "context_budget", "logic_execution", "adversarial_edge_cases", "anti_slop_compliance"]

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".")
    parser.add_argument("--refresh-baseline", action="store_true")
    args = parser.parse_args()
    target = Path(args.target).resolve()
    validation = subprocess.run([sys.executable, str(target / "scripts" / "validate.py"), "--target", str(target)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        report = json.loads(validation.stdout)
    except json.JSONDecodeError:
        report = {"status": "fail", "errors": ["validator did not return JSON"]}

    func_test = target / "evals" / "test_functional.py"
    func_ok = True
    func_detail = "no functional test file"
    if func_test.is_file():
        ft = subprocess.run([sys.executable, str(func_test)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        func_ok = ft.returncode == 0
        func_detail = "pass" if func_ok else (ft.stderr.strip()[-300:] or "functional tests failed")

    evals_path = target / "evals" / "evals.json"
    evals_ok = True
    if evals_path.is_file():
        try:
            evals_data = json.loads(evals_path.read_text(encoding="utf-8"))
            evals_ok = len(evals_data.get("evals", [])) >= 2
        except (OSError, json.JSONDecodeError):
            evals_ok = False

    matrix_path = target / "evals" / "eval_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8")) if matrix_path.exists() else {}
    categories = matrix.get("categories", [])
    category_set_ok = sorted(categories) == sorted(CATEGORIES)
    all_ok = report.get("status") == "pass" and category_set_ok and func_ok and evals_ok
    results = {category: {"status": "pass" if all_ok else "fail"} for category in CATEGORIES}
    score = sum(item["status"] == "pass" for item in results.values())
    digest = hashlib.sha256(json.dumps(matrix, sort_keys=True).encode("utf-8")).hexdigest()
    baseline_path = target / "evals" / "baseline.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.exists() else None
    ratchet_ok = baseline is None or args.refresh_baseline or (score >= baseline.get("score", 0) and digest == baseline.get("matrix_digest"))
    if all_ok and ratchet_ok:
        baseline_path.write_text(json.dumps({"score": score, "matrix_digest": digest}, indent=2) + "\n", encoding="utf-8")
    output = {
        "status": "pass" if all_ok and ratchet_ok else "fail",
        "score": score,
        "categories": results,
        "functional_tests": {"pass": func_ok, "detail": func_detail},
        "behavioral_evals_ok": evals_ok,
        "ratchet_ok": ratchet_ok,
        "validator": report,
    }
    print(json.dumps(output, sort_keys=True))
    return 0 if output["status"] == "pass" else 1

if __name__ == "__main__":
    sys.exit(main())
