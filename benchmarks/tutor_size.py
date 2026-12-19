"""Measure installed local components without counting unrelated Ollama weights."""

import hashlib
import json
import os
from pathlib import Path

from huggingface_hub.constants import HF_HUB_CACHE


def size(folder):
    return sum(p.stat().st_size for p in folder.rglob("*") if p.is_file() and not p.is_symlink())


def run():
    package = Path("dist/GUTS Tutor")
    ollama = Path(os.getenv("OLLAMA_MODELS", Path.home() / ".ollama" / "models"))
    runtime = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Ollama"
    models = ollama / "manifests" / "registry.ollama.ai" / "library"
    parts = {"desktop_with_voices": size(package), "ollama_runtime": size(runtime)}
    for name, version in (("qwen3", "1.7b"), ("bge-m3", "latest")):
        f = models / name / version
        m = json.loads(f.read_text(encoding="utf8"))
        parts[name] = f.stat().st_size + sum(
            (ollama / "blobs" / item["digest"].replace(":", "-")).stat().st_size
            for item in [m["config"], *m["layers"]]
        )
    for variant in ("base", "small"):
        parts[f"whisper_{variant}"] = size(Path(HF_HUB_CACHE) / f"models--Systran--faster-whisper-{variant}")
    assert all(parts.values()) and sum(parts.values()) < 20_000_000_000
    assert not list(package.rglob(".env"))
    result = {
        "bytes": parts,
        "total": sum(parts.values()),
        "whole_shared_ollama_store": size(ollama),
        "desktop_sha256": hashlib.sha256((package / "GUTS Tutor.exe").read_bytes()).hexdigest(),
    }
    print(result)
    Path("docs/test-runs/tutor-size.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    run()
