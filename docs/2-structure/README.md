# Lab 2 — Structure and data

## Class diagram (domain model)

```mermaid
classDiagram
    direction LR
    class Student {
        name
        email
        group
    }
    class ClubPresident {
        name
        email
    }
    class Club {
        title
        description
        capacity
        /freeSpots
    }
    class Category {
        name
    }
    class MembershipRequest {
        submittedAt
        motivation
        status : MembershipRequestStatus
    }
    class MembershipRequestStatus {
        <<enumeration>>
        Submitted
        Approved
        Rejected
        Withdrawn
        Expired
    }
    ClubPresident "1" -- "0..*" Club : leads
    Student "1" -- "0..*" MembershipRequest : submits
    MembershipRequest "0..*" -- "1" Club : is for
    Club "0..*" -- "1..*" Category : belongs to
    MembershipRequest ..> MembershipRequestStatus
```

How to read it:

- A ClubPresident leads any number of Clubs; a club has exactly one club president.
- A Student submits any number of MembershipRequests over time; a membership request belongs to exactly one student.
- A MembershipRequest is for exactly one Club; a club receives any number of membership requests.
- A Club belongs to one or more Categories (Tech, Arts, Sports, Volunteering …); a category can include any number of clubs — many-to-many.
- `/freeSpots` is derived: the club's member capacity minus its approved membership requests. It is computed, not stored.
- There is no composition in this model: a membership request connects a student and a club, and must remain in the history even if the club stops accepting new members.

A rule that the diagram cannot show: a student has at most one active membership request (`Submitted` or `Approved`) per club, and at most three active membership requests across all clubs.

## ERD

```mermaid
erDiagram
    club_presidents ||--o{ clubs : leads
    students ||--o{ membership_requests : submits
    membership_requests }o--|| clubs : "is for"
    clubs ||--|{ club_categories : "belongs to"
    categories ||--o{ club_categories : groups
    students {
        integer id PK
        text name
        text email UK
        text group_name
    }
    club_presidents {
        integer id PK
        text name
        text email UK
    }
    clubs {
        integer id PK
        integer club_president_id FK
        text title
        text description
        integer capacity
    }
    categories {
        integer id PK
        text name UK
    }
    club_categories {
        integer club_id PK, FK
        integer category_id PK, FK
    }
    membership_requests {
        integer id PK
        integer student_id FK
        integer club_id FK
        text submitted_at
        text motivation
        text status
    }
    outbox {
        integer id PK
        text recipient
        text subject
        text created_at
        text sent_at
    }
```

*Note:* `outbox` holds e-mail notifications waiting to be sent when the external E-mail Service is unavailable (UC2, extension 6a). Because it is a technical table rather than a domain concept, it appears in the ERD and not in the domain class diagram.

## From the class diagram to the ERD

| In the class diagram | In the ERD | Rule used |
|---|---|---|
| class `Student` | table `students` | a class becomes a table; its name is plural and snake_case |
| *(domain classes show no identifier)* | `id` PK in every entity table | every table created from a class gets a primary key so other tables can reference it |
| `MembershipRequest.submittedAt` | `membership_requests.submitted_at` | an attribute becomes a column; camelCase in classes becomes snake_case in the database |
| `Student.group` | `students.group_name` | `group` is a reserved SQL keyword, so the column uses a safe descriptive name |
| `email` of a student or president; `name` of a category | `UK` (unique key) | a value that must not repeat across rows becomes a unique key |
| `ClubPresident "1" -- "0..*" Club` | `clubs.club_president_id` FK | one-to-many: the foreign key is placed on the "many" side |
| `Student "1" -- "0..*" MembershipRequest` | `membership_requests.student_id` FK | one-to-many: the foreign key is placed on the "many" side |
| `MembershipRequest "0..*" -- "1" Club` | `membership_requests.club_id` FK | one-to-many: the foreign key is placed on the "many" side |
| `Club "0..*" -- "1..*" Category` | table `club_categories (club_id, category_id)` | many-to-many: mapped to a join table with a two-column composite primary/foreign key |
| `status : MembershipRequestStatus` | `membership_requests.status` | an enumeration becomes a `text` column restricted to a fixed list of allowed values |
| `/freeSpots` | *(not stored)* | derived attribute: computed by a query when needed, never stored as a column |

**Rules the ERD keys cannot express — and where they will be enforced:**

- **At most one active membership request per student per club (BR-2):** enforced by a partial unique index in the database (`ON membership_requests (student_id, club_id) WHERE status IN ('Submitted', 'Approved')`) and checked in the API code.
- **At most three active membership requests per student across all clubs (BR-2):** enforced in the application business logic inside a database transaction before inserting a new request.
- **A club has at least one spot (`capacity >= 1`, BR-1) and approved requests never exceed capacity (BR-3):** `capacity >= 1` is enforced by a `CHECK` constraint in the database schema, while free-spot availability is checked by the code when submitting or approving a request.
- **A club belongs to at least one category (`1..*`):** enforced by the code when publishing a club so that the club and its category links are saved in the same transaction.
