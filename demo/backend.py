"""Shared mock provider fixture for offline gateway comparisons; no real inference."""
import json
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Backend(BaseHTTPRequestHandler):
    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        body = {
            "id": "chatcmpl-rehearsal", "object": "chat.completion", "created": 0,
            "model": "rehearsal",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "Demo backend reached."},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 4, "total_tokens": 14},
        }
        if self.path == "/v1/responses" and payload.get("input"):
            # LiteLLM's Messages endpoint translates via the OpenAI Responses API.
            body = {
                "id": "resp-rehearsal", "object": "response", "created_at": 0,
                "status": "completed", "model": "rehearsal", "error": None,
                "output": [{"id": "msg-rehearsal", "type": "message", "status": "completed",
                            "role": "assistant", "content": [{"type": "output_text",
                            "text": "Demo backend reached.", "annotations": []}]}],
                "usage": {"input_tokens": 10, "output_tokens": 4, "total_tokens": 14,
                          "input_tokens_details": {"cached_tokens": 0},
                          "output_tokens_details": {"reasoning_tokens": 0}},
            }
        elif self.path != "/v1/chat/completions" or not payload.get("messages"):
            self.send_error(400)
            return
        body = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    ThreadingHTTPServer(("0.0.0.0", 8000), Backend).serve_forever()
