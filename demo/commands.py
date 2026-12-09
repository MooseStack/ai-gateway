"""Feature demos and command dispatch."""
import argparse
import re
from urllib.error import URLError

from .benchmark import benchmark
from .gateway import URLS, chat, require_success, show
from .readiness import ready


def run_compare(args):
    gateways = [args.gateway] if args.gateway else list(URLS)
    if args.model == "rehearsal":
        print("Local rehearsal: no API keys or provider access needed.")
        print("Answers and token counts are synthetic; this checks gateway behavior.")
    else:
        print(f"Live comparison using {args.model}. Provider charges apply.")
    steps = [
        ("Send a chat request", "Each gateway accepts an OpenAI-style request.", run_chat),
        ("Translate a request", "Send Anthropic's message format to the same model. No Anthropic key needed.", run_translate),
    ]
    for number, (title, explanation, action) in enumerate(steps, 1):
        print(f"\nStep {number}/{len(steps)}: {title}\n{explanation}")
        for gateway in gateways:
            print(f"\n--- {gateway} ---", flush=True)
            try:
                action(argparse.Namespace(**{**vars(args), "gateway": gateway}))
            except (URLError, TimeoutError, OSError) as error:
                raise ValueError(f"Cannot reach {gateway}. Start it with bash podman-up.sh "
                                 f"{'praxis-ai' if gateway == 'praxis' else gateway}: {error}") from error
    print("\nComparison complete. Selected gateways handled chat and message translation.")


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


def run_providers(args):
    if args.gateway == "praxis" and any(re.fullmatch(r"anthropic(?:_\d+)?", model) for model in args.models):
        raise ValueError("This Praxis config supports OpenAI and Gemini's OpenAI-compatible endpoint. "
                         "Use --models openai google; native Anthropic routing is not configured.")
    for model in args.models:
        print(f"\nOpenAI client → {model} backend")
        result = chat(URLS[args.gateway], model, args.prompt)
        show(result)
        require_success(result)


def run_limits(args):
    if args.gateway == "bifrost":
        raise ValueError("The Bifrost config does not implement the limits demo; "
                         "use --gateway litellm for the configured 100-input-token/minute limit.")
    if args.gateway == "praxis":
        raise ValueError("Praxis 0.14.0's standard image does not include token_rate_limit. "
                         "This comparison config does not implement the limits demo for Praxis.")
    print("A prompt larger than the limited alias's 100-input-token/minute budget")
    result = chat(URLS[args.gateway], "limited", "hello " * 300, max_tokens=16)
    show(result)
    if result[0] != 429:
        raise ValueError(f"Expected local ITPM rejection (HTTP 429), got HTTP {result[0]}")


def run_failover(args):
    model = "failover"
    if args.model == "rehearsal":
        model = "failover-rehearsal"
        print("REHEARSAL: failover target is mocked; usage is synthetic")
    result = chat(URLS[args.gateway], model, args.prompt)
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
