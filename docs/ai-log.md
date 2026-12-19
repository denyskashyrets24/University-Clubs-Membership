# AI log

One short entry per lab — a few honest lines are enough.
If you did not use AI in a lab, write one line instead: "Lab 2 — AI not used."
Never give an AI tool passwords, keys or other people's personal data.

## Lab 1 — 2026-12-19

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Provided my draft system description, `use-case-diagram.puml`, and `UC2 Apply for Club Membership` specification, asking to check naming consistency, verb + noun use case names, actor placement, and missing extensions against the Lab 1 checklist. |
| **What I accepted** | Added extension `4b` (enforcing the 3-club active request limit from BR-2) and `6a` (handling temporary E-mail Service unavailability), and verified the rendered `use-case-diagram.svg` on PlantUML and GitHub. |
| **What I rejected, and why** | Rejected adding extra administrative use cases such as `Edit Club Profile` and `View Request History` to keep the diagram focused on the 5 core user goals and avoid turning it into a CRUD list. |

## Lab 2 — 2026-12-19

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Provided my `UC2` specification, domain class diagram, and ERD in Mermaid, asking to verify multiplicities, foreign key placement, derived attributes, and rules that keys cannot express. |
| **What I accepted** | Kept `/freeSpots` as a derived attribute (not stored as a column in `clubs`), verified the `club_categories` join table and crow's-foot notation in Mermaid Preview, and documented the partial unique index for active requests per student per club. |
| **What I rejected, and why** | Rejected introducing a `Notification` domain class in the class diagram because e-mail queuing (`outbox`) is an implementation detail rather than a domain concept talked about by users. |

## Lab 3 — 2026-12-19

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Provided my sequence diagram for `UC2 Apply for Club Membership`, state machine for `MembershipRequest`, and state-event table, asking to check message replies, alignment with Lab 1–2 names, and race-condition cells. |
| **What I accepted** | Confirmed finding `F1` (`Approved --> Withdrawn` so students can leave a club and free up a spot per BR-5) and `F2` (`Withdrawn × approve -> reject` to prevent approving a just-withdrawn request), and added explicit `alt` branches for `4a`, `4b`, and `4c`. |
| **What I rejected, and why** | Rejected adding an intermediate `UnderReview` state because `MembershipRequestStatus` in Lab 2 defines five concrete states (`Submitted`, `Approved`, `Rejected`, `Withdrawn`, `Expired`) and adding another state would break model consistency. |

## Lab 4 — 2026-12-19

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Provided my Structurizr DSL (`workspace.dsl`) and `ADR-001` draft, asking to verify consistency with Lab 1 actors and Lab 3 participants, relationship labels, and trade-offs in the decision record. |
| **What I accepted** | Clarified container responsibilities in the table (keeping all business rules in the Python `API` container), added concrete negative consequences to `ADR-001` (delivery delay and duplicate risk), and exported `context.svg` and `containers.svg` in light mode from Structurizr Playground. |
| **What I rejected, and why** | Rejected adding a separate message broker container (such as RabbitMQ) for sending e-mails because a transactional `outbox` table in SQLite avoids extra infrastructure and dual-write complexity for a system of this size. |

## Lab 5 — 2026-12-19

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Provided my Python vertical slice (`src/db.py`, `src/membership_requests.py`, `src/api.py`), unit tests (`tests/test_state_machine.py`), and the `Code against the models` comparison table to check consistency across all five labs. |
| **What I accepted** | Fixed the `409 Conflict` response for extension `4a` so it returns the `existing` membership request object as required by UC2, verified all 20 `(state, event)` pairs in `unittest`, and tested persistence across server restarts using `curl`. |
| **What I rejected, and why** | Rejected implementing an HTML frontend and a live SMTP e-mail sender in this iteration so the MVP stays focused on one clean vertical slice from the REST API to SQLite, documenting those omissions honestly in the comparison table. |
