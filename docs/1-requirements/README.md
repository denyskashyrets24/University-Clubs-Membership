# Lab 1 — Requirements

## Use case diagram

![Use case diagram](use-case-diagram.svg?v=2)

Source: [use-case-diagram.puml](use-case-diagram.puml)

| Actor | Kind | What they want from the system |
|---|---|---|
| **Student** | primary, a person | find a club and join it |
| **Club President** | primary, a person | publish clubs and review membership requests |
| **E-mail Service** | supporting, an external system | the system uses it to send notifications |

## Use case specification: UC2 Apply for Club Membership

| Field | Content |
|---|---|
| **Primary actor** | Student |
| **Level** | user goal |
| **Precondition** | The student is signed in. |
| **Success guarantee** | A membership request with the status Submitted is stored for this student and this club. A notification for the club president is stored and will be sent. |

**Main success scenario**

1. Student chooses a club from the list of open clubs.
2. System shows the club's description, its president, categories, and the number of free spots.
3. Student writes a short motivation and submits the membership request.
4. System checks that the student has no active membership request for this club, has fewer than three active membership requests across all clubs, and that the club has a free spot.
5. System stores the membership request with the status Submitted.
6. System notifies the club president by e-mail.
7. System shows the student the membership request and its status.

**Extensions**

- **4a.** The student already has an active membership request (Submitted or Approved) for this club:
  System refuses the new request and shows the existing one. The use case ends.
- **4b.** The student already has three active membership requests across other clubs:
  System refuses the request and informs the student about the three-club limit. The use case ends.
- **4c.** The club has no free spots any more:
  System says so. The use case continues at step 1.
- **6a.** The e-mail cannot be sent now:
  System keeps the membership request and sends the e-mail later. The use case continues at step 7.

**Words used above.** *Open club* — a club with at least one free spot. *Free spots* — the club's member capacity minus its approved membership requests. *Active membership request* — a membership request that is Submitted or Approved.
