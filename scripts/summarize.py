#!/usr/bin/env python3
"""Turn a Newman JSON report into a Markdown defect table.

Usage: python summarize.py newman/report.json cases.json
"""
import argparse
import json


def collect(report, spec):
    """One result dict per executed case (setup cases skipped), in run order."""
    cases = {f"{c['id']} - {c['name']}": c for c in spec["cases"]}
    results = []
    for ex in report["run"]["executions"]:
        name = ex["item"]["name"]
        case = cases.get(name, {})
        if case.get("setup"):
            continue
        response = ex.get("response", {})
        errors = [a["error"]["message"] for a in ex.get("assertions", []) if a.get("error")]
        if ex.get("requestError"):
            errors.insert(0, f"Request error: {ex['requestError'].get('message', 'no response')}")
        errors += [f"Test script error: {t['error'].get('message', '')}"
                   for t in ex.get("testScript", []) if t.get("error")]
        results.append({
            "name": name,
            "case": case,
            "code": response.get("code", "-"),
            "status_text": response.get("status", ""),
            "response_time": response.get("responseTime"),
            "error": errors[0] if errors else "",
            "expected": case.get("expectedText") or ", ".join(
                f"{k}={v}" for k, v in case.get("expect", {}).items()),
            "passed": not errors,
        })
    return results


def md_cell(value):
    """Keep a value inside one Markdown table cell."""
    return " ".join(str(value).splitlines()).replace("|", "\\|")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("spec")
    args = ap.parse_args()
    results = collect(json.load(open(args.report, encoding="utf-8")), json.load(open(args.spec, encoding="utf-8")))

    failed = sum(not r["passed"] for r in results)
    print("| Test case | Expected | Actual | Result |")
    print("|---|---|---|---|")
    for r in results:
        actual = f"{r['code']}" + (f" ({r['error']})" if r["error"] else "")
        cells = [md_cell(v) for v in (r["name"], r["expected"], actual)]
        print(f"| {' | '.join(cells)} | {'PASS' if r['passed'] else 'FAIL'} |")
    print(f"\n**{len(results) - failed} passed, {failed} failed** out of {len(results)} test cases.")


if __name__ == "__main__":
    main()
