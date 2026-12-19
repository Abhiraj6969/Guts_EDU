import os
import platform
import subprocess
from functools import lru_cache

import psutil


@lru_cache(maxsize=1)
def hardware():
    gpu = None
    try:
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=3,
            check=True,
            creationflags=flags,
        )
        name, mb = result.stdout.splitlines()[0].rsplit(",", 1)
        gpu = {"name": name, "memory_mib": int(mb)}
    except (ValueError, OSError, IndexError, subprocess.SubprocessError):
        pass
    return {
        "platform": platform.system(),
        "logical_cpus": os.cpu_count(),
        "ram_mib": psutil.virtual_memory().total // 1048576,
        "gpu": gpu,
    }


def utilization():
    ram = psutil.virtual_memory()
    used = None
    if hardware()["gpu"]:
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=2,
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            used = int(result.stdout.splitlines()[0])
        except (ValueError, OSError, IndexError, subprocess.SubprocessError):
            pass
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.05),
        "ram_available_mib": ram.available // 1048576,
        "gpu_used_mib": used,
        "process_rss_mib": psutil.Process().memory_info().rss // 1048576,
    }
