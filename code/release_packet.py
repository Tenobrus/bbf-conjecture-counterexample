#!/usr/bin/env python3
"""Create and verify the integrity manifest and deterministic release archive."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "SHA256SUMS"
ARCHIVE = ROOT / "bbf-disproof-packet.zip"
ARCHIVE_HASH = ROOT / "bbf-disproof-packet.zip.sha256"

PACKET_FILES = tuple(
    sorted(
        {
            "README.md",
            "Makefile",
            "bbf_counterexample.pdf",
            "bbf_counterexample.tex",
            "code/README.md",
            "code/release_packet.py",
            "code/verify_counterexample.py",
            "data/README.md",
            "data/SHA256SUMS",
            "data/common_card_maps.tsv",
            "data/parents_t15.g6",
            "figures/Makefile",
            "figures/README.md",
            "figures/build_figures.py",
            "figures/full_counterexample.pdf",
            "figures/full_counterexample.png",
            "figures/full_counterexample.svg",
            "figures/make_figures.py",
            "figures/parity_release.pdf",
            "figures/parity_release.png",
            "figures/parity_release.svg",
            "figures/quotient_graph.pdf",
            "figures/quotient_graph.png",
            "figures/quotient_graph.svg",
            "figures/verify_figures.py",
            "notes/verification.md",
        }
    )
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ensure_files() -> None:
    missing = [relative for relative in PACKET_FILES if not (ROOT / relative).is_file()]
    if missing:
        raise SystemExit("missing release files: " + ", ".join(missing))


def manifest_text() -> str:
    ensure_files()
    return "".join(f"{sha256(ROOT / relative)}  {relative}\n" for relative in PACKET_FILES)


def write_manifest() -> None:
    MANIFEST.write_text(manifest_text(), encoding="utf-8")
    print(f"wrote {MANIFEST.name} for {len(PACKET_FILES)} files")


def check_manifest() -> None:
    expected = manifest_text()
    if not MANIFEST.is_file():
        raise SystemExit("SHA256SUMS is missing; run with --write-manifest")
    actual = MANIFEST.read_text(encoding="utf-8")
    if actual != expected:
        raise SystemExit("SHA256SUMS does not match the current packet")
    print(f"PASS: {MANIFEST.name} matches all {len(PACKET_FILES)} release files")


def archive() -> None:
    check_manifest()
    members = PACKET_FILES + (MANIFEST.name,)
    with zipfile.ZipFile(
        ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as bundle:
        for relative in members:
            source = ROOT / relative
            info = zipfile.ZipInfo(f"bbf-disproof/{relative}")
            info.date_time = (2026, 7, 22, 0, 0, 0)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, source.read_bytes(), compresslevel=9)
    digest = sha256(ARCHIVE)
    ARCHIVE_HASH.write_text(f"{digest}  {ARCHIVE.name}\n", encoding="utf-8")
    print(f"wrote {ARCHIVE.name} ({ARCHIVE.stat().st_size} bytes)")
    print(f"SHA-256: {digest}")


def main() -> None:
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write-manifest", action="store_true")
    action.add_argument("--check", action="store_true")
    action.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    if args.write_manifest:
        write_manifest()
    elif args.check:
        check_manifest()
    else:
        archive()


if __name__ == "__main__":
    main()
