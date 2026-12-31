"""
Beast 2.0 - General RAAM Balance Patcher (RAAM_Beast_SF.xxx)
============================================================
100% synchronous, zero-polling General RAAM 2-Lives (1 Self-Revive -> Blade-Only Rage)
patch using `GearPawn_LocustGeneralRaam.ForceReformShieldEffectsCount` (Exp 778, IntProperty,
starts at 0 on every fresh pawn, NEVER reset by GSM_DBNO or ScaleDefaultHealth!):

  - Life 1 (count == 0): Full General RAAM with Kryll Shield, Kryll Swarms & Blade Executions.
  - 1st Down -> Self-Revive (`Exp 971 DBNO.DoRevival`):
      ++ForceReformShieldEffectsCount (0 -> 1); since count >= 1, IMMEDIATELY calls
      DisperseShield(true), ShutdownShieldEffects(), and ShutdownShield() ->
      Kryll Shield shatters & Kryll flock flies away -> STRAIGHT INTO BLADE-ONLY RAGE!
  - Life 2 (count == 1): Blade-Only Rage (no Kryll Shield, no Kryll Swarms, no DBNO).
      Next lethal hit kills RAAM cleanly!
  - `Exp 858 Died`: Blocks Beast Mode's forced `GDT_BledOut` kill while count < 1 so RAAM
      always gets his self-revive even 100% solo / with zero Kantus alive.
"""
import os
import struct

RAAM_PKG = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite\GearGame\CookedXbox360\RAAM_Beast_SF.xxx"
MAX_REVIVES = 1             # 2 lives total: 1 self-revive -> straight to Blade-Only Rage!
EXP_REVIVE_CNT = 778        # GearPawn_LocustGeneralRaam.ForceReformShieldEffectsCount (IntProperty, starts at 0!)
IMP_GDT_BLEDOUT = -527      # GearGame.GDT_BledOut (Class)
IMP_B_BLEDOUT = -153        # GearPawn.bBledOut (BoolProperty)
EXP_DIED_DMGTYPE = 856      # GearPawn_LocustGeneralRaam.Died.DamageType (ClassProperty)
IMP_DBNO_CNT = -252         # Older patch prefix cleanup
IMP_DEFAULT_HEALTH = -1459  # Older patch prefix cleanup


def read_fstr(d, pos):
    sl = struct.unpack_from(">i", d, pos)[0]; pos += 4
    if sl > 0:
        s = d[pos:pos+sl-1].decode("latin1", errors="replace"); pos += sl
    elif sl < 0:
        s = d[pos:pos+(-sl-1)*2].decode("utf-16-be", errors="replace"); pos += (-sl) * 2
    else:
        s = ""
    return s, pos


def patch_raam_balance(pkg_path=RAAM_PKG):
    print(f"=== Patching General RAAM 2-Lives (1 Revive -> Blade-Only Rage) in {os.path.basename(pkg_path)} ===")
    with open(pkg_path, "rb") as f:
        d = bytearray(f.read())

    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0, "RAAM_Beast_SF.xxx must be uncompressed!"
    nc, no, ec, eo, ic, io, _ = struct.unpack_from(">7I", d, pos)

    names = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(d, q); q += 8; names.append(s)
    name_idx = {s: i for i, s in enumerate(names)}

    targets = {
        778: "ForceReformShieldEffectsCount",
        858: "Died",
        880: "IsShieldActive",
        882: "ShouldReformShield",
        898: "PlayHitReactionAnimation",
        905: "PickHitReactionAnim",
        944: "ShouldForceDBNO",
        946: "AllowedToDBNO",
        952: "SwitchToNormalShieldFromDBNO",
        971: "DoRevival",
        1232: "ShouldPreventTargeting",
    }
    found = {}
    q = eo
    for i in range(ec):
        q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 8 + 12
        sz_pos = q
        ssz, soff = struct.unpack_from(">II", d, q); q += 8 + 4
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        eid = i + 1
        if eid in targets:
            assert names[ni] == targets[eid], f"Exp {eid} expected {targets[eid]}, got {names[ni]}"
            found[eid] = (sz_pos, ssz, soff)
    assert len(found) == len(targets)

    def fn_bytes(fn_name):
        return struct.pack(">II", name_idx[fn_name], 0)

    # 1. Exp 944 (ShouldForceDBNO) & Exp 946 (AllowedToDBNO) -> `return (ForceReformShieldEffectsCount < MAX_REVIVES);`
    for eid, ret_eid in ((944, 940), (946, 945)):
        sz_pos, ssz, soff = found[eid]
        orig = bytes(d[soff : soff + ssz])
        hdr = bytearray(orig[:32])
        old_msz, old_dsz = struct.unpack_from(">ii", hdr, 24)
        tail = orig[32 + old_dsz :]
        assert len(tail) == 7

        bc = (
            bytes([0x04, 0x96, 0x01])
            + struct.pack(">i", EXP_REVIVE_CNT)
            + bytes([0x2C, MAX_REVIVES, 0x16, 0x04, 0x3A])
            + struct.pack(">i", ret_eid)
            + bytes([0x53])
        )
        assert len(bc) == 17
        struct.pack_into(">ii", hdr, 24, 25, 17)
        new_body = bytes(hdr) + bc + tail
        new_off = len(d)
        d.extend(new_body)
        struct.pack_into(">II", d, sz_pos, len(new_body), new_off)
        print(f"  [OK] Exp {eid} {targets[eid]:28s} @ 0x{new_off:x}: return (count < {MAX_REVIVES}) (dsz=17, msz=25)")

    # 2. Exp 880 (IsShieldActive) & Exp 882 (ShouldReformShield):
    #    Prepend `if (ForceReformShieldEffectsCount >= MAX_REVIVES) return false;`
    old_prefixes = [
        (17, 21, bytes([0x07, 0x00, 0x15, 0x98, 0x01]) + struct.pack(">i", IMP_DEFAULT_HEALTH) + bytes([0x1D]) + struct.pack(">i", 4496) + bytes([0x16, 0x04, 0x28])),
        (16, 20, bytes([0x07, 0x00, 0x14, 0x99, 0x38, 0x3A, 0x01]) + struct.pack(">i", IMP_DBNO_CNT) + bytes([0x2C, 0x04, 0x16, 0x04, 0x28])),
        (14, 18, bytes([0x07, 0x00, 0x12, 0x99, 0x01]) + struct.pack(">i", EXP_REVIVE_CNT) + bytes([0x2C, 0x02, 0x16, 0x04, 0x28])),
    ]
    new_prefix = (
        bytes([0x07, 0x00, 0x12, 0x99, 0x01])
        + struct.pack(">i", EXP_REVIVE_CNT)
        + bytes([0x2C, MAX_REVIVES, 0x16, 0x04, 0x28])
    )
    assert len(new_prefix) == 14

    for eid in (880, 882):
        sz_pos, ssz, soff = found[eid]
        orig = bytes(d[soff : soff + ssz])
        hdr = bytearray(orig[:32])
        old_msz, old_dsz = struct.unpack_from(">ii", hdr, 24)
        orig_bc = orig[32 : 32 + old_dsz]
        tail = orig[32 + old_dsz :]
        assert len(tail) == 7

        if orig_bc.startswith(new_prefix):
            print(f"  [SKIP] Exp {eid} {targets[eid]:28s} already patched for MAX_REVIVES={MAX_REVIVES}.")
            continue
        for pd, pm, pbytes in old_prefixes:
            if orig_bc.startswith(pbytes):
                orig_bc = orig_bc[pd:]
                old_dsz -= pd; old_msz -= pm
                break

        new_bc = new_prefix + orig_bc
        new_msz = old_msz + 18
        new_dsz = old_dsz + 14
        struct.pack_into(">ii", hdr, 24, new_msz, new_dsz)
        new_body = bytes(hdr) + new_bc + tail
        new_off = len(d)
        d.extend(new_body)
        struct.pack_into(">II", d, sz_pos, len(new_body), new_off)
        print(f"  [OK] Exp {eid} {targets[eid]:28s} @ 0x{new_off:x}: if (count >= {MAX_REVIVES}) return false; (dsz {old_dsz}->{new_dsz}, msz {old_msz}->{new_msz})")

    # 3. Exp 952 (SwitchToNormalShieldFromDBNO):
    #    `if (ForceReformShieldEffectsCount < MAX_REVIVES) InitializeShieldEffects();`
    sz_pos, ssz, soff = found[952]
    orig = bytes(d[soff : soff + ssz])
    hdr = bytearray(orig[:32])
    old_msz, old_dsz = struct.unpack_from(">ii", hdr, 24)
    tail = orig[32 + old_dsz :]
    assert len(tail) == 7
    bc_952 = (
        bytes([0x07, 0x00, 0x1A, 0x96, 0x01])
        + struct.pack(">i", EXP_REVIVE_CNT)
        + bytes([0x2C, MAX_REVIVES, 0x16, 0x1B])
        + fn_bytes("InitializeShieldEffects")
        + bytes([0x16, 0x04, 0x0B, 0x53])
    )
    assert len(bc_952) == 25
    struct.pack_into(">ii", hdr, 24, 29, 25)
    new_body_952 = bytes(hdr) + bc_952 + tail
    new_off_952 = len(d)
    d.extend(new_body_952)
    struct.pack_into(">II", d, sz_pos, len(new_body_952), new_off_952)
    print(f"  [OK] Exp 952 SwitchToNormalShieldFromDBNO @ 0x{new_off_952:x}: guard InitializeShieldEffects by count < {MAX_REVIVES} (dsz=25, msz=29)")

    # 4. Exp 971 (DBNO.DoRevival):
    #    On 1st revive (count 0 -> 1 >= MAX_REVIVES), IMMEDIATELY dismiss Kryll Shield & Kryll flock -> Blade-Only Rage!
    sz_pos, ssz, soff = found[971]
    orig = bytes(d[soff : soff + ssz])
    hdr = bytearray(orig[:32])
    old_msz, old_dsz = struct.unpack_from(">ii", hdr, 24)
    orig_bc = orig[32 : 32 + old_dsz]
    tail = orig[32 + old_dsz :]
    assert len(tail) == 7

    # Preserve original 91-byte prefix regardless of whether previously patched (dsz=144) or clean (dsz=94)
    assert old_dsz in (94, 144), f"Unexpected Exp 971 layout: dsz={old_dsz}, msz={old_msz}"
    base_91 = orig_bc[:91]
    suffix_971 = (
        bytes([0xA5, 0x01]) + struct.pack(">i", EXP_REVIVE_CNT) + bytes([0x16])
        + bytes([0x07, 0x00, 0xB9, 0x99, 0x01]) + struct.pack(">i", EXP_REVIVE_CNT) + bytes([0x2C, MAX_REVIVES, 0x16])
        + bytes([0x1B]) + fn_bytes("DisperseShield") + bytes([0x27, 0x16])
        + bytes([0x1B]) + fn_bytes("ShutdownShieldEffects") + bytes([0x16])
        + bytes([0x1B]) + fn_bytes("ShutdownShield") + bytes([0x16])
        + bytes([0x04, 0x0B, 0x53])
    )
    new_bc_971 = base_91 + suffix_971
    assert len(new_bc_971) == 144
    struct.pack_into(">ii", hdr, 24, 188, 144)
    new_body_971 = bytes(hdr) + new_bc_971 + tail
    new_off_971 = len(d)
    d.extend(new_body_971)
    struct.pack_into(">II", d, sz_pos, len(new_body_971), new_off_971)
    print(f"  [OK] Exp 971 DBNO.DoRevival               @ 0x{new_off_971:x}: ++count; if (>={MAX_REVIVES}) Blade-Only Rage! (dsz=144, msz=188)")

    # 5. Exp 858 (Died): Block GearPC_Siege.Reviving's forced GDT_BledOut kill while count < MAX_REVIVES!
    sz_pos, ssz, soff = found[858]
    orig = bytes(d[soff : soff + ssz])
    hdr = bytearray(orig[:32])
    old_msz, old_dsz = struct.unpack_from(">ii", hdr, 24)
    orig_bc = orig[32 : 32 + old_dsz]
    tail = orig[32 + old_dsz :]
    assert len(tail) == 7

    def mk_died_prefix(lim):
        return (
            bytes([0x07, 0x00, 0x35, 0x72, 0x00]) + struct.pack(">i", EXP_DIED_DMGTYPE)
            + bytes([0x20]) + struct.pack(">i", IMP_GDT_BLEDOUT) + bytes([0x16])
            + bytes([0x07, 0x00, 0x35, 0x96, 0x01]) + struct.pack(">i", EXP_REVIVE_CNT) + bytes([0x2C, lim, 0x16])
            + bytes([0x14, 0x2D, 0x01]) + struct.pack(">i", IMP_B_BLEDOUT) + bytes([0x28, 0x04, 0x28])
        )

    old_died_prefix = mk_died_prefix(2)
    died_prefix = mk_died_prefix(MAX_REVIVES)
    assert len(died_prefix) == 37

    if orig_bc.startswith(died_prefix):
        print(f"  [SKIP] Exp 858 Died already guards GDT_BledOut for count < {MAX_REVIVES}.")
    else:
        if orig_bc.startswith(old_died_prefix):
            orig_bc = orig_bc[37:]
            old_dsz -= 37; old_msz -= 53
        assert old_dsz == 49 and old_msz == 69, f"Unexpected Exp 858 Died layout: dsz={old_dsz}, msz={old_msz}"
        new_bc_858 = died_prefix + orig_bc
        struct.pack_into(">ii", hdr, 24, old_msz + 53, old_dsz + 37)
        new_body_858 = bytes(hdr) + new_bc_858 + tail
        new_off_858 = len(d)
        d.extend(new_body_858)
        struct.pack_into(">II", d, sz_pos, len(new_body_858), new_off_858)
        print(f"  [OK] Exp 858 Died                         @ 0x{new_off_858:x}: block forced GDT_BledOut while count < {MAX_REVIVES} (dsz=86, msz=122)")

    # 6. Exp 898 (PlayHitReactionAnimation -> return false) & Exp 905 (PickHitReactionAnim -> return -1):
    #    Keep RAAM's hit-reaction/flinch immunity in Blade-Only Rage (when IsShieldActive() is false)
    #    so explosions/damage during Blade Charge or Melee never trigger a broken hit-reaction softlock!
    for eid, ret_eid, ret_expr, dsz_new, msz_new, desc in (
        (898, 896, bytes([0x04, 0x28]), 9, 13, "return false"),
        (905, 899, bytes([0x04, 0x1D, 0xFF, 0xFF, 0xFF, 0xFF]), 13, 17, "return -1"),
    ):
        sz_pos, ssz, soff = found[eid]
        orig = bytes(d[soff : soff + ssz])
        hdr = bytearray(orig[:32])
        old_msz, old_dsz = struct.unpack_from(">ii", hdr, 24)
        tail = orig[32 + old_dsz :]
        assert len(tail) == 7
        bc_hr = ret_expr + bytes([0x04, 0x3A]) + struct.pack(">i", ret_eid) + bytes([0x53])
        assert len(bc_hr) == dsz_new
        struct.pack_into(">ii", hdr, 24, msz_new, dsz_new)
        new_body_hr = bytes(hdr) + bc_hr + tail
        new_off_hr = len(d)
        d.extend(new_body_hr)
        struct.pack_into(">II", d, sz_pos, len(new_body_hr), new_off_hr)
        print(f"  [OK] Exp {eid} {targets[eid]:28s} @ 0x{new_off_hr:x}: {desc} (dsz={dsz_new}, msz={msz_new})")

    # 7. Exp 1232 (GearWeap_GeneralRaam_KryllFinger.ShouldPreventTargeting):
    #    Disable RMB Kryll aiming/pointing completely during Blade-Only Rage (ForceReformShieldEffectsCount >= 1).
    sz_pos, ssz, soff = found[1232]
    orig = bytes(d[soff : soff + ssz])
    hdr = bytearray(orig[:32])
    old_msz, old_dsz = struct.unpack_from(">ii", hdr, 24)
    orig_bc = bytearray(orig[32 : 32 + old_dsz])
    tail = orig[32 + old_dsz :]
    assert len(tail) == 7

    tgt_prefix = (
        bytes([0x07, 0x00, 0x30, 0x99, 0x19, 0x2E])
        + struct.pack(">i", 1021)
        + bytes([0x01]) + struct.pack(">i", -1561)
        + struct.pack(">H", 9) + struct.pack(">i", EXP_REVIVE_CNT) + bytes([0x00])
        + bytes([0x01]) + struct.pack(">i", EXP_REVIVE_CNT)
        + bytes([0x2C, MAX_REVIVES, 0x16, 0x04, 0x27])
    )
    assert len(tgt_prefix) == 32
    if bytes(orig_bc).startswith(tgt_prefix):
        print(f"  [SKIP] Exp 1232 ShouldPreventTargeting       already patched for Blade-Only Rage.")
    else:
        assert old_dsz == 65 and old_msz == 101, f"Unexpected Exp 1232 layout: dsz={old_dsz}, msz={old_msz}"
        # Shift the two original JumpIfNot targets (0x004F -> 0x007F) by +48 mem bytes
        for joff in (17, 28):
            old_t = struct.unpack_from(">H", orig_bc, joff)[0]
            struct.pack_into(">H", orig_bc, joff, old_t + 48)
        new_bc_1232 = tgt_prefix + bytes(orig_bc)
        struct.pack_into(">ii", hdr, 24, old_msz + 48, old_dsz + 32)
        new_body_1232 = bytes(hdr) + new_bc_1232 + tail
        new_off_1232 = len(d)
        d.extend(new_body_1232)
        struct.pack_into(">II", d, sz_pos, len(new_body_1232), new_off_1232)
        print(f"  [OK] Exp 1232 ShouldPreventTargeting       @ 0x{new_off_1232:x}: disable RMB aim in Blade-Only Rage (dsz=97, msz=149)")

    with open(pkg_path, "wb") as f:
        f.write(d)
    print(f"  [DONE] Saved patched {os.path.basename(pkg_path)} ({len(d):,} bytes)")


if __name__ == "__main__":
    patch_raam_balance()
