"""Smoke-test chat, embeddings, and transcription through native gateway APIs."""
import argparse
import json
import os
import uuid
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .gateway import URLS
from .settings import local_settings, read_env

PATHS = {"instruct": "chat/completions", "embedding": "embeddings", "audio": "audio/transcriptions"}


def native_request(gateway, alias, audio):
    base = URLS[gateway]
    model = f"{alias}/{alias}" if gateway == "bifrost" else alias
    if alias == "audio":
        if gateway == "praxis":
            root = Path(__file__).resolve().parent.parent
            env = root / ".env"
            model = local_settings(root, read_env(env) if env.exists() else {})["LOCAL_AUDIO_MODEL"]
        boundary = uuid.uuid4().hex
        content_type = f"multipart/form-data; boundary={boundary}"
        data = (f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\n{model}\r\n'
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="sample.wav"\r\n'
                'Content-Type: audio/wav\r\n\r\n').encode() + audio + f'\r\n--{boundary}--\r\n'.encode()
    else:
        prompt = "Say hello in one sentence."
        fields = ({"input": prompt} if alias == "embedding" else
                  {"messages": [{"role": "user", "content": prompt}], "max_tokens": 128})
        data = json.dumps({"model": model, **fields}).encode()
        content_type = "application/json"
    return Request(f"{base}/v1/{PATHS[alias]}", data=data, headers={
        "Content-Type": content_type,
        "Authorization": "Bearer " + os.getenv("GATEWAY_KEY", "demo-local"),
    })


def check(req, alias):
    try:
        with urlopen(req, timeout=190) as response:
            body = json.load(response)
    except HTTPError as error:
        raise ValueError(f"HTTP {error.code}: {error.read().decode()}") from error
    if alias == "embedding":
        vector = body["data"][0]["embedding"]
        if not isinstance(vector, list) or not vector or not all(type(x) in (float, int) for x in vector):
            raise ValueError("Expected numeric embedding")
        return f"{len(vector)} dimensions"
    text = body["text"] if alias == "audio" else body["choices"][0]["message"]["content"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Expected nonempty text")
    return text.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway", choices=URLS)
    parser.add_argument("--wav", type=Path, default=Path(__file__).with_name("fixtures") / "hello.wav")
    args = parser.parse_args()
    audio = args.wav.read_bytes()
    failures = 0
    for gateway in [args.gateway] if args.gateway else URLS:
        for alias in PATHS:
            req = native_request(gateway, alias, audio)
            print(f"{gateway} {req.full_url} [{alias}]", flush=True)
            try:
                print(check(req, alias))
            except (ValueError, OSError, KeyError, IndexError, TypeError) as error:
                print(f"FAILED: {error}")
                failures += 1
    raise SystemExit(bool(failures))


if __name__ == "__main__":
    main()
