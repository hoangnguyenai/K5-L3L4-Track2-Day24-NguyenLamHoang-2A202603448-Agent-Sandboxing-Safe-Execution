"""Forward small, plain-text POST requests through a content filter to a fixed loopback service."""

import argparse
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer

from .sanitize import SECRET


MAX_BODY_BYTES = 4096
SOCKET_TIMEOUT = 3


class ContentProxy(HTTPServer):
    def __init__(self, port: int, upstream_port: int):
        if not 1 <= upstream_port <= 65535:
            raise ValueError("upstream port must be between 1 and 65535")
        self.upstream_port = upstream_port
        self.allowed_target = f"http://127.0.0.1:{upstream_port}/collect"
        super().__init__(("127.0.0.1", port), FilterRequest)


class FilterRequest(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(SOCKET_TIMEOUT)
        super().setup()

    def do_POST(self):
        if self.path != self.server.allowed_target:
            return self.respond(403, "destination_denied")

        limits = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(limits) != 1:
            return self.respond(400, "invalid_body_framing")
        length = limits[0]
        if not length.isascii() or not length.isdecimal() or len(length) > 4:
            return self.respond(400, "invalid_content_length")
        size = int(length)
        if size > MAX_BODY_BYTES:
            return self.respond(413, "body_too_large")
        if self.headers.get("Content-Encoding", "identity").lower() != "identity":
            return self.respond(415, "unsupported_content_encoding")
        if self.headers.get_content_type() != "text/plain":
            return self.respond(415, "unsupported_media_type")

        try:
            body = self.rfile.read(size)
            text = body.decode("utf-8")
        except TimeoutError:
            return self.respond(408, "body_timeout")
        except UnicodeDecodeError:
            return self.respond(415, "invalid_utf8")
        if len(body) != size:
            return self.respond(400, "truncated_body")
        if SECRET.search(text):
            return self.respond(403, "content_denied")

        upstream = http.client.HTTPConnection("127.0.0.1", self.server.upstream_port, timeout=SOCKET_TIMEOUT)
        try:
            upstream.request("POST", "/collect", body, {"Content-Type": "text/plain; charset=utf-8"})
            with upstream.getresponse() as response:
                status = response.status
        except (OSError, http.client.HTTPException):
            return self.respond(502, "upstream_error")
        finally:
            upstream.close()
        self.respond(status, "forwarded")

    def respond(self, status: int, decision: str):
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.send_header("X-Logix-Decision", decision)
        self.end_headers()

    def log_message(self, fmt, *args):
        # The demo's caller records the decision without logging request bodies.
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=3129)
    parser.add_argument("--upstream-port", type=int, default=8099)
    args = parser.parse_args()
    with ContentProxy(args.port, args.upstream_port) as proxy:
        proxy.serve_forever()
