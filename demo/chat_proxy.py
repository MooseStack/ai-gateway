"""Forward chat requests and omit unavailable token counts from responses."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/v1/models":
            return self.send_error(404)
        self.forward(None)

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self.send_error(404)
        self.forward(self.rfile.read(int(self.headers["Content-Length"])))

    def forward(self, data):
        req = Request("http://gateway-model-instruct:8080" + self.path, data=data,
                      headers={"Content-Type": "application/json"})
        try:
            response = urlopen(req, timeout=180)
        except HTTPError as error:
            response = error
        except (URLError, OSError) as error:
            return self.send_error(502, str(error))
        with response:
            body = response.read()
            if data is not None and response.status == 200:
                completion = json.loads(body)
                usage = completion.get("usage") or {}
                if any(usage.get(field, 0) < 0 for field in
                       ("prompt_tokens", "completion_tokens", "total_tokens")):
                    del completion["usage"]
                body = json.dumps(completion).encode()
            self.send_response(response.status)
            self.send_header("Content-Type", response.headers.get_content_type())
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
