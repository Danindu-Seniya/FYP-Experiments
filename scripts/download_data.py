#!/usr/bin/env python3
"""Download the public mouse datasets into data/raw/.

    python scripts/download_data.py sapimouse balabit
    python scripts/download_data.py --list

Bogazici is on Mendeley Data and is downloaded by hand (instructions printed).
Licences and citations are in docs/datasets.md. Standard library only.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

SAPIMOUSE_URL = "https://www.ms.sapientia.ro/~manyi/sapimouse/sapimouse.zip"
# Copy of the raw SapiMouse logs inside a visualisation project (MIT). Used when the
# official host is unreachable; verify with `--verify` against docs/data-manifest.txt.
SAPIMOUSE_MIRROR_GIT = "https://github.com/jjmatthiesen/trajectoryAnimation_SapiMouse.git"
SAPIMOUSE_MIRROR_COMMIT = "fc670c14cd4ffcd4290352c21e26d25899cf8fd3"
BALABIT_GIT = "https://github.com/balabit/Mouse-Dynamics-Challenge.git"
BOGAZICI_PAGE = "https://data.mendeley.com/datasets/w6cxr8yc7p"


def sapimouse() -> None:
    dest = RAW / "sapimouse"
    if dest.exists() and any(dest.iterdir()):
        print(f"sapimouse: already in {dest}")
        return
    dest.mkdir(parents=True, exist_ok=True)
    zip_path = RAW / "sapimouse.zip"
    print(f"sapimouse: downloading {SAPIMOUSE_URL}")
    with urllib.request.urlopen(SAPIMOUSE_URL, timeout=120) as r, zip_path.open("wb") as f:
        shutil.copyfileobj(r, f)
    with zipfile.ZipFile(zip_path) as z:
        for member in z.namelist():
            # Refuse paths that would escape the destination folder.
            target = (dest / member).resolve()
            if not target.is_relative_to(dest.resolve()):
                raise RuntimeError(f"unsafe path in zip: {member}")
        z.extractall(dest)
    zip_path.unlink()
    print(f"sapimouse: extracted to {dest}")


def sapimouse_mirror() -> None:
    dest = RAW / "sapimouse"
    if dest.exists() and any(dest.iterdir()):
        print(f"sapimouse: already in {dest}")
        return
    tmp = RAW / "_sapimouse_mirror"
    subprocess.run(["git", "clone", "-q", SAPIMOUSE_MIRROR_GIT, str(tmp)], check=True)
    subprocess.run(["git", "-C", str(tmp), "checkout", "-q", SAPIMOUSE_MIRROR_COMMIT], check=True)
    shutil.copytree(tmp / "data" / "sapimouse", dest)
    shutil.rmtree(tmp)
    print(f"sapimouse: copied mirror into {dest}")


def manifest(name: str) -> str:
    """SHA-256 over every file of a dataset, in path order, for docs/data-manifest.txt."""
    import hashlib

    root = RAW / name
    h = hashlib.sha256()
    files = sorted(p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)
    for p in files:
        h.update(p.relative_to(root).as_posix().encode())
        h.update(p.read_bytes())
    return f"{name} {len(files)} files sha256={h.hexdigest()}"


def balabit() -> None:
    dest = RAW / "balabit"
    if dest.exists():
        print(f"balabit: already in {dest}")
        return
    print(f"balabit: cloning {BALABIT_GIT}")
    subprocess.run(["git", "clone", "--depth", "1", BALABIT_GIT, str(dest)], check=True)


def bogazici() -> None:
    dest = RAW / "bogazici"
    dest.mkdir(parents=True, exist_ok=True)
    print(
        "bogazici: download by hand (CC BY 4.0).\n"
        f"  1. Open {BOGAZICI_PAGE} and choose 'Download All'.\n"
        f"  2. Unzip into {dest} so each user's CSV files sit in a folder named user_<N>.\n"
        "  3. Check the assumed column names in eval/vpl_eval/datasets/bogazici.py."
    )


DATASETS = {
    "sapimouse": sapimouse,
    "sapimouse-mirror": sapimouse_mirror,
    "balabit": balabit,
    "bogazici": bogazici,
}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("datasets", nargs="*", metavar="DATASET", help=", ".join(DATASETS))
    p.add_argument("--list", action="store_true")
    p.add_argument("--verify", action="store_true", help="print checksums of downloaded data")
    args = p.parse_args()
    if args.verify:
        for name in ("sapimouse", "balabit", "bogazici"):
            if (RAW / name).exists():
                print(manifest(name))
        return 0
    if args.list or not args.datasets:
        print("available:", ", ".join(DATASETS))
        return 0
    unknown = [d for d in args.datasets if d not in DATASETS]
    if unknown:
        p.error(f"unknown dataset(s) {unknown}; choose from {', '.join(DATASETS)}")
    for name in args.datasets:
        DATASETS[name]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
