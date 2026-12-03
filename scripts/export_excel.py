#!/usr/bin/env python3
"""Export a Newman run to an Excel (.xlsx) test report.

Usage: python export_excel.py newman/report.json cases.json -o newman/report.xlsx

Sheet "Test Results": one row per case with test data, expected vs actual, and PASS/FAIL.
Sheet "Summary": totals and pass rate. Standard library only (writes the .xlsx XML directly).
"""
import argparse
import json
import re
import zipfile
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from summarize import collect

HEADERS = ["ID", "Test Scenario", "Category", "Method", "Endpoint", "Test Data",
           "Expected Result", "Actual Result", "Status", "Response Time (ms)"]
WIDTHS = [8, 40, 20, 9, 18, 34, 28, 42, 9, 12]

# Style ids, see STYLES_XML: 0 default, 1 header, 2 cell, 3 PASS, 4 FAIL, 5 bold label
HEADER, CELL, PASS, FAIL, LABEL = 1, 2, 3, 4, 5


def test_data(case):
    if case.get("testData"):
        return str(case["testData"])
    parts = []
    if case.get("headers"):
        parts += [f"{k}: {v}" for k, v in case["headers"].items()]
    if "body" in case:
        parts.append(json.dumps(case["body"], ensure_ascii=False))
    return "\n".join(parts)


def result_rows(results):
    rows = []
    for r in results:
        case = r["case"]
        actual = f"{r['code']} {r['status_text']}".strip()
        if r["error"]:
            actual += f"\n{r['error']}"
        rows.append([
            case.get("id") or r["name"].split(" - ")[0],
            case.get("name") or r["name"],
            case.get("category", ""),
            case.get("method", ""),
            case.get("path", ""),
            test_data(case),
            r["expected"],
            actual,
            "PASS" if r["passed"] else "FAIL",
            r["response_time"] if r["response_time"] is not None else "",
        ])
    return rows


def summary_rows(spec, report, results):
    total = len(results)
    passed = sum(r["passed"] for r in results)
    started = report.get("run", {}).get("timings", {}).get("started")
    run_at = (datetime.fromtimestamp(started / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
              if started else "")
    return [
        ["Collection", spec.get("name", "")],
        ["Base URL", spec.get("baseUrl", "")],
        ["Run at", run_at],
        ["Total test cases", total],
        ["Passed", passed],
        ["Failed", total - passed],
        ["Pass rate", f"{passed / total:.0%}" if total else "-"],
    ]


def _col(i):
    name = ""
    i += 1
    while i:
        i, rem = divmod(i - 1, 26)
        name = chr(65 + rem) + name
    return name


INVALID_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
ESCAPE_CODE = re.compile("(_x[0-9A-Fa-f]{4}_)")


def _cell(ref, value, style):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}" s="{style}"><v>{value}</v></c>'
    text = escape(ESCAPE_CODE.sub(r"_x005F\1", INVALID_XML.sub("", str(value))))
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'


def sheet_xml(rows, widths, styles, freeze_header=False):
    cols = "".join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>'
                   for i, w in enumerate(widths))
    body = []
    for r, row in enumerate(rows, 1):
        cells = "".join(_cell(f"{_col(c)}{r}", v, styles(r, c, v)) for c, v in enumerate(row))
        body.append(f'<row r="{r}">{cells}</row>')
    pane = ('<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" '
            'activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            if freeze_header else "")
    last = f"{_col(len(rows[0]) - 1)}{len(rows)}"
    autofilter = f'<autoFilter ref="A1:{last}"/>' if freeze_header else ""
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'{pane}<cols>{cols}</cols><sheetData>{"".join(body)}</sheetData>{autofilter}'
            '</worksheet>')


STYLES_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
    '<fonts count="4"><font><sz val="11"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FF006100"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FF9C0006"/><name val="Calibri"/></font></fonts>'
    '<fills count="5"><fill><patternFill patternType="none"/></fill>'
    '<fill><patternFill patternType="gray125"/></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E78"/></patternFill></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFC6EFCE"/></patternFill></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFFFC7CE"/></patternFill></fill></fills>'
    '<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><left style="thin"><color rgb="FFBFBFBF"/></left>'
    '<right style="thin"><color rgb="FFBFBFBF"/></right><top style="thin"><color rgb="FFBFBFBF"/></top>'
    '<bottom style="thin"><color rgb="FFBFBFBF"/></bottom><diagonal/></border></borders>'
    '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
    '<cellXfs count="6"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
    '<xf numFmtId="0" xfId="0" fontId="1" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
    '<alignment vertical="top" wrapText="1"/></xf>'
    '<xf numFmtId="0" xfId="0" fillId="0" fontId="0" borderId="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
    '<xf numFmtId="0" xfId="0" fontId="2" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
    '<alignment horizontal="center" vertical="top"/></xf>'
    '<xf numFmtId="0" xfId="0" fontId="3" fillId="4" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
    '<alignment horizontal="center" vertical="top"/></xf>'
    '<xf numFmtId="0" xfId="0" fontId="1" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/></cellXfs>'
    '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
    '</styleSheet>')


def write_xlsx(path, sheets):
    """sheets: list of (name, sheet_xml)."""
    ns = "http://schemas.openxmlformats.org"
    overrides = "".join(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/'
        f'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, len(sheets) + 1))
    files = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Types xmlns="{ns}/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            f'{overrides}</Types>'),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{ns}/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{ns}/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/></Relationships>'),
        "xl/workbook.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<workbook xmlns="{ns}/spreadsheetml/2006/main" '
            f'xmlns:r="{ns}/officeDocument/2006/relationships"><sheets>'
            + "".join(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
                      for i, (name, _) in enumerate(sheets, 1))
            + "</sheets></workbook>"),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{ns}/package/2006/relationships">'
            + "".join(f'<Relationship Id="rId{i}" Type="{ns}/officeDocument/2006/relationships/'
                      f'worksheet" Target="worksheets/sheet{i}.xml"/>'
                      for i in range(1, len(sheets) + 1))
            + f'<Relationship Id="rId{len(sheets) + 1}" Type="{ns}/officeDocument/2006/'
              'relationships/styles" Target="styles.xml"/></Relationships>'),
        "xl/styles.xml": STYLES_XML,
    }
    for i, (_, xml) in enumerate(sheets, 1):
        files[f"xl/worksheets/sheet{i}.xml"] = xml
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)


def export(report, spec, path):
    results = collect(report, spec)

    def result_style(r, c, v):
        if r == 1:
            return HEADER
        if HEADERS[c] == "Status":
            return PASS if v == "PASS" else FAIL
        return CELL

    def summary_style(r, c, v):
        return LABEL if c == 0 else CELL

    write_xlsx(path, [
        ("Test Results", sheet_xml([HEADERS] + result_rows(results), WIDTHS, result_style,
                                   freeze_header=True)),
        ("Summary", sheet_xml(summary_rows(spec, report, results), [20, 50], summary_style)),
    ])
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("spec")
    ap.add_argument("-o", "--output", default="newman/report.xlsx")
    args = ap.parse_args()
    results = export(json.load(open(args.report, encoding="utf-8")), json.load(open(args.spec, encoding="utf-8")), args.output)
    failed = sum(not r["passed"] for r in results)
    print(f"Excel report: {args.output} ({len(results) - failed} passed, {failed} failed)")


if __name__ == "__main__":
    main()
