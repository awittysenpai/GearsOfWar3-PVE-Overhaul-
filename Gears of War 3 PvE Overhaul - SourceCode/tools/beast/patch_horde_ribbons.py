"""
Enable Solo & Private Match Ribbons in Horde (GEARGAMEHORDE_SF.xxx)
Adds `bAlwaysAllowAwards = True` to Exp 18 (`Default__GearGameHorde`) cleanly inside TotalHeaderSize.
"""
import os
import struct

HORDE_PKG = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite\GearGame\CookedXbox360\GEARGAMEHORDE_SF.xxx"


def read_fstr(d, pos):
    sl = struct.unpack_from(">i", d, pos)[0]; pos += 4
    if sl > 0:
        s = d[pos:pos+sl-1].decode("latin1", errors="replace"); pos += sl
    elif sl < 0:
        s = d[pos:pos+(-sl-1)*2].decode("utf-16-be", errors="replace"); pos += (-sl) * 2
    else:
        s = ""
    return s, pos


def patch_horde_ribbons(pkg_path=HORDE_PKG):
    print(f"=== Enabling Solo & Private Ribbons in {os.path.basename(pkg_path)} ===")
    with open(pkg_path, "rb") as f:
        d = bytearray(f.read())

    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0, "GEARGAMEHORDE_SF.xxx must be uncompressed!"
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep = struct.unpack_from(">7I", d, pos)

    names = []; nflags = []; q = no
    for _ in range(nc):
        s, q = read_fstr(d, q)
        nf = struct.unpack_from(">Q", d, q)[0]; q += 8
        names.append(s); nflags.append(nf)
    assert q == io

    if "bAlwaysAllowAwards" in names:
        print("  [SKIP] bAlwaysAllowAwards already present in GEARGAMEHORDE_SF.xxx.")
        return

    bool_ni = names.index("BoolProperty")
    none_ni = names.index("None")
    std_nf = nflags[bool_ni]

    # Parse ExportTable end & locate Exp 18 (Default__GearGameHorde)
    q = eo
    e18_est = e18_ssz = e18_soff = None
    for i in range(ec):
        est = q
        q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", d, q); q += 8 + 4
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        if i + 1 == 18:
            assert names[ni] == "Default__GearGameHorde"
            e18_est = est - eo
            e18_ssz, e18_soff = ssz, soff
    exp_tbl_end = q
    assert e18_est is not None

    # Add 1 Name: "bAlwaysAllowAwards"
    new_ni = nc
    raw_nm = b"bAlwaysAllowAwards\x00"
    new_name_entry = struct.pack(">i", len(raw_nm)) + raw_nm + struct.pack(">Q", std_nf)

    new_name_table = bytes(d[no:io]) + new_name_entry
    imp_table = bytes(d[io:eo])
    exp_table = bytearray(d[eo:exp_tbl_end])

    # Patch Exp 18 Default__GearGameHorde: insert BoolProperty bAlwaysAllowAwards = 1 before trailing None
    body_18 = bytes(d[e18_soff : e18_soff + e18_ssz])
    assert struct.unpack_from(">II", body_18, len(body_18) - 8) == (none_ni, 0), "Exp 18 missing trailing None!"
    prop_bytes = struct.pack(">IIIIIIB", new_ni, 0, bool_ni, 0, 0, 0, 1)  # BoolProperty: sz=0, idx=0, val=1 (25 B)
    new_body_18 = body_18[:-8] + prop_bytes + body_18[-8:]
    new_18_off = len(d)
    d.extend(new_body_18)
    struct.pack_into(">II", exp_table, e18_est + 32, len(new_body_18), new_18_off)

    # Rebuild header inside TotalHeaderSize
    new_nc = nc + 1
    new_io = no + len(new_name_table)
    new_eo = new_io + len(imp_table)
    tables_end = new_eo + len(exp_table)
    assert tables_end <= ths, f"GEARGAMEHORDE_SF header overflow: 0x{tables_end:x} > 0x{ths:x}"

    summary = bytearray(d[0:no])
    struct.pack_into(">7I", summary, hdr_counts_off, new_nc, no, ec, new_eo, ic, new_io, 0)
    # Update Generations[0] (ExportCount, NameCount) at 0x59 if matching
    if struct.unpack_from(">2I", summary, 0x59) == (ec, nc):
        struct.pack_into(">2I", summary, 0x59, ec, new_nc)

    new_hdr = bytearray(ths)
    cur = 0
    for chunk in (summary, new_name_table, imp_table, exp_table):
        new_hdr[cur : cur + len(chunk)] = chunk
        cur += len(chunk)
    d[0:ths] = new_hdr

    with open(pkg_path, "wb") as f:
        f.write(d)
    print(f"  [OK] Default__GearGameHorde (Exp 18) @ 0x{new_18_off:x}: bAlwaysAllowAwards=True (slack={ths - tables_end:,} B)")


if __name__ == "__main__":
    patch_horde_ribbons()
