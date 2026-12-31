import struct
import sys
from pathlib import Path

OPS = {
    0x00: "END", 0x0A: "ADD", 0x0B: "SUB", 0x0C: "MUL", 0x0D: "DIV",
    0x0E: "EQ", 0x0F: "LT", 0x10: "AND", 0x11: "OR", 0x12: "NOT",
    0x17: "POP", 0x1C: "GETVAR", 0x1D: "SETVAR", 0x26: "TRACE",
    0x3A: "DEL", 0x3C: "DEFLOC", 0x3D: "CALLFN", 0x3E: "RET",
    0x47: "ADD2", 0x48: "LT2", 0x49: "EQ2", 0x4E: "GETMEM",
    0x4F: "SETMEM", 0x50: "INC", 0x51: "DEC", 0x52: "CALLMETH",
    0x53: "NEWMETH", 0x67: "GT", 0x87: "STOREREG",
}

def dump_at(path: Path, search_start: int):
    b = path.read_bytes()
    pos = b.find(b"\x88", search_start)
    plen = struct.unpack_from("<H", b, pos + 1)[0]
    cnt = struct.unpack_from("<H", b, pos + 3)[0]
    p = pos + 5
    pool = []
    for _ in range(cnt):
        e = b.index(0, p)
        pool.append(b[p:e].decode("latin1", errors="replace"))
        p = e + 1
    out = []
    while p < len(b) and len(out) < 1200:
        op = b[p]
        p += 1
        if op == 0:
            out.append("END")
            break
        if op >= 0x80:
            ln = struct.unpack_from("<H", b, p)[0]
            p += 2
            payload = b[p : p + ln]
            p += ln
            if op == 0x96:
                q = 0
                vals = []
                while q < len(payload):
                    t = payload[q]
                    q += 1
                    if t == 0:
                        e = payload.index(0, q)
                        vals.append(repr(payload[q:e].decode("latin1")))
                        q = e + 1
                    elif t == 1:
                        vals.append(f"f32({struct.unpack_from('<f', payload, q)[0]})")
                        q += 4
                    elif t == 2:
                        vals.append("null")
                    elif t == 3:
                        vals.append("undef")
                    elif t == 4:
                        vals.append(f"r{payload[q]}")
                        q += 1
                    elif t == 5:
                        vals.append(str(bool(payload[q])))
                        q += 1
                    elif t == 6:
                        vals.append(f"f64({struct.unpack_from('<d', payload, q)[0]})")
                        q += 8
                    elif t == 7:
                        vals.append(f"i32({struct.unpack_from('<i', payload, q)[0]})")
                        q += 4
                    elif t == 8:
                        idx = payload[q]
                        q += 1
                        vals.append(f"P[{idx}]={pool[idx] if idx < len(pool) else '?'}")
                    elif t == 9:
                        idx = struct.unpack_from("<H", payload, q)[0]
                        q += 2
                        vals.append(f"P[{idx}]={pool[idx] if idx < len(pool) else '?'}")
                    else:
                        vals.append(f"t{t}")
                        break
                out.append("PUSH " + ", ".join(vals))
            elif op == 0x8E:
                e = payload.index(0)
                fn = payload[:e].decode("latin1")
                out.append(f"--- DEF_FUNC2 {fn!r} ---")
            elif op in (0x99, 0x9D):
                off = struct.unpack_from("<h", payload, 0)[0]
                out.append(f"{'JMP' if op == 0x99 else 'IF'} {off:+d}")
            else:
                out.append(f"OP_{op:02X} ({ln}B)")
        else:
            out.append(OPS.get(op, f"OP_{op:02X}"))
    if len(sys.argv) >= 5:
        start_i = int(sys.argv[3])
        end_i = int(sys.argv[4])
        for i in range(max(0, start_i), min(len(out), end_i)):
            print(f"{i:04d}: {out[i]}")
    else:
        for i, line in enumerate(out):
            if any(k in line for k in (
                "DEF_FUNC2", "TopLockedRow", "TierUnlockCosts", "LockCover",
                "InitialTopLockedRow", "unselectable", "bIsLocked", "CurrentScore",
                "SelectedChar", "UnitItem", "selectedIndex", "GT", "LT", "EQ",
                "DIV", "IF", "i32(", "f64(", "Unlock", "Initialize", "UpdateCurrent"
            )):
                print(f"{i:04d}: {line}")

if __name__ == "__main__":
    dump_at(Path(sys.argv[1]), int(sys.argv[2], 16))
