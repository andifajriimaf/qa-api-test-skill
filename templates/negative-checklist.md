# API negative test checklist

Go through every category for each endpoint. Skip a category only when it cannot apply
(e.g. no auth on a public endpoint) and say why in the test case table.

| # | Category | What to send | Usually expected |
|---|---|---|---|
| 1 | Authentication | No token, expired token, malformed token | 401 |
| 2 | Authorization | Valid token of a user who does not own the resource | 403 / 404 |
| 3 | Required fields | Remove each required field, one at a time | 400 with the field name |
| 4 | Data types | String in a number field, number in a string field, wrong date format | 400 |
| 5 | Boundary values | 0, -1, max, max + 1, empty string, very long string | 400 outside the allowed range |
| 6 | Business rules | Checkout before checkin, amount above limit, invalid status change | 400 / 422 |
| 7 | Duplicates / idempotency | Send the same create or payment request twice | 409, or the same resource returned |
| 8 | Not found | Non-existent id, deleted id | 404 |
| 9 | Method | Wrong HTTP method on the endpoint | 405 |
| 10 | Content type | Wrong `Content-Type`, invalid JSON body | 400 / 415 |
| 11 | Injection | `' OR 1=1 --`, `<script>alert(1)</script>` in text fields | 400 or safely stored, never a 500 |
| 12 | Errors | Any negative case | No 5xx, no stack trace or SQL in the response |

Fintech / banking extras: double charge on retry, rounding of amounts, currency mismatch,
transaction limit per day, and actions on a blocked or closed account.
