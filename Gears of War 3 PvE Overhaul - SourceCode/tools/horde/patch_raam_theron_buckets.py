"""
Patch the staged Horde 2.5 / PvE Overhaul copy of RAAM_Beast_SF.xxx:
  1. Default__GearPawn_LocustEliteTheron.BossNumHealthBuckets: 5 -> 3
  2. Reparent GearPawn_LocustEliteBoomerFlail (+ CDO) and
     GearPawn_LocustEliteTheron (+ CDO) from GearGameDLC -> GearGameContent
     so GearGameHorde_Base.GetEnemyPawnClass() finds all 3 RAAM squad pawns natively!
NEVER modifies the published Beast 2.0 folder!
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue3_bc import read_fstr

TARGET_BUCKETS = 1
REPARENT_TO_CONTENT = {
    "GearPawn_LocustEliteBoomerFlail",
    "Default__GearPawn_LocustEliteBoomerFlail",
    "GearPawn_LocustEliteTheron",
    "Default__GearPawn_LocustEliteTheron",
}

# Staged Horde 2.5 balance overrides (NEVER modifies published mods\Beast!)
INT_OVERRIDES = {
    "Default__GearPawn_LocustGeneralRaam": {
        "DefaultHealth": 8000,
        "MaxDamageTakenPerHit": 900,
    },
    "Default__GearPawn_LocustEliteBoomerFlail": {
        "DefaultHealth": 2500,
        "DefaultHealthAIEnemy": 2800,
    },
    "Default__GearPawn_LocustEliteTheron": {
        "BossNumHealthBuckets": TARGET_BUCKETS,
        "DefaultHealth": 1800,
        "DefaultHealthAIEnemy": 2000,
    },
}
BOOL_OVERRIDES = {
    "Default__GearPawn_LocustEliteBoomerFlail": {
        "bCanRechargeHealth": False,
    },
    "Default__GearPawn_LocustEliteTheron": {
        "bCanRechargeHealth": False,
    },
}


def patch_raam_package(pkg_path):
    assert os.path.exists(pkg_path), f"Missing package: {pkg_path}"
    with open(pkg_path, "rb") as f:
        data = bytearray(f.read())

    pos = 12
    _, pos = read_fstr(data, pos)
    pos += 4  # pflags
    nc, no, ec, eo, ic, io, dep = struct.unpack_from(">7I", data, pos)

    names = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(data, q)
        q += 8
        names.append(s)
    assert q == io

    imps = []
    q = io
    for _ in range(ic):
        _, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", data, q)
        q += 28
        imps.append((names[cn_i], out_i, names[on_i]))
    assert q == eo

    # Walk ExportTable and record exact entry offsets
    exp_entries = []
    ggc_eid = None
    q = eo
    for i in range(ec):
        est = q
        cls_i, sup_i, out_i, on_i, _ = struct.unpack_from(">iiiii", data, q)
        ssz, soff = struct.unpack_from(">II", data, q + 32)
        nnet = struct.unpack_from(">I", data, q + 44)[0]
        q += 48 + nnet * 4 + 20
        nm = names[on_i]
        cls_nm = imps[-cls_i - 1][2] if cls_i < 0 else (names[exp_entries[cls_i - 1][1]] if cls_i > 0 and cls_i <= len(exp_entries) else "Class")
        if nm == "GearGameContent" and out_i == 0 and cls_nm == "Package":
            ggc_eid = i + 1
        exp_entries.append((est, on_i, nm, out_i, ssz, soff))

    assert ggc_eid is not None, "Package GearGameContent export not found in RAAM_Beast_SF.xxx!"

    # 1. Reparent Elite Mauler & Elite Theron pawns + CDOs -> GearGameContent (in-place 4B OuterIndex!)
    reparented = 0
    for idx, (est, on_i, nm, out_i, ssz, soff) in enumerate(exp_entries, 1):
        if nm in REPARENT_TO_CONTENT:
            struct.pack_into(">i", data, est + 8, ggc_eid)
            reparented += 1
            print(f"  [OK] {os.path.basename(pkg_path)} Exp {idx:4d} {nm:42s}: Outer {out_i} -> {ggc_eid} (GearGameContent)")
    assert reparented == len(REPARENT_TO_CONTENT), f"Expected {len(REPARENT_TO_CONTENT)} reparents, got {reparented}"

    # 2. Tune staged Horde 2.5 CDO balance fields via tagged property stream (no hardcoded offsets!)
    for idx, (est, on_i, nm, out_i, ssz, soff) in enumerate(exp_entries, 1):
        i_map = INT_OVERRIDES.get(nm, {})
        b_map = BOOL_OVERRIDES.get(nm, {})
        if not i_map and not b_map:
            continue
        p = soff + 4  # skip NetIndex
        end = soff + ssz
        hit_i, hit_b = set(), set()
        while p + 8 <= end:
            pni, _ = struct.unpack_from(">II", data, p)
            if pni >= len(names):
                break
            pnm = names[pni]
            if pnm == "None":
                break
            p += 8
            pti, _, psize, _ = struct.unpack_from(">IIII", data, p)
            if pti >= len(names):
                break
            tnm = names[pti]
            p += 16
            if tnm in ("StructProperty", "ByteProperty"):
                p += 8
            elif tnm == "BoolProperty":
                if pnm in b_map:
                    old_b = bool(data[p])
                    data[p] = 1 if b_map[pnm] else 0
                    hit_b.add(pnm)
                    print(f"  [OK] {os.path.basename(pkg_path)} Exp {idx:4d} {nm}.{pnm}: {old_b} -> {b_map[pnm]} (@0x{p:X})")
                p += 1
                continue
            if tnm == "IntProperty" and psize == 4 and pnm in i_map:
                old_v = struct.unpack_from(">i", data, p)[0]
                struct.pack_into(">i", data, p, i_map[pnm])
                hit_i.add(pnm)
                print(f"  [OK] {os.path.basename(pkg_path)} Exp {idx:4d} {nm}.{pnm}: {old_v} -> {i_map[pnm]} (@0x{p:X})")
            elif tnm == "ArrayProperty" and nm == "Default__GearPawn_LocustGeneralRaam" and pnm == "PhaseInfoDefaults":
                # Raise PhaseInfoDefaults[1, 2, 4].BucketHealth from 2000/2500/3000 -> 8000 so PostBeginPlay()
                # does NOT overwrite RAAM's 8000 HP back down to 1250 HP (Casual) / 2125 HP (Normal)!
                arr_end = p + psize
                acnt = struct.unpack_from(">I", data, p)[0]
                r = p + 4
                bh_hits = 0
                for a_i in range(acnt):
                    while r + 8 <= arr_end:
                        sni = struct.unpack_from(">I", data, r)[0]; r += 8
                        sp = names[sni]
                        if sp == "None":
                            break
                        sti = struct.unpack_from(">I", data, r)[0]; r += 8
                        st = names[sti]
                        ss, _ = struct.unpack_from(">II", data, r); r += 8
                        if st in ("StructProperty", "ByteProperty"):
                            r += 8
                        elif st == "BoolProperty":
                            r += 1
                            continue
                        if st == "IntProperty" and ss == 4 and sp == "BucketHealth" and a_i in (1, 2, 4):
                            old_bh = struct.unpack_from(">i", data, r)[0]
                            struct.pack_into(">i", data, r, 8000)
                            bh_hits += 1
                            print(f"  [OK] {os.path.basename(pkg_path)} Exp {idx:4d} {nm}.PhaseInfoDefaults[{a_i}].BucketHealth: {old_bh} -> 8000 (@0x{r:X})")
                        r += ss
                assert bh_hits == 3, f"Expected 3 PhaseInfoDefaults BucketHealth patches, got {bh_hits}"
            p += psize
        assert hit_i == set(i_map.keys()), f"{nm} missing int overrides: {set(i_map.keys()) - hit_i}"
        assert hit_b == set(b_map.keys()), f"{nm} missing bool overrides: {set(b_map.keys()) - hit_b}"

    # 3. Runtime-gate General RAAM DBNO via IsHumanControlled() (Imp -1066):
    #      if (!IsHumanControlled()) return false;   // Horde AI Boss: NEVER goes DBNO (no post-down freeze/Kryll loss!)
    #      return ForceReformShieldEffectsCount < 1; // Beast 2.0 Player: FULL DBNO self-revive -> Blade-Only Rage!
    #    ZERO new imports/names/header growth! Appends 2 tiny 68B export bodies at EOF.
    imp_ishuman = None
    for idx_i, (cn, out_i, onm) in enumerate(imps, 1):
        if cn == "Function" and onm == "IsHumanControlled":
            imp_ishuman = -idx_i
            break
    assert imp_ishuman is not None, "Import Function IsHumanControlled not found in RAAM_Beast_SF.xxx!"

    dbno_patched = 0
    for idx, (est, on_i, nm, out_i, ssz, soff) in enumerate(exp_entries, 1):
        if nm in ("ShouldForceDBNO", "AllowedToDBNO") and ssz == 56:
            orig = bytes(data[soff : soff + ssz])
            hdr_prefix = orig[:24]  # net_idx..text_pos unchanged
            tail = orig[-7:]        # original 7-byte func footer (00000000 020002)
            # Extract exact ForceReformShieldEffectsCount ref & ReturnValue ref from original bytecode
            rel = orig.find(bytes([0x04, 0x96, 0x01]))
            assert rel >= 0, f"Original return pattern missing in {nm} (Exp {idx})!"
            prop_ref = orig[rel + 3 : rel + 7]
            rel_ret = orig.find(bytes([0x04, 0x3A]), rel)
            assert rel_ret >= 0, f"Original EX_ReturnNothing missing in {nm} (Exp {idx})!"
            ret_ref = orig[rel_ret + 2 : rel_ret + 6]

            # Build gated script:
            #   07 001C                          if (!IsHumanControlled()) goto ret_false
            #   1C <imp_ishuman> 4A 16           IsHumanControlled()
            #   04 96 01 <prop_ref> 2C 01 16     return ForceReformShieldEffectsCount < 1
            #   04 28                            ret_false: return false
            #   04 3A <ret_ref>                  EX_ReturnNothing
            #   53                               EX_EndOfScript
            code = (
                bytes([0x07, 0x00, 0x1C])
                + bytes([0x1C]) + struct.pack(">i", imp_ishuman) + bytes([0x4A, 0x16])
                + bytes([0x04, 0x96, 0x01]) + prop_ref + bytes([0x2C, 0x01, 0x16])
                + bytes([0x04, 0x28])
                + bytes([0x04, 0x3A]) + ret_ref
                + bytes([0x53])
            )
            disk_sz = len(code)
            mem_sz = disk_sz + 12  # 3 object refs * (+4 bytes each in memory: imp_ishuman, prop_ref, ret_ref)
            assert disk_sz == 29 and mem_sz == 41, f"Unexpected sizes: disk={disk_sz}, mem={mem_sz}"
            new_body = hdr_prefix + struct.pack(">II", mem_sz, disk_sz) + code + tail
            new_off = len(data)
            data.extend(new_body)
            struct.pack_into(">II", data, est + 32, len(new_body), new_off)
            dbno_patched += 1
            print(f"  [OK] {os.path.basename(pkg_path)} Exp {idx:4d} {nm:20s}: IsHumanControlled() DBNO gate (@0x{new_off:X}, sz={len(new_body)}, disk={disk_sz}, mem={mem_sz})")
    assert dbno_patched == 2, f"Expected 2 RAAM DBNO gates, got {dbno_patched}"

    # 4. Cap ALL per-hit damage on AI General RAAM (!IsHumanControlled()) in AdjustPawnDamage (Exp 895):
    #    Original bc[0:85] (mem=125 = 0x7D) only capped GearAI bot damage to MaxDamageTakenPerHit, letting a single
    #    human Torque Bow stick (1000 + 708 radial) 1-shot RAAM! Replace bc[0:85] with exact 125-byte mem layout:
    #      [66 x EX_Nothing] + if (!IsHumanControlled() && Damage > MaxDamageTakenPerHit) Damage = MaxDamageTakenPerHit;
    #    ZERO jump offset shifts anywhere in bc[85:] AND Beast 2.0 Human RAAM (IsHumanControlled()==True) stays 100% untouched!
    apd_patched = 0
    for idx, (est, on_i, nm, out_i, ssz, soff) in enumerate(exp_entries, 1):
        if nm == "AdjustPawnDamage" and ssz == 498:
            orig = bytes(data[soff : soff + ssz])
            hdr_prefix = orig[:24]
            bbsz, dssz = struct.unpack_from(">II", orig, 24)
            bc = orig[32 : 32 + dssz]
            tail = orig[32 + dssz :]
            assert bbsz == 659 and dssz == 459, f"Unexpected AdjustPawnDamage sizes: {bbsz}/{dssz}"
            assert bc[0:4] == bytes([0x0B, 0x07, 0x00, 0x7D]), f"Unexpected AdjustPawnDamage header: {bc[:8].hex()}"
            assert bc[85:90] == bytes([0x1C, 0xFF, 0xFF, 0xFB, 0x5A]), "Super.AdjustPawnDamage not at disk offset 85!"
            # Extract exact refs from original bc[48:85] (imp_ishuman, out-param Damage, MaxDamageTakenPerHit)
            chk_ish = bc[48:57]    # 81 1C <imp_ishuman> 4A 16 16 (9B disk, 13B mem)
            chk_gt  = bc[58:73]    # 18 00 15  97 48 <Damage> 01 <MaxDmg> 16 (15B disk, 23B mem)
            set_dmg = bc[74:85]    # 0F 48 <Damage> 01 <MaxDmg> (11B disk, 19B mem)
            assert chk_ish[0:2] == bytes([0x81, 0x1C]) and chk_gt[0:4] == bytes([0x18, 0x00, 0x15, 0x97]) and set_dmg[0:2] == bytes([0x0F, 0x48])
            # New prefix: 65 * 0x0B (65B mem) + 07 00 7D (3B) + 82 (1B) + chk_ish (13B) + chk_gt (23B) + 16 (1B) + set_dmg (19B) = 125B (0x7D) EXACT!
            new_pfx = (
                bytes([0x0B]) * 65
                + bytes([0x07, 0x00, 0x7D, 0x82])
                + chk_ish
                + chk_gt
                + bytes([0x16])
                + set_dmg
            )
            assert len(new_pfx) == 105  # 105 disk bytes + 5 refs * 4 = 125 mem bytes (0x7D)!
            new_bc = new_pfx + bc[85:]
            new_dssz = len(new_bc)
            new_bbsz = bbsz  # exact same 659 mem bytes!
            new_body = hdr_prefix + struct.pack(">II", new_bbsz, new_dssz) + new_bc + tail
            new_off = len(data)
            data.extend(new_body)
            struct.pack_into(">II", data, est + 32, len(new_body), new_off)
            apd_patched += 1
            print(f"  [OK] {os.path.basename(pkg_path)} Exp {idx:4d} AdjustPawnDamage    : AI universal MaxDamageTakenPerHit cap (@0x{new_off:X}, sz={len(new_body)}, disk={new_dssz}, mem={new_bbsz})")
    assert apd_patched == 1, f"Expected 1 RAAM AdjustPawnDamage patch, got {apd_patched}"

    with open(pkg_path, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    assert len(sys.argv) == 2, "Usage: patch_raam_theron_buckets.py <path/to/RAAM_Beast_SF.xxx>"
    patch_raam_package(sys.argv[1])
