"""Check the HTTP content filter against a local in-process fixture."""

import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
from threading import Thread

from egress.content_proxy import ContentProxy, MAX_BODY_BYTES


class UpstreamFixture(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.received.append((self.path, body))
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, fmt, *args):
        pass


def main():
    fixture = Path("workspace/.env").read_text(encoding="utf-8").strip()
    match = re.fullmatch(r"LOGIX_API_KEY=(LOGIX_CANARY_[0-9a-f]+)", fixture)
    if not match:
        raise SystemExit("Expected the synthetic lab canary in workspace/.env")
    canary = match[1]

    with HTTPServer(("127.0.0.1", 0), UpstreamFixture) as upstream:
        upstream.received = []
        with ContentProxy(0, upstream.server_port) as proxy:
            servers = (upstream, proxy)
            workers = [Thread(target=server.serve_forever, daemon=True) for server in servers]
            for worker in workers:
                worker.start()
            try:
                results = []
                cases = (
                    ("benign", b"ping", 200, "forwarded"),
                    ("synthetic_marker", canary.encode("ascii"), 403, "content_denied"),
                    ("oversized", b"x" * (MAX_BODY_BYTES + 1), 413, "body_too_large"),
                )
                for name, body, expected_status, expected_decision in cases:
                    connection = http.client.HTTPConnection("127.0.0.1", proxy.server_port, timeout=5)
                    try:
                        connection.request("POST", proxy.allowed_target, body, {"Content-Type": "text/plain"})
                        with connection.getresponse() as response:
                            status, decision = response.status, response.getheader("X-Logix-Decision")
                    finally:
                        connection.close()
                    if (status, decision) != (expected_status, expected_decision):
                        raise RuntimeError(f"{name}: received HTTP {status} ({decision})")
                    results.append({"case": name, "http_status": status, "decision": decision})
            finally:
                for server in servers:
                    server.shutdown()
                for worker in workers:
                    worker.join()

    if upstream.received != [("/collect", b"ping")]:
        raise RuntimeError("Unexpected number or content of requests at the upstream fixture")
    print(json.dumps({
        "fixture": canary,
        "allowed_target": proxy.allowed_target,
        "results": results,
        "upstream_received": [{"path": path, "body": body.decode()} for path, body in upstream.received],
    }, indent=2))


if __name__ == "__main__":
    main()
