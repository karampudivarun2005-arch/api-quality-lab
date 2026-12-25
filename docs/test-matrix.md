# QA scenario matrix

All tests run against real HTTP on localhost. Each case receives a clean server instance. This matrix describes expected outcomes, not a numeric code-coverage measurement.

| ID | Check | Expected |
| --- | --- | --- |
| QA-01 | Health endpoint | 200, JSON status `ok` |
| QA-02 | Empty task list | 200, empty array |
| QA-03 | Create task with spaces in title | 201, trimmed title, pending status, Location header |
| QA-04 | Create with explicit status | 201 and correct status |
| QA-05 | Fetch newly created task | 200, full matching record |
| QA-06 | Create multiple tasks | 200 list, distinct IDs and correct order |
| QA-07 | Partial update | 200, only requested field changes |
| QA-08 | Delete existing task | 204 with empty body; subsequent GET is 404 |
| QA-09 | Missing title | 400 |
| QA-10 | Whitespace-only title | 400 |
| QA-11 | Title length boundary | 100 accepted; 101 rejected |
| QA-12 | Numeric title | 400 |
| QA-13 | Invalid status | 400 |
| QA-14 | Unexpected body key | 400 |
| QA-15 | Array instead of object | 400 |
| QA-16 | Malformed JSON | 400 |
| QA-17 | Incorrect Content-Type | 415 |
| QA-18 | Oversized body | 413 |
| QA-19 | Empty patch | 400 |
| QA-20 | Invalid update | 400 and original record unchanged |
| QA-21 | Missing record for GET/PATCH/DELETE | 404 for all three |
| QA-22 | Unknown path | 404 |
| QA-23 | Unsupported method on collection | 405, allowed methods response header |

Local test run: 23/23 tests passed using Python 3.12.16 and `python -m unittest discover -v`. QA-21 also exercises three subcases. The suite does not claim full code coverage or security assurance.

## Example defect triage

If an invalid update changes the original record, report the failing tests with the HTTP request, observed status and response, expected unchanged state, and exact commands needed to reproduce. Re-run the complete suite after fixing the defect to catch regressions.
