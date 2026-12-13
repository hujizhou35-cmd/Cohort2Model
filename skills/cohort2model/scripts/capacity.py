"""Local observations and explicit scenario arithmetic. No network or data transfer."""

import importlib.metadata as metadata
import os
import platform
import shutil
import subprocess
import sys

from common import fields, number, require


def machine(root):
    info = {
        "python": platform.python_version(),
        "platform": platform.system(),
        "architecture": platform.machine(),
        "logical_cpus": os.cpu_count(),
        "free_disk_bytes": shutil.disk_usage(root).free,
        "ram_bytes": None,
        "free_ram_bytes": None,
        "nvidia_smi": None,
        "Rscript_available": bool(shutil.which("Rscript")),
        "packages": {},
    }
    try:
        import psutil

        mem = psutil.virtual_memory()
        info.update(
            ram_bytes=mem.total, free_ram_bytes=mem.available, physical_cpus=psutil.cpu_count(logical=False)
        )
    except (ImportError, OSError):
        pass
    for pkg in ("numpy", "scipy", "pandas", "scikit-learn", "psutil", "torch", "pydicom", "openpyxl"):
        try:
            info["packages"][pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            continue
    if shutil.which("nvidia-smi"):
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version", "--format=csv"],
                capture_output=True,
                text=True,
                timeout=8,
                check=True,
            )
            info["nvidia_smi"] = result.stdout.strip() or None
        except (subprocess.SubprocessError, OSError):
            pass
    info["python_implementation"] = sys.implementation.name
    return info


def estimate(scenario):
    """Each row is a feasible combination. Count explicit fits, never a blind Cartesian product."""
    fields(scenario, "device", "basis")
    require(isinstance(scenario["rows"], list) and scenario["rows"], "no workloads")
    by_name = {}
    for item in scenario["rows"]:
        fields(item, "name")
        name = item["name"]
        require(name not in by_name, "duplicate workload")
        count = 1
        for key in ("folds", "seeds", "trials"):
            value = item[key]
            require(type(value) is int and value > 0, f"positive integer {key} required")
            count *= value
        low = number(item["low_seconds_per_fit"], "lower time", positive=True)
        high = number(item["high_seconds_per_fit"], "upper time", positive=True)
        require(low <= high, "reversed duration bounds")
        by_name[name] = dict(fits=count, seconds=[count * low, count * high])
    times = [sum(v["seconds"][i] for v in by_name.values()) for i in (0, 1)]
    output = {
        "device": scenario["device"],
        "basis": scenario["basis"],
        "workloads": by_name,
        "fits": sum(v["fits"] for v in by_name.values()),
        "serial_seconds": times,
        "compute_only": None,
    }
    if (quote := scenario.get("quote")) is not None:
        fields(quote, "provider", "date", "region", "currency", "url")
        rate = number(quote["per_hour"], "per_hour")
        require(rate >= 0, "negative quote")
        output["compute_only"] = {"quote": quote, "cost": [t * rate / 3600 for t in times]}
    return output
