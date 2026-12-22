"""Feature demos and command dispatch."""
import argparse
import re
import time
from urllib.error import URLError

from .benchmark import benchmark
from .gateway import LOCAL_CHAT, SECOND_CHAT, URLS, chat, require_success, show
from .readiness import ready


def run_compare(args):
    gateways = [args.gateway] if args.gateway else list(URLS)
    print(f"Comparing gateways using {args.model}.")
    steps = [
        ("Send a chat request", "Each gateway accepts an OpenAI-style request.", run_chat),
    ]
    if args.model not in LOCAL_CHAT:
        steps.append(
            ("Translate a request", "Send Anthropic's message format to the same model. No Anthropic key needed.", run_translate))
    for number, (title, explanation, action) in enumerate(steps, 1):
        print(f"\nStep {number}/{len(steps)}: {title}\n{explanation}")
        for gateway in gateways:
            print(f"\n--- {gateway} ---", flush=True)
            try:
                action(argparse.Namespace(**{**vars(args), "gateway": gateway}))
            except (URLError, TimeoutError, OSError) as error:
                raise ValueError(f"Cannot reach {gateway}. Start it with bash podman-up.sh "
                                 f"{'praxis-ai' if gateway == 'praxis' else gateway}: {error}") from error
    print("\nComparison complete.")


def run_chat(args):
    result = chat(URLS[args.gateway], args.model, args.prompt)
    show(result)
    body = require_success(result)
    if "choices" not in body:
        raise ValueError("Expected an OpenAI Chat Completions response")


def run_translate(args):
    result = chat(URLS[args.gateway], args.model, args.prompt, protocol="anthropic")
    show(result)
    body = require_success(result)
    if body.get("type") != "message" or "content" not in body:
        raise ValueError("Expected an Anthropic Messages response")
    blocks = ", ".join(block.get("type", "?") for block in body["content"])
    print(f"Anthropic Messages response: type=message | content blocks={blocks}")


def run_providers(args):
    if args.gateway == "praxis" and any(re.fullmatch(r"anthropic(?:_\d+)?", model) for model in args.models):
        raise ValueError("This Praxis config supports OpenAI and Gemini's OpenAI-compatible endpoint. "
                         "Use --models openai google; native Anthropic routing is not configured.")
    for model in args.models:
        print(f"\nOpenAI client → {model} backend")
        result = chat(URLS[args.gateway], model, args.prompt, show_auth=True)
        show(result)
        require_success(result)


def run_limits(args):
    print("Testing the limited alias: 100 tokens per minute")
    result = chat(URLS[args.gateway], "limited", "hello " * 300, max_tokens=16)
    reason = "oversized prompt rejected before generation"
    if args.gateway == "bifrost":
        reason = "provider token budget already exhausted"
        if result[0] == 200:
            # Governance records actual usage asynchronously after inference.
            total = (result[1].get("usage") or {}).get("total_tokens")
            if not isinstance(total, int) or total < 100:
                raise ValueError(f"Expected at least 100 reported tokens, got {total}")
            print(f"HTTP 200 | Bifrost charged {total} tokens; checking the next request")
            time.sleep(0.5)
            result = chat(URLS[args.gateway], "limited", "hello", max_tokens=1)
            reason = "follow-up rejected after provider usage was recorded"
    if result[0] != 429:
        show(result)
        raise ValueError(f"Expected token limit rejection (HTTP 429), got HTTP {result[0]}")
    print(f"PASS: HTTP 429 | {result[3]:.2f}s | {reason}")


def run_failover(args):
    if args.model not in ("openai", SECOND_CHAT):
        raise ValueError(f"Failover supports {SECOND_CHAT} or openai")
    alias = "local-failover" if args.model == SECOND_CHAT else "failover"
    print(f"Recovery target: {args.model}")
    result = chat(URLS[args.gateway], alias, args.prompt)
    show(result)
    require_success(result)


def run_benchmark(args):
    benchmark(args, URLS[args.gateway])


COMMANDS = {
    "compare": run_compare,
    "chat": run_chat,
    "translate": run_translate,
    "providers": run_providers,
    "limits": run_limits,
    "failover": run_failover,
    "ready": lambda args: ready([args.gateway]),
    "benchmark": run_benchmark,
}
