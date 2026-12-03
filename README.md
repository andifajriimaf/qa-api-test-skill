# QA API Test Skill

[![Tests](https://github.com/andifajriimaf/qa-api-test-skill/actions/workflows/tests.yml/badge.svg)](https://github.com/andifajriimaf/qa-api-test-skill/actions/workflows/tests.yml)

An agent skill (`SKILL.md`) that tests APIs the way a QA engineer does: design the test cases
first, get them approved, then generate a Postman collection, run it with Newman, and report
defects. Works with Claude Code, Devin, and other agents that read `SKILL.md`.

Skill buat bikin test case API (positive, negative, boundary), generate collection Postman,
jalanin pakai Newman, dan bikin laporan defect.

![Example result: 5 negative test cases against Restful Booker](examples/restful-booker/results.png)

The result above comes from [examples/restful-booker](examples/restful-booker): 5 negative
cases against a public practice API found 4 defects.

### Proof from a real run

Newman CLI output: TC01 passes, TC02 returns 500, TC03 and TC04 accept invalid data, and TC05b
creates a second booking.

![Newman CLI output](examples/restful-booker/screenshots/newman-cli.png)

Newman HTML report (htmlextra): summary and failed assertions.

![Newman HTML report summary](examples/restful-booker/screenshots/newman-report-summary.png)
![Newman HTML report failed tests](examples/restful-booker/screenshots/newman-report-failed.png)

### Excel report

After the Newman run, `scripts/export_excel.py` writes `newman/report.xlsx`: one row per test
case with category, test data, expected vs actual, PASS/FAIL and response time, plus a Summary
sheet. Sample file: [examples/restful-booker/report.xlsx](examples/restful-booker/report.xlsx).

![Excel report: Test Results sheet](examples/restful-booker/screenshots/excel-test-results.png)
![Excel report: Summary sheet](examples/restful-booker/screenshots/excel-summary.png)

## Features

- Negative test checklist with 12 categories (auth, required fields, data types, boundaries,
  duplicates/idempotency, injection, and more), plus fintech/banking extras
- Test case table the agent shows for approval before writing any automation
- `cases.json` spec converted to a Postman v2.1 collection you can import into Postman
- Newman run with CLI, JSON and HTML reports
- Markdown summary of expected vs actual results, with PASS/FAIL per case
- Excel report (`.xlsx`) with a Test Results sheet and a Summary sheet, no extra Python packages

## Install

```bash
git clone https://github.com/andifajriimaf/qa-api-test-skill.git
cp -r qa-api-test-skill ~/.claude/skills/qa-api-test
npm install -g newman newman-reporter-htmlextra
```

## Usage

Ask your agent, for example:

```
Bikin negative test buat endpoint POST /booking di https://restful-booker.herokuapp.com
```

The agent lists the test cases for you to approve, then builds and runs the collection.

Manual run of the example:

```bash
cd examples/restful-booker
python ../../scripts/build_collection.py cases.json -o collection.json
npx newman run collection.json -r cli,json --reporter-json-export newman/report.json
python ../../scripts/summarize.py newman/report.json cases.json
python ../../scripts/export_excel.py newman/report.json cases.json -o newman/report.xlsx
```

Steps:

1. `build_collection.py` turns `cases.json` into `collection.json` (import it into Postman if you like).
2. `newman run` executes the collection and saves the raw results to `newman/report.json`.
   Newman exits with code 1 when a test fails; that is expected, the report is still written.
3. `summarize.py` prints the expected vs actual table in the terminal.
4. `export_excel.py` writes `newman/report.xlsx`. Open it in Excel, Google Sheets or LibreOffice.

To get your own scenario details in the Excel report, add two optional keys to each case in
`cases.json`: `category` (for example `"Boundary"`) and `testData` (for example
`"totalprice: -100"`). Without `testData`, the report shows the request headers and body.

![Terminal output of the four steps](examples/restful-booker/screenshots/excel-export-steps.png)

## Files

| Path | Purpose |
|---|---|
| `SKILL.md` | Instructions the agent follows |
| `templates/negative-checklist.md` | Negative test categories to cover for each endpoint |
| `templates/test-case-table.md` | Test case table format for user approval |
| `scripts/build_collection.py` | `cases.json` to Postman v2.1 collection |
| `scripts/summarize.py` | Newman JSON report to a Markdown result table |
| `scripts/export_excel.py` | Newman JSON report to an Excel test report (`.xlsx`) |
| `examples/restful-booker/` | Example spec, generated collection and results |
| `tests/` | Unit test (`python -m unittest discover -s tests`) |

## Skill terkait

- [qa-testcase-skill](https://github.com/andifajriimaf/qa-testcase-skill) — test case
  UI/fungsional siap Excel dari PRD/user story. Pakai itu untuk dokumentasi uji,
  lalu lanjut ke skill ini untuk automate endpoint API-nya.

## Requirements

- Python 3.9+ (standard library only)
- Node.js 18+ and Newman

## License

MIT
