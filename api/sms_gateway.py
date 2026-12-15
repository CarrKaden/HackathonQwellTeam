"""Public SMS gateway: the only thing exposed to the internet.

Accepts Twilio's inbound-SMS webhook at POST /sms, forwards it to the local
central API (/entry/sms/twilio), and answers Twilio with empty TwiML, so no
text is ever sent back. Every other path returns 404.

Run: python3 api/sms_gateway.py     (listens on 127.0.0.1:8901; tunnel to it)
"""
import os
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API = os.environ.get("QWELL_API", "http://127.0.0.1:8900")
EMPTY_TWIML = b'<?xml version="1.0" encoding="UTF-8"?><Response></Response>'


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path.split("?")[0] != "/sms":
            return self._reply(404, b"not found", "text/plain")
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        req = urllib.request.Request(API + "/entry/sms/twilio", data=body, method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
        try:
            urllib.request.urlopen(req, timeout=10).read()
        except Exception as e:  # still answer Twilio; the text is in Twilio's log
            print("forward failed:", e)
        self._reply(200, EMPTY_TWIML, "application/xml")

    def do_GET(self):
        self._reply(404, b"not found", "text/plain")

    def _reply(self, code, data, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *a):
        print("gateway:", fmt % a)


if __name__ == "__main__":
    print("SMS gateway on http://127.0.0.1:8901/sms ->", API)
    ThreadingHTTPServer(("127.0.0.1", 8901), H).serve_forever()
