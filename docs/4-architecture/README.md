# Lab 4 — Architecture

The model is one text file: [workspace.dsl](workspace.dsl) (Structurizr DSL). Both pictures below are **views of that
one model**, exported from it.

## System context view

![System context view](context.svg)

## Container view

![Container view](containers.svg)

| Container | Technology | What it is responsible for |
|---|---|---|
| **Web App** | HTML, JavaScript | the pages that students and club presidents see; no business rules |
| **API** | Python | every business rule: who may apply, the 3-club limit, free spots, and the life cycle of a membership request |
| **Database** | SQLite | everything the system must remember, including the e-mails that wait to be sent |

## ADR-001 — E-mails are stored first and sent later

**Status:** accepted

**Context.** When a student submits a membership request, the club president must be notified by e-mail (UC2, step 6). The E-mail Service is an external system that can be slow or temporarily unavailable. Extension 6a requires that the membership request is still saved and the e-mail is delivered later. During club recruitment weeks, many students apply at the same time, which is when external service delays hurt most.

**Decision.** The API does not call the E-mail Service synchronously while the student waits for a response. Instead, it writes the e-mail notification into the `outbox` table within the same database transaction as the membership request. A background worker inside the API reads unsent rows from `outbox`, sends them through the E-mail Service, marks them as sent, and retries on failure.

**Consequences.**

- ✓ A membership request is never lost or rejected due to an E-mail Service outage.
- ✓ Response time for the student is fast because the API does not wait for an external SMTP connection.
- ✗ The club president may receive the notification with a short delay.
- ✗ Adds an extra technical table (`outbox`) and a background sending loop that must be monitored so unsent e-mails do not pile up unnoticed.
- ✗ Duplicate notifications can occasionally happen if the worker crashes after sending an e-mail but before updating `sent_at`.

**Alternatives that were rejected.** Sending the e-mail directly inside the `POST /membership-requests` handler is simpler, but any slowdown or outage in the E-mail Service would fail or block the student's request. Firing a background thread without saving to `outbox` avoids blocking the user, but loses notifications if the API restarts or the external service is down. Introducing a separate message broker (such as RabbitMQ) adds another container to deploy and monitor and creates a dual-write consistency risk between the database and the broker.
