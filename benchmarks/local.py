"""Run directly from the repository with python -m benchmarks.local MODEL ..."""

import json
import sys
import time

import httpx


def run(model, prompt, cpu=False):
    start = time.perf_counter()
    first = None
    response = ""
    options = {"num_ctx": 2048, "num_predict": 60}
    if cpu:
        options["num_gpu"] = 0
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "keep_alive": 0,
        "options": options,
    }
    if model.startswith("qwen"):
        body["think"] = False
    with (
        httpx.Client(timeout=180, trust_env=False) as client,
        client.stream("POST", "http://127.0.0.1:11434/api/chat", json=body) as result,
    ):
        result.raise_for_status()
        for line in result.iter_lines():
            packet = json.loads(line)
            token = packet.get("message", {}).get("content", "")
            if token:
                if first is None:
                    first = time.perf_counter() - start
                response += token
    return {
        "model": model,
        "cpu_only": cpu,
        "first_token_s": first,
        "total_s": time.perf_counter() - start,
        "tokens_s": packet["eval_count"] * 1e9 / max(1, packet["eval_duration"]),
        "text": response,
    }


if __name__ == "__main__":
    for model in sys.argv[1:]:
        for cpu in [False, True]:
            print(
                json.dumps(run(model, "In one short sentence explain why ice floats on liquid water.", cpu)),
                flush=True,
            )
