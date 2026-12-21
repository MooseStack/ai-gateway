"""Parse options for python3 -m demo."""
import argparse
import re
import sys
from urllib.error import URLError

from .commands import COMMANDS
from .gateway import DEFAULT_CHAT, LOCAL_CHAT, URLS


def parse_args():
    parser = argparse.ArgumentParser(
        description="Compare three AI gateways. With no arguments, compare local chat without API keys.",
        epilog="Start: bash podman-up.sh. Local: python3 -m demo. OpenAI: python3 -m demo --model openai.")
    parser.add_argument("command", choices=COMMANDS, nargs="?", default="compare")
    parser.add_argument("--gateway", choices=URLS,
                        help="Gateway to use (compare: all; other commands: litellm)")
    parser.add_argument("--model", help=f"Model ID or alias (compare/chat: {DEFAULT_CHAT}; other commands: openai)")
    parser.add_argument("--models", nargs="+",
                        default=["openai"], help="Provider aliases to compare (default: openai; optional: anthropic, google)")
    parser.add_argument("--prompt", default="Explain an AI gateway in one sentence.")
    parser.add_argument("--judge-model", help="Optional model alias for quality scoring")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--output", help="Benchmark JSONL path (default: results/<gateway>-benchmark.jsonl)")
    args = parser.parse_args()
    if args.command != "compare" and args.gateway is None:
        args.gateway = "litellm"
    if args.model is None:
        args.model = DEFAULT_CHAT if args.command in ("compare", "chat") else "openai"
    if args.command == "compare" and args.model not in LOCAL_CHAT and not re.fullmatch(r"openai(?:_\d+)?", args.model):
        parser.error(f"compare uses {', '.join(LOCAL_CHAT)} or an openai alias so translation needs no Anthropic key; "
                     "use providers --models for optional providers")
    if args.output is None:
        args.output = f"results/{args.gateway}-benchmark.jsonl"
    if args.runs < 1:
        parser.error("--runs must be positive")
    return args


def run():
    args = parse_args()
    try:
        if args.command != "compare":
            print(f"\n--- {args.gateway} ---", flush=True)
        COMMANDS[args.command](args)
    except (ValueError, KeyError, URLError, TimeoutError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
