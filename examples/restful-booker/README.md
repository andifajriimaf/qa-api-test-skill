# Example: Restful Booker negative tests

[Restful Booker](https://restful-booker.herokuapp.com) is a public API built for practicing
API testing, and it has intentional bugs.

```bash
python ../../scripts/build_collection.py cases.json -o collection.json
npx newman run collection.json -r cli,json --reporter-json-export newman/report.json
python ../../scripts/summarize.py newman/report.json cases.json
python ../../scripts/export_excel.py newman/report.json cases.json -o newman/report.xlsx
```

![Results](results.png)

| # | Test case | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | Invalid token | 401 / 403 | 403 Forbidden | PASS |
| 2 | Missing required field (`firstname`) | 400 | 500 Internal Server Error | FAIL |
| 3 | Wrong data type (`totalprice: "abc"`) | 400 | 200, saved as `null` | FAIL |
| 4 | Boundary value (`totalprice: -100`) | 400 | 200, saved as `-100` | FAIL |
| 5 | Duplicate request | 409 / same booking | 200, second booking created | FAIL |

### Screenshots from the run

![Newman CLI output](screenshots/newman-cli.png)
![Newman HTML report summary](screenshots/newman-report-summary.png)
![Newman HTML report failed tests](screenshots/newman-report-failed.png)

### Excel report

[report.xlsx](report.xlsx) is the Excel report from this run.

![Excel report: Test Results sheet](screenshots/excel-test-results.png)
![Excel report: Summary sheet](screenshots/excel-summary.png)

`collection.json` is the generated collection; import it into Postman to run it there.
