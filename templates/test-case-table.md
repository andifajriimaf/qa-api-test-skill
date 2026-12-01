# Test case table template

Show this table to the user and wait for approval before generating the collection.

| ID | Category | Endpoint | Scenario | Input | Expected result | Priority |
|---|---|---|---|---|---|---|
| TC01 | Positive | POST /booking | Create a booking with valid data | Valid body | 200, booking id returned | High |
| TC02 | Authentication | PUT /booking/{id} | Update with an invalid token | `Cookie: token=invalid` | 401 / 403, no data returned | High |
| TC03 | Required fields | POST /booking | Missing `firstname` | Body without `firstname` | 400 with a clear message | High |
