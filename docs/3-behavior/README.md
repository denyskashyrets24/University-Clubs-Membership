# Lab 3 — Behavior

## Sequence diagram: UC2 Apply for Club Membership

```mermaid
sequenceDiagram
    actor Student
    participant Web as Web App
    participant API
    participant DB as Database
    participant Mail as E-mail Service

    Note over Student, Web: the list of open clubs is on the screen (steps 1–2)
    Student->>Web: apply(club, motivation)
    Web->>API: POST /membership-requests
    API->>DB: read the club, its approved requests, and the student's active requests
    DB-->>API: rows
    alt the student already has an active request for this club (4a)
        API-->>Web: 409 Conflict, with the existing request
        Web-->>Student: shows the existing request
    else the student already has 3 active requests across clubs (4b)
        API-->>Web: 409 Conflict, with the reason
        Web-->>Student: shows the three-club limit message
    else the club has no free spots (4c)
        API-->>Web: 409 Conflict, with the reason
        Web-->>Student: shows the reason
    else the request is allowed
        API->>DB: insert the membership request (Submitted) and the e-mail for the club president
        DB-->>API: saved
        API-->>Web: 201 Created, with the membership request
        Web-->>Student: shows the membership request and its status
    end
    Note over API, Mail: later, outside this request
    API-)Mail: send "New membership request" to the club president
```

How it follows the use case:

| Use case | In the diagram |
|---|---|
| steps 1–2: student chooses a club, system shows its details | not drawn: the note at the top says where the diagram starts (loaded earlier via `GET /clubs` in UC1 Browse Clubs) |
| steps 3–4: student submits motivation, system checks the rules | `apply`, `POST /membership-requests`, and reading the club and active requests from the database |
| extension 4a: student already has an active request for this club | first branch of `alt`: `409 Conflict, with the existing request` |
| extension 4b: student already has 3 active requests across clubs | second branch of `alt`: `409 Conflict, with the reason` |
| extension 4c: club has no free spots | third branch of `alt`: `409 Conflict, with the reason` |
| steps 5 and 7: store the request and show it to the student | fourth branch of `alt`: `insert`, `201 Created, with the membership request` |
| step 6 and extension 6a: notify president by e-mail, even if e-mail is down | e-mail is stored in `outbox` inside the same transaction and sent later via an asynchronous message (`-)`) |

## State machine: MembershipRequest

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Submitted : apply / notify club president
    Submitted --> Approved : approve [club has a free spot] / notify student
    Submitted --> Rejected : reject / notify student
    Submitted --> Withdrawn : withdraw / notify club president
    Submitted --> Expired : after(7 days) / notify student
    Approved --> Withdrawn : withdraw / notify club president
    Rejected --> [*]
    Withdrawn --> [*]
    Expired --> [*]
```

The states are the values of `MembershipRequestStatus` in the [class diagram](../2-structure/README.md).

## State-event table

Every state meets every event. A cell says what happens: **→ State** (a transition), **reject** (the user gets an error, nothing changes), **ignore** (nothing changes, no error) or **n/a** (the event cannot occur in this state). No cell stays empty.

| State \ Event | approve | reject | withdraw | after(7 days) |
|---|---|---|---|---|
| **Submitted** | → Approved, if the club has a free spot; else reject | → Rejected | → Withdrawn | → Expired |
| **Approved** | reject | reject | → Withdrawn (F1) | n/a |
| **Rejected** | reject | reject | reject | n/a |
| **Withdrawn** | reject (F2) | reject | reject | n/a |
| **Expired** | reject | reject | reject | n/a |

*Note:* `n/a` is used for `after(7 days)` in non-Submitted states because the 7-day response timer runs only while a request is awaiting a decision in `Submitted`.

## Findings

| # | Cell | What the table showed | Decision |
|---|---|---|---|
| **F1** | Approved × withdraw | The initial diagram had no transition out of `Approved`. However, a student may decide to leave a club after being approved (BR-5), and without this transition the spot would stay occupied forever. | Allowed. Added transition `Approved --> Withdrawn : withdraw / notify club president`. The club gains a free spot again because `/freeSpots` is computed from `Approved` requests. |
| **F2** | Withdrawn × approve | A club president might open an outdated list of pending requests and click approve just seconds after the student withdrew the request. | Reject with `409 Conflict` (`'approve' is not allowed when the membership request is Withdrawn`). The API must check the current state in the database at the moment of the update. |

## Tests that follow from the model

| Test | Events | Expected | Covers |
|---|---|---|---|
| TC1 | `apply`, `approve` | `Approved` | the main path |
| TC2 | two students apply to a club with 1 spot; `approve` first, `approve` second | second `approve` is rejected; request stays `Submitted` | the guard `[club has a free spot]` |
| TC3 | `apply`, `approve`, `withdraw` | `Withdrawn`; club has a free spot again | finding F1 |
| TC4 | `apply`, `withdraw`, `approve` | `approve` is rejected; request stays `Withdrawn` | finding F2 |
| TC5 | `apply`, 7 days pass | `Expired` | the time event `after(7 days)` |
