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

## Features

- Negative test checklist with 12 categories (auth, required fields, data types, boundaries,
  duplicates/idempotency, injection, and more), plus fintech/banking extras
- Test case table the agent shows for approval before writing any automation
- `cases.json` spec converted to a Postman v2.1 collection you can import into Postman
- Newman run with CLI, JSON and HTML reports
- Markdown summary of expected vs actual results, with PASS/FAIL per case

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
```

## Files

| Path | Purpose |
|---|---|
| `SKILL.md` | Instructions the agent follows |
| `templates/negative-checklist.md` | Negative test categories to cover for each endpoint |
| `templates/test-case-table.md` | Test case table format for user approval |
| `scripts/build_collection.py` | `cases.json` to Postman v2.1 collection |
| `scripts/summarize.py` | Newman JSON report to a Markdown result table |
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
