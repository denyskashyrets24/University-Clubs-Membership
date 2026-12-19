# ClubHub

ClubHub is a small web system for managing student club memberships at a university. Club presidents publish open clubs across one or more categories (tech, arts, sports, volunteering …); students apply to join a club; the club president approves or rejects each membership request. Today this is done through scattered forms and messenger chats: clubs exceed their member limits, duplicate applications get lost, and students wait weeks without knowing their status.

| | |
|---|---|
| **Author** | *Kashyrets Denys, ІПЗ-32* |
| **Roles** | Student, Club President |
| **Main use case** | UC2 Apply for Club Membership |
| **Entity with a life cycle** | MembershipRequest: Submitted → Approved, Rejected, Withdrawn or Expired |
| **External system** | E-mail Service (simulated: the code stores each e-mail in a table instead of sending it) |

## Labs

| Lab | What is in it | Page |
|---|---|---|
| 1 — Requirements | use case diagram; specification of UC2 | [docs/1-requirements](docs/1-requirements/README.md) |
| 2 — Structure and data | class diagram; ERD; how one maps to the other | [docs/2-structure](docs/2-structure/README.md) |
| 3 — Behavior | sequence diagram of UC2; state machine of MembershipRequest; state-event table with findings | [docs/3-behavior](docs/3-behavior/README.md) |
| 4 — Architecture | C4 model: system context and container views; one decision record | [docs/4-architecture](docs/4-architecture/README.md) |
| 5 — Build and check | the code of UC2, its tests, and the code compared with the models | [docs/5-build](docs/5-build/README.md) |

How AI was used: [docs/ai-log.md](docs/ai-log.md).

## Run the code

Python 3.10 or newer; nothing to install.

```bash
python3 src/api.py
```

```bash
python3 -m unittest discover -s tests -v
```

Details and example requests: [docs/5-build](docs/5-build/README.md#how-to-run-it).

## Business rules

| # | Rule |
|---|---|
| BR-1 | A club has a fixed member capacity, at least one. Its *free spots* are its capacity minus its approved membership requests. |
| BR-2 | A student has at most one *active* membership request per club, and at most three *active* requests across all clubs (Submitted or Approved). |
| BR-3 | A club president can approve a membership request only while the club has a free spot. |
| BR-4 | A membership request that gets no answer within 7 days expires, so that the student can apply elsewhere. |
| BR-5 | A student can withdraw a membership request while it is Submitted or Approved. |
