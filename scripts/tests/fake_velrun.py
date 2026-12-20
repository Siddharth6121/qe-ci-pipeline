"""A tiny stand-in for the VELRUN API (the same routes and shapes as the real
backend), so the pipeline client can be tested without the platform."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make(scenario="pass", polls_running=2, token="good-pat"):
    state = {"polls": 0, "started": False, "seen_auth": []}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, obj=None, raw=None, ctype="application/json"):
            body = raw if raw is not None else json.dumps(obj or {}).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _json(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")

        def do_POST(self):
            if self.path == "/api/auth/pat":
                if scenario == "not_allowed":
                    return self._send(403, {"error": {"code": "not_allowed",
                                                      "message": "This account doesn't have access."}})
                if self._json().get("token") != token:
                    return self._send(400, {"error": {"code": "pat_refused", "message": "Token refused."}})
                return self._send(200, {"access_token": "sess-123", "token_type": "Bearer"})
            if self.path.endswith("/run"):
                state["seen_auth"].append(self.headers.get("Authorization"))
                if self.headers.get("Authorization") != "Bearer sess-123":
                    return self._send(401, {"error": {"code": "unauthorized", "message": "no"}})
                state["started"] = True
                return self._send(202, {"run": {"run_no": 7, "label": "R-7", "status": "running"}})
            self._send(404, {"error": {"code": "nf", "message": "not found"}})

        def do_GET(self):
            if self.path.endswith("/runs/7"):
                state["polls"] += 1
                running = state["polls"] <= polls_running or scenario == "hang"
                bad = scenario == "fail"
                status = "running" if running else ("failed" if bad else "passed")
                tiles = {"passed": 0 if running else (1 if bad else 2), "failed": 0 if running or not bad else 1,
                         "blocked": 0, "skipped": 0}
                results = [{"tc_id": "TC_1", "title": "Login works", "verdict": None if running else "passed",
                            "report": not running, "duration_s": 3},
                           {"tc_id": "TC_2", "title": "Checkout works",
                            "verdict": None if running else ("failed" if bad else "passed"),
                            "report": not running, "duration_s": 5}]
                return self._send(200, {"run": {"run_no": 7, "label": "R-7", "status": status},
                                        "tiles": tiles, "groups": [{"story_key": "US_1", "results": results}]})
            if "/report" in self.path:
                return self._send(200, raw=b"<html>report</html>", ctype="text/html")
            self._send(404, {"error": {"code": "nf", "message": "not found"}})

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, state
