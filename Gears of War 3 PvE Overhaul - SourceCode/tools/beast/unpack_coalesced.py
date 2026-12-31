import struct
import sys
from pathlib import Path

def read_fstring_be(data: bytes, pos: int):
    (length,) = struct.unpack_from(">i", data, pos)
    pos += 4
    if length == 0:
        return "", pos
    if length < 0:
        nchars = -length
        raw = data[pos : pos + nchars * 2]
        pos += nchars * 2
        return raw.decode("utf-16-le").rstrip("\x00"), pos
    else:
        raw = data[pos : pos + length]
        pos += length
        return raw.decode("latin1").rstrip("\x00"), pos

def parse_coalesced(path: Path):
    data = path.read_bytes()
    pos = 0
    (file_count,) = struct.unpack_from(">I", data, pos)
    pos += 4
    files = {}
    for _ in range(file_count):
        fname, pos = read_fstring_be(data, pos)
        (sec_count,) = struct.unpack_from(">I", data, pos)
        pos += 4
        sections = []
        for _ in range(sec_count):
            sname, pos = read_fstring_be(data, pos)
            (kv_count,) = struct.unpack_from(">I", data, pos)
            pos += 4
            pairs = []
            for _ in range(kv_count):
                k, pos = read_fstring_be(data, pos)
                v, pos = read_fstring_be(data, pos)
                pairs.append((k, v))
            sections.append((sname, pairs))
        files[fname] = sections
    return files, pos, len(data)

def render_ini(sections) -> str:
    lines = []
    for sname, pairs in sections:
        lines.append(f"[{sname}]")
        for k, v in pairs:
            lines.append(f"{k}={v}")
        lines.append("")
    return "\n".join(lines)

if __name__ == "__main__":
    p = Path(sys.argv[1])
    files, pos, total = parse_coalesced(p)
    print(f"Parsed {len(files)} files from {p.name} (pos={pos}/{total})")
    if len(sys.argv) > 2:
        out_dir = Path(sys.argv[2])
        out_dir.mkdir(parents=True, exist_ok=True)
        for fname, sections in files.items():
            safe = fname.replace("..\\", "").replace("\\", "__")
            (out_dir / safe).write_text(render_ini(sections), encoding="utf-8")
        print(f"Dumped {len(files)} files to {out_dir}")
    else:
        for fname, sections in files.items():
            print(f"  {fname} ({len(sections)} sections)")
