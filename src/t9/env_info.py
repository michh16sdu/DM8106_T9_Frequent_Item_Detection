"""Record hardware and software versions with every result."""
import importlib.metadata
import platform
import sys

import psutil

TRACKED_PACKAGES = ("numpy", "pandas", "pyarrow", "pyspark", "psutil",
                    "datasketches", "pyprobables")


def env_info():
    packages = {}
    for name in TRACKED_PACKAGES:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            pass
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu": platform.processor(),
        "cpu_cores_physical": psutil.cpu_count(logical=False),
        "cpu_cores_logical": psutil.cpu_count(logical=True),
        "ram_bytes": psutil.virtual_memory().total,
        "packages": packages,
    }
