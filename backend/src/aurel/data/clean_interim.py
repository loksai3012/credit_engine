from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
INTERIM = ROOT / "data" / "interim"


def main() -> None:
    if INTERIM.exists():
        if INTERIM.resolve() != (ROOT / "data" / "interim").resolve():
            raise ValueError("Refusing to clean an unexpected path.")
        shutil.rmtree(INTERIM)
        print(f"Removed regenerable intermediate directory: {INTERIM}")
    else:
        print("No intermediate directory to clean.")


if __name__ == "__main__":
    main()
