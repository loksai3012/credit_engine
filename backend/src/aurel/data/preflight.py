from __future__ import annotations

import shutil
from pathlib import Path

from aurel.data.catalog import RAW

ROOT = Path(__file__).resolve().parents[4]


def check_storage() -> None:
    raw_bytes = sum(path.stat().st_size for path in RAW.glob("*.csv") if path.is_file())
    available = shutil.disk_usage(ROOT).free
    estimate = raw_bytes * 2
    gib = 1024**3
    print(
        f"Storage preflight: raw={raw_bytes / gib:.2f} GiB, "
        f"available={available / gib:.2f} GiB, working estimate={estimate / gib:.2f} GiB."
    )
    if available < estimate + gib:
        raise OSError(
            f"Insufficient free space for feature processing: need approximately "
            f"{(estimate + gib) / gib:.2f} GiB, have {available / gib:.2f} GiB."
        )
