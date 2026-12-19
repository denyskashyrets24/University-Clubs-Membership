import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "clubhub.db"


def connect(db_path=DEFAULT_DB_PATH):
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            group_name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS club_presidents (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS clubs (
            id INTEGER PRIMARY KEY,
            club_president_id INTEGER NOT NULL REFERENCES club_presidents(id),
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            capacity INTEGER NOT NULL CHECK (capacity >= 1)
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS club_categories (
            club_id INTEGER NOT NULL REFERENCES clubs(id),
            category_id INTEGER NOT NULL REFERENCES categories(id),
            PRIMARY KEY (club_id, category_id)
        );

        CREATE TABLE IF NOT EXISTS membership_requests (
            id INTEGER PRIMARY KEY,
            student_id INTEGER NOT NULL REFERENCES students(id),
            club_id INTEGER NOT NULL REFERENCES clubs(id),
            submitted_at TEXT NOT NULL,
            motivation TEXT NOT NULL,
            status TEXT NOT NULL CHECK (
                status IN ('Submitted', 'Approved', 'Rejected', 'Withdrawn', 'Expired')
            )
        );

        -- BR-2: at most one active membership request per student per club
        CREATE UNIQUE INDEX IF NOT EXISTS one_active_request_per_club
        ON membership_requests (student_id, club_id)
        WHERE status IN ('Submitted', 'Approved');

        CREATE TABLE IF NOT EXISTS outbox (
            id INTEGER PRIMARY KEY,
            recipient TEXT NOT NULL,
            subject TEXT NOT NULL,
            created_at TEXT NOT NULL,
            sent_at TEXT
        );
        """
    )
    seed_demo_data(conn)


def seed_demo_data(conn):
    existing = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    if existing > 0:
        return

    with conn:
        conn.executemany(
            "INSERT INTO students (id, name, email, group_name) VALUES (?, ?, ?, ?)",
            [
                (1, "Olena Kovalenko", "olena.k@univ.edu", "CS-21"),
                (2, "Taras Bondarenko", "taras.b@univ.edu", "CS-22"),
            ],
        )
        conn.executemany(
            "INSERT INTO club_presidents (id, name, email) VALUES (?, ?, ?)",
            [
                (1, "Maksym Melnyk", "maksym.m@univ.edu"),
                (2, "Iryna Shevchenko", "iryna.s@univ.edu"),
            ],
        )
        conn.executemany(
            "INSERT INTO categories (id, name) VALUES (?, ?)",
            [
                (1, "Tech"),
                (2, "Arts"),
                (3, "Sports"),
                (4, "Volunteering"),
            ],
        )
        conn.executemany(
            "INSERT INTO clubs (id, club_president_id, title, description, capacity) VALUES (?, ?, ?, ?, ?)",
            [
                (1, 1, "Robotics Lab", "Building autonomous drones and rovers.", 2),
                (2, 1, "AI Reading Group", "Weekly paper discussions on machine learning.", 5),
                (3, 2, "Drama Studio", "Student theater productions and workshops.", 1),
                (4, 2, "Eco Volunteers", "Campus sustainability and charity initiatives.", 4),
            ],
        )
        conn.executemany(
            "INSERT INTO club_categories (club_id, category_id) VALUES (?, ?)",
            [
                (1, 1),
                (2, 1),
                (3, 2),
                (4, 4),
            ],
        )
        # Pre-fill the 1 available spot in Drama Studio (club_id=3) to test extension 4c
        conn.execute(
            """
            INSERT INTO membership_requests (id, student_id, club_id, submitted_at, motivation, status)
            VALUES (1, 2, 3, '2026-12-01T10:00:00+00:00', 'Love acting on stage.', 'Approved')
            """
        )