from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from aurel.data.catalog import FILES, MANIFEST, RAW, sha256_file, verify_manifest


def main() -> int:
    missing = [name for name in FILES if not (RAW / name).is_file()]
    if not missing:
        if MANIFEST.exists():
            import json

            verify_manifest(json.loads(MANIFEST.read_text(encoding="utf-8")))
        print("All required local source tables exist; no download performed.")
        return 0
    RAW.mkdir(parents=True, exist_ok=True)
    if MANIFEST.exists():
        import json

        existing_manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        for name in FILES:
            path = RAW / name
            entry = existing_manifest.get("files", {}).get(name)
            if path.exists() and entry and (
                path.stat().st_size != entry.get("size_bytes")
                or sha256_file(path) != entry.get("sha256")
            ):
                raise ValueError(f"Existing source file {name} is corrupted; it was not overwritten.")
    if shutil.which("kaggle") is None:
        raise RuntimeError(
            "Kaggle CLI is required to acquire missing source tables. Install it and configure "
            "credentials without placing them in the repository; no existing file was changed."
        )
    with tempfile.TemporaryDirectory(prefix="aurel-kaggle-") as directory:
        temp = Path(directory)
        for name in missing:
            result = subprocess.run(
                [
                    "kaggle",
                    "competitions",
                    "download",
                    "-c",
                    "home-credit-default-risk",
                    "-f",
                    name,
                    "-p",
                    str(temp),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            if result.returncode:
                raise RuntimeError(
                    f"Kaggle download failed for {name} (exit {result.returncode}): "
                    f"{result.stderr.strip() or result.stdout.strip()}"
                )
            archive = temp / f"{name}.zip"
            candidates = list(temp.glob("*.zip"))
            if archive.is_file():
                source = archive
            elif len(candidates) == 1:
                source = candidates[0]
            else:
                raise RuntimeError(f"Kaggle output for {name} did not contain a unique ZIP archive.")
            with zipfile.ZipFile(source) as bundle:
                if name not in bundle.namelist():
                    raise RuntimeError(f"Kaggle archive does not contain expected {name}.")
                destination = RAW / name
                if destination.exists():
                    raise FileExistsError(f"Refusing to overwrite existing source file: {destination}")
                with bundle.open(name) as incoming, destination.open("xb") as outgoing:
                    shutil.copyfileobj(incoming, outgoing, length=1024 * 1024)
            source.unlink(missing_ok=True)
    print(f"Acquired only missing tables: {', '.join(missing)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as exc:
        print(f"data acquisition: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
