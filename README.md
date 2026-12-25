# API Quality Lab

[![API contract tests](https://github.com/karampudivarun2005-arch/api-quality-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/karampudivarun2005-arch/api-quality-lab/actions/workflows/ci.yml)

A small REST API and a repeatable, automated QA suite for a task tracker. It demonstrates end-to-end HTTP testing, CRUD verification, negative and boundary testing, API contract checks, isolated test data, and continuous integration.

**Verified locally:** 23 tests passed on Python 3.12.16. The built-in `unittest` runner requires no third-party dependencies; the same test cases are discoverable by pytest.

## Quick start

Requirements: Python 3.10+ (tested with 3.12).

```bash
python api.py
```

The server listens on `http://127.0.0.1:8000`. In another terminal:

```bash
curl -i http://127.0.0.1:8000/health
curl -i -X POST http://127.0.0.1:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Review smoke tests"}'
curl -i http://127.0.0.1:8000/tasks/1
curl -i -X PATCH http://127.0.0.1:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status":"done"}'
curl -i -X DELETE http://127.0.0.1:8000/tasks/1
```

On Windows PowerShell, use `curl.exe` explicitly, or run the test suite below instead.

## Run the automated checks

The tests run their own local server, using an ephemeral port and fresh state for every test. Do not start the API manually for this step.

```bash
python -m unittest discover -v
```

Optional pytest workflow (requires installing pytest separately):

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

Expected test runner summary after all checks succeed:

```text
Ran 23 tests
OK
```

The [test matrix](docs/test-matrix.md) maps the scenarios to expected status codes, state changes and response contracts.

## What the suite verifies

| Endpoint | Success cases | Negative and boundary cases |
|---|---|---|
| `GET /health` | 200, health JSON | — |
| `GET /tasks` | 200, empty and populated list | Unsupported method |
| `POST /tasks` | 201, default status, Location header, explicit status | Missing/invalid title, length boundary, invalid status, unknown field, malformed JSON, non-object JSON, unsupported media type, oversized request |
| `GET /tasks/{id}` | 200, newly created task | Missing task, unknown route |
| `PATCH /tasks/{id}` | 200, partial update and persistence | Empty patch, invalid status with no mutation, missing task |
| `DELETE /tasks/{id}` | 204, empty body, removal verified | Missing task |

### API contract

A valid task:

```json
{
  "id": 1,
  "title": "Validate checkout",
  "status": "pending"
}
```

The allowed statuses are `pending`, `in_progress`, and `done`. The service trims titles and requires 1–100 characters. The API returns errors as `{"error":"reason"}` with appropriate HTTP status codes. A failed validation does not update or create a record.

## Architecture

```text
┌─────────────────┐    real HTTP     ┌──────────────────────┐
│ test_api.py     │ ───────────────> │ api.py / HTTP router │
│ unittest/pytest │ <─────────────── │ JSON responses       │
└─────────────────┘                  └──────────┬───────────┘
                                               │
                                      ┌────────▼────────┐
                                      │ TaskStore       │
                                      │ in-memory state │
                                      └─────────────────┘
```

The tests are black-box at the HTTP boundary rather than just function calls. Each test starts and cleans up its own server to avoid dependencies between scenarios. Assertions check HTTP status, parsed JSON, selected headers, and persisted state.

## Repository contents

```text
api.py                       local API and validation rules
tests/test_api.py             23 automated HTTP contract scenarios
docs/test-matrix.md           scenario inventory and expected outcomes
.github/workflows/ci.yml      GitHub Actions test workflow
requirements-dev.txt         optional pytest dependency
```

## Design decisions and limitations

- The sample API stores records in memory and resets on restart. No external database, credentials or paid services are needed.
- This is a learning/demo API, not production infrastructure. Authentication, authorization, durable storage, load testing, rate limits, and deployment hardening are outside the tested scope.
- GitHub Actions is configured to run the dependency-free test suite against Python 3.10 and 3.12. The first published [GitHub Actions run](https://github.com/karampudivarun2005-arch/api-quality-lab/actions/runs/51735185853) completed successfully.
- Development assistance: this portfolio starter was created with AI assistance. Review and run the implementation locally before presenting it in an interview. The test results describe the code, not the owner's personal employment experience.

