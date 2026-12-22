"""Send gateway requests and display responses."""
import base64
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .settings import CHAT_PROVIDERS, local_settings, read_env


def load_local_settings():
    root = Path(__file__).resolve().parent.parent
    env = root / ".env"
    return local_settings(root, read_env(env) if env.exists() else {})



LOCAL_SETTINGS = load_local_settings()
LOCAL_CHAT = {LOCAL_SETTINGS[key]: provider for provider, key in CHAT_PROVIDERS.items()}
DEFAULT_CHAT = next(iter(LOCAL_CHAT))
SECOND_CHAT = LOCAL_SETTINGS["LOCAL_CHAT_2_MODEL_ID"]


def bifrost_model(model):
    if model in LOCAL_CHAT:
        return f"{LOCAL_CHAT[model]}/{model}"
    return f"{model}/{model}" if "/" not in model else model


URLS = {"litellm": "http://127.0.0.1:4000", "praxis": "http://127.0.0.1:" + os.getenv("PRAXIS_PORT", "8080"),
        "bifrost": "http://127.0.0.1:8081"}


def gateway_key():
    return os.getenv("GATEWAY_KEY", LOCAL_SETTINGS["GATEWAY_KEY"])


def auth_headers(base):
    key = gateway_key()
    if base == URLS["praxis"]:
        token = base64.b64encode(f"demo:{key}".encode()).decode()
        return {"Authorization": "Basic " + token}
    if base == URLS["bifrost"]:
        return {"x-bf-vk": key}
    return {"Authorization": "Bearer " + key}


def request(base, path, payload, timeout=90):
    data = json.dumps(payload).encode()
    req = Request(base.rstrip("/") + path, data=data, headers={
        **auth_headers(base),
        "anthropic-version": "2023-06-01", "Content-Type": "application/json",
    })
    started = time.perf_counter()
    try:
        with urlopen(req, timeout=timeout) as response:
            return response.status, json.load(response), dict(response.headers), time.perf_counter() - started
    except HTTPError as error:
        if error.code == 401:
            # Praxis returns an empty body; other gateways may echo credentials.
            error.close()
            return 401, {"error": "Check GATEWAY_KEY and the selected provider credential"}, error.headers, time.perf_counter() - started
        body = error.read().decode()
        try:
            body = json.loads(body)
        except ValueError:
            body = {"error": body}
        return error.code, body, dict(error.headers), time.perf_counter() - started


def complete(base, model, messages, max_tokens=256, protocol="openai", *, show_auth=False):
    """Apply gateway routing to both user requests and benchmark judge calls."""
    path = "/v1/messages" if protocol == "anthropic" else "/v1/chat/completions"
    payload = {"model": model, "max_tokens": max_tokens,
               "messages": messages}
    if base == URLS["bifrost"]:
        # Bifrost routes provider/alias; each deployment has its own credentials.
        payload["model"] = bifrost_model(model)
        if protocol == "anthropic":
            path = "/anthropic/v1/messages"
        if model in ("failover", "local-failover"):
            payload["model"] = "unavailable/demo-unavailable"
            target = SECOND_CHAT if model == "local-failover" else "openai"
            payload["fallbacks"] = [bifrost_model(target)]
    label = "Anthropic Messages" if protocol == "anthropic" else "OpenAI Chat Completions"
    print(f"{label} request: POST {base}{path}")
    if show_auth:
        for header, value in auth_headers(base).items():
            print(f"{header}: {value}")
    # Keep repeated benchmark and limit prompts readable without changing the request.
    preview = []
    for message in messages:
        content = message["content"]
        if len(content) > 300:
            content = f"{content[:150]} … [{len(content) - 250} characters omitted] … {content[-100:]}"
        preview.append({**message, "content": content})
    print(json.dumps({**payload, "messages": preview}, indent=2, ensure_ascii=False), flush=True)
    return request(base, path, payload)


def chat(base, model, prompt, max_tokens=256, protocol="openai", *, show_auth=False):
    return complete(base, model, [{"role": "user", "content": prompt}], max_tokens, protocol, show_auth=show_auth)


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
    print(f"HTTP {status} | {elapsed:.2f}s | model={body.get('model', '?')}")
    print(answer(body) if status == 200 else json.dumps(body, indent=2))
    print("usage:", json.dumps(body.get("usage", {})))
    for key, value in headers.items():
        if key.lower() in ("x-litellm-model-name", "x-litellm-attempted-fallbacks", "retry-after"):
            print(f"{key}: {value}")
