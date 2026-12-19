# Lab 5 — Build and check

## What was built

One vertical slice — the main use case **UC2 Apply for Club Membership**, from an HTTP API request down to an SQLite database, together with the state transition table of `MembershipRequest` and its automated tests.

| File | What it is | Model it follows |
|---|---|---|
| `src/api.py` | HTTP REST API (`GET /clubs`, `POST /membership-requests`, `GET /membership-requests/{id}`) | Sequence diagram (`POST /membership-requests` and `409`/`201` responses, Lab 3) & Container view (`API` container in Python, Lab 4) |
| `src/membership_requests.py` | Business rules (`apply()`) and the single state transition table (`TRANSITIONS`, `next_state()`) | Use case specification UC2 (Lab 1), State machine & state-event table (Lab 3) |
| `src/db.py` | SQLite schema creation, constraints, partial unique index, and demo data | ERD and mapping rules (Lab 2), `Database` container in SQLite (Lab 4) |
| `tests/test_state_machine.py` | Unit tests covering all transitions, rejected state-event pairs, and UC2 extensions `4a`, `4b`, `4c` | State-event table & findings `F1`/`F2` (Lab 3), UC2 extensions (Lab 1) |

## How to run it

Python 3.10 or newer; no external libraries to install.

Start the API server (creates `clubhub.db` with demo students, club presidents, and clubs):

```bash
python3 src/api.py
```

Run the automated tests:

```bash
python3 -m unittest discover -s tests -v
```

*(Note: on Windows Command Prompt or PowerShell, use `python` or `py` instead of `python3`, and run `curl` commands in Git Bash.)*

**Example 1 — Main success scenario (`201 Created`):**

```bash
curl -X POST [http://127.0.0.1:8000/membership-requests](http://127.0.0.1:8000/membership-requests) \
  -H "Content-Type: application/json" \
  -d '{"studentId": 1, "clubId": 1, "motivation": "I want to build autonomous drones."}'
```

Response (`201 Created`):

```json
{
  "id": 2,
  "studentId": 1,
  "clubId": 1,
  "submittedAt": "2026-12-19T08:00:00.000000+00:00",
  "motivation": "I want to build autonomous drones.",
  "status": "Submitted"
}
```

**Example 2 — Refused by extension 4a (`409 Conflict` when applying twice to the same club):**

```bash
curl -X POST [http://127.0.0.1:8000/membership-requests](http://127.0.0.1:8000/membership-requests) \
  -H "Content-Type: application/json" \
  -d '{"studentId": 1, "clubId": 1, "motivation": "Applying again."}'
```

Response (`409 Conflict`):

```json
{
  "error": "the student already has an active membership request for this club",
  "existing": {
    "id": 2,
    "studentId": 1,
    "clubId": 1,
    "submittedAt": "2026-12-19T08:00:00.000000+00:00",
    "motivation": "I want to build autonomous drones.",
    "status": "Submitted"
  }
}
```

## The state machine in the code

All transitions of `MembershipRequest` are decided in one place — `TRANSITIONS` and `next_state()` in `src/membership_requests.py`:

```python
TRANSITIONS = {
    ("Submitted", "approve"): "Approved",   # guard: [club has a free spot]
    ("Submitted", "reject"): "Rejected",
    ("Submitted", "withdraw"): "Withdrawn",
    ("Submitted", "expire"): "Expired",
    ("Approved", "withdraw"): "Withdrawn",  # finding F1
}


def next_state(state, event):
    """The only place that decides whether an event is allowed in a state."""
    if (state, event) not in TRANSITIONS:
        raise NotAllowed(f"'{event}' is not allowed when the membership request is {state}")
    return TRANSITIONS[(state, event)]
```

## Code against the models

Each row compares one thing in the models with the code. **Convergence** — the code is as designed. **Divergence** — the code has something the models do not. **Absence** — the models have something the code does not. Every difference has a decision: fix the code, fix the model, or accept it with a reason.

| # | In the models | In the code | Verdict | Decision |
|---|---|---|---|---|
| 1 | Class `MembershipRequest`, table `membership_requests`, states `Submitted`, `Approved`, `Rejected`, `Withdrawn`, `Expired` (Labs 1–2) | Table `membership_requests` in `src/db.py`, `CHECK (status IN ...)` and `TRANSITIONS` in `src/membership_requests.py` use the exact same names | **convergence** | Confirmed: naming is consistent across all layers. |
| 2 | Class diagram attributes use camelCase (`submittedAt`), while ERD columns use snake_case (`submitted_at`) (Lab 2) | `src/db.py` stores `submitted_at`, `student_id`, `club_id`, while `_format_request()` in `src/membership_requests.py` serializes JSON fields as `submittedAt`, `studentId`, `clubId` | **convergence** | Confirmed: database columns follow ERD conventions and API payloads follow domain model attributes. |
| 3 | UC2 extension `4a`: system refuses the duplicate request and shows the existing one (Lab 1 & Lab 3) | First draft of `apply()` raised `NotAllowed` with text only; updated `NotAllowed` and `src/api.py` so `409 Conflict` returns both `error` and `existing` | **divergence** (repaired) | **Fixed the code:** `409 Conflict` now includes the `existing` membership request object as specified in UC2 and the sequence diagram. |
| 4 | State machine has 5 transitions including `Approved --> Withdrawn` from finding `F1` (Lab 3) | `TRANSITIONS` in `src/membership_requests.py` defines the exact same 5 pairs and `tests/test_state_machine.py` verifies all 20 `(state, event)` combinations | **convergence** | Confirmed: code transition table matches the state machine diagram and state-event table. |
| 5 | Trigger `after(7 days)` in the state machine (Lab 3) and `BR-4` | No background scheduler triggers `expire` automatically after 7 days; only `("Submitted", "expire")` exists in `TRANSITIONS` | **absence** | **Accept for the MVP:** automatic time-based expiration is deferred to a scheduled job; requests do not auto-expire while the API is idle. |
| 6 | Container `Web App` (`HTML, JavaScript`) in C4 Container view (Lab 4) | Not built: the vertical slice is driven via HTTP requests (`curl`) and automated unit tests | **absence** | **Accept for the MVP:** building the API vertical slice first validates all rules and persistence before adding browser pages. |
| 7 | External system `E-mail Service` (`SMTP`) in Use Case, Sequence, and C4 diagrams (Labs 1, 3, 4) | `_notify()` in `src/membership_requests.py` inserts rows into `outbox` (`sent_at = NULL`), and no SMTP sender daemon transmits them | **absence** | **Accept for the MVP:** external e-mail delivery is simulated via the `outbox` table as decided in `ADR-001`. |
| 8 | UC2 precondition: *"The student is signed in"* (Lab 1) | No authentication or session check in `src/api.py`; `studentId` is accepted directly in the JSON request body | **absence** | **Accept for the MVP only:** authentication is out of scope for the single-slice prototype, though in production `studentId` must come from a verified session. |
| 9 | API endpoints `GET /clubs` and `GET /membership-requests/{id}` and HTTP `400`/`404` responses in `src/api.py` | Not shown in the Lab 3 sequence diagram (which covers only `POST /membership-requests` with `201` and `409`) | **divergence** | **Accept with a reason:** `GET /clubs` supports UC1 (`Browse Clubs`), `GET /membership-requests/{id}` lets users verify persistence after restart, and `400`/`404` handle malformed input. |

**What the comparison showed.** The code and models agree on all domain names, database tables, constraints, business rules (`BR-1`–`BR-3`), and the 5 transitions of `MembershipRequest`. One divergence found during testing (missing `existing` payload in `409 Conflict` for extension `4a`) was fixed in the code, while the unbuilt `Web App`, authentication, scheduled expiry job, and live SMTP sender are documented as deliberate MVP boundaries.
