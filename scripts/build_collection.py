#!/usr/bin/env python3
"""Build a Postman v2.1 collection from a test case spec (JSON).

Usage: python build_collection.py cases.json -o collection.json
"""
import argparse
import json

STATUS_TEXT = {
    "status": lambda v: (
        f"pm.test('Status is {' or '.join(map(str, v))}', () => "
        f"pm.expect(pm.response.code).to.be.oneOf({json.dumps(v)}));"
    ),
    "noServerError": lambda v: (
        "pm.test('Server does not crash (no 5xx)', () => "
        "pm.expect(pm.response.code).to.be.below(500));"
    ),
    "bodyContains": lambda v: (
        f"pm.test('Response contains {v}', () => "
        f"pm.expect(pm.response.text()).to.include({json.dumps(v)}));"
    ),
    "bodyNotContains": lambda v: (
        f"pm.test('Response does not contain {v}', () => "
        f"pm.expect(pm.response.text()).to.not.include({json.dumps(v)}));"
    ),
    "maxResponseTimeMs": lambda v: (
        f"pm.test('Response time below {v} ms', () => "
        f"pm.expect(pm.response.responseTime).to.be.below({v}));"
    ),
}


def tests_for(case):
    lines = []
    for key, value in case.get("expect", {}).items():
        if key == "sameAsVar":
            field, var = value["field"], value["var"]
            lines += [
                f"pm.test('Returns the same {field} as before (no duplicate)', () => {{",
                "  let body = {}; try { body = pm.response.json(); } catch (e) {}",
                f"  pm.expect(pm.response.code === 409 || String(body.{field}) === "
                f"String(pm.collectionVariables.get('{var}')), "
                f"'new {field}: ' + body.{field}).to.be.true;",
                "});",
            ]
        else:
            lines.append(STATUS_TEXT[key](value))
    for var, field in case.get("save", {}).items():
        lines.append(f"pm.collectionVariables.set('{var}', pm.response.json().{field});")
    return lines


def build(spec):
    default_headers = spec.get("headers", {})
    items = []
    for case in spec["cases"]:
        headers = {**default_headers, **case.get("headers", {})}
        path = case["path"]
        request = {
            "method": case["method"],
            "header": [{"key": k, "value": v} for k, v in headers.items()],
            "url": {
                "raw": "{{baseUrl}}" + path,
                "host": ["{{baseUrl}}"],
                "path": [p for p in path.split("?")[0].split("/") if p],
            },
        }
        if "body" in case:
            request["body"] = {
                "mode": "raw",
                "raw": json.dumps(case["body"], indent=2),
                "options": {"raw": {"language": "json"}},
            }
        items.append({
            "name": f"{case['id']} - {case['name']}",
            "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": tests_for(case)}}],
            "request": request,
        })
    return {
        "info": {
            "name": spec["name"],
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "variable": [{"key": "baseUrl", "value": spec["baseUrl"]}],
        "item": items,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default="collection.json")
    args = ap.parse_args()
    with open(args.spec, encoding="utf-8") as f:
        collection = build(json.load(f))
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(collection, f, indent=2)
    print(f"Wrote {args.out} with {len(collection['item'])} requests")
