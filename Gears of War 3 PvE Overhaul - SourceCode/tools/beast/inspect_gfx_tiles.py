import struct
from pathlib import Path

def read_bits_reader(data, byte_off):
    pos = [byte_off * 8]
    def rb(n, signed=False):
        v = 0
        for _ in range(n):
            b = data[pos[0] // 8]
            v = (v << 1) | ((b >> (7 - (pos[0] % 8))) & 1)
            pos[0] += 1
        if signed and n > 0 and (v & (1 << (n - 1))):
            v -= (1 << n)
        return v
    return rb, pos

def parse_sprite88_detail(path: Path):
    b = path.read_bytes()
    nbits = b[8] >> 3
    p = 8 + ((5 + 4 * nbits + 7) // 8) + 4
    while p < len(b):
        code_len = struct.unpack_from("<H", b, p)[0]; p += 2
        tag = code_len >> 6; ln = code_len & 0x3F
        if ln == 0x3F: ln = struct.unpack_from("<I", b, p)[0]; p += 4
        data = b[p:p+ln]; p += ln
        if tag == 0: break
        if tag == 39 and struct.unpack_from("<H", data, 0)[0] == 88:
            sp = 4
            while sp < len(data):
                cl = struct.unpack_from("<H", data, sp)[0]; sp += 2
                stag = cl >> 6; sln = cl & 0x3F
                if sln == 0x3F: sln = struct.unpack_from("<I", data, sp)[0]; sp += 4
                sdata = data[sp:sp+sln]; sp += sln
                if stag == 0: break
                if stag == 26:
                    flags = sdata[0]
                    depth = struct.unpack_from("<H", sdata, 1)[0]
                    if depth in (1, 17, 33, 49, 129, 345):
                        print(f"\n=== depth={depth} flags={flags:#04x} len={sln} ===")
                        print("  raw:", sdata[:120])
                        # find printable strings
                        strs = [s.decode("latin1") for s in sdata.split(b"\x00") if len(s) >= 2 and all(32 <= c < 127 for c in s)]
                        print("  strings:", strs)
                        if flags & 0x08:
                            # parse matrix then cxform
                            rb, pos = read_bits_reader(sdata, 5) # after flags(1)+depth(2)+cid(2)
                            if rb(1): nb=rb(5); rb(nb,True); rb(nb,True)
                            if rb(1): nb=rb(5); rb(nb,True); rb(nb,True)
                            nb=rb(5); tx=rb(nb,True)/20; ty=rb(nb,True)/20
                            pos[0] = ((pos[0] + 7) // 8) * 8
                            has_add = rb(1); has_mul = rb(1); cnb = rb(4)
                            mul = [rb(cnb, True) for _ in range(4)] if has_mul else None
                            add = [rb(cnb, True) for _ in range(4)] if has_add else None
                            print(f"  pos=({tx},{ty}) CXFORM has_mul={has_mul} mul(RGBA/256)={mul} has_add={has_add} add={add}")

parse_sprite88_detail(Path(r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\omega_audit\UI_BeastEliteCharSelect.gfx"))
