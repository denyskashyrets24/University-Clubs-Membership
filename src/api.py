import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

import db as database
import membership_requests


class ClubHubHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, payload):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/")
        conn = database.connect()
        try:
            if path == "/clubs":
                self._send_json(200, membership_requests.list_clubs(conn))
            elif path.startswith("/membership-requests/"):
                raw_id = path.split("/")[-1]
                if not raw_id.isdigit():
                    self._send_json(400, {"error": "invalid request id"})
                    return
                item = membership_requests.get(conn, int(raw_id))
                self._send_json(200, item)
            else:
                self._send_json(404, {"error": "not found"})
        except membership_requests.NotFound as exc:
            self._send_json(404, {"error": str(exc)})
        finally:
            conn.close()

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/")
        if path != "/membership-requests":
            self._send_json(404, {"error": "not found"})
            return

        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(400, {"error": "invalid JSON"})
            return

        student_id = data.get("studentId")
        club_id = data.get("clubId")
        motivation = data.get("motivation")
        if student_id is None or club_id is None or motivation is None:
            self._send_json(400, {"error": "studentId, clubId, and motivation are required"})
            return

        conn = database.connect()
        try:
            created = membership_requests.apply(conn, student_id, club_id, motivation)
            self._send_json(201, created)
        except membership_requests.NotFound as exc:
            self._send_json(404, {"error": str(exc)})
        except membership_requests.NotAllowed as exc:
            payload = {"error": exc.message}
            if exc.existing is not None:
                payload["existing"] = exc.existing
            self._send_json(409, payload)
        finally:
            conn.close()


def run(host="127.0.0.1", port=8000):
    conn = database.connect()
    database.init_db(conn)
    conn.close()
    server = HTTPServer((host, port), ClubHubHandler)
    print(f"ClubHub API listening on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()