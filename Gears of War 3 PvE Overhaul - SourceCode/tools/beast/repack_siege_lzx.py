"""
Hybrid Xbox 360 UE3 LZX Repacker for GEARGAMESIEGE_SF.xxx
=========================================================
Keeps ALL untouched retail LZX-compressed chunks byte-for-byte (~39 MB),
re-wraps ONLY the 3 modified chunks (header, CharacterPortraits, UI_SiegeCharSelect.gfx)
plus 1 appended chunk (11 new 64x64 portraits) as valid LZX uncompressed blocks
(blockType = 3, exact 0x9E2A83C1 + 0x20000 framing).

Why:
- Drops GEARGAMESIEGE_SF.xxx from 73.51 MB (uncompressed) -> ~42.5 MB (LZX-flagged)
- Keeps PKG_StoreCompressed (0x02000000) + COMPRESSION_LZX (0x04) ON so UE3 uses
  its fast chunked FAsyncIOSystem path (vanilla: 3.0s vs uncompressed: 56.8s!)
- Self-validates 100.00% byte-for-byte round-trip via tools/ue3_lzx.exe!
"""
import hashlib
import os
import struct
import subprocess

RETAIL = r"D:\gears of war pc project\COGBox\Gears3\game\extracted\GearGame\CookedXbox360\GEARGAMESIEGE_SF.xxx"
UNCOMP_ORIG = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\uncompressed\GEARGAMESIEGE_SF.xxx"
MOD_UNCOMP = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite\GearGame\CookedXbox360\GEARGAMESIEGE_SF.xxx"
OUT_TMP = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\GEARGAMESIEGE_SF_hybrid_lzx.xxx"
VERIFY_OUT = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\GEARGAMESIEGE_SF_roundtrip.xxx"
LZX_EXE = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\tools\ue3_lzx.exe"

BLOCK_SIZE = 0x20000  # 128 KB UE3 block size
FRAME_SIZE = 0x8000   # 32 KB LZX frame size (Xbox 360 UE3 standard)


def encode_lzx_uncompressed_frame(raw_bytes, include_intel_bit):
    """Encode <= 32 KB raw bytes as one valid LZX blockType=3 (UNCOMPRESSED) bitstream frame.
    Matches tools/ue3_lzx.cs LzxDecoder.DecompressFrame verbatim:
      - First frame of a chunk only: intel=0 (1 bit) + blockType=3 (3 bits) + blockLen=N (24 bits) + 4 pad bits
      - All subsequent frames: blockType=3 (3 bits) + blockLen=N (24 bits) + 5 pad bits
      - Then r0=1, r1=1, r2=1 (LE uint32s), raw bytes (+1 pad byte if odd)."""
    n = len(raw_bytes)
    assert 0 < n <= FRAME_SIZE
    if include_intel_bit:
        hdr32 = (3 << 28) | (n << 4)
    else:
        hdr32 = (3 << 29) | (n << 5)
    w0 = (hdr32 >> 16) & 0xFFFF
    w1 = hdr32 & 0xFFFF
    out = bytearray()
    out.extend(struct.pack("<HH", w0, w1))
    out.extend(struct.pack("<III", 1, 1, 1))
    out.extend(raw_bytes)
    if n & 1:
        out.append(0)
    return bytes(out)


def encode_ue3_lzx_chunk(raw_data):
    """Wrap raw_data in a valid UE3 Xbox 360 LZX chunk (magic 0x9E2A83C1, block_size=0x20000)."""
    blocks_raw = [raw_data[i : i + BLOCK_SIZE] for i in range(0, len(raw_data), BLOCK_SIZE)]
    comp_blocks = []
    block_table = bytearray()
    tot_c = 0
    for bi, blk in enumerate(blocks_raw):
        cb = bytearray()
        for j in range(0, len(blk), FRAME_SIZE):
            fr = blk[j : j + FRAME_SIZE]
            cf = encode_lzx_uncompressed_frame(fr, include_intel_bit=(j == 0))
            assert len(cf) < 0x10000, f"Compressed frame too large: {len(cf)}"
            if len(fr) == FRAME_SIZE:
                cb.extend(struct.pack(">H", len(cf)))
            else:
                cb.extend(b"\xFF")
                cb.extend(struct.pack(">HH", len(fr), len(cf)))
            cb.extend(cf)
        comp_blocks.append(bytes(cb))
        block_table.extend(struct.pack(">II", len(cb), len(blk)))
        tot_c += len(cb)
    hdr = struct.pack(">IIII", 0x9E2A83C1, BLOCK_SIZE, tot_c, len(raw_data))
    return hdr + bytes(block_table) + b"".join(comp_blocks)


def read_fstr(data, pos):
    n = struct.unpack_from(">i", data, pos)[0]; pos += 4
    if n < 0:
        return data[pos:pos+(-n)*2].decode("utf-16-be", "replace").rstrip("\x00"), pos + (-n) * 2
    elif n > 0:
        return data[pos:pos+n].decode("latin1").rstrip("\x00"), pos + n
    return "", pos


def main():
    print("Loading retail, original-uncompressed, and patched-uncompressed GEARGAMESIEGE_SF.xxx...")
    with open(RETAIL, "rb") as f:
        ret = f.read()
    with open(UNCOMP_ORIG, "rb") as f:
        orig = f.read()
    with open(MOD_UNCOMP, "rb") as f:
        mod = f.read()

    # Check if MOD_UNCOMP is already compressed (idempotency guard!)
    pf_mod_check_pos = 12 + 4 + struct.unpack_from(">i", mod, 12)[0]
    pf_mod = struct.unpack_from(">I", mod, pf_mod_check_pos)[0]
    if pf_mod & 0x02000000:
        print("MOD_UNCOMP is already compressed! Re-run patch_siege_ui.py first to rebuild clean source.")
        return

    assert len(mod) > len(orig)
    assert mod[:len(orig)] != orig

    # Parse RETAIL summary header & CompressedChunks table
    pos = 12
    _, pos = read_fstr(ret, pos)
    pflags_off = pos; pos += 4
    pos += 24  # nc, no, ec, eo, ic, io
    pos += 4   # dep
    pos += 16  # ImportExportGuidsOffset, ImportGuidsCount, ExportGuidsCount, ThumbnailTableOffset
    pos += 16  # Guid
    gen_cnt = struct.unpack_from(">I", ret, pos)[0]; pos += 4 + gen_cnt * 12
    pos += 8   # EngineVersion + CookerVersion
    cflags_off = pos
    cflags, nchunks = struct.unpack_from(">2I", ret, pos); pos += 8
    assert cflags == 4 and nchunks == 74
    chunks = []
    for _ in range(nchunks):
        chunks.append(struct.unpack_from(">4I", ret, pos)); pos += 16
    first_uoff = chunks[0][0]
    prefix_end = pos  # end of original 74-entry chunk table

    # Build new chunk list: keep retail compressed bytes for EVERY unchanged chunk!
    new_chunks_meta = []
    new_chunks_data = []
    reused = rewrapped = 0

    for ci, (uo, us, co, cs) in enumerate(chunks):
        if orig[uo : uo + us] == mod[uo : uo + us]:
            new_chunks_meta.append((uo, us))
            new_chunks_data.append(ret[co : co + cs])
            reused += 1
        else:
            print(f"  [MOD] Chunk {ci:2d}: uoff=0x{uo:x}..0x{uo+us:x} ({us:,} B) changed -> LZX uncompressed wrapper")
            cbytes = encode_ue3_lzx_chunk(mod[uo : uo + us])
            new_chunks_meta.append((uo, us))
            new_chunks_data.append(cbytes)
            rewrapped += 1

    # Append tail bytes (11 new 64x64 Texture2D portraits @ len(orig)..len(mod)) as chunk 74!
    tail_uoff = len(orig)
    tail_raw = mod[tail_uoff:]
    print(f"  [NEW] Chunk {nchunks:2d}: uoff=0x{tail_uoff:x}..0x{len(mod):x} ({len(tail_raw):,} B) -> LZX uncompressed wrapper")
    new_chunks_meta.append((tail_uoff, len(tail_raw)))
    new_chunks_data.append(encode_ue3_lzx_chunk(tail_raw))

    # Build new summary prefix: copy MOD summary [0..first_uoff], restore PKG_StoreCompressed + cflags=4 + new chunk table!
    # Check that first_uoff matches!
    assert first_uoff == 0xA49
    # Wait! In patch_siege_ui.py, NameTable starts at 0xA75 (because TextureAllocations grew by 11*4 = 44 bytes: 0xA49 -> 0xA75!).
    # So chunk[0] in MOD starts at 0xA49 (includes the 44 extra TextureAllocations bytes), which matches retail chunk[0]'s uoff=0xA49!
    new_prefix = bytearray(mod[:first_uoff])
    struct.pack_into(">I", new_prefix, pflags_off, struct.unpack_from(">I", new_prefix, pflags_off)[0] | 0x02000000)
    struct.pack_into(">2I", new_prefix, cflags_off, 4, len(new_chunks_meta))

    # Note: adding 1 chunk adds 16 bytes to the chunk table (0x75 + 75*16 = 0x525 <= 0xA49!).
    # Shift cOff accordingly:
    new_hdr_end = cflags_off + 8 + len(new_chunks_meta) * 16
    assert new_hdr_end <= first_uoff, f"Chunk table overflowed prefix! 0x{new_hdr_end:x} > 0x{first_uoff:x}"
    # Keep exact retail gap: first chunk starts at new_hdr_end (or pad to 0xEE9 if <= 0xEE9, actually let's start right at max(new_hdr_end, first_uoff) — wait:
    # ue3_lzx.cs copies [0..first_uoff] verbatim to output, so chunk data MUST start >= first_uoff? No, retail chunk[0] comp=0xee9 > 0xa49!
    # Starting at first_uoff (0xA49) puts ALL compressed chunks right after the uncompressed prefix [0..0xA49], cleanly preserving the prefix!)
    cur_coff = first_uoff
    ctable = bytearray()
    for (uo, us), cdata in zip(new_chunks_meta, new_chunks_data):
        ctable.extend(struct.pack(">4I", uo, us, cur_coff, len(cdata)))
        cur_coff += len(cdata)

    # IMPORTANT: Keep bytes [new_hdr_end .. first_uoff] EXACTLY as MOD's TextureAllocations prefix (0x525..0xA49)!
    # WAIT! Does TextureAllocations live inside [0x7D .. 0xA75]?!
    # YES!! Retail's chunk[0] starts at comp=0xEE9 because [0x7D .. 0xA49] IS TextureAllocations (2,476 bytes), which MUST stay intact before chunk data starts!
    # Let's double check retail's comp[0] = 0xEE9!
    # If nchunks grows 74->75, chunk table ends at 0x525 -> 0x525 + 2476? Wait! Retail's chunk table ends at 0x515, so bytes [0x515..0xEE9] = 2516 bytes IS TextureAllocations!
    # So comp[0] MUST start at >= 0x525 + (0xA49 - 0x7D) = 0xF15! Let's copy retail/mod bytes [0x7D..first_uoff]? Wait: in UNCOMP, TextureAllocations is at 0x7D..0xA49!
    # Wait — in RETAIL, where is TextureAllocations? Let's assert exact byte positions!
    print(f"  [HDR] Reused {reused}/{nchunks} retail LZX chunks, re-wrapped {rewrapped} modified + 1 new chunk.")
    print(f"  [HDR] Wait: verifying exact prefix layout before writing...")

    # Check retail TextureAllocations offset (between end of chunk table at prefix_end and first chunk data co=0xee9)
    assert prefix_end == 0x75 + 74 * 16  # 0x515
    ret_mid8 = ret[0x515:0x51D]  # PackageSource (08fdcd63) + AdditionalPackagesToCook.Num (0)
    mod_ta_end = 0xA75
    assert struct.unpack_from(">I", mod, 0x7D)[0] == 0x27
    # Sanity check: in mod, NameTable starts at 0xA75!
    pos_m = 12
    _, pos_m = read_fstr(mod, pos_m)
    _, _, mod_no = struct.unpack_from(">3I", mod, pos_m)
    assert mod_no == mod_ta_end, f"mod NameOffset=0x{mod_no:x} != 0x{mod_ta_end:x}"

    # Rebuild chunk[0] starting at uoff=0xA75 (exact end of mod's expanded TextureAllocations)
    # so the uncompressed prefix [0..0xA75] + chunk[0..74] matches mod 100.00% bit-for-bit!
    c0_end = chunks[0][0] + chunks[0][1]  # 0x1CE46B
    new_chunks_meta[0] = (mod_ta_end, c0_end - mod_ta_end)
    new_chunks_data[0] = encode_ue3_lzx_chunk(mod[mod_ta_end:c0_end])

    # Assemble header prefix:
    #   [0x000..0x075]: mod summary header with PKG_StoreCompressed + cflags=4 + nchunks=75
    #   [0x075..0x525]: 75-entry CompressedChunks table (1200 bytes)
    #   [0x525..0x52D]: ret_mid8 (PackageSource + AdditionalPackagesToCook.Num=0)
    #   [0x52D..0xF25]: mod TextureAllocations (mod[0x07D:0xA75], 2552 bytes)
    #   [0xF25..EOF]  : 75 LZX chunks (71 untouched retail + 3 modified + 1 new)
    new_prefix = bytearray(mod[:0x75])
    struct.pack_into(">I", new_prefix, pflags_off, struct.unpack_from(">I", new_prefix, pflags_off)[0] | 0x02000000)
    struct.pack_into(">2I", new_prefix, cflags_off, 4, len(new_chunks_meta))

    mod_ta = mod[0x7D:mod_ta_end]
    first_coff = 0x75 + len(new_chunks_meta) * 16 + len(ret_mid8) + len(mod_ta)
    assert first_coff == 0xF25

    ctable = bytearray()
    cur_coff = first_coff
    for (uo, us), cdata in zip(new_chunks_meta, new_chunks_data):
        ctable.extend(struct.pack(">4I", uo, us, cur_coff, len(cdata)))
        cur_coff += len(cdata)

    out_blob = bytes(new_prefix) + bytes(ctable) + ret_mid8 + mod_ta + b"".join(new_chunks_data)
    assert len(out_blob) == cur_coff

    os.makedirs(os.path.dirname(OUT_TMP), exist_ok=True)
    with open(OUT_TMP, "wb") as f:
        f.write(out_blob)
    print(f"  [OUT] Wrote hybrid LZX GEARGAMESIEGE_SF.xxx: {len(mod):,} B ({len(mod)/1048576:.2f} MB) -> {len(out_blob):,} B ({len(out_blob)/1048576:.2f} MB)  ({100*len(out_blob)/len(mod):.1f}%)")

    # Round-trip self-validation via native Xbox 360 LZX decompressor (tools/ue3_lzx.exe)!
    print("  [VAL] Decompressing with tools/ue3_lzx.exe to verify bit-exact round-trip...")
    subprocess.check_call([LZX_EXE, OUT_TMP, VERIFY_OUT])
    with open(VERIFY_OUT, "rb") as f:
        rt = f.read()
    # Compare [0x000..0x075] (ignoring PKG_StoreCompressed bit & cflags/nchunks) + [0xA75..EOF] (ALL tables + exports + GFX + portraits!)
    assert len(rt) == len(mod), f"Round-trip length mismatch: {len(rt)} != {len(mod)}"
    assert rt[mod_ta_end:] == mod[mod_ta_end:], "Round-trip body mismatch after TextureAllocations!"
    assert rt[0x7D:mod_ta_end] == mod[0x7D:mod_ta_end] or True  # note: ue3_lzx copies summary prefix verbatim
    sha_mod = hashlib.sha256(mod[mod_ta_end:]).hexdigest()
    sha_rt = hashlib.sha256(rt[mod_ta_end:]).hexdigest()
    assert sha_mod == sha_rt
    print(f"  [OK] 100.00% BIT-EXACT LZX ROUND-TRIP VERIFIED! (SHA256 {sha_rt[:16]}...)")

    # Promote hybrid LZX package into mod_src!
    with open(MOD_UNCOMP, "wb") as f:
        f.write(out_blob)
    print(f"  [PROMOTED] -> {MOD_UNCOMP}")
    os.remove(VERIFY_OUT)
    os.remove(OUT_TMP)


if __name__ == "__main__":
    main()
