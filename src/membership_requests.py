import sqlite3
from datetime import datetime, timezone


class NotAllowed(Exception):
    def __init__(self, message, existing=None):
        super().__init__(message)
        self.message = message
        self.existing = existing


class NotFound(Exception):
    pass


# Single place deciding all state transitions of MembershipRequest (Lab 3)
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


def _format_request(row):
    return {
        "id": row["id"],
        "studentId": row["student_id"],
        "clubId": row["club_id"],
        "submittedAt": row["submitted_at"],
        "motivation": row["motivation"],
        "status": row["status"],
    }


def free_spots(db, club_id):
    club = db.execute("SELECT capacity FROM clubs WHERE id = ?", (club_id,)).fetchone()
    if club is None:
        raise NotFound("no such club")
    approved_count = db.execute(
        "SELECT COUNT(*) FROM membership_requests WHERE club_id = ? AND status = 'Approved'",
        (club_id,),
    ).fetchone()[0]
    return club["capacity"] - approved_count


def active_request_for_club(db, student_id, club_id):
    row = db.execute(
        """
        SELECT * FROM membership_requests
        WHERE student_id = ? AND club_id = ? AND status IN ('Submitted', 'Approved')
        """,
        (student_id, club_id),
    ).fetchone()
    return _format_request(row) if row else None


def active_requests_count(db, student_id):
    return db.execute(
        """
        SELECT COUNT(*) FROM membership_requests
        WHERE student_id = ? AND status IN ('Submitted', 'Approved')
        """,
        (student_id,),
    ).fetchone()[0]


def get(db, request_id):
    row = db.execute("SELECT * FROM membership_requests WHERE id = ?", (request_id,)).fetchone()
    if row is None:
        raise NotFound("no such membership request")
    return _format_request(row)


def list_clubs(db):
    rows = db.execute(
        """
        SELECT c.id, c.title, c.description, c.capacity, cp.name AS president_name
        FROM clubs c
        JOIN club_presidents cp ON cp.id = c.club_president_id
        ORDER BY c.id
        """
    ).fetchall()
    result = []
    for r in rows:
        result.append(
            {
                "id": r["id"],
                "title": r["title"],
                "description": r["description"],
                "president": r["president_name"],
                "capacity": r["capacity"],
                "freeSpots": free_spots(db, r["id"]),
            }
        )
    return result


def _notify(db, recipient, subject, now):
    # Extension 6a & ADR-001: store notification in outbox inside the same transaction
    db.execute(
        "INSERT INTO outbox (recipient, subject, created_at, sent_at) VALUES (?, ?, ?, NULL)",
        (recipient, subject, now.isoformat()),
    )


def apply(db, student_id, club_id, motivation, now=None):
    """UC2 Apply for Club Membership, steps 4 to 6 of the main success scenario."""
    now = now or datetime.now(timezone.utc)
    if not motivation or not str(motivation).strip():
        raise NotAllowed("motivation is required")

    with db:
        student = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        club = db.execute(
            """
            SELECT c.*, cp.email AS president_email
            FROM clubs c
            JOIN club_presidents cp ON cp.id = c.club_president_id
            WHERE c.id = ?
            """,
            (club_id,),
        ).fetchone()
        if student is None or club is None:
            raise NotFound("no such student or club")

        # Extension 4a: student already has an active request for this club
        existing = active_request_for_club(db, student_id, club_id)
        if existing:
            raise NotAllowed(
                "the student already has an active membership request for this club",
                existing=existing,
            )

        # Extension 4b: student already has 3 active requests across all clubs (BR-2)
        if active_requests_count(db, student_id) >= 3:
            raise NotAllowed("the student already has three active membership requests")

        # Extension 4c: club has no free spots (BR-1)
        if free_spots(db, club_id) <= 0:
            raise NotAllowed("the club has no free spots")

        try:
            cursor = db.execute(
                """
                INSERT INTO membership_requests (student_id, club_id, submitted_at, motivation, status)
                VALUES (?, ?, ?, ?, 'Submitted')
                """,
                (student_id, club_id, now.isoformat(), motivation.strip()),
            )
        except sqlite3.IntegrityError:
            raise NotAllowed(
                "the student already has an active membership request for this club",
                existing=active_request_for_club(db, student_id, club_id),
            ) from None

        _notify(
            db,
            club["president_email"],
            f"New membership request from {student['name']} for '{club['title']}'",
            now,
        )
        return get(db, cursor.lastrowid)