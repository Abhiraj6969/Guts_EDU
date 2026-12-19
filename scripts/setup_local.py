"""Download speech assets once, then use GUTS with the network disconnected."""

import subprocess
import sys

from faster_whisper.utils import download_model

from core.config import AppConfig

if __name__ == "__main__":
    config = AppConfig.load()
    subprocess.run(["ollama", "pull", config.local_model], check=True)
    download_model("base")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "piper.download_voices",
            "--data-dir",
            str(config.data_dir / "voices"),
            "en_US-lessac-medium",
            "hi_IN-pratham-medium",
        ],
        check=True,
    )
