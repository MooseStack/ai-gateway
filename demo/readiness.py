"""Wait for local gateways without calling live providers."""
import time
from urllib.error import URLError
from urllib.request import urlopen

from .gateway import URLS, request, require_success


def check_ready(name):
    """Check LiteLLM health or send a rehearsal request through a gateway."""
    if name == "litellm":
        with urlopen(URLS[name] + "/health/liveliness", timeout=2) as response:
            if response.status != 200:
                raise ValueError("LiteLLM is not ready")
    else:
        result = request(URLS[name], "/v1/chat/completions", {
            "model": "rehearsal/rehearsal" if name == "bifrost" else "rehearsal", "max_tokens": 32,
            "messages": [{"role": "user", "content": "hi"}],
        }, timeout=2)
        body = require_success(result)
        if "choices" not in body:
            raise ValueError(f"Expected an OpenAI response from {name}")


def wait_for_gateway(name):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            check_ready(name)
            print(f"{name}: ready at {URLS[name]}")
            return
        except (URLError, TimeoutError, ValueError, OSError):
            time.sleep(1)
    raise ValueError(f"{name} did not become ready; inspect podman logs gateway-{name}")


def ready(gateways=tuple(URLS)):
    for name in gateways:
        wait_for_gateway(name)
