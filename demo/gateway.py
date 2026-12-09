"""Send gateway requests and display responses."""
import json
import os
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

URLS = {"litellm": "http://127.0.0.1:4000", "praxis": "http://127.0.0.1:8080",
        "bifrost": "http://127.0.0.1:8081"}


def request(base, path, payload, timeout=90):
    data = json.dumps(payload).encode()
    req = Request(base.rstrip("/") + path, data=data, headers={
        "Authorization": "Bearer " + os.getenv("GATEWAY_KEY", "sk-demo-local"),
        "x-api-key": os.getenv("GATEWAY_KEY", "sk-demo-local"),
        "anthropic-version": "2023-06-01", "Content-Type": "application/json",
    })
    started = time.perf_counter()
    try:
        with urlopen(req, timeout=timeout) as response:
            return response.status, json.load(response), dict(response.headers), time.perf_counter() - started
    except HTTPError as error:
        body = error.read().decode()
        try:
            body = json.loads(body)
        except ValueError:
            body = {"error": body}
        return error.code, body, dict(error.headers), time.perf_counter() - started


def complete(base, model, messages, max_tokens=256, protocol="openai"):
    """Apply gateway routing to both user requests and benchmark judge calls."""
    path = "/v1/messages" if protocol == "anthropic" else "/v1/chat/completions"
    payload = {"model": model, "max_tokens": max_tokens,
               "messages": messages}
    if base == URLS["bifrost"]:
        # Bifrost routes provider/alias; each deployment has its own credentials.
        payload["model"] = f"{model}/{model}" if "/" not in model else model
        if protocol == "anthropic":
            path = "/anthropic/v1/messages"
        if model in ("failover", "failover-rehearsal"):
            payload["model"] = "unavailable/demo-unavailable"
            target = "rehearsal" if model == "failover-rehearsal" else "openai"
            payload["fallbacks"] = [f"{target}/{target}"]
    return request(base, path, payload)


def chat(base, model, prompt, max_tokens=256, protocol="openai"):
    return complete(base, model, [{"role": "user", "content": prompt}], max_tokens, protocol)


def answer(body):
    if "choices" in body:
        return body["choices"][0]["message"].get("content") or ""
    return "".join(block.get("text", "") for block in body.get("content", []) if block.get("type") == "text")


def require_success(result):
    status, body, _, _ = result
    if status != 200:
        raise ValueError(f"HTTP {status}: {json.dumps(body)}")
    if not answer(body):
        raise ValueError("Response contains no text answer")
    return body


def show(result):
    status, body, headers, elapsed = result
    if body.get("model") == "rehearsal":
        print("REHEARSAL: synthetic response and usage; no provider call")
    print(f"HTTP {status} | {elapsed:.2f}s | model={body.get('model', '?')}")
    print(answer(body) if status == 200 else json.dumps(body, indent=2))
    print("usage:", json.dumps(body.get("usage", {})))
    for key, value in headers.items():
        if key.lower() in ("x-litellm-model-name", "x-litellm-attempted-fallbacks", "retry-after"):
            print(f"{key}: {value}")
