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


DATASETS = {"sapimouse": sapimouse, "balabit": balabit, "bogazici": bogazici}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("datasets", nargs="*", metavar="DATASET", help=", ".join(DATASETS))
    p.add_argument("--list", action="store_true")
    args = p.parse_args()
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
