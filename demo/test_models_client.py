"""Smoke-test chat, embeddings, and transcription through native gateway APIs."""
import argparse
import json
import re
import uuid
from textwrap import indent
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .gateway import LOCAL_CHAT, LOCAL_SETTINGS, URLS, auth_headers, bifrost_model
from .settings import LOCAL_PROVIDERS

GATEWAY_NAMES = {"litellm": "LiteLLM", "praxis": "Praxis AI", "bifrost": "Bifrost"}
PATHS = {**dict.fromkeys(LOCAL_CHAT, "chat/completions"), "embedding": "embeddings", "asr": "audio/transcriptions"}


def native_request(gateway, alias, audio):
    base = URLS[gateway]
    if alias in ("asr", "embedding"):
        model = LOCAL_SETTINGS[LOCAL_PROVIDERS[alias]]
        if gateway == "bifrost":
            model = f"{alias}/{model}"
    else:
        model = bifrost_model(alias) if gateway == "bifrost" else alias
    if alias == "asr":
        boundary = uuid.uuid4().hex
        content_type = f"multipart/form-data; boundary={boundary}"
        data = (f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\n{model}\r\n'
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="sample.wav"\r\n'
                'Content-Type: audio/wav\r\n\r\n').encode() + audio + f'\r\n--{boundary}--\r\n'.encode()
    else:
        prompt = "Say hello in one sentence."
        fields = ({"input": prompt} if alias == "embedding" else
                  {"messages": [{"role": "user", "content": prompt}], "max_tokens": 256})
        data = json.dumps({"model": model, **fields}).encode()
        content_type = "application/json"
    return Request(f"{base}/v1/{PATHS[alias]}", data=data, headers={
        "Content-Type": content_type,
        **auth_headers(base),
    })


def check(req, alias):
    try:
        with urlopen(req, timeout=190) as response:
            body = json.load(response)
    except HTTPError as error:
        if error.code == 401:
            error.close()
            raise ValueError("HTTP 401: check GATEWAY_KEY") from error
        raise ValueError(f"HTTP {error.code}: {error.read().decode()}") from error
    if alias == "embedding":
        vector = body["data"][0]["embedding"]
        if not isinstance(vector, list) or not vector or not all(type(x) in (float, int) for x in vector):
            raise ValueError("Expected numeric embedding")
        return f"{len(vector)} dimensions"
    text = body["text"] if alias == "asr" else body["choices"][0]["message"]["content"]
    if alias in LOCAL_CHAT and isinstance(text, str):
        text = re.sub(r"^\s*<think>\s*</think>\s*", "", text)
    if not isinstance(text, str) or not text.strip():
        if alias in LOCAL_CHAT and body["choices"][0].get("finish_reason") == "length":
            raise ValueError("Token limit reached before the model returned an answer")
        raise ValueError("Expected nonempty text")
    return text.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway", choices=URLS)
    parser.add_argument("--wav", type=Path, default=Path(__file__).with_name("fixtures") / "hello.wav")
    args = parser.parse_args()
    audio = args.wav.read_bytes()
    failures = 0
    gateways = [args.gateway] if args.gateway else URLS
    for index, gateway in enumerate(gateways):
        if index:
            print()
        print(f"{GATEWAY_NAMES[gateway]}  |  {URLS[gateway]}")
        print("-" * 64)
        for alias in PATHS:
            req = native_request(gateway, alias, audio)
            model = LOCAL_SETTINGS[LOCAL_PROVIDERS[alias]] if alias in ("embedding", "asr") else alias
            print(f"  {req.selector:<26} [{model}]", flush=True)
            try:
                print(indent(check(req, alias), "    "))
            except (ValueError, OSError, KeyError, IndexError, TypeError) as error:
                print(indent(f"FAILED: {error}", "    "))
                failures += 1
    raise SystemExit(bool(failures))


if __name__ == "__main__":
    main()
