---
title: Prompt benchmarks
---

# Prompt benchmarks

Compare an original prompt with a shorter version containing the same facts,
using the shared Python harness through each gateway. No key is needed for Qwen.

## Compare prompts

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo benchmark --gateway "$gateway" --model qwen3.5-2b --runs 1
done
```

Each gateway heading groups the original and compact trials. The log shortens
long prompts for display only. Use `--runs 3` for three pairs per gateway.
Results go to `results/<gateway>-benchmark.jsonl`.

The original repeats reference facts 16 times; the compact prompt includes them
once. Both ask the same question. Trial order alternates to reduce warm-up bias.
This measures a client-side prompt edit, not automatic gateway compression.

## Read results

Each JSONL row records the trial, variant, answer, latency, usage, and whether
all reference facts appear. The summary compares reported input-token totals.
Failed fact checks fail the command after saving answers for review.

Use `--output results/my-run.jsonl` to preserve another experiment. These small,
sequential runs do not establish gateway overhead, latency savings, or dollar savings.

## Add an OpenAI judge (optional)

Set `OPENAI_API_KEY` and [reload](../03-operations.md#reload-configuration).
Without `--model`, both generation and judging below use OpenAI and incur charges.

```bash
python3 -m demo benchmark --gateway bifrost --runs 3 --judge-model openai
```

The judge scores each answer against reference facts through the gateway under
test. Calls cost extra; judge usage is recorded separately and excluded from
prompt-token reduction. A failed score or invalid verdict fails the command.
