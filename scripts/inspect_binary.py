#!/usr/bin/env python3
"""Inspect executable binary formats and CPU architectures without external tools.

Supports thin and universal Mach-O (macOS), ELF (Linux) and PE (Windows)
headers. Used by the runtime build, smoke test and release verification scripts
to prove that each packaged binary targets the intended platform architecture.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

MACHO_CPU_TYPES = {
    7: "x86",
    12: "arm",
    18: "ppc",
    0x01000007: "x86_64",
    0x0100000C: "arm64",
    0x0200000C: "arm64_32",
}

ELF_MACHINES = {
    3: "x86",
    8: "mips",
    20: "ppc",
    21: "ppc64",
    40: "arm",
    62: "x86_64",
    183: "arm64",
    243: "riscv",
}

PE_MACHINES = {
    0x014C: "x86",
    0x01C0: "arm",
    0x01C4: "armv7",
    0x0200: "ia64",
    0x8664: "x86_64",
    0xAA64: "arm64",
}

MACHO_FAT_MAGIC = 0xCAFEBABE
MACHO_FAT_CIGAM = 0xBEBAFECA
MACHO_FAT_MAGIC_64 = 0xCAFEBABF
MACHO_FAT_CIGAM_64 = 0xBFBAFECA
MACHO_THIN_MAGICS = {
    b"\xfe\xed\xfa\xce": ">",
    b"\xce\xfa\xed\xfe": "<",
    b"\xfe\xed\xfa\xcf": ">",
    b"\xcf\xfa\xed\xfe": "<",
}


def _unpack(fmt: str, data: bytes, offset: int):
    size = struct.calcsize(fmt)
    if offset + size > len(data):
        raise ValueError("Truncated binary header")
    return struct.unpack_from(fmt, data, offset)


def inspect_macho(data: bytes) -> dict:
    magic = struct.unpack_from(">I", data, 0)[0]
    if magic in (MACHO_FAT_MAGIC, MACHO_FAT_CIGAM) or magic in (
        MACHO_FAT_MAGIC_64,
        MACHO_FAT_CIGAM_64,
    ):
        endian = ">" if magic in (MACHO_FAT_MAGIC, MACHO_FAT_MAGIC_64) else "<"
        is64 = magic in (MACHO_FAT_MAGIC_64, MACHO_FAT_CIGAM_64)
        nfat = _unpack(endian + "I", data, 4)[0]
        if not 1 <= nfat <= 32:
            raise ValueError(f"Implausible Mach-O fat architecture count: {nfat}")
        entry_size = 32 if is64 else 20
        architectures: list[str] = []
        cputypes: list[int] = []
        for index in range(nfat):
            offset = 8 + index * entry_size
            cputype = _unpack(endian + "I", data, offset)[0]
            cputypes.append(cputype)
            architectures.append(MACHO_CPU_TYPES.get(cputype, f"unknown-{cputype:#x}"))
        return {
            "format": "Mach-O",
            "kind": "universal",
            "architectures": architectures,
            "cputypes": cputypes,
            "bits": 64,
        }

    header = data[:4]
    endian = MACHO_THIN_MAGICS.get(header)
    if endian is None:
        raise ValueError("Not a Mach-O binary")
    cputype = _unpack(endian + "I", data, 4)[0]
    is64 = "64" in ("64" if header in (b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe") else "32")
    return {
        "format": "Mach-O",
        "kind": "thin",
        "architectures": [MACHO_CPU_TYPES.get(cputype, f"unknown-{cputype:#x}")],
        "cputypes": [cputype],
        "bits": 64 if is64 else 32,
    }


def inspect_elf(data: bytes) -> dict:
    if data[:4] != b"\x7fELF":
        raise ValueError("Not an ELF binary")
    elf_class = data[4] if len(data) > 4 else 0
    endian_byte = data[5] if len(data) > 5 else 0
    endian = "<" if endian_byte == 1 else ">" if endian_byte == 2 else None
    if endian is None:
        raise ValueError("Unknown ELF endianness")
    machine = _unpack(endian + "H", data, 18)[0]
    return {
        "format": "ELF",
        "kind": "thin",
        "architectures": [ELF_MACHINES.get(machine, f"unknown-{machine}")],
        "machine": machine,
        "bits": 64 if elf_class == 2 else 32,
    }


def inspect_pe(data: bytes) -> dict:
    if data[:2] != b"MZ":
        raise ValueError("Not a PE binary")
    pe_offset = _unpack("<I", data, 0x3C)[0]
    if data[pe_offset : pe_offset + 4] != b"PE\x00\x00":
        # Some minimal test images may be truncated before the PE signature.
        if pe_offset + 6 > len(data):
            raise ValueError("Truncated PE header")
        raise ValueError("Missing PE signature")
    machine = struct.unpack_from("<H", data, pe_offset + 4)[0]
    optional_offset = pe_offset + 24
    magic = None
    bits = None
    if optional_offset + 2 <= len(data):
        magic = struct.unpack_from("<H", data, optional_offset)[0]
        bits = 64 if magic == 0x20B else 32 if magic == 0x10B else None
    return {
        "format": "PE",
        "kind": "thin",
        "architectures": [PE_MACHINES.get(machine, f"unknown-{machine:#x}")],
        "machine": machine,
        "bits": bits,
    }


def inspect(path: str | Path) -> dict:
    binary = Path(path)
    data = binary.read_bytes()
    if len(data) < 16:
        raise ValueError(f"File is too small to be an executable: {binary}")
    result: dict
    if data[:4] == b"\x7fELF":
        result = inspect_elf(data)
    elif data[:2] == b"MZ":
        result = inspect_pe(data)
    else:
        result = inspect_macho(data)
    result["path"] = str(binary)
    result["size"] = len(data)
    return result


def _format_matches(actual: str, expected: str) -> bool:
    expected = expected.lower()
    actual = actual.lower()
    return (
        (expected in ("macho", "mach-o") and actual == "mach-o")
        or (expected == "elf" and actual == "elf")
        or (expected == "pe" and actual == "pe")
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--expect-format", help="macho, elf or pe")
    parser.add_argument(
        "--expect-arch",
        action="append",
        default=[],
        help="Expected architecture (repeat for a universal binary)",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        info = inspect(args.path)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    errors = []
    if args.expect_format and not _format_matches(info["format"], args.expect_format):
        errors.append(f"format {info['format']} != {args.expect_format}")
    if args.expect_arch:
        expected = set(args.expect_arch)
        actual = set(info["architectures"])
        if actual != expected:
            errors.append(
                f"architectures {sorted(actual)} != expected {sorted(expected)}"
            )
    payload = {"ok": not errors, "errors": errors, **info}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(
            f"{info['format']} {info['kind']} "
            f"[{', '.join(info['architectures'])}] {info['size']} bytes: {info['path']}"
        )
        for error in errors:
            print(f"Error: {error}", file=sys.stderr)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
