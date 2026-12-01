#!/usr/bin/env python3
"""Turn a Newman JSON report into a Markdown defect table.

Usage: python summarize.py newman/report.json cases.json
"""
import argparse
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("spec")
    args = ap.parse_args()
    report = json.load(open(args.report))
    spec = {f"{c['id']} - {c['name']}": c for c in json.load(open(args.spec))["cases"]}

    rows, failed = [], 0
    for ex in report["run"]["executions"]:
        name = ex["item"]["name"]
        case = spec.get(name, {})
        if case.get("setup"):
            continue
        code = ex.get("response", {}).get("code", "-")
        errors = [a for a in ex.get("assertions", []) if a.get("error")]
        failed += bool(errors)
        expected = case.get("expectedText") or ", ".join(
            f"{k}={v}" for k, v in case.get("expect", {}).items())
        actual = f"{code}" + (f" ({errors[0]['error']['message']})" if errors else "")
        rows.append(f"| {name} | {expected} | {actual} | {'FAIL' if errors else 'PASS'} |")

    print("| Test case | Expected | Actual | Result |")
    print("|---|---|---|---|")
    print("\n".join(rows))
    print(f"\n**{len(rows) - failed} passed, {failed} failed** out of {len(rows)} test cases.")


if __name__ == "__main__":
    main()
