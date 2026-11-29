"""Benchmark corpus integrity (spec §6, README §9.7): the corpus is hashed when frozen.

`verify_frozen` fails if any contract or the manifest changed after freezing, so
the test set cannot be edited while detectors are being tuned.
"""

import hashlib
import json
from pathlib import Path

FROZEN_NAME = "FROZEN.json"
MANIFEST_NAME = "manifest.json"


class BenchmarkError(Exception):
    pass


def corpus_files(root: Path) -> list[Path]:
    root = Path(root)
    return sorted([*root.glob("contracts/*/*.sol"), root / MANIFEST_NAME])


def file_hashes(root: Path) -> dict[str, str]:
    root = Path(root)
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in corpus_files(root)}


def combined_hash(hashes: dict[str, str]) -> str:
    text = "".join(f"{path} {digest}\n" for path, digest in sorted(hashes.items()))
    return hashlib.sha256(text.encode()).hexdigest()


def load_manifest(root: Path) -> list[dict]:
    return json.loads((Path(root) / MANIFEST_NAME).read_text())["entries"]


def verify_frozen(root: Path) -> None:
    root = Path(root)
    frozen = json.loads((root / FROZEN_NAME).read_text())
    current = file_hashes(root)
    changed = sorted(p for p in set(frozen["files"]) | set(current) if frozen["files"].get(p) != current.get(p))
    if changed:
        raise BenchmarkError("Benchmark changed after freezing: " + ", ".join(changed))
    if combined_hash(current) != frozen["combined_sha256"]:
        raise BenchmarkError("Benchmark combined hash does not match FROZEN.json")
