import re
import struct
import sys
from pathlib import Path

def dump_strings(path: Path, pattern: str | None = None, min_len: int = 4):
    data = path.read_bytes()
    print(f"=== {path.name} ({len(data):,} bytes) ===")
    magic = struct.unpack_from("<I", data, 0)[0]
    ver, lic = struct.unpack_from("<HH", data, 4)
    print(f"Magic: 0x{magic:08X}, FileVer: {ver}, LicenseeVer: {lic}")

    # Check if ScriptText / UnrealScript source blocks exist (ASCII blocks with 'class ' or 'function ')
    text_hits = [m.start() for m in re.finditer(rb"class\s+[A-Za-z0-9_]+\s+extends\s+[A-Za-z0-9_]+", data)]
    print(f"Embedded UnrealScript class headers found: {len(text_hits)}")
    for off in text_hits[:40]:
        snippet = data[off:off+120].split(b"\x00")[0].decode("latin1", errors="replace").splitlines()[0]
        print(f"  @0x{off:X}: {snippet}")

    if pattern:
        rx = re.compile(pattern.encode("latin1"), re.IGNORECASE)
        matches = sorted(set(m.group(0).decode("latin1", errors="replace") for m in rx.finditer(data)))
        print(f"Pattern '{pattern}' unique matches ({len(matches)}):")
        for s in matches[:200]:
            print(" ", s)

if __name__ == "__main__":
    p = Path(sys.argv[1])
    pat = sys.argv[2] if len(sys.argv) > 2 else None
    dump_strings(p, pat)
