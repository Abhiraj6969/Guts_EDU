"""Count local installation components in decimal GB, deduplicating shared model files."""

import json
import os
import sys
from pathlib import Path


def measure(paths):
    files = set()
    for path in paths:
        if path.is_dir():
            files.update(item.resolve() for item in path.rglob("*") if item.is_file())
        elif path.is_file():
            files.add(path.resolve())
        else:
            raise FileNotFoundError(path)
    return sum(item.stat().st_size for item in files)


def run():
    root = Path(__file__).resolve().parents[1]
    models = Path(os.getenv("OLLAMA_MODELS", Path.home() / ".ollama/models"))
    hub = Path.home() / ".cache/huggingface/hub"
    manifest = models / "manifests/registry.ollama.ai/library"
    active = []
    for tag in ("qwen3/1.7b", "bge-m3/latest"):
        source = manifest / tag
        active.append(source)
        entry = json.loads(source.read_text())
        for layer in [entry["config"], *entry["layers"]]:
            active.append(models / "blobs" / layer["digest"].replace(":", "-"))
    parts = {
        "app": [
            root / p
            for p in (
                "app",
                "core",
                "ui",
                "audio",
                "vision",
                "focus",
                "education",
                "storage",
                "security",
                "main.py",
                "data/voices",
            )
        ],
        "environment": [root / ".venv"],
        "python_runtime": [Path(sys.base_prefix)],
        "ollama_runtime": [Path(os.environ["LOCALAPPDATA"]) / "Programs/Ollama"],
        "active_ollama_models": active,
        "whisper_base": [hub / "models--Systran--faster-whisper-base"],
    }
    sizes = {k: measure(paths) for k, paths in parts.items()}
    extras = (
        measure([models])
        - sizes["active_ollama_models"]
        + measure(
            [
                p
                for p in hub.glob("models--Systran--faster-whisper-*")
                if p.name != "models--Systran--faster-whisper-base"
            ]
        )
    )
    print(
        json.dumps(
            {
                "component_bytes": sizes,
                "configured_GB": sum(sizes.values()) / 1e9,
                "additional_model_cache_GB": extras / 1e9,
            }
        )
    )


if __name__ == "__main__":
    run()
