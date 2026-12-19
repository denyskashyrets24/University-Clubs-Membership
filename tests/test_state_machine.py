import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import db as database
import membership_requests


class TestStateMachineAndUseCase(unittest.TestCase):
    def test_every_transition_of_the_diagram(self):
        self.assertEqual(membership_requests.next_state("Submitted", "approve"), "Approved")
        self.assertEqual(membership_requests.next_state("Submitted", "reject"), "Rejected")
        self.assertEqual(membership_requests.next_state("Submitted", "withdraw"), "Withdrawn")
        self.assertEqual(membership_requests.next_state("Submitted", "expire"), "Expired")
        # Finding F1: student can withdraw after being approved
        self.assertEqual(membership_requests.next_state("Approved", "withdraw"), "Withdrawn")

    def test_every_other_pair_is_rejected(self):
        states = ["Submitted", "Approved", "Rejected", "Withdrawn", "Expired"]
        events = ["approve", "reject", "withdraw", "expire"]
        allowed = set(membership_requests.TRANSITIONS)
        self.assertEqual(len(allowed), 5)

        for state in states:
            for event in events:
                if (state, event) not in allowed:
                    with self.assertRaises(
                        membership_requests.NotAllowed, msg=f"{state} x {event}"
                    ):
                        membership_requests.next_state(state, event)

    def test_apply_main_scenario_and_extensions(self):
        conn = database.connect(":memory:")
        database.init_db(conn)

        # Main success scenario: student 1 applies to club 1 (Robotics Lab)
        req1 = membership_requests.apply(conn, 1, 1, "I want to build autonomous drones.")
        self.assertEqual(req1["status"], "Submitted")

        # Outbox notification created in the same transaction (ADR-001)
        outbox_count = conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0]
        self.assertEqual(outbox_count, 1)

        # Extension 4a: duplicate active request for the same club
        with self.assertRaises(membership_requests.NotAllowed) as ctx_4a:
            membership_requests.apply(conn, 1, 1, "Second attempt.")
        self.assertEqual(ctx_4a.exception.existing["id"], req1["id"])

        # Extension 4c: Drama Studio (club 3) has capacity 1 and is already full
        with self.assertRaises(membership_requests.NotAllowed) as ctx_4c:
            membership_requests.apply(conn, 1, 3, "I love theater.")
        self.assertIn("no free spots", ctx_4c.exception.message)

        # Extension 4b: student 1 fills remaining 2 active slots (clubs 2 and 4), then hits 3-club limit
        membership_requests.apply(conn, 1, 2, "Interested in ML papers.")
        membership_requests.apply(conn, 1, 4, "Want to help with eco events.")
        conn.execute(
            "INSERT INTO clubs (id, club_president_id, title, description, capacity) VALUES (5, 1, 'Chess Club', 'Weekly blitz', 10)"
        )
        with self.assertRaises(membership_requests.NotAllowed) as ctx_4b:
            membership_requests.apply(conn, 1, 5, "Love chess.")
        self.assertIn("three active", ctx_4b.exception.message)

        conn.close()


if __name__ == "__main__":
    unittest.main()