#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Pack the reset code and ROM modules into a 4 MiB OpenPS2BIOS image."""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path


ROM_SIZE = 4 * 1024 * 1024
ALIGNMENT = 16
ROMVER = b"0008AD20261214"
ENTRY = struct.Struct("<10sHI")
RESERVED_NAMES = {"RESET", "ROMDIR", "EXTINFO", "ROMVER", "-"}
FILLER_NAME = "-"
REGION_OFFSET = 0x7FF52


def _align(value: int) -> int:
    return (value + ALIGNMENT - 1) & ~(ALIGNMENT - 1)


def _validate_name(name: str) -> bytes:
    try:
        encoded = name.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError(f"file name is not ASCII: {name!r}") from exc
    if not 1 <= len(encoded) <= 9 or b"\0" in encoded:
        raise ValueError(f"file names must be 1 to 9 non-NUL ASCII bytes: {name!r}")
    return encoded


def _directory_entry(name: str, size: int) -> bytes:
    encoded = _validate_name(name)
    if not 0 <= size <= 0xFFFFFFFF:
        raise ValueError(f"file is too large for ROMDIR: {name}")
    return ENTRY.pack(encoded + b"\0" * (10 - len(encoded)), 0, size)


def _place(files: list[tuple[str, bytes]], directory_end: int,
           filler_at: int | None) -> tuple[list[tuple[str, int, bytes]], int | None]:
    """Give each file after the directory its ROM offset.

    Programs read the console region from a fixed ROM byte that repeats
    ROMVER's region letter. Files are contiguous, so one of them could cover
    that byte. A filler file named "-" (as in retail ROMs) goes before the
    file at index filler_at and ends after the byte. Returns the placed files
    and the index of the first file that would cover the byte, or None.
    """
    cursor = _align(directory_end)
    placed: list[tuple[str, int, bytes]] = []
    for index, (name, data) in enumerate(files):
        if index == filler_at:
            end = _align(REGION_OFFSET + 1)
            placed.append((FILLER_NAME, cursor, b"\xff" * (end - cursor)))
            cursor = end
        if cursor <= REGION_OFFSET < cursor + len(data):
            return placed, index
        placed.append((name, cursor, data))
        cursor = _align(cursor + len(data))
    return placed, None


def build_rom(reset: bytes, modules: list[tuple[str, bytes]], romver: bytes = ROMVER) -> bytes:
    """Return a 4 MiB ROM image; the unused area is erased (0xFF)."""
    if not reset:
        raise ValueError("RESET must not be empty")
    if len(romver) != 14:
        raise ValueError("ROMVER must be exactly 14 bytes")

    reset_data = reset + b"\xff" * (_align(len(reset)) - len(reset))
    files: list[tuple[str, bytes]] = [("RESET", reset_data), ("EXTINFO", b""), ("ROMVER", romver)]
    seen = set(RESERVED_NAMES)
    for name, data in modules:
        _validate_name(name)
        if name in seen:
            raise ValueError(f"duplicate or reserved file name: {name}")
        seen.add(name)
        files.append((name, data))

    # ROMDIR is the second file. Its size includes one all-zero terminator.
    # A filler adds an entry, which moves every file, so place them again
    # until none covers the region byte.
    body = files[1:]
    count = len(files) + 2
    placed, overlap = _place(body, len(reset_data) + count * ENTRY.size, None)
    if overlap is not None:
        count += 1
    while overlap is not None:
        placed, overlap = _place(body, len(reset_data) + count * ENTRY.size, overlap)
    directory_end = len(reset_data) + count * ENTRY.size

    records = [_directory_entry("RESET", len(reset_data)),
               _directory_entry("ROMDIR", count * ENTRY.size)]
    records.extend(_directory_entry(name, len(data)) for name, _, data in placed)
    directory = b"".join(records) + bytes(ENTRY.size)

    rom = bytearray(b"\xff" * ROM_SIZE)
    rom[:len(reset_data)] = reset_data
    rom[len(reset_data):directory_end] = directory
    for name, offset, data in placed:
        end = offset + len(data)
        if end > ROM_SIZE:
            raise ValueError(f"ROM contents exceed the 4 MiB image at {name}")
        rom[offset:end] = data
    rom[REGION_OFFSET] = romver[4]
    return bytes(rom)


def _module_argument(value: str) -> tuple[str, Path]:
    name, sep, path = value.partition("=")
    if not sep or not path:
        raise argparse.ArgumentTypeError("module must be NAME=PATH")
    try:
        _validate_name(name)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    return name, Path(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", required=True, type=Path)
    parser.add_argument("--module", action="append", default=[], type=_module_argument,
                        metavar="NAME=PATH")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        modules = [(name, path.read_bytes()) for name, path in args.module]
        args.output.write_bytes(build_rom(args.reset.read_bytes(), modules))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
