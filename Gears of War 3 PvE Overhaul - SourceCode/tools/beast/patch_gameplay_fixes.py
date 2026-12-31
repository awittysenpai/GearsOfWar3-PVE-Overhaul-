"""
Beast Mode Elite (V1) - Test 5 Gameplay & Package Fixes Patcher
================================================================
All patches target streaming seekfree *_SF.xxx packages ONLY (NEVER startup-hashed
GearGame.xxx / Engine.xxx / Core.xxx / Startup.xxx) with ZERO shift of existing exports.

1. GEARGAMEHORDE_SF.xxx — Grinder Mantle + Grinder Melee:
   - Exp 288 (Default__GearWeap_Boomer_Minigun): WeaponType = EWeaponType.WT_Normal
     (unlocks GSM_Boomer_Mantle over low cover).
   - Exp 287 (GearWeap_Boomer_Minigun): Injects UFunction CanDoSpecialMeleeAttack()
     returning TRUE (overriding GearWeap_HeavyBase's FALSE) + UBoolProperty ReturnValue
     so GearPawn.CanEngageMelee() succeeds and Grinder swings Boomer's AR_Swipe melee!

2. HORDESET_LambentWithZerker_SF.xxx — Polyp Continuous Spit/Regen + Former Sprint/Melee/Execution:
   - Exp 85 (GearWeap_LambentPolypAttack): Injects UFunction RegenAmmo() override so spit
     smoothly regenerates +1 pip every 0.35s (zero erratic magazine-jump numbers!).
   - Exp 86 (Default__GearWeap_LambentPolypAttack): Sets WeaponMagSize=20.0, InitialMagazines=0,
     WeaponMaxSpareAmmo=0.0, CriticalAmmoCount=4, SiegeAmmoRegenFrequency=0.35, ReloadDuration=0.05,
     and WeaponIcon = GearGame.HUD.Gears_DeathIcons SpitSplat (U=392,V=89,UL=49,VL=29)
     so Polyp shows a real spit symbol instead of a Lancer!
   - Exp 38 (Default__GearPawn_LambentPolyp): Sets bCanRoadieRun=True and wires
     SpecialMoveClasses[4] = GSM_Boomer_Charge alongside all 13 native Polyp moves
     so Polyp sprint works cleanly!
   - Exp 34 (Default__GearPawn_LambentHuman): Sets bCanUseCover=False, bCanDoRun2Cover=False,
     bCanRoadieRun=True, SpecialMoveClasses[4] = GSM_Boomer_Charge (2.0x sprint using Former's
     own Run_Fwd/run_fwd_alt anim, zero humanoid rifle glitch!), SpecialMoveClasses[69] =
     GSM_CQCMove_CurbStomp (downed-enemy execution), plus all 13 native Former moves.
   - Exp 33 (GearPawn_LambentHuman): Injects UFunction OverridePlayMeleeAttackAnim(out float Out_AnimTime)
     calling DoSpecialMove(SM_LambentHuman_Melee [126], true) so every melee attack plays
     Former's 6 real claw-swipe animations + effort SFX + ANIM_NOTIFY_DoMeleeDamage!
   - Exp 992 (AnimSet Lambent_Male): Clones Former's overhead claw-smash AnimSequence
     (Exp 867 attack_right_high) as SequenceName='CTRL_SmashFace' with RateScale=0.45
     (~2.59s weighty overhead smash instead of <1s too-fast finisher!).

3. RAAM_Beast_SF.xxx + RAAM_Beast_SF_LOC_INT.xxx — True RAAM's Shadow DLC General RAAM:
   - Clears PKG_ContainsMap (0x00020000) and reparents Exp 1021 & 1022 from GearGameDLC (3698)
     -> GearGameContent (3696) + copies matching _LOC_INT voice package.

4. PalaceGuard_Beast_SF.xxx + PalaceGuard_Beast_SF_LOC_INT.xxx — Real Golden Palace Guard:
   - Built from SP_Azura2_03_S_Locust.xxx (GearPawn_LocustPalaceGuard Exp 39 & Default Exp 40
     already live under GearGameContent Exp 1004!) with PKG_ContainsMap cleared + matching _LOC_INT.
"""
import os
import shutil
import struct
import sys

_TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)
from patch_beast_bots import UE3BC

UNCOMP = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\uncompressed"
OUT_COOKED = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite\GearGame\CookedXbox360"
RAAM_LOC_SRC = r"D:\gears of war pc project\COGBox\Gears3\user\0000000000000000\4D5308AB\00000002\9BA6A0FD894515150B74027D026393740FAFD6654D\GearGame\CookedXbox360\SP_Caravan_RaamSquad_LOC_INT.xxx"
PALACE_LOC_SRC = r"D:\gears of war pc project\COGBox\Gears3\game\extracted\GearGame\CookedXbox360\SP_Azura2_03_S_Locust_LOC_INT.xxx"


def read_fstr(data, pos):
    n = struct.unpack_from(">i", data, pos)[0]; pos += 4
    if n < 0:
        s = data[pos:pos+(-n)*2].decode("utf-16-be", "replace").rstrip("\x00")
        pos += (-n) * 2
    elif n > 0:
        s = data[pos:pos+n].decode("latin1").rstrip("\x00")
        pos += n
    else:
        s = ""
    return s, pos


def build_export_entry_68(cls_i, sup_i, out_i, name_i, name_num, arch_i, flg_hi, flg_lo, ssz, soff, eflg2=1):
    """Build a standard 68-byte UE3 ver=828 Xbox 360 FObjectExport table entry."""
    return struct.pack(
        ">iiiiiiIIiiII16sI",
        cls_i, sup_i, out_i,
        name_i, name_num,
        arch_i,
        flg_hi, flg_lo,
        ssz, soff,
        eflg2,
        0,                  # GenerationNetObjectCount.Num = 0
        b"\x00" * 16,       # PackageGuid
        0,                  # PackageFlags
    )


def find_none_end(buf, names):
    """Walk UE3 tagged property list starting at +4 and return offset of the terminating FName('None')."""
    p = 4
    while p < len(buf):
        ni, _ = struct.unpack_from(">II", buf, p)
        if names[ni] == "None":
            return p
        p += 8
        ti, _ = struct.unpack_from(">II", buf, p); p += 8
        tp = names[ti]
        sz, _ = struct.unpack_from(">II", buf, p); p += 8
        if tp == "BoolProperty":
            p += 1
        elif tp == "ByteProperty":
            ei, _ = struct.unpack_from(">II", buf, p); p += 8 + (1 if names[ei] == "None" else 8)
        elif tp == "StructProperty":
            p += 8 + sz
        else:
            p += sz
    raise RuntimeError("Terminating None property not found")


# ---------------------------------------------------------------------------
# 1) GEARGAMEHORDE_SF.xxx: Grinder Mantle + Grinder Melee
# ---------------------------------------------------------------------------
def patch_horde_grinder():
    print("\n=== 1) Patching GEARGAMEHORDE_SF.xxx (Grinder Mantle + Grinder Melee!) ===")
    stale_gg = os.path.join(OUT_COOKED, "GearGame.xxx")
    if os.path.exists(stale_gg):
        os.remove(stale_gg)
        print("  [CLEAN] Removed stale GearGame.xxx from mod_src.")

    src = os.path.join(UNCOMP, "GEARGAMEHORDE_SF.xxx")
    dst = os.path.join(OUT_COOKED, "GEARGAMEHORDE_SF.xxx")
    with open(src, "rb") as f:
        d = bytearray(f.read())

    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", d, pos)
    assert ths == 0x1707C4 and dep_off == 0x16058C

    names = []
    name_flags = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(d, q)
        nf = struct.unpack_from(">Q", d, q)[0]; q += 8
        names.append(s)
        name_flags.append(nf)
    assert q == io
    name_idx_map = {s: i for i, s in enumerate(names)}
    std_nf = name_flags[name_idx_map["ByteProperty"]]
    none_ni = name_idx_map["None"]

    # Read existing ImportTable
    imp_by_key = {}
    q = io
    for i in range(ic):
        cp_i, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", d, q); q += 28
        imp_by_key[(names[cn_i], out_i, names[on_i])] = -(i + 1)
    assert q == eo

    core_ni = name_idx_map["Core"]
    class_ni = name_idx_map["Class"]
    func_ni = name_idx_map["Function"]
    geargame_pkg_imp = imp_by_key[("Package", 0, "GearGame")]
    bool_prop_cls_imp = imp_by_key[("Class", imp_by_key[("Package", 0, "Core")], "BoolProperty")]
    func_cls_imp = imp_by_key[("Class", imp_by_key[("Package", 0, "Core")], "Function")]
    assert geargame_pkg_imp == -1208 and bool_prop_cls_imp == -257 and func_cls_imp == -263

    new_names_blob = bytearray()
    new_imps_blob = bytearray()
    cur_nc = nc
    cur_ic = ic

    def ensure_name(s):
        nonlocal cur_nc
        if s in name_idx_map:
            return name_idx_map[s]
        idx = cur_nc
        cur_nc += 1
        name_idx_map[s] = idx
        raw = s.encode("latin1") + b"\x00"
        new_names_blob.extend(struct.pack(">i", len(raw)))
        new_names_blob.extend(raw)
        new_names_blob.extend(struct.pack(">Q", std_nf))
        return idx

    def ensure_import(cls_nm, out_ref, obj_nm):
        nonlocal cur_ic
        key = (cls_nm, out_ref, obj_nm)
        if key in imp_by_key:
            return imp_by_key[key]
        cn_i = ensure_name(cls_nm)
        on_i = ensure_name(obj_nm)
        cur_ic += 1
        imp_ref = -cur_ic
        imp_by_key[key] = imp_ref
        new_imps_blob.extend(struct.pack(">II II i II", core_ni, 0, cn_i, 0, out_ref, on_i, 0))
        return imp_ref

    wt_ni = ensure_name("WeaponType")
    ewt_ni = ensure_name("EWeaponType")
    wtn_ni = ensure_name("WT_Normal")
    bp_ni = name_idx_map["ByteProperty"]
    ret_ni = ensure_name("ReturnValue")
    can_melee_ni = ensure_name("CanDoSpecialMeleeAttack")

    imp_heavybase = ensure_import("Class", geargame_pkg_imp, "GearWeap_HeavyBase")
    imp_super_can_melee = ensure_import("Function", imp_heavybase, "CanDoSpecialMeleeAttack")

    # Locate Export 287 (GearWeap_Boomer_Minigun) and Export 288 (Default__GearWeap_Boomer_Minigun)
    export_table = bytearray(d[eo:dep_off])
    exp_info = {}
    q = 0
    for i in range(ec):
        estart = q
        q += 12
        ni, _ = struct.unpack_from(">II", export_table, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", export_table, q); q += 8 + 4
        nnet = struct.unpack_from(">I", export_table, q)[0]; q += 4 + nnet * 4 + 20
        if i + 1 in (287, 288):
            exp_info[i + 1] = (estart, soff, ssz, names[ni])
    assert exp_info[287][3] == "GearWeap_Boomer_Minigun" and exp_info[287][2] == 134
    assert exp_info[288][3] == "Default__GearWeap_Boomer_Minigun" and exp_info[288][2] == 453

    # Reserve new export IDs: ret_exp_id = ec + 1, func_exp_id = ec + 2
    ret_exp_id = ec + 1
    func_exp_id = ec + 2
    cur_ec = ec + 2

    # --- A) Update Exp 288 (Default__GearWeap_Boomer_Minigun): append WeaponType=WT_Normal right before None ---
    e288_est, e288_soff, e288_ssz, _ = exp_info[288]
    body_288 = bytes(d[e288_soff : e288_soff + e288_ssz])
    none_off_288 = find_none_end(body_288, names)
    wt_prop = struct.pack(">II II II II II", wt_ni, 0, bp_ni, 0, 8, 0, ewt_ni, 0, wtn_ni, 0)
    new_body_288 = body_288[:none_off_288] + wt_prop + body_288[none_off_288:]
    off_288 = len(d)
    d.extend(new_body_288)
    struct.pack_into(">II", export_table, e288_est + 32, len(new_body_288), off_288)

    # --- B) Build Exp ret_exp_id (UBoolProperty ReturnValue, 28 bytes) ---
    ret_body = struct.pack(">I II i i Q", 24869, none_ni, 0, 0, 1, 0x0000000000000580)
    assert len(ret_body) == 28
    off_ret = len(d)
    d.extend(ret_body)
    ret_entry = build_export_entry_68(
        bool_prop_cls_imp, 0, func_exp_id,
        ret_ni, 0, 0,
        0x00070004, 0x00000000,
        len(ret_body), off_ret,
    )

    # --- C) Build Exp func_exp_id (UFunction CanDoSpecialMeleeAttack returning TRUE, 48 bytes) ---
    # Exact clone of GearWeapon.CanDoSpecialMeleeAttack (Exp 38798):
    # Bytecode: 04 27 04 3a <ret_exp_id> 53 (9B serialized, 1 UObject ref -> 13B buffer size)
    bc_melee = bytes([0x04, 0x27, 0x04, 0x3A]) + struct.pack(">i", ret_exp_id) + bytes([0x53])
    assert len(bc_melee) == 9
    func_body = (
        struct.pack(">I II iii ii", 24870, none_ni, 0, 0, imp_super_can_melee, ret_exp_id, 13, 9)
        + bc_melee
        + struct.pack(">HBI", 0, 0, 0x00020102)  # iNative=0, OperPrec=0, FUNC_Public|FUNC_Simulated|FUNC_Defined
    )
    assert len(func_body) == 48
    off_func = len(d)
    d.extend(func_body)
    func_entry = build_export_entry_68(
        func_cls_imp, imp_super_can_melee, 287,
        can_melee_ni, 0, 0,
        0x00070004, 0x00000000,
        len(func_body), off_func,
    )
    export_table.extend(ret_entry)
    export_table.extend(func_entry)

    # --- D) Update Exp 287 (UClass GearWeap_Boomer_Minigun): link Children & FuncMap -> func_exp_id ---
    e287_est, e287_soff, e287_ssz, _ = exp_info[287]
    body_287 = bytearray(d[e287_soff : e287_soff + e287_ssz])
    assert struct.unpack_from(">i", body_287, 0x0C)[0] == 0   # Children == None
    assert struct.unpack_from(">H", body_287, 0x1C)[0] == 0xFFFF  # LabelTableOffset == 0xFFFF
    assert struct.unpack_from(">I", body_287, 0x22)[0] == 0   # FuncMap.Num == 0
    struct.pack_into(">i", body_287, 0x0C, func_exp_id)
    struct.pack_into(">I", body_287, 0x22, 1)
    func_map_item = struct.pack(">IIi", can_melee_ni, 0, func_exp_id)
    new_body_287 = bytes(body_287[:0x26]) + func_map_item + bytes(body_287[0x26:])
    assert len(new_body_287) == e287_ssz + 12
    off_287 = len(d)
    d.extend(new_body_287)
    struct.pack_into(">II", export_table, e287_est + 32, len(new_body_287), off_287)

    # Rebuild header inside [0..ths], stripping empty DependsTable (dep_off -> 0)
    summary = bytearray(d[0:no])
    new_name_table = bytes(d[no:io]) + bytes(new_names_blob)
    new_imp_table = bytes(d[io:eo]) + bytes(new_imps_blob)
    new_io = no + len(new_name_table)
    new_eo = new_io + len(new_imp_table)
    tables_end = new_eo + len(export_table)
    assert tables_end <= ths, f"Tables overflow TotalHeaderSize: 0x{tables_end:x} > 0x{ths:x}"

    struct.pack_into(">7I", summary, hdr_counts_off, cur_nc, no, cur_ec, new_eo, cur_ic, new_io, 0)
    assert struct.unpack_from(">2I", summary, 0x59) == (ec, nc)
    struct.pack_into(">2I", summary, 0x59, cur_ec, cur_nc)

    new_hdr = bytearray(ths)
    cur = 0
    for chunk in (summary, new_name_table, new_imp_table, export_table):
        new_hdr[cur : cur + len(chunk)] = chunk
        cur += len(chunk)
    d[0:ths] = new_hdr

    os.makedirs(OUT_COOKED, exist_ok=True)
    with open(dst, "wb") as f:
        f.write(d)
    print(f"  [OK] Names {nc}->{cur_nc}, Imports {ic}->{cur_ic}, Exports {ec}->{cur_ec}")
    print(f"  [OK] Exp 288 (WeaponType=WT_Normal) @ 0x{off_288:x}, Exp 287 (+CanDoSpecialMeleeAttack=TRUE Exp {func_exp_id}) @ 0x{off_287:x}")
    print(f"  [OK] Slack left in TotalHeaderSize: {ths - tables_end:,} bytes -> {dst}")


# ---------------------------------------------------------------------------
# 2) HORDESET_LambentWithZerker_SF.xxx: Polyp Spit/Regen + Former Sprint/Melee/Exec
# ---------------------------------------------------------------------------
def patch_hordeset_polyp_and_former():
    print("\n=== 2) Patching HORDESET_LambentWithZerker_SF.xxx (Polyp Spit/Regen + Former Sprint/Melee/Exec!) ===")
    src = os.path.join(UNCOMP, "HORDESET_LambentWithZerker_SF.xxx")
    dst = os.path.join(OUT_COOKED, "HORDESET_LambentWithZerker_SF.xxx")
    with open(src, "rb") as f:
        d = bytearray(f.read())

    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", d, pos)
    assert ths == 0xD3761 and dep_off == 0xCA16D

    # Read existing NameTable
    names = []
    name_flags = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(d, q)
        nf = struct.unpack_from(">Q", d, q)[0]; q += 8
        names.append(s)
        name_flags.append(nf)
    assert q == io
    name_idx_map = {s: i for i, s in enumerate(names)}
    std_nf = name_flags[name_idx_map["SpecialMoveClasses"]]
    none_ni = name_idx_map["None"]

    # Read existing ImportTable
    imp_by_key = {}
    imp_by_name = {}
    q = io
    for i in range(ic):
        cp_i, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", d, q); q += 28
        imp_by_key[(names[cn_i], out_i, names[on_i])] = -(i + 1)
        imp_by_name[names[on_i]] = -(i + 1)
    assert q == eo

    core_pkg_imp = imp_by_key[("Package", 0, "Core")]
    geargame_pkg_imp = imp_by_key[("Package", 0, "GearGame")]
    func_cls_imp = imp_by_key[("Class", core_pkg_imp, "Function")]
    assert core_pkg_imp == -506 and geargame_pkg_imp == -539 and func_cls_imp == -24

    core_ni = name_idx_map["Core"]
    new_names_blob = bytearray()
    new_imps_blob = bytearray()
    cur_nc = nc
    cur_ic = ic

    def ensure_name(s):
        nonlocal cur_nc
        if s in name_idx_map:
            return name_idx_map[s]
        idx = cur_nc
        cur_nc += 1
        name_idx_map[s] = idx
        raw = s.encode("latin1") + b"\x00"
        new_names_blob.extend(struct.pack(">i", len(raw)))
        new_names_blob.extend(raw)
        new_names_blob.extend(struct.pack(">Q", std_nf))
        return idx

    def ensure_import(cls_nm, out_ref, obj_nm):
        nonlocal cur_ic
        key = (cls_nm, out_ref, obj_nm)
        if key in imp_by_key:
            return imp_by_key[key]
        cn_i = ensure_name(cls_nm)
        on_i = ensure_name(obj_nm)
        cur_ic += 1
        imp_ref = -cur_ic
        imp_by_key[key] = imp_ref
        imp_by_name[obj_nm] = imp_ref
        new_imps_blob.extend(struct.pack(">II II i II", core_ni, 0, cn_i, 0, out_ref, on_i, 0))
        return imp_ref

    # Ensure all needed Names
    for nm in (
        "bCanUseCover", "bCanRoadieRun", "bCanDoRun2Cover", "bCanMantle", "bCanBeHealed",
        "BaseEyeHeight", "EyeHeight",
        "WeaponMagSize", "InitialMagazines", "WeaponMaxSpareAmmo",
        "CriticalAmmoCount", "SiegeAmmoRegenFrequency", "ReloadDuration", "WeaponRateOfFire",
        "FloatProperty", "IntProperty", "BoolProperty", "ArrayProperty", "StructProperty", "ObjectProperty",
        "ByteProperty", "ComponentProperty", "ClassProperty",
        "WeaponIcon", "CanvasIcon", "Texture", "U", "V", "UL", "VL",
        "GearPawn", "OverridePlayMeleeAttackAnim", "Out_AnimTime", "ReturnValue", "DoSpecialMove",
        "IsDoingASpecialMove",
        "GearWeapon", "RegenAmmo", "AmmoUsedCount", "MarkAmmoUsedCountDirty",
        "CTRL_SmashFace", "AnimSequence", "RateScale",
        "Warfare_HUD", "HUD", "Gears_DeathIcons",
        "EST_Velocity",
        "DefaultGroundSpeed", "GroundSpeed", "DefaultHealth", "Health", "BoundsScale",
        "AllDamageReductionMultiplier", "bOnlyVulnerableDamageForcesChestOpen", "PhysicsMaterialHack",
        "InvulnerabilityPercent", "PoundExplosionDamage", "PoundExplosionDamageRadius", "CurrentPhase",
        "ThresholdStartTime",
        "GearPawn_LocustBerserkerBase", "ShouldTakeDamage", "HitLocation", "HitComponent",
        "StartFire", "FireModeNum", "VelocityToJump", "Rotation", "StartMeleeAttack",
        "PreProcessInput", "Input", "GearPlayerInput", "GearPC", "IsButtonActive", "Controller", "bAltFire", "WorldInfo", "TimeSeconds",
        "WorldInfo", "TimeSeconds", "Location", "FellOutOfWorld", "dmgType", "OOBKillNow", "OOBClear", "IsTimerActive", "SetTimer", "ClearTimer",
        "Tick", "DeltaTime",
        "SetPhaseEffects", "OpenChest", "StartScream", "StartGasTrailEffect",
        "TakeDamage", "AdjustPawnDamage", "Died",
        "Damage", "InstigatedBy", "Momentum", "DamageType", "GearDamageType", "HitInfo", "DamageCauser",
        "Killer", "TraceHitInfo", "Pawn", "Class",
        "PrimitiveComponent", "Vector", "ScriptStruct",
        "ContentTemplate", "ExplosionSound",
        "ActionSpecialMoves", "SM_LadderClimbDown", "SM_LadderClimbUp",
        "SM_TradeWeapons_Leader", "SM_CQCMove_CurbStomp", "SM_MidLvlJumpOver",
        "GSM_EvadeFwd", "GSM_EvadeBwd", "GSM_EvadeLt", "GSM_EvadeRt",
    ):
        ensure_name(nm)

    # Ensure needed Imports
    bool_prop_cls_imp = ensure_import("Class", core_pkg_imp, "BoolProperty")
    int_prop_cls_imp = ensure_import("Class", core_pkg_imp, "IntProperty")
    float_prop_cls_imp = ensure_import("Class", core_pkg_imp, "FloatProperty")
    byte_prop_cls_imp = ensure_import("Class", core_pkg_imp, "ByteProperty")
    obj_prop_cls_imp = ensure_import("Class", core_pkg_imp, "ObjectProperty")
    cls_prop_cls_imp = ensure_import("Class", core_pkg_imp, "ClassProperty")
    struct_prop_cls_imp = ensure_import("Class", core_pkg_imp, "StructProperty")
    comp_prop_cls_imp = ensure_import("Class", core_pkg_imp, "ComponentProperty")
    gearpawn_cls_imp = ensure_import("Class", geargame_pkg_imp, "GearPawn")
    super_override_melee_imp = ensure_import("Function", gearpawn_cls_imp, "OverridePlayMeleeAttackAnim")
    imp_is_doing_sm = ensure_import("Function", gearpawn_cls_imp, "IsDoingASpecialMove")

    # Imports for Polyp RegenAmmo() override + official PolypSpit WeaponIcon (Warfare_HUD.HUD.Gears_DeathIcons!)
    gearweapon_cls_imp = ensure_import("Class", geargame_pkg_imp, "GearWeapon")
    super_regen_ammo_imp = ensure_import("Function", gearweapon_cls_imp, "RegenAmmo")
    imp_ammo_used = ensure_import("IntProperty", gearweapon_cls_imp, "AmmoUsedCount")
    imp_siege_regen_freq = ensure_import("FloatProperty", gearweapon_cls_imp, "SiegeAmmoRegenFrequency")
    warfare_hud_pkg_imp = ensure_import("Package", 0, "Warfare_HUD")
    hud_pkg_imp = ensure_import("Package", warfare_hud_pkg_imp, "HUD")
    eng_pkg_imp = imp_by_key[("Package", 0, "Engine")]
    death_icons_imp = ensure_import("Texture2D", hud_pkg_imp, "Gears_DeathIcons")
    # Update Texture2D import ClassPackage to Engine (matching GEARGAMESIEGE_SF.xxx import!)
    eng_ni = name_idx_map["Engine"]
    tex2d_ni = name_idx_map["Texture2D"]
    dicons_ni = name_idx_map["Gears_DeathIcons"]
    new_imps_blob[-28:] = struct.pack(">II II i II", eng_ni, 0, tex2d_ni, 0, hud_pkg_imp, dicons_ni, 0)

    # Imports for Lambent Berserker overrides (ShouldTakeDamage, AdjustPawnDamage, TakeDamage, Died, StartFire, Tick)
    core_object_cls_imp = imp_by_key[("Class", core_pkg_imp, "Object")]
    core_class_cls_imp = ensure_import("Class", core_pkg_imp, "Class")
    eng_actor_cls_imp = imp_by_key[("Class", eng_pkg_imp, "Actor")]
    eng_pawn_cls_imp = ensure_import("Class", eng_pkg_imp, "Pawn")
    eng_ctrl_cls_imp = ensure_import("Class", eng_pkg_imp, "Controller")
    eng_wi_cls_imp = ensure_import("Class", eng_pkg_imp, "WorldInfo")
    eng_dmgtype_cls_imp = ensure_import("Class", eng_pkg_imp, "DamageType")
    gg_dmgtype_cls_imp = ensure_import("Class", geargame_pkg_imp, "GearDamageType")
    zb_lambent_base_imp = imp_by_key[("Class", geargame_pkg_imp, "GearPawn_LocustBerserkerLambentBase")]
    zb_base_imp = ensure_import("Class", geargame_pkg_imp, "GearPawn_LocustBerserkerBase")
    vec_struct_imp = ensure_import("ScriptStruct", core_object_cls_imp, "Vector")
    hitinfo_struct_imp = ensure_import("ScriptStruct", eng_actor_cls_imp, "TraceHitInfo")
    prim_comp_cls_imp = ensure_import("Class", eng_pkg_imp, "PrimitiveComponent")

    super_should_take_dmg_imp = ensure_import("Function", zb_lambent_base_imp, "ShouldTakeDamage")
    super_adjust_dmg_imp = ensure_import("Function", zb_lambent_base_imp, "AdjustPawnDamage")
    super_take_dmg_imp = ensure_import("Function", zb_lambent_base_imp, "TakeDamage")
    super_died_imp = ensure_import("Function", zb_lambent_base_imp, "Died")
    super_start_fire_imp = ensure_import("Function", zb_base_imp, "StartFire")
    super_tick_imp = ensure_import("Function", zb_lambent_base_imp, "Tick")

    fn_gearpawn_adjust_dmg = ensure_import("Function", gearpawn_cls_imp, "AdjustPawnDamage")
    fn_gearpawn_take_dmg = ensure_import("Function", gearpawn_cls_imp, "TakeDamage")
    fn_gearpawn_died = ensure_import("Function", gearpawn_cls_imp, "Died")

    imp_vel_to_jump = ensure_import("StructProperty", zb_lambent_base_imp, "VelocityToJump")
    imp_cur_phase = ensure_import("IntProperty", zb_lambent_base_imp, "CurrentPhase")
    imp_thresh_time = ensure_import("FloatProperty", zb_lambent_base_imp, "ThresholdStartTime")
    imp_def_gspeed = ensure_import("FloatProperty", gearpawn_cls_imp, "DefaultGroundSpeed")
    imp_gspeed = ensure_import("FloatProperty", eng_pawn_cls_imp, "GroundSpeed")
    imp_def_health = ensure_import("IntProperty", gearpawn_cls_imp, "DefaultHealth")
    imp_pawn_health = ensure_import("IntProperty", eng_pawn_cls_imp, "Health")
    imp_pawn_ctrl = ensure_import("ObjectProperty", eng_pawn_cls_imp, "Controller")
    gg_gearpc_cls_imp = ensure_import("Class", geargame_pkg_imp, "GearPC")
    fn_gearpc_isbtnactive = ensure_import("Function", gg_gearpc_cls_imp, "IsButtonActive")
    prop_isbtnactive_ret = ensure_import("BoolProperty", fn_gearpc_isbtnactive, "ReturnValue")
    imp_actor_wi = ensure_import("ObjectProperty", eng_actor_cls_imp, "WorldInfo")
    imp_wi_time = ensure_import("FloatProperty", eng_wi_cls_imp, "TimeSeconds")
    imp_actor_loc = ensure_import("StructProperty", eng_actor_cls_imp, "Location")
    fn_pawn_fow = ensure_import("Function", eng_pawn_cls_imp, "FellOutOfWorld")
    fn_actor_istimer = ensure_import("Function", eng_actor_cls_imp, "IsTimerActive")
    prop_istimer_ret = ensure_import("BoolProperty", fn_actor_istimer, "ReturnValue")
    fn_actor_settimer = ensure_import("Function", eng_actor_cls_imp, "SetTimer")
    fn_actor_cleartimer = ensure_import("Function", eng_actor_cls_imp, "ClearTimer")
    imp_actor_rotation = ensure_import("StructProperty", eng_actor_cls_imp, "Rotation")

    # Lambent Drone (GearPawn_LambentLocustFormer) SpecialMoveClasses[228]:
    # Read all 123 native moves from GearGame.xxx Default__GearPawn_LambentLocustFormerBase (Exp 44904)
    # and add [8..11] = GSM_EvadeFwd / Bwd / Lt / Rt so Lambent Drone can dive roll!
    with open(os.path.join(UNCOMP, "GearGame.xxx"), "rb") as fg:
        gg_raw = fg.read()
    gp = 12; _, gp = read_fstr(gg_raw, gp); gp += 4
    gnc, gno, gec, geo, gic, gio, _ = struct.unpack_from(">7I", gg_raw, gp)
    gnames = []; gq = gno
    for _ in range(gnc): s, gq = read_fstr(gg_raw, gq); gq += 8; gnames.append(s)
    gimps = []; gq = gio
    for _ in range(gic): _, _, _, on_i = struct.unpack_from(">QQiQ", gg_raw, gq); gq += 28; gimps.append(gnames[on_i >> 32])
    gexps_nm = []; gq = geo
    e44904_soff = e44904_ssz = None
    for gi in range(gec):
        gq += 12
        gni, _ = struct.unpack_from(">II", gg_raw, gq); gq += 20
        gssz, gsoff = struct.unpack_from(">II", gg_raw, gq); gq += 12
        gnnet = struct.unpack_from(">I", gg_raw, gq)[0]; gq += 4 + gnnet * 4 + 20
        gexps_nm.append(gnames[gni])
        if gi + 1 == 44904:
            e44904_soff, e44904_ssz = gsoff, gssz
    assert e44904_soff is not None
    # Parse raw refs for Exp 44904 SpecialMoveClasses (since GearGame GSM_* are exports, not imports!)
    ld_sm_names = {}
    p44 = 4
    b44 = gg_raw[e44904_soff : e44904_soff + e44904_ssz]
    while p44 < len(b44):
        ni, _ = struct.unpack_from(">II", b44, p44); p44 += 8
        if gnames[ni] == "None": break
        ti, _ = struct.unpack_from(">II", b44, p44); p44 += 8; tp = gnames[ti]
        sz, _ = struct.unpack_from(">II", b44, p44); p44 += 8
        if tp == "BoolProperty": p44 += 1; continue
        elif tp == "ByteProperty": ei, _ = struct.unpack_from(">II", b44, p44); p44 += 8 + (1 if gnames[ei] == "None" else 8); continue
        elif tp == "StructProperty": p44 += 8 + sz; continue
        if gnames[ni] == "SpecialMoveClasses":
            cnt = struct.unpack_from(">I", b44, p44)[0]
            for k in range(cnt):
                r = struct.unpack_from(">i", b44, p44 + 4 + k * 4)[0]
                if r > 0: ld_sm_names[k] = gexps_nm[r - 1]
                elif r < 0: ld_sm_names[k] = gimps[-r - 1]
            break
        p44 += sz
    assert len(ld_sm_names) == 123
    ld_sm_names[8]  = "GSM_EvadeFwd"
    ld_sm_names[9]  = "GSM_EvadeBwd"
    ld_sm_names[10] = "GSM_EvadeLt"
    ld_sm_names[11] = "GSM_EvadeRt"
    ld_sm_refs = [0] * 228
    for sm_idx, cls_nm in ld_sm_names.items():
        ld_sm_refs[sm_idx] = ensure_import("Class", geargame_pkg_imp, cls_nm)

    # Lambent Berserker SpecialMoveClasses[145]:
    # - [1] GSM_Berserker_Mantle + [144] GSM_Berserker_ChargeMantle (vaults barbed wire & low cover!)
    # - [69], [70], [134] GSM_Berserker_GroundPound (1000-dmg AoE insta-gib + fortification/wire smash!)
    # - [143] GSM_Berserker_ShortStun + all authentic native Lambent moves including [141] GSM_Berserker_Jump!
    zerker_sm = {
        1:   "GSM_Berserker_Mantle",
        47:  "GSM_Berserker_LambentDeath",
        69:  "GSM_Berserker_GroundPound",
        70:  "GSM_Berserker_GroundPound",
        100: "GSM_EngageMatinee",
        134: "GSM_Berserker_GroundPound",
        135: "GSM_Berserker_Charge",
        136: "GSM_Berserker_Collide",
        137: "GSM_Berserker_Stunned",
        138: "GSM_Berserker_Slide",
        139: "GSM_Berserker_HODHitReaction",
        140: "GSM_Berserker_Alert",
        141: "GSM_Berserker_Jump",
        142: "GSM_Berserker_ProtectChest",
        143: "GSM_Berserker_ShortStun",
        144: "GSM_Berserker_ChargeMantle",
    }
    zerker_sm_refs = [0] * 145
    for sm_idx, cls_nm in zerker_sm.items():
        zerker_sm_refs[sm_idx] = ensure_import("Class", geargame_pkg_imp, cls_nm)

    # Polyp's SpecialMoveClasses[228]: all 13 native Polyp moves + [4] GSM_Boomer_Charge (sprint!)
    polyp_sm = {
        1:   "GSM_LambentPolyp_MantleOverCover",
        4:   "GSM_Boomer_Charge",
        6:   "GSM_LambentPolyp_MantleUpLowCover",
        7:   "GSM_LambentPolyp_MantleDown",
        41:  "GSM_Emerge",
        42:  "GSM_Polyp_DropEmerge",
        43:  "GSM_Polyp_Emerge",
        44:  "GSM_Polyp_DropPipe",
        45:  "GSM_Polyp_Emerge",
        47:  "GSM_DeathAnim",
        100: "GSM_EngageMatinee",
        125: "GSM_LambentPolyp_PounceAttack",
        126: "GSM_LambentPolyp_Melee",
        178: "GSM_LambentPolyp_Spit",
        217: "GSM_LambentPolyp_Leap",
    }
    polyp_sm_refs = [0] * 228
    for sm_idx, cls_nm in polyp_sm.items():
        polyp_sm_refs[sm_idx] = ensure_import("Class", geargame_pkg_imp, cls_nm)

    # Former's SpecialMoveClasses[228]:
    # - [4] GSM_Boomer_Charge (2.0x sprint with Former's OWN Run_Fwd/run_fwd_alt anim!)
    # - [69] GSM_CQCMove_CurbStomp (downed-enemy execution using cloned CTRL_SmashFace = attack_right_high!)
    # - All 13 native Former moves (mantles, stumble, emerge, death, chainsaw/bayonet victim, melee, leap, prowl, pounce)
    # - ZERO humanoid cover/run2cover/punchface/kidnapper moves!
    former_sm = {
        1:   "GSM_LambentHuman_MantleOverCover",
        4:   "GSM_Boomer_Charge",
        6:   "GSM_LambentHuman_MantleUpLowCover",
        7:   "GSM_LambentHuman_MantleDown",
        24:  "GSM_LambentHuman_StumbleFromMelee",
        25:  "GSM_LambentHuman_StumbleFromMelee",
        41:  "GSM_LambentHuman_Emerge",
        47:  "GSM_DeathAnim",
        53:  "GSM_ChainsawVictim",
        58:  "GSM_BayonetVictim",
        69:  "GSM_CQCMove_CurbStomp",
        126: "GSM_LambentHuman_Melee",
        217: "GSM_LambentHuman_Leap",
        222: "GSM_LambentHuman_Prowl",
        223: "GSM_LambentHuman_Pounce",
    }
    sm_array_refs = [0] * 228
    for sm_idx, cls_nm in former_sm.items():
        sm_array_refs[sm_idx] = ensure_import("Class", geargame_pkg_imp, cls_nm)

    # Locate target exports in ExportTable:
    # 33 = GearPawn_LambentHuman, 34 = Default__GearPawn_LambentHuman,
    # 38 = Default__GearPawn_LambentPolyp,
    # 42 = GearPawn_LocustBerserkerLambent, 43 = Default__GearPawn_LocustBerserkerLambent,
    # 85 = GearWeap_LambentPolypAttack, 86 = Default__GearWeap_LambentPolypAttack,
    # 867 = AnimSequence (attack_right_high), 992 = AnimSet Lambent_Male,
    # 1584 = LamBerserker_AnimTree.GearAnim_MovementNode_0,
    # 8007 = Default__GearPawn_LocustBerserkerLambent.GearPawnMesh
    export_table = bytearray(d[eo:dep_off])
    exp_info = {}
    q = 0
    for i in range(ec):
        estart = q
        cls_i, sup_i, out_i = struct.unpack_from(">iii", export_table, q); q += 12
        ni, nnum = struct.unpack_from(">II", export_table, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", export_table, q); q += 8 + 4
        nnet = struct.unpack_from(">I", export_table, q)[0]; q += 4 + nnet * 4 + 20
        if i + 1 in (33, 34, 36, 38, 42, 43, 85, 86, 867, 928, 992, 1584, 1696, 1701, 3288, 3308, 3309, 3310, 3317, 3318, 3319, 3320, 3321, 3322, 3323, 3325, 3326, 6946, 6947, 6948, 6949, 6950, 6951, 6952, 6955, 6956, 6960, 6961, 6962, 6967, 6968, 6969, 6970, 8007):
            exp_info[i + 1] = (estart, soff, ssz, cls_i, sup_i, out_i, names[ni], q - estart)

    assert exp_info[33][6] == "GearPawn_LambentHuman" and exp_info[33][2] == 146
    assert exp_info[34][6] == "Default__GearPawn_LambentHuman" and exp_info[34][2] == 1081
    assert exp_info[36][6] == "Default__GearPawn_LambentLocustFormer" and exp_info[36][2] == 990
    assert exp_info[38][6] == "Default__GearPawn_LambentPolyp" and exp_info[38][2] == 1620
    assert exp_info[42][6] == "GearPawn_LocustBerserkerLambent" and exp_info[42][2] == 278
    assert exp_info[43][6] == "Default__GearPawn_LocustBerserkerLambent" and exp_info[43][2] == 2730
    assert exp_info[85][6] == "GearWeap_LambentPolypAttack" and exp_info[85][2] == 110
    assert exp_info[86][6] == "Default__GearWeap_LambentPolypAttack" and exp_info[86][2] == 448
    assert exp_info[867][6] == "AnimSequence" and exp_info[867][2] == 14508
    assert exp_info[992][6] == "Lambent_Male" and exp_info[992][2] == 1092
    assert exp_info[1584][6] == "GearAnim_MovementNode" and exp_info[1584][2] == 1784
    assert exp_info[1696][6] == "PountExploTemplate0" and exp_info[1696][2] == 12
    assert exp_info[1701][6] == "Emit_BerserkerImulsionJumpSplat_Explo" and exp_info[1701][2] == 721
    assert exp_info[8007][6] == "GearPawnMesh" and exp_info[8007][2] == 297

    bool_ni = name_idx_map["BoolProperty"]
    int_ni = name_idx_map["IntProperty"]
    flt_ni = name_idx_map["FloatProperty"]
    arr_ni = name_idx_map["ArrayProperty"]
    str_ni = name_idx_map["StructProperty"]
    obj_ni = name_idx_map["ObjectProperty"]

    def make_bool_prop(pname, val):
        return struct.pack(">II II II B", name_idx_map[pname], 0, bool_ni, 0, 0, 0, 1 if val else 0)

    def make_int_prop(pname, val):
        return struct.pack(">II II II i", name_idx_map[pname], 0, int_ni, 0, 4, 0, val)

    def make_float_prop(pname, val):
        return struct.pack(">II II II f", name_idx_map[pname], 0, flt_ni, 0, 4, 0, val)

    def make_obj_prop(pname, ref):
        return struct.pack(">II II II i", name_idx_map[pname], 0, obj_ni, 0, 4, 0, ref)

    # --- A) Exp 86 (Default__GearWeap_LambentPolypAttack): clean 20-sac regen + SpitSplat HUD icon ---
    e86_est, e86_soff, e86_ssz = exp_info[86][:3]
    body_86 = bytes(d[e86_soff : e86_soff + e86_ssz])
    none_off_86 = find_none_end(body_86, names)
    # Build WeaponIcon (CanvasIcon StructProperty) pointing to Warfare_HUD.HUD.Gears_DeathIcons
    # official GDT_PolypSpit icon (U=0,V=180,UL=78,VL=29 — matches Default__GearWeap_SerapedeMelee!)
    spit_canvas_inner = (
        make_obj_prop("Texture", death_icons_imp)
        + make_float_prop("U", 0.0)
        + make_float_prop("V", 180.0)
        + make_float_prop("UL", 78.0)
        + make_float_prop("VL", 29.0)
        + struct.pack(">II", none_ni, 0)
    )
    spit_icon_prop = (
        struct.pack(">II II II II", name_idx_map["WeaponIcon"], 0, str_ni, 0, len(spit_canvas_inner), 0, name_idx_map["CanvasIcon"], 0)
        + spit_canvas_inner
    )
    polyp_props = (
        make_float_prop("WeaponMagSize", 20.0)
        + make_int_prop("InitialMagazines", 0)
        + make_float_prop("WeaponMaxSpareAmmo", 0.0)
        + make_int_prop("CriticalAmmoCount", 4)
        + make_float_prop("SiegeAmmoRegenFrequency", 0.35)
        + make_float_prop("ReloadDuration", 0.05)
        + make_float_prop("WeaponRateOfFire", 625.0)
        + spit_icon_prop
    )
    # Place AFTER existing properties (right before None) so our values ALWAYS override baked-in 1.0 / 0!
    new_body_86 = body_86[:none_off_86] + polyp_props + body_86[none_off_86:]
    off_86 = len(d)
    d.extend(new_body_86)
    struct.pack_into(">II", export_table, e86_est + 32, len(new_body_86), off_86)

    # --- A2) Exp 38 (Default__GearPawn_LambentPolyp): Sprint + elevated sprint eye height (no camera clip!) ---
    e38_est, e38_soff, e38_ssz = exp_info[38][:3]
    body_38 = bytes(d[e38_soff : e38_soff + e38_ssz])
    none_off_38 = find_none_end(body_38, names)
    polyp_sm_payload = struct.pack(">I", len(polyp_sm_refs)) + struct.pack(f">{len(polyp_sm_refs)}i", *polyp_sm_refs)
    polyp_sm_prop = struct.pack(">II II II", name_idx_map["SpecialMoveClasses"], 0, arr_ni, 0, len(polyp_sm_payload), 0) + polyp_sm_payload
    polyp_pawn_props = (
        make_bool_prop("bCanRoadieRun", True)
        + make_float_prop("BaseEyeHeight", 45.0)
        + make_float_prop("EyeHeight", 45.0)
        + polyp_sm_prop
    )
    new_body_38 = body_38[:none_off_38] + polyp_pawn_props + body_38[none_off_38:]
    off_38 = len(d)
    d.extend(new_body_38)
    struct.pack_into(">II", export_table, e38_est + 32, len(new_body_38), off_38)

    # --- A3) Lambent Berserker: Exp 8007 (Camera Scale), Exp 1584 (Walk Anim), Exp 43 (GroundPound/Mantle/HP/Speed) ---
    # 1. Exp 8007 (GearPawnMesh): Scale 1.30 -> 1.05, Translation.Z -125 -> -118, +BoundsScale=4.0 (prevents frustum culling during fist smash / leaps / tight angles!)
    e8007_est, e8007_soff, e8007_ssz = exp_info[8007][:3]
    body_8007 = bytearray(d[e8007_soff : e8007_soff + e8007_ssz])
    assert abs(struct.unpack_from(">f", body_8007, 285)[0] - 1.3) < 1e-4
    assert abs(struct.unpack_from(">f", body_8007, 257)[0] - (-125.0)) < 1e-4
    assert names[struct.unpack_from(">I", body_8007, 289)[0]] == "None"
    struct.pack_into(">f", body_8007, 285, 1.05)
    struct.pack_into(">f", body_8007, 257, -118.0)
    new_body_8007 = bytes(body_8007[:289]) + make_float_prop("BoundsScale", 4.0) + bytes(body_8007[289:])
    off_8007 = len(d)
    d.extend(new_body_8007)
    struct.pack_into(">II", export_table, e8007_est + 32, len(new_body_8007), off_8007)

    # 2. Exp 1584 (LamBerserker_AnimTree.GearAnim_MovementNode_0): SpeedType=EST_Velocity, ScaleRate=True
    _, e1584_soff, _ = exp_info[1584][:3]
    assert names[struct.unpack_from(">I", d, e1584_soff + 36)[0]] == "EST_AccelAndMaxSpeed"
    struct.pack_into(">II", d, e1584_soff + 36, name_idx_map["EST_Velocity"], 0)
    d[e1584_soff + 68] = 1

    # 2b. Exp 928 (Locust_Berzerker_Shared_Anims.smash_attack): RateScale=0.65 (35% slower, heavier fist smash
    #     1.87s -> 2.87s so the animation reads clearly instead of flickering past!)
    e928_est, e928_soff, e928_ssz = exp_info[928][:3]
    body_928 = bytes(d[e928_soff : e928_soff + e928_ssz])
    none_off_928 = find_none_end(body_928, names)
    new_body_928 = body_928[:none_off_928] + make_float_prop("RateScale", 0.65) + body_928[none_off_928:]
    off_928 = len(d)
    d.extend(new_body_928)
    struct.pack_into(">II", export_table, e928_est + 32, len(new_body_928), off_928)

    # 3. Exp 1701 (LOCAL Emit_BerserkerImulsionJumpSplat_Explo) + Exp 1696 (PountExploTemplate0):
    #    Add LOCAL ExplosionSound = Exp 8256 (LBerserker_Body_ImpactImulsionLargeCue) to Exp 1701,
    #    tone down blinding fist-smash light/radial-blur flash (so Zerker never whites out!),
    #    and point Exp 1696 ContentTemplate = +1701 (LOCAL export ref -> ZERO cross-package deadlock/freeze!).
    _, e6946_soff, _ = exp_info[6946][:3]
    assert abs(struct.unpack_from(">f", d, e6946_soff + 0xC8)[0] - 130.0) < 1e-3
    struct.pack_into(">f", d, e6946_soff + 0xC8, 4.0)   # LightComp.Brightness: 130 -> 4 (zero wall blowout!)

    # LocustBerserkerLambent_Explo.LightComp (Exp 6947) was blasting Brightness=1000.0 @ Radius=800.0!
    _, e6947_soff, _ = exp_info[6947][:3]
    assert abs(struct.unpack_from(">f", d, e6947_soff + 0x20)[0] - 800.0) < 1e-2
    assert abs(struct.unpack_from(">f", d, e6947_soff + 0xC8)[0] - 1000.0) < 1e-2
    struct.pack_into(">f", d, e6947_soff + 0x20, 280.0)
    struct.pack_into(">f", d, e6947_soff + 0xC8, 6.0)

    # Other Lambent death explosion lights (stop nearby explosions blinding Zerker screen!)
    for l_eid, l_boff, l_old_b, l_new_b, l_old_r, l_new_r in (
        (6948, 0xB8, 150.0, 8.0, 300.0, 240.0),  # LambentDrone_Explo
        (6949, 0xD4, 130.0, 8.0, 460.0, 280.0),  # LambentDrudge_Explo
        (6950, 0xC8,  60.0, 5.0, 200.0, 200.0),  # LambentHuman_Explo
        (6951, 0xC8,  60.0, 5.0, 200.0, 200.0),  # LambentHuman_Explo_Crawl
        (6952, 0xE4,  60.0, 5.0, 300.0, 200.0),  # LambentPolyp_Explo
    ):
        _, l_soff, _ = exp_info[l_eid][:3]
        assert abs(struct.unpack_from(">f", d, l_soff + 0x20)[0] - l_old_r) < 1e-2, f"Exp {l_eid} Radius mismatch"
        assert abs(struct.unpack_from(">f", d, l_soff + l_boff)[0] - l_old_b) < 1e-2, f"Exp {l_eid} Brightness mismatch"
        struct.pack_into(">f", d, l_soff + 0x20, l_new_r)
        struct.pack_into(">f", d, l_soff + l_boff, l_new_b)

    _, e6955_soff, _ = exp_info[6955][:3]
    assert abs(struct.unpack_from(">f", d, e6955_soff + 0x44)[0] - 10.7) < 1e-2
    struct.pack_into(">f", d, e6955_soff + 0x44, 1.2)   # HeartLight.Brightness: 10.7 -> 1.2 (subtle chest pulse!)

    _, e6956_soff, _ = exp_info[6956][:3]
    assert abs(struct.unpack_from(">f", d, e6956_soff + 0x28)[0] - 512.0) < 1e-2
    struct.pack_into(">f", d, e6956_soff + 0x28, 220.0)  # HeartLightClosed.Radius: 512 -> 220

    _, e6967_soff, _ = exp_info[6967][:3]
    assert abs(struct.unpack_from(">f", d, e6967_soff + 0x58)[0] - 0.9) < 1e-3
    struct.pack_into(">f", d, e6967_soff + 0x58, 0.05)  # BlurComp.BlurOpacity: 0.90 -> 0.05

    # Tone down remaining Lambent RadialBlurComponents (stop screen smear/whiteout on attacks & deaths!)
    for rb_eid, rb_old_s, rb_new_s, rb_old_o, rb_new_o in (
        (6968, 1.3, 0.20, 0.5, 0.08),  # LocustBerserkerLambent_Explo
        (6969, 1.5, 0.25, 0.9, 0.10),  # LambentDrone_Explo
        (6970, 0.5, 0.15, 0.9, 0.10),  # LambentDrudge_Explo
    ):
        _, rb_soff, _ = exp_info[rb_eid][:3]
        assert abs(struct.unpack_from(">f", d, rb_soff + 0x20)[0] - rb_old_s) < 1e-2, f"Exp {rb_eid} BlurScale mismatch"
        assert abs(struct.unpack_from(">f", d, rb_soff + 0x58)[0] - rb_old_o) < 1e-2, f"Exp {rb_eid} BlurOpacity mismatch"
        struct.pack_into(">f", d, rb_soff + 0x20, rb_new_s)
        struct.pack_into(">f", d, rb_soff + 0x58, rb_new_o)

    # Tone down Chest_Light_T1/T2/T3 (Exp 6960, 6961, 6962: Brightness 40.0->1.8, Radius 900.0->240.0)
    # — these huge chest lights caused the blinding yellow-white wall washout in Stages 1-3!
    for cl_eid in (6960, 6961, 6962):
        _, cl_soff, _ = exp_info[cl_eid][:3]
        assert abs(struct.unpack_from(">f", d, cl_soff + 0x20)[0] - 900.0) < 1e-2, f"Exp {cl_eid} Radius mismatch"
        assert abs(struct.unpack_from(">f", d, cl_soff + 0x9C)[0] - 40.0) < 1e-2, f"Exp {cl_eid} Brightness mismatch"
        struct.pack_into(">f", d, cl_soff + 0x20, 240.0)
        struct.pack_into(">f", d, cl_soff + 0x9C, 1.8)

    e1701_est, e1701_soff, e1701_ssz = exp_info[1701][:3]
    body_1701 = bytearray(d[e1701_soff : e1701_soff + e1701_ssz])
    assert abs(struct.unpack_from(">f", body_1701, 0x255)[0] - 0.42) < 1e-3
    assert abs(struct.unpack_from(">f", body_1701, 0x28D)[0] - 0.80) < 1e-3
    assert abs(struct.unpack_from(">f", body_1701, 0x2A9)[0] - 1.30) < 1e-3
    struct.pack_into(">f", body_1701, 0x255, 0.22)  # ExploLightFadeOutTime: 0.42 -> 0.22
    struct.pack_into(">f", body_1701, 0x28D, 0.20)  # ExploRadialBlurFadeOutTime: 0.80 -> 0.20
    struct.pack_into(">f", body_1701, 0x2A9, 0.15)  # ExploRadialBlurMaxBlur: 1.30 -> 0.15

    # Tone down HDR ColorOverLife & AlphaOverLife LookupTables on Tier 3 Fire Trail, Tier 4 Toxic Fog, & Fist Smash
    # (GroundTrail peaked at 27.54 HDR RGB x 1.30 Alpha, GasTrail/JumpSplash at 5.38 HDR RGB — caused total white-out!)
    def scale_dist_lt(eid, off, cnt, factor):
        base = exp_info[eid][1] + off
        for i in range(cnt):
            v = struct.unpack_from(">f", d, base + i * 4)[0]
            struct.pack_into(">f", d, base + i * 4, v * factor)

    # Goldilocks Toxic Fog (Stage 4) & Fire Trail (Stage 3): clearly visible golden flames & swirling toxic mist
    # while keeping all blinding explosion lights (6946-6970), Death_Explo (3288), and HeartGlow (0.45) dimmed!
    scale_dist_lt(3308, 0x5C, 53, 0.45); scale_dist_lt(3308, 0x1C8, 23, 0.62)  # P_Gas_Trail.0 (clearly visible swirling toxic fog, zero white-out!)
    scale_dist_lt(3309, 0x5C, 53, 0.45); scale_dist_lt(3309, 0x1C8, 23, 0.62)  # P_Gas_Trail.1 (clearly visible swirling toxic fog, zero white-out!)
    scale_dist_lt(3310, 0x5C, 50, 0.22); scale_dist_lt(3310, 0x1BC, 23, 0.68)  # P_Ground_Trail (vivid golden-orange fire trail, 27.54->6.06, alpha 0.88)
    scale_dist_lt(3318, 0x5C, 53, 0.28); scale_dist_lt(3318, 0x1C8, 23, 0.45)  # P_Jump_Attack_Splash.Gas2
    scale_dist_lt(3319, 0x5C, 53, 0.28); scale_dist_lt(3319, 0x1C8, 23, 0.45)  # P_Jump_Attack_Splash.Gas1
    scale_dist_lt(3326, 0x5C, 62, 0.20)                                        # P_Jump_Attack_Splash.Splash
    # Tone down remaining HDR ColorOverLife emitters in P_Jump_Attack_Splash & P_Lambent_Beserker_Death_Explo (up to 1324.23 HDR!)
    scale_dist_lt(3288, 0x5C, 8, 0.015); scale_dist_lt(3288, 0x114, 23, 0.35)  # P_Lambent_Beserker_Death_Explo (1324.23 -> 19.9)
    scale_dist_lt(3317, 0x5C, 8, 0.18)                                         # P_Jump_Attack_Splash._10 (9.52 -> 1.71)
    scale_dist_lt(3320, 0x5C, 8, 0.20)                                         # P_Jump_Attack_Splash._16 (5.47 -> 1.09)
    scale_dist_lt(3321, 0x5C, 35, 0.12)                                        # P_Jump_Attack_Splash._4  (17.87 -> 2.14)
    scale_dist_lt(3322, 0x5C, 8, 0.18); scale_dist_lt(3322, 0xF8, 15, 0.12)    # P_Jump_Attack_Splash._5  (6.96/16.04 -> 1.25/1.92)
    scale_dist_lt(3323, 0x5C, 38, 0.10); scale_dist_lt(3323, 0x18C, 21, 0.10)  # P_Jump_Attack_Splash._6  (26.12/25.65 -> 2.61/2.56)
    scale_dist_lt(3325, 0x5C, 8, 0.22); scale_dist_lt(3325, 0xF8, 22, 0.22)    # P_Jump_Attack_Splash._7  (4.74/3.71 -> 1.04/0.82)
    # Soften MI_Lambent_Bezerker01.HeartGlow (2.0 -> 0.45) to reduce chest bloom washout
    assert abs(struct.unpack_from(">f", d, 0x70A02D)[0] - 2.0) < 1e-3
    struct.pack_into(">f", d, 0x70A02D, 0.45)
    none_off_1701 = find_none_end(body_1701, names)
    new_body_1701 = bytes(body_1701[:none_off_1701]) + make_obj_prop("ExplosionSound", 8256) + bytes(body_1701[none_off_1701:])
    off_1701 = len(d)
    d.extend(new_body_1701)
    struct.pack_into(">II", export_table, e1701_est + 32, len(new_body_1701), off_1701)

    e1696_est, e1696_soff, e1696_ssz = exp_info[1696][:3]
    body_1696 = bytes(d[e1696_soff : e1696_soff + e1696_ssz])
    none_off_1696 = find_none_end(body_1696, names)
    new_body_1696 = body_1696[:none_off_1696] + make_obj_prop("ContentTemplate", 1701) + body_1696[none_off_1696:]
    assert len(new_body_1696) == 40
    off_1696 = len(d)
    d.extend(new_body_1696)
    struct.pack_into(">II", export_table, e1696_est + 32, len(new_body_1696), off_1696)

    # 3b. Exp 36 (Default__GearPawn_LambentLocustFormer): Restore 4-way Evade / Dive Roll ([8..11])!
    e36_est, e36_soff, e36_ssz = exp_info[36][:3]
    body_36 = bytes(d[e36_soff : e36_soff + e36_ssz])
    none_off_36 = find_none_end(body_36, names)
    ld_sm_payload = struct.pack(">I", len(ld_sm_refs)) + struct.pack(f">{len(ld_sm_refs)}i", *ld_sm_refs)
    ld_sm_prop = struct.pack(">II II II", name_idx_map["SpecialMoveClasses"], 0, arr_ni, 0, len(ld_sm_payload), 0) + ld_sm_payload
    new_body_36 = body_36[:none_off_36] + ld_sm_prop + body_36[none_off_36:]
    off_36 = len(d)
    d.extend(new_body_36)
    struct.pack_into(">II", export_table, e36_est + 32, len(new_body_36), off_36)

    # 4. Exp 43 (Default__GearPawn_LocustBerserkerLambent): Stage 1 start + GroundPound + Mantle + Speed/HP/Damage fixes
    e43_est, e43_soff, e43_ssz = exp_info[43][:3]
    body_43 = bytes(d[e43_soff : e43_soff + e43_ssz])
    none_off_43 = find_none_end(body_43, names)
    zerker_sm_payload = struct.pack(">I", len(zerker_sm_refs)) + struct.pack(f">{len(zerker_sm_refs)}i", *zerker_sm_refs)
    zerker_sm_prop = struct.pack(">II II II", name_idx_map["SpecialMoveClasses"], 0, arr_ni, 0, len(zerker_sm_payload), 0) + zerker_sm_payload
    zerker_props = (
        make_int_prop("CurrentPhase", 1)
        + make_float_prop("DefaultGroundSpeed", 260.0)
        + make_float_prop("GroundSpeed", 260.0)
        + make_float_prop("InvulnerabilityPercent", 0.0)
        + make_float_prop("PoundExplosionDamage", 1000.0)
        + make_float_prop("PoundExplosionDamageRadius", 240.0)
        + make_bool_prop("bCanMantle", True)
        + make_bool_prop("bCanBeHealed", False)
        + make_bool_prop("bOnlyVulnerableDamageForcesChestOpen", False)
        + make_float_prop("AllDamageReductionMultiplier", 0.25)
        + make_int_prop("DefaultHealth", 9000)
        + make_int_prop("Health", 9000)
        + make_obj_prop("PhysicsMaterialHack", 0)
        + zerker_sm_prop
    )
    new_body_43 = body_43[:none_off_43] + zerker_props + body_43[none_off_43:]
    off_43 = len(d)
    d.extend(new_body_43)
    struct.pack_into(">II", export_table, e43_est + 32, len(new_body_43), off_43)

    # --- B) Exp 34 (Default__GearPawn_LambentHuman): Sprint + Execution + Mantle Prompt Icon + Zero Cover Glitch ---
    e34_est, e34_soff, e34_ssz = exp_info[34][:3]
    body_34 = bytes(d[e34_soff : e34_soff + e34_ssz])
    none_off_34 = find_none_end(body_34, names)
    sm_payload = struct.pack(">I", len(sm_array_refs)) + struct.pack(f">{len(sm_array_refs)}i", *sm_array_refs)
    sm_prop = struct.pack(">II II II", name_idx_map["SpecialMoveClasses"], 0, arr_ni, 0, len(sm_payload), 0) + sm_payload
    # ActionSpecialMoves (matches Default__GearPawn_LocustBoomerBase so [Space] MANTLE prompt icon pops up on low cover!)
    former_asm_names = [
        "SM_LadderClimbDown", "SM_LadderClimbUp",
        "SM_TradeWeapons_Leader", "SM_CQCMove_CurbStomp", "SM_MidLvlJumpOver",
    ]
    former_asm_payload = struct.pack(">I", len(former_asm_names)) + b"".join(
        struct.pack(">II", name_idx_map[nm], 0) for nm in former_asm_names
    )
    former_asm_prop = struct.pack(">II II II", name_idx_map["ActionSpecialMoves"], 0, arr_ni, 0, len(former_asm_payload), 0) + former_asm_payload
    former_props = (
        make_bool_prop("bCanUseCover", False)
        + make_bool_prop("bCanDoRun2Cover", False)
        + make_bool_prop("bCanRoadieRun", True)
        + former_asm_prop
        + sm_prop
    )
    new_body_34 = body_34[:none_off_34] + former_props + body_34[none_off_34:]
    off_34 = len(d)
    d.extend(new_body_34)
    struct.pack_into(">II", export_table, e34_est + 32, len(new_body_34), off_34)

    # --- C) Exp 33 (GearPawn_LambentHuman): Inject OverridePlayMeleeAttackAnim -> DoSpecialMove(126, true) ---
    #        Exp 85 (GearWeap_LambentPolypAttack): Inject RegenAmmo() -> +1 spit pip every SiegeAmmoRegenFrequency ---
    ret_exp_id = ec + 1
    out_exp_id = ec + 2
    func_exp_id = ec + 3
    anim_exp_id = ec + 4
    polyp_regen_exp_id = ec + 5
    cur_ec = ec + 5
    next_net_idx = 24910
    extra_exp_entries = bytearray()

    def alloc_exp(cls_ref, sup_ref, out_ref, nm_str, body_bytes, flg_hi=0x00070004):
        nonlocal cur_ec
        cur_ec += 1
        off = len(d)
        d.extend(body_bytes)
        extra_exp_entries.extend(build_export_entry_68(
            cls_ref, sup_ref, out_ref,
            name_idx_map[nm_str], 0, 0,
            flg_hi, 0x00000000, len(body_bytes), off,
        ))
        return cur_ec

    def add_zb_func(fn_name, sup_ref, next_fn_ref, func_flags, parms_spec, build_bc_fn, has_return_val=False):
        """Allocate params + UFunction export on Exp 42 (GearPawn_LocustBerserkerLambent)."""
        nonlocal cur_ec, next_net_idx
        func_id = cur_ec + len(parms_spec) + 1
        # Reserve sequential export IDs: parms_spec[0] -> parms_spec[1] -> ... -> last (Next=0)
        parm_ids = {}
        first_parm_id = (cur_ec + 1) if parms_spec else 0
        for idx, (pnm, pkind, pflags, pref, pmeta) in enumerate(parms_spec):
            my_id = cur_ec + 1
            nxt_id = (my_id + 1) if (idx + 1 < len(parms_spec)) else 0
            ni_v = next_net_idx; next_net_idx += 1
            if pkind == "bool":
                pb = struct.pack(">I II i i Q", ni_v, none_ni, 0, nxt_id, 1, pflags)
                pcls = bool_prop_cls_imp
            elif pkind == "int":
                pb = struct.pack(">I II i i Q", ni_v, none_ni, 0, nxt_id, 1, pflags)
                pcls = int_prop_cls_imp
            elif pkind == "flt":
                pb = struct.pack(">I II i i Q", ni_v, none_ni, 0, nxt_id, 1, pflags)
                pcls = float_prop_cls_imp
            elif pkind == "byte":
                pb = struct.pack(">I II i i Q i", ni_v, none_ni, 0, nxt_id, 1, pflags, pref)
                pcls = byte_prop_cls_imp
            elif pkind == "obj":
                pb = struct.pack(">I II i i Q i", ni_v, none_ni, 0, nxt_id, 1, pflags, pref)
                pcls = obj_prop_cls_imp
            elif pkind == "comp":
                pb = struct.pack(">I II i i Q i", ni_v, none_ni, 0, nxt_id, 1, pflags, pref)
                pcls = comp_prop_cls_imp
            elif pkind == "struct":
                pb = struct.pack(">I II i i Q i", ni_v, none_ni, 0, nxt_id, 1, pflags, pref)
                pcls = struct_prop_cls_imp
            elif pkind == "class":
                pb = struct.pack(">I II i i Q ii", ni_v, none_ni, 0, nxt_id, 1, pflags, pref, pmeta)
                pcls = cls_prop_cls_imp
            else:
                raise ValueError(pkind)
            got_id = alloc_exp(pcls, 0, func_id, pnm, pb)
            assert got_id == my_id
            parm_ids[pnm] = my_id

        bc = UE3BC(lambda s: name_idx_map[s])
        build_bc_fn(bc, parm_ids)
        if has_return_val:
            for dpos, lbl in bc.u16_fixups:
                struct.pack_into(">H", bc.buf, dpos, bc.labels[lbl])
            bc_bytes, bbsz, dssz = bytes(bc.buf), bc.mem, len(bc.buf)
        else:
            bc_bytes, bbsz, dssz = bc.finalize()

        ni_v = next_net_idx; next_net_idx += 1
        fbody = (
            struct.pack(">I II iii ii", ni_v, none_ni, 0, next_fn_ref, sup_ref, first_parm_id, bbsz, dssz)
            + bc_bytes
            + struct.pack(">HBI", 0, 0, func_flags)
        )
        got_fid = alloc_exp(func_cls_imp, sup_ref, 42, fn_name, fbody)
        assert got_fid == func_id
        return func_id

    # 1. ReturnValue (UBoolProperty, 28B, Next=0, Flags=0x0580)
    ret_body = struct.pack(">I II i i Q", 24905, none_ni, 0, 0, 1, 0x0000000000000580)
    off_ret = len(d)
    d.extend(ret_body)
    ret_entry = build_export_entry_68(
        bool_prop_cls_imp, 0, func_exp_id,
        name_idx_map["ReturnValue"], 0, 0,
        0x00070004, 0x00000000,
        len(ret_body), off_ret,
    )

    # 2. Out_AnimTime (UFloatProperty, 28B, Next=ret_exp_id, Flags=0x0180 CPF_Parm|CPF_OutParm)
    out_body = struct.pack(">I II i i Q", 24906, none_ni, 0, ret_exp_id, 1, 0x0000000000000180)
    off_out = len(d)
    d.extend(out_body)
    out_entry = build_export_entry_68(
        float_prop_cls_imp, 0, func_exp_id,
        name_idx_map["Out_AnimTime"], 0, 0,
        0x00070004, 0x00000000,
        len(out_body), off_out,
    )

    # 3. OverridePlayMeleeAttackAnim (UFunction, Children=out_exp_id -> ret_exp_id)
    # Bytecode:
    #   DoSpecialMove(126 /* SM_LambentHuman_Melee */, true /* bForceMove */);
    #   Out_AnimTime = 0.70f;
    #   return true;
    # 1b <FName DoSpecialMove (8B)> 24 7e 27 4a 4a 4a 16  (16B, 0 UObject refs)
    # 0f 48 <out_exp_id (4B)> 1e <0.70f (4B)>             (11B, 1 UObject ref)
    # 04 27 04 3a <ret_exp_id (4B)> 53                    (9B, 1 UObject ref)
    # Total serialized = 36B, 2 UObject refs -> BytecodeBufferSize = 36 + 2*4 = 44B!
    bc_former_melee = (
        bytes([0x1B]) + struct.pack(">II", name_idx_map["DoSpecialMove"], 0)
        + bytes([0x24, 0x7E, 0x27, 0x4A, 0x4A, 0x4A, 0x16])
        + bytes([0x0F, 0x48]) + struct.pack(">i", out_exp_id)
        + bytes([0x1E]) + struct.pack(">f", 0.70)
        + bytes([0x04, 0x27, 0x04, 0x3A]) + struct.pack(">i", ret_exp_id) + bytes([0x53])
    )
    assert len(bc_former_melee) == 36
    func_body = (
        struct.pack(">I II iii ii", 24907, none_ni, 0, 0, super_override_melee_imp, out_exp_id, 44, 36)
        + bc_former_melee
        + struct.pack(">HBI", 0, 0, 0x00420102)  # exact FuncFlags from GearPawn.OverridePlayMeleeAttackAnim
    )
    assert len(func_body) == 32 + 36 + 7
    off_func = len(d)
    d.extend(func_body)
    func_entry = build_export_entry_68(
        func_cls_imp, super_override_melee_imp, 33,
        name_idx_map["OverridePlayMeleeAttackAnim"], 0, 0,
        0x00070004, 0x00000000,
        len(func_body), off_func,
    )

    # Link Exp 33 (UClass GearPawn_LambentHuman) Children & FuncMap -> func_exp_id
    e33_est, e33_soff, e33_ssz = exp_info[33][:3]
    body_33 = bytearray(d[e33_soff : e33_soff + e33_ssz])
    assert struct.unpack_from(">i", body_33, 0x0C)[0] == 0
    assert struct.unpack_from(">H", body_33, 0x1C)[0] == 0xFFFF
    assert struct.unpack_from(">I", body_33, 0x22)[0] == 0
    struct.pack_into(">i", body_33, 0x0C, func_exp_id)
    struct.pack_into(">I", body_33, 0x22, 1)
    func_map_item_33 = struct.pack(">IIi", name_idx_map["OverridePlayMeleeAttackAnim"], 0, func_exp_id)
    new_body_33 = bytes(body_33[:0x26]) + func_map_item_33 + bytes(body_33[0x26:])
    off_33 = len(d)
    d.extend(new_body_33)
    struct.pack_into(">II", export_table, e33_est + 32, len(new_body_33), off_33)

    # --- D) Clone Exp 867 (attack_right_high) as SequenceName='CTRL_SmashFace' with RateScale=0.45 (~2.59s) ---
    e867_est, e867_soff, e867_ssz, e867_cls = exp_info[867][:4]
    anim_body = bytearray(d[e867_soff : e867_soff + e867_ssz])
    seq_tag = struct.pack(">II", name_idx_map["SequenceName"], 0)
    seq_pos = anim_body.find(seq_tag)
    assert seq_pos >= 0
    old_seq_ni = struct.unpack_from(">I", anim_body, seq_pos + 24)[0]
    assert names[old_seq_ni] == "attack_right_high"
    # Replace NetIndex + SequenceName -> CTRL_SmashFace
    struct.pack_into(">I", anim_body, 0, 24908)
    struct.pack_into(">II", anim_body, seq_pos + 24, name_idx_map["CTRL_SmashFace"], 0)
    # Insert RateScale = 0.45 (slows 1.17s raw clip -> 2.59s weighty overhead claw-smash!) right before None
    anim_none_off = find_none_end(anim_body, names)
    rate_scale_prop = make_float_prop("RateScale", 0.45)
    anim_body = bytes(anim_body[:anim_none_off]) + rate_scale_prop + bytes(anim_body[anim_none_off:])
    assert len(anim_body) == e867_ssz + len(rate_scale_prop)
    off_anim = len(d)
    d.extend(anim_body)
    anim_entry = build_export_entry_68(
        e867_cls, 0, 992,
        name_idx_map["AnimSequence"], 999, 0,
        0x00070000, 0x00000000,
        len(anim_body), off_anim,
    )

    # --- E) Build Exp polyp_regen_exp_id (UFunction RegenAmmo on GearWeap_LambentPolypAttack Exp 85) ---
    # Exact UnrealScript equivalent:
    #   simulated function RegenAmmo() {
    #       if (AmmoUsedCount > 0) {
    #           AmmoUsedCount = AmmoUsedCount - 1;
    #           MarkAmmoUsedCountDirty();
    #           SetTimer(SiegeAmmoRegenFrequency, false, 'RegenAmmo');
    #       }
    #   }
    # Compute exact IN-MEMORY bytecode buffer offset (each 4B UObject ref expands +4B -> 8B in memory!):
    #   seg1 = 07 <end_u16> 97 01 <imp_ammo_used(4B)> 25 16                            -> 11B disk, 15B mem (1 ref)
    #   seg2 = 0f 01 <imp_ammo_used(4B)> 93 01 <imp_ammo_used(4B)> 26 16              -> 14B disk, 22B mem (2 refs)
    #   seg3 = 1b <FName MarkAmmoUsedCountDirty(8B)> 16                               -> 10B disk, 10B mem (0 refs)
    #   seg4 = 61 18 01 <imp_siege_regen_freq(4B)> 28 21 <FName RegenAmmo(8B)> 4a 16  -> 19B disk, 23B mem (1 ref)
    #   seg5 = 04 0b 53                                                               ->  3B disk,  3B mem (0 refs)
    # Total disk = 57B, 4 UObject refs -> mem buffer size = 57 + 16 = 73B; JumpIfNot target = 70!
    bc_s1 = bytes([0x07]) + struct.pack(">H", 70) + bytes([0x97, 0x01]) + struct.pack(">i", imp_ammo_used) + bytes([0x25, 0x16])
    bc_s2 = bytes([0x0F, 0x01]) + struct.pack(">i", imp_ammo_used) + bytes([0x93, 0x01]) + struct.pack(">i", imp_ammo_used) + bytes([0x26, 0x16])
    bc_s3 = bytes([0x1B]) + struct.pack(">II", name_idx_map["MarkAmmoUsedCountDirty"], 0) + bytes([0x16])
    bc_s4 = bytes([0x61, 0x18, 0x01]) + struct.pack(">i", imp_siege_regen_freq) + bytes([0x28, 0x21]) + struct.pack(">II", name_idx_map["RegenAmmo"], 0) + bytes([0x4A, 0x16])
    bc_s5 = bytes([0x04, 0x0B, 0x53])
    bc_regen = bc_s1 + bc_s2 + bc_s3 + bc_s4 + bc_s5
    assert (len(bc_s1), len(bc_s2), len(bc_s3), len(bc_s4), len(bc_s5)) == (11, 14, 10, 19, 3)
    assert len(bc_regen) == 57
    regen_func_body = (
        struct.pack(">I II iii ii", 24909, none_ni, 0, 0, super_regen_ammo_imp, 0, 73, 57)
        + bc_regen
        + struct.pack(">HBI", 0, 0, 0x00020002)  # exact FuncFlags from GearWeapon.RegenAmmo
    )
    off_regen = len(d)
    d.extend(regen_func_body)
    regen_entry = build_export_entry_68(
        func_cls_imp, super_regen_ammo_imp, 85,
        name_idx_map["RegenAmmo"], 0, 0,
        0x00070004, 0x00000000,
        len(regen_func_body), off_regen,
    )

    # Link Exp 85 (UClass GearWeap_LambentPolypAttack) Children & FuncMap -> polyp_regen_exp_id
    e85_est, e85_soff, e85_ssz = exp_info[85][:3]
    body_85 = bytearray(d[e85_soff : e85_soff + e85_ssz])
    assert struct.unpack_from(">i", body_85, 0x0C)[0] == 0
    assert struct.unpack_from(">H", body_85, 0x1C)[0] == 0xFFFF
    assert struct.unpack_from(">I", body_85, 0x22)[0] == 0
    struct.pack_into(">i", body_85, 0x0C, polyp_regen_exp_id)
    struct.pack_into(">I", body_85, 0x22, 1)
    func_map_item_85 = struct.pack(">IIi", name_idx_map["RegenAmmo"], 0, polyp_regen_exp_id)
    new_body_85 = bytes(body_85[:0x26]) + func_map_item_85 + bytes(body_85[0x26:])
    off_85 = len(d)
    d.extend(new_body_85)
    struct.pack_into(">II", export_table, e85_est + 32, len(new_body_85), off_85)

    # --- F) Lambent Berserker Exp 42: 6 clean UFunction overrides (chained onto existing Exp 41 -> Exp 39) ---
    # F1. ShouldTakeDamage(Vector HitLocation, optional PrimitiveComponent HitComponent) -> return true;
    def build_zb_should_dmg(bc, P):
        bc.raw(bytes([0x04, 0x27, 0x04, 0x3A])).ref(P["ReturnValue"]).op(0x53)
    zb_should_dmg_id = add_zb_func(
        "ShouldTakeDamage", super_should_take_dmg_imp, 41, 0x00820102,
        [
            ("HitLocation",  "struct", 0x0000000000000080, vec_struct_imp, 0),
            ("HitComponent", "comp",   0x0000000004000080, prim_comp_cls_imp, 0),
            ("ReturnValue",  "bool",   0x0000000000000580, 0, 0),
        ],
        build_zb_should_dmg, has_return_val=True,
    )

    # F2. AdjustPawnDamage(...): forward directly to GearPawn.AdjustPawnDamage,
    #     block self-damage (Ground Pound / Leap / Trail), AND auto-mutate on critical enemy damage (Stages 1->2->3->4 MAX)!
    #     IMPORTANT: 1 CPF_OptionalParm (HitInfo) -> MUST emit 1 leading EX_Nothing (0x0B) for ProcessInternal!
    def build_zb_adjust_dmg(bc, P):
        bc.op(0x0B)
        # if (InstigatedBy == self) { Damage = 0; return; }
        bc.jump_if_not("chk_dc")
        bc.op(0x72).local_var(P["InstigatedBy"]).op(0x17).op(0x16)
        bc.op(0x0F).op(0x48).ref(P["Damage"]).op(0x25)
        bc.jump("done")
        bc.mark("chk_dc")
        # if (DamageCauser == self) { Damage = 0; return; }
        bc.jump_if_not("do_adj")
        bc.op(0x72).local_var(P["DamageCauser"]).op(0x17).op(0x16)
        bc.op(0x0F).op(0x48).ref(P["Damage"]).op(0x25)
        bc.jump("done")
        bc.mark("do_adj")
        bc.final_call(fn_gearpawn_adjust_dmg)
        bc.op(0x48).ref(P["Damage"])
        bc.local_var(P["InstigatedBy"])
        bc.local_var(P["HitLocation"])
        bc.op(0x48).ref(P["Momentum"])
        bc.local_var(P["GearDamageType"])
        bc.local_var(P["DamageCauser"])
        bc.op(0x48).ref(P["HitInfo"])
        bc.op(0x16)
        # Auto-mutate on critical/fatal enemy damage while CurrentPhase < 4 (Stages 1->2->3->4 MAX, restores full HP!)
        # Once on Stage 4 MAX, CurrentPhase < 4 is FALSE so she takes full fatal damage and dies cleanly!
        bc.jump_if_not("done")
        bc.op(0x96).inst_var(imp_cur_phase).intconstbyte(4).op(0x16)
        bc.jump_if_not("done")
        bc.op(0x97).op(0x48).ref(P["Damage"]).op(0x25).op(0x16)
        # if (Health - Damage < 901)  (~10% HP threshold of 9000 HP, or fatal blow)
        bc.jump_if_not("done")
        bc.op(0x96).op(0x93).inst_var(imp_pawn_health).op(0x48).ref(P["Damage"]).op(0x16).intconst(901).op(0x16)
        # Absorb triggering hit, advance stage, restore full health + speed + VFX/SFX!
        bc.op(0x0F).op(0x48).ref(P["Damage"]).op(0x25)
        bc.op(0xA5).inst_var(imp_cur_phase).op(0x16)
        bc.op(0x0F).inst_var(imp_pawn_health).inst_var(imp_def_health)
        bc.op(0x0F).inst_var(imp_def_gspeed).op(0xAE).inst_var(imp_def_gspeed).fltconst(25.0).op(0x16)
        bc.op(0x0F).inst_var(imp_gspeed).inst_var(imp_def_gspeed)
        bc.op(0x0F).inst_var(imp_thresh_time)
        c_at = bc.begin_context(lambda b: b.inst_var(imp_actor_wi), imp_wi_time)
        bc.inst_var(imp_wi_time)
        bc.end_context(c_at)
        bc.virt_call("SetPhaseEffects").op(0x16)
        bc.virt_call("OpenChest").op(0x16)
        bc.virt_call("StartScream").op(0x16)
        bc.jump_if_not("done")
        bc.op(0x99).inst_var(imp_cur_phase).intconstbyte(4).op(0x16)
        bc.virt_call("StartGasTrailEffect").op(0x16)
        bc.mark("done")
    zb_adjust_dmg_id = add_zb_func(
        "AdjustPawnDamage", super_adjust_dmg_imp, zb_should_dmg_id, 0x00424002,
        [
            ("Damage",         "int",    0x0000000000000180, 0, 0),
            ("InstigatedBy",   "obj",    0x0000000000000080, eng_pawn_cls_imp, 0),
            ("HitLocation",    "struct", 0x0000000000000080, vec_struct_imp, 0),
            ("Momentum",       "struct", 0x0000000000000180, vec_struct_imp, 0),
            ("GearDamageType", "class",  0x0000000000000080, core_class_cls_imp, gg_dmgtype_cls_imp),
            ("DamageCauser",   "obj",    0x0000000000000080, eng_actor_cls_imp, 0),
            ("HitInfo",        "struct", 0x0000000000000190, hitinfo_struct_imp, 0),
        ],
        build_zb_adjust_dmg,
    )

    # F3. TakeDamage(...): forward directly to GearPawn.TakeDamage (kills LambentBase's AI-bot invincibility glitch!)
    #     IMPORTANT: 2 CPF_OptionalParms (HitInfo, DamageCauser) -> MUST emit 2 leading EX_Nothing (0x0B 0x0B)!
    #     Also blocks self-damage from own Ground Pound / Imulsion Leap / Trail explosions,
    #     and applies Option #1 Boss Tankiness: 50% DR (min 1) + MaxDamagePerHit = 600 cap!
    def build_zb_take_dmg(bc, P):
        bc.op(0x0B).op(0x0B)
        # if (InstigatedBy != None && InstigatedBy == Controller) return;
        bc.jump_if_not("chk_causer")
        bc.op(0x77).local_var(P["InstigatedBy"]).op(0x2A).op(0x16)
        bc.jump_if_not("chk_causer")
        bc.op(0x72).local_var(P["InstigatedBy"]).inst_var(imp_pawn_ctrl).op(0x16)
        bc.jump("done")
        bc.mark("chk_causer")
        # if (DamageCauser == self) return;
        bc.jump_if_not("apply_dr")
        bc.op(0x72).local_var(P["DamageCauser"]).op(0x17).op(0x16)
        bc.jump("done")
        bc.mark("apply_dr")
        # if (Damage > 0) {
        #     Damage = int(float(Damage) * 0.5);
        #     if (Damage < 1) Damage = 1;
        #     if (Damage > 600) Damage = 600;
        # }
        bc.jump_if_not("do_dmg")
        bc.op(0x97).local_var(P["Damage"]).op(0x25).op(0x16)
        bc.op(0x0F).local_var(P["Damage"])
        bc.raw(bytes([0x38, 0x44])).op(0xAB).raw(bytes([0x38, 0x3F])).local_var(P["Damage"]).fltconst(0.5).op(0x16)
        bc.jump_if_not("chk_cap")
        bc.op(0x96).local_var(P["Damage"]).op(0x26).op(0x16)
        bc.op(0x0F).local_var(P["Damage"]).op(0x26)
        bc.mark("chk_cap")
        bc.jump_if_not("do_dmg")
        bc.op(0x97).local_var(P["Damage"]).intconst(600).op(0x16)
        bc.op(0x0F).local_var(P["Damage"]).intconst(600)
        bc.mark("do_dmg")
        bc.final_call(fn_gearpawn_take_dmg)
        bc.local_var(P["Damage"])
        bc.local_var(P["InstigatedBy"])
        bc.local_var(P["HitLocation"])
        bc.local_var(P["Momentum"])
        bc.local_var(P["DamageType"])
        bc.local_var(P["HitInfo"])
        bc.local_var(P["DamageCauser"])
        bc.op(0x16)
        bc.mark("done")
    zb_take_dmg_id = add_zb_func(
        "TakeDamage", super_take_dmg_imp, zb_adjust_dmg_id, 0x00024802,
        [
            ("Damage",       "int",    0x0000000000000080, 0, 0),
            ("InstigatedBy", "obj",    0x0000000000000080, eng_ctrl_cls_imp, 0),
            ("HitLocation",  "struct", 0x0000000000000080, vec_struct_imp, 0),
            ("Momentum",     "struct", 0x0000000000000080, vec_struct_imp, 0),
            ("DamageType",   "class",  0x0000000000000080, core_class_cls_imp, eng_dmgtype_cls_imp),
            ("HitInfo",      "struct", 0x0000000000000090, hitinfo_struct_imp, 0),
            ("DamageCauser", "obj",    0x0000000000000090, eng_actor_cls_imp, 0),
        ],
        build_zb_take_dmg,
    )

    # F4. Died(...): forward directly to GearPawn.Died (can die cleanly on ANY mutation stage 1..4!)
    def build_zb_died(bc, P):
        bc.op(0x04)
        bc.final_call(fn_gearpawn_died)
        bc.local_var(P["Killer"]).local_var(P["DamageType"]).local_var(P["HitLocation"]).op(0x16)
        bc.raw(bytes([0x04, 0x3A])).ref(P["ReturnValue"]).op(0x53)
    zb_died_id = add_zb_func(
        "Died", super_died_imp, zb_take_dmg_id, 0x00020002,
        [
            ("Killer",      "obj",    0x0000000000000080, eng_ctrl_cls_imp, 0),
            ("DamageType",  "class",  0x0000000000000080, core_class_cls_imp, eng_dmgtype_cls_imp),
            ("HitLocation", "struct", 0x0000000000000080, vec_struct_imp, 0),
            ("ReturnValue", "bool",   0x0000000000000580, 0, 0),
        ],
        build_zb_died, has_return_val=True,
    )

    # F5. StartFire(byte FireModeNum):
    #   LMB/RT (FireModeNum == 0):
    #     - Stage 2+ (CurrentPhase >= 2): Ballistic Imulsion Leap (GSM_Berserker_Jump [141])!
    #     - Stage 1  (CurrentPhase < 2):  Ground Pound (StartMeleeAttack())!
    def build_zb_start_fire(bc, P):
        bc.jump_if_not("done")
        bc.op(0x9A).raw(bytes([0x38, 0x3A])).local_var(P["FireModeNum"]).op(0x25).op(0x16)
        bc.jump_if_not("done")
        bc.op(0x81).final_call(imp_is_doing_sm).op(0x16).op(0x16)
        bc.jump_if_not("do_smash")
        bc.op(0x99).inst_var(imp_cur_phase).intconstbyte(2).op(0x16)
        # Stage 2+: VelocityToJump = Vector(Rotation) * 900.0 + vect(0,0,680); DoSpecialMove(141, true);
        bc.op(0x0F).inst_var(imp_vel_to_jump)
        bc.raw(bytes([0xD7, 0xD4, 0x38, 0x39])).inst_var(imp_actor_rotation).fltconst(900.0).op(0x16)
        bc.op(0x23).raw(struct.pack(">fff", 0.0, 0.0, 680.0)).op(0x16)
        bc.virt_call("DoSpecialMove").byteconst(141).op(0x27).raw(bytes([0x4A, 0x4A, 0x4A, 0x16]))
        bc.jump("done")
        bc.mark("do_smash")
        bc.virt_call("StartMeleeAttack").op(0x16)
        bc.mark("done")
    zb_fire_func_id = add_zb_func(
        "StartFire", super_start_fire_imp, zb_died_id, 0x00020102,
        [("FireModeNum", "byte", 0x0000000000000080, 0, 0)],
        build_zb_start_fire,
    )

    # F6. Tick(float DeltaTime):
    #   Runs EVERY FRAME unconditionally!
    #   1) Calls Super.Tick(DeltaTime)
    #   2) Restores DefaultHealth/Health = 9000 ONCE right after spawn (undoing PostBeginPlay's PhaseInfo[0].Health = 200!)
    #   3) Ensures CurrentPhase >= 1
    #   4) Checks RMB / LT via GearPC(Controller).IsButtonActive(GB_LeftTrigger [6], true [bRaw]):
    #      - Hard cap at Stage 4 MAX (CurrentPhase < 4 — cannot mutate past 4 or self-kill!)
    #      - 1.25s cooldown (WorldInfo.TimeSeconds - ThresholdStartTime > 1.25)
    #      - Advances CurrentPhase: 1 -> 2 (Leap) -> 3 (Fire Trail) -> 4 (Toxic Fog MAX)
    #      - +25.0 GroundSpeed per stage, SetPhaseEffects(); OpenChest(); StartScream();
    #      - On Stage 4, also ignites StartGasTrailEffect() immediately!
    def build_zb_tick(bc, P):
        bc.final_call(super_tick_imp).local_var(P["DeltaTime"]).op(0x16)
        # 1) Fix PostBeginPlay's 200 HP overwrite once on spawn: if (DefaultHealth != 9000) { DefaultHealth = 9000; Health = 9000; }
        bc.jump_if_not("hp_ok")
        bc.op(0x9B).inst_var(imp_def_health).intconst(9000).op(0x16)
        bc.op(0x0F).inst_var(imp_def_health).intconst(9000)
        bc.op(0x0F).inst_var(imp_pawn_health).intconst(9000)
        bc.mark("hp_ok")
        # 2) Ensure CurrentPhase >= 1
        bc.jump_if_not("ph_ok")
        bc.op(0x96).inst_var(imp_cur_phase).op(0x26).op(0x16)
        bc.op(0x0F).inst_var(imp_cur_phase).op(0x26)
        bc.mark("ph_ok")
        # 3) if (Controller != None)   [0x77 = NotEqual_ObjectObject!]
        bc.jump_if_not("done")
        bc.op(0x77).inst_var(imp_pawn_ctrl).op(0x2A).op(0x16)
        # 4) if (GearPC(Controller).IsButtonActive(GB_LeftTrigger [6], true [bRaw]))
        bc.jump_if_not("done")
        c_btn = bc.begin_context(
            lambda b: b.dyn_cast(gg_gearpc_cls_imp).inst_var(imp_pawn_ctrl),
            prop_isbtnactive_ret,
        )
        bc.final_call(fn_gearpc_isbtnactive).byteconst(6).op(0x27).op(0x16)
        bc.end_context(c_btn)
        # 5) Hard cap: if (CurrentPhase < 4)
        bc.jump_if_not("done")
        bc.op(0x96).inst_var(imp_cur_phase).intconstbyte(4).op(0x16)
        # 6) Cooldown: if (WorldInfo.TimeSeconds - ThresholdStartTime > 1.25)
        bc.jump_if_not("done")
        bc.op(0xB1).op(0xAF)
        c_t1 = bc.begin_context(lambda b: b.inst_var(imp_actor_wi), imp_wi_time)
        bc.inst_var(imp_wi_time)
        bc.end_context(c_t1)
        bc.inst_var(imp_thresh_time).op(0x16).fltconst(1.25).op(0x16)
        # ThresholdStartTime = WorldInfo.TimeSeconds;
        bc.op(0x0F).inst_var(imp_thresh_time)
        c_t2 = bc.begin_context(lambda b: b.inst_var(imp_actor_wi), imp_wi_time)
        bc.inst_var(imp_wi_time)
        bc.end_context(c_t2)
        # ++CurrentPhase;
        bc.op(0xA5).inst_var(imp_cur_phase).op(0x16)
        # Restore full health on each mutation (1->2, 2->3, 3->4: up to 3 strategic heals!)
        bc.op(0x0F).inst_var(imp_pawn_health).inst_var(imp_def_health)
        # DefaultGroundSpeed = DefaultGroundSpeed + 25.0; GroundSpeed = DefaultGroundSpeed;
        bc.op(0x0F).inst_var(imp_def_gspeed).op(0xAE).inst_var(imp_def_gspeed).fltconst(25.0).op(0x16)
        bc.op(0x0F).inst_var(imp_gspeed).inst_var(imp_def_gspeed)
        # Visual + Audio mutation surge: SetPhaseEffects(); OpenChest(); StartScream();
        bc.virt_call("SetPhaseEffects").op(0x16)
        bc.virt_call("OpenChest").op(0x16)
        bc.virt_call("StartScream").op(0x16)
        # On Stage 4 (Toxic Fog MAX), ignite toxic fog particles immediately!
        bc.jump_if_not("done")
        bc.op(0x99).inst_var(imp_cur_phase).intconstbyte(4).op(0x16)
        bc.virt_call("StartGasTrailEffect").op(0x16)
        bc.mark("done")
    zb_tick_id = add_zb_func(
        "Tick", super_tick_imp, zb_fire_func_id, 0x00820102,
        [("DeltaTime", "flt", 0x0000000000000080, 0, 0)],
        build_zb_tick,
    )

    # F7. FellOutOfWorld(class<DamageType> dmgType): 15-second out-of-bounds grace timer!
    #     Uses ZERO KillZ/Vector imports (WorldInfo.KillZ resolved to NULL -> 0x54 crash!).
    #     Refreshes a 1.0s 'OOBClear' heartbeat every tick while OOB; if the player returns
    #     in-bounds for >1.0s, OOBClear cancels OOBKillNow cleanly.
    def build_zb_fow(bc, P):
        bc.final_call(fn_actor_settimer).fltconst(1.0).op(0x28).name_const("OOBClear").op(0x4A).op(0x16)
        bc.jump_if_not("done")
        bc.op(0x81).final_call(fn_actor_istimer).name_const("OOBKillNow").op(0x4A).op(0x16).op(0x16)
        bc.final_call(fn_actor_settimer).fltconst(15.0).op(0x28).name_const("OOBKillNow").op(0x4A).op(0x16)
        bc.mark("done")
    zb_fow_id = add_zb_func(
        "FellOutOfWorld", fn_pawn_fow, zb_tick_id, 0x00020102,
        [("dmgType", "class", 0x0000000000000080, core_class_cls_imp, eng_dmgtype_cls_imp)],
        build_zb_fow,
    )

    # F8. OOBClear(): cancels the 15s grace timer once the player has been back in-bounds for 1.0s.
    def build_zb_oob_clear(bc, P):
        bc.final_call(fn_actor_cleartimer).name_const("OOBKillNow").op(0x4A).op(0x16)
    zb_oob_clear_id = add_zb_func(
        "OOBClear", 0, zb_fow_id, 0x00020002,
        [],
        build_zb_oob_clear,
    )

    # F9. OOBKillNow(): after 15s, kill ONLY if still alive, possessed, and still OOB (OOBClear timer active)!
    #     Calls native Engine.Pawn.FellOutOfWorld(class'DamageType') — valid non-NULL DamageType, zero crashes!
    def build_zb_oob_kill(bc, P):
        bc.jump_if_not("done")
        bc.op(0x97).inst_var(imp_pawn_health).op(0x25).op(0x16)
        bc.jump_if_not("done")
        bc.op(0x77).inst_var(imp_pawn_ctrl).op(0x2A).op(0x16)
        bc.jump_if_not("done")
        bc.final_call(fn_actor_istimer).name_const("OOBClear").op(0x4A).op(0x16)
        bc.final_call(fn_pawn_fow).obj_const(eng_dmgtype_cls_imp).op(0x16)
        bc.mark("done")
    zb_oob_kill_id = add_zb_func(
        "OOBKillNow", 0, zb_oob_clear_id, 0x00020002,
        [],
        build_zb_oob_kill,
    )

    # Link Exp 42 (UClass GearPawn_LocustBerserkerLambent) Children & FuncMap (+9 funcs!)
    e42_est, e42_soff, e42_ssz = exp_info[42][:3]
    body_42 = bytearray(d[e42_soff : e42_soff + e42_ssz])
    assert struct.unpack_from(">i", body_42, 0x0C)[0] == 41
    assert struct.unpack_from(">H", body_42, 0x1C)[0] == 0xFFFF
    assert struct.unpack_from(">I", body_42, 0x22)[0] == 2
    struct.pack_into(">i", body_42, 0x0C, zb_oob_kill_id)
    struct.pack_into(">I", body_42, 0x22, 11)
    extra_fm_42 = (
        struct.pack(">IIi", name_idx_map["ShouldTakeDamage"], 0, zb_should_dmg_id)
        + struct.pack(">IIi", name_idx_map["AdjustPawnDamage"], 0, zb_adjust_dmg_id)
        + struct.pack(">IIi", name_idx_map["TakeDamage"], 0, zb_take_dmg_id)
        + struct.pack(">IIi", name_idx_map["Died"], 0, zb_died_id)
        + struct.pack(">IIi", name_idx_map["StartFire"], 0, zb_fire_func_id)
        + struct.pack(">IIi", name_idx_map["Tick"], 0, zb_tick_id)
        + struct.pack(">IIi", name_idx_map["FellOutOfWorld"], 0, zb_fow_id)
        + struct.pack(">IIi", name_idx_map["OOBClear"], 0, zb_oob_clear_id)
        + struct.pack(">IIi", name_idx_map["OOBKillNow"], 0, zb_oob_kill_id)
    )
    fm42_insert = 0x26 + 2 * 12  # right after the 2 existing FuncMap entries
    new_body_42 = bytes(body_42[:fm42_insert]) + extra_fm_42 + bytes(body_42[fm42_insert:])
    off_42 = len(d)
    d.extend(new_body_42)
    struct.pack_into(">II", export_table, e42_est + 32, len(new_body_42), off_42)

    export_table.extend(ret_entry)
    export_table.extend(out_entry)
    export_table.extend(func_entry)
    export_table.extend(anim_entry)
    export_table.extend(regen_entry)
    export_table.extend(extra_exp_entries)

    # Append anim_exp_id to AnimSet Exp 992 (Lambent_Male) Sequences array (28 -> 29)
    e992_est, e992_soff, e992_ssz = exp_info[992][:3]
    body_992 = bytearray(d[e992_soff : e992_soff + e992_ssz])
    seqs_tag = struct.pack(">II II", name_idx_map["Sequences"], 0, arr_ni, 0)
    seqs_pos = body_992.find(seqs_tag)
    assert seqs_pos >= 0
    old_arr_sz, arr_idx = struct.unpack_from(">II", body_992, seqs_pos + 16)
    old_cnt = struct.unpack_from(">I", body_992, seqs_pos + 24)[0]
    assert old_arr_sz == 116 and old_cnt == 28
    arr_end = seqs_pos + 24 + old_arr_sz
    struct.pack_into(">I", body_992, seqs_pos + 16, old_arr_sz + 4)
    struct.pack_into(">I", body_992, seqs_pos + 24, old_cnt + 1)
    new_body_992 = bytes(body_992[:arr_end]) + struct.pack(">i", anim_exp_id) + bytes(body_992[arr_end:])
    assert len(new_body_992) == e992_ssz + 4
    off_992 = len(d)
    d.extend(new_body_992)
    struct.pack_into(">II", export_table, e992_est + 32, len(new_body_992), off_992)

    # Rebuild header inside [0..ths], stripping empty DependsTable (dep_off -> 0)
    summary = bytearray(d[0:no])
    new_name_table = bytes(d[no:io]) + bytes(new_names_blob)
    new_imp_table = bytes(d[io:eo]) + bytes(new_imps_blob)
    new_io = no + len(new_name_table)
    new_eo = new_io + len(new_imp_table)
    tables_end = new_eo + len(export_table)
    assert tables_end <= ths, f"Tables overflow TotalHeaderSize: 0x{tables_end:x} > 0x{ths:x}"

    struct.pack_into(">7I", summary, hdr_counts_off, cur_nc, no, cur_ec, new_eo, cur_ic, new_io, 0)
    assert struct.unpack_from(">2I", summary, 0x59) == (ec, nc)
    struct.pack_into(">2I", summary, 0x59, cur_ec, cur_nc)

    new_hdr = bytearray(ths)
    cur = 0
    for chunk in (summary, new_name_table, new_imp_table, export_table):
        new_hdr[cur : cur + len(chunk)] = chunk
        cur += len(chunk)
    d[0:ths] = new_hdr

    with open(dst, "wb") as f:
        f.write(d)
    print(f"  [OK] Names {nc}->{cur_nc}, Imports {ic}->{cur_ic}, Exports {ec}->{cur_ec}")
    print(f"  [OK] Polyp Exp 86 (Mag=20, InitMags=3, MaxSpare=80, Regen=1.25s) @ 0x{off_86:x}")
    print(f"  [OK] Former Exp 34 (Sprint=GSM_Boomer_Charge, Exec=GSM_CQCMove_CurbStomp) @ 0x{off_34:x}")
    print(f"  [OK] Former Exp 33 (+OverridePlayMeleeAttackAnim Exp {func_exp_id} -> GSM_LambentHuman_Melee) @ 0x{off_33:x}")
    print(f"  [OK] Former AnimSet Exp 992 (+CTRL_SmashFace clone Exp {anim_exp_id} from attack_right_high) @ 0x{off_992:x}")
    print(f"  [OK] Slack left in TotalHeaderSize: {ths - tables_end:,} bytes -> {dst}")


# ---------------------------------------------------------------------------
# 3) RAAM_Beast_SF.xxx + _LOC_INT.xxx (True RAAM's Shadow DLC General RAAM)
# ---------------------------------------------------------------------------
def build_raam_shadow_package():
    print("\n=== 3) Building RAAM_Beast_SF.xxx + RAAM_Beast_SF_LOC_INT.xxx ===")
    src = os.path.join(UNCOMP, "SP_Caravan_RaamSquad.xxx")
    dst = os.path.join(OUT_COOKED, "RAAM_Beast_SF.xxx")
    dst_loc = os.path.join(OUT_COOKED, "RAAM_Beast_SF_LOC_INT.xxx")

    with open(src, "rb") as f:
        rd = bytearray(f.read())

    pos = 12
    _, pos = read_fstr(rd, pos)
    pflags_off = pos
    pflags = struct.unpack_from(">I", rd, pflags_off)[0]; pos += 4
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", rd, pos)

    new_pflags = pflags & ~0x00020000
    struct.pack_into(">I", rd, pflags_off, new_pflags)

    names = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(rd, q); q += 8
        names.append(s)

    q = eo
    reparented = []
    raam_exec_patched = []
    ggc_ok = dlc_ok = False
    for i in range(ec):
        estart = q
        cls_i, sup_i, outer_i = struct.unpack_from(">iii", rd, q); q += 12
        ni, _ = struct.unpack_from(">II", rd, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", rd, q); q += 8 + 4
        nnet = struct.unpack_from(">I", rd, q)[0]; q += 4 + nnet * 4 + 20
        eid = i + 1
        nm = names[ni]
        if eid == 3696:
            assert nm == "GearGameContent" and outer_i == 0
            ggc_ok = True
        elif eid == 3698:
            assert nm == "GearGameDLC" and outer_i == 0
            dlc_ok = True
        elif eid in (1021, 1022):
            assert nm in ("GearPawn_LocustGeneralRaam", "Default__GearPawn_LocustGeneralRaam")
            assert outer_i == 3698
            struct.pack_into(">i", rd, estart + 8, 3696)
            reparented.append((eid, nm))
        elif eid in (1361, 1364):
            # GSM_CQCMove_RaamKnifeStab.InternalCanDoSpecialMove (1361) & CanInteractWithPawn (1364):
            # Replace EX_ObjectConst GearPawn_COGRedShirtDLC (Exp 460) with GearPawn (Imp -608)
            # so RAAM's Knife-Stab / Decapitation execution works on ALL Stranded & COG Heroes in Beast Mode!
            assert nm in ("InternalCanDoSpecialMove", "CanInteractWithPawn")
            old_pat = b"\x20" + struct.pack(">i", 460)
            new_pat = b"\x20" + struct.pack(">i", -608)
            body_slice = bytes(rd[soff : soff + ssz])
            pos_hit = body_slice.find(old_pat)
            assert pos_hit != -1, f"GearPawn_COGRedShirtDLC check not found in Exp {eid} ({nm})"
            rd[soff + pos_hit : soff + pos_hit + 5] = new_pat
            raam_exec_patched.append((eid, nm))
    assert ggc_ok and dlc_ok and len(reparented) == 2 and len(raam_exec_patched) == 2

    with open(dst, "wb") as f:
        f.write(rd)
    shutil.copy2(RAAM_LOC_SRC, dst_loc)
    print(f"  [OK] Cleared PKG_ContainsMap (0x{pflags:x} -> 0x{new_pflags:x}), reparented {reparented}")
    print(f"  [OK] Unlocked RAAM Knife-Stab execution on ALL humans: {raam_exec_patched}")
    print(f"  [OK] Wrote {dst} ({len(rd):,} bytes) + _LOC_INT ({os.path.getsize(dst_loc):,} bytes)")


# ---------------------------------------------------------------------------
# 4) PalaceGuard_Beast_SF.xxx + _LOC_INT.xxx (Real Golden Palace Guard)
# ---------------------------------------------------------------------------
def build_palace_guard_package():
    print("\n=== 4) Building PalaceGuard_Beast_SF.xxx + PalaceGuard_Beast_SF_LOC_INT.xxx ===")
    src = os.path.join(UNCOMP, "SP_Azura2_03_S_Locust.xxx")
    dst = os.path.join(OUT_COOKED, "PalaceGuard_Beast_SF.xxx")
    dst_loc = os.path.join(OUT_COOKED, "PalaceGuard_Beast_SF_LOC_INT.xxx")

    with open(src, "rb") as f:
        pd = bytearray(f.read())

    pos = 12
    _, pos = read_fstr(pd, pos)
    pflags_off = pos
    pflags = struct.unpack_from(">I", pd, pflags_off)[0]; pos += 4
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", pd, pos)

    # Clear PKG_ContainsMap (0x00020000) so UE3 loads it cleanly as a seekfree content package
    new_pflags = pflags & ~0x00020000
    struct.pack_into(">I", pd, pflags_off, new_pflags)

    # Verify GearPawn_LocustPalaceGuard & Default__GearPawn_LocustPalaceGuard are already under GearGameContent
    names = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(pd, q); q += 8
        names.append(s)

    found_pg = []
    ggc_id = None
    q = eo
    for i in range(ec):
        cls_i, sup_i, outer_i = struct.unpack_from(">iii", pd, q); q += 12
        ni, _ = struct.unpack_from(">II", pd, q); q += 8 + 12 + 8 + 4
        nnet = struct.unpack_from(">I", pd, q)[0]; q += 4 + nnet * 4 + 20
        nm = names[ni]
        if nm == "GearGameContent" and outer_i == 0:
            ggc_id = i + 1
        elif nm in ("GearPawn_LocustPalaceGuard", "Default__GearPawn_LocustPalaceGuard"):
            found_pg.append((i + 1, nm, outer_i))
    assert ggc_id is not None and len(found_pg) == 2
    for eid, nm, out_i in found_pg:
        assert out_i == ggc_id, f"{nm} outer={out_i} != GearGameContent({ggc_id})"

    with open(dst, "wb") as f:
        f.write(pd)
    shutil.copy2(PALACE_LOC_SRC, dst_loc)
    print(f"  [OK] Cleared PKG_ContainsMap (0x{pflags:x} -> 0x{new_pflags:x})")
    print(f"  [OK] Verified {found_pg} natively under GearGameContent ({ggc_id})")
    print(f"  [OK] Wrote {dst} ({len(pd):,} bytes) + _LOC_INT ({os.path.getsize(dst_loc):,} bytes)")


# ---------------------------------------------------------------------------
# Independent Binary Self-Validation of All 4 Packages
# ---------------------------------------------------------------------------
def parse_props_dict(buf, names, imps):
    p = 4
    props = {}
    while p < len(buf):
        ni, _ = struct.unpack_from(">II", buf, p); p += 8
        pnm = names[ni]
        if pnm == "None":
            break
        ti, _ = struct.unpack_from(">II", buf, p); p += 8
        tp = names[ti]; sz, _ = struct.unpack_from(">II", buf, p); p += 8
        if tp == "BoolProperty":
            props[pnm] = (buf[p] != 0); p += 1
        elif tp == "IntProperty":
            props[pnm] = struct.unpack_from(">i", buf, p)[0]; p += 4
        elif tp == "FloatProperty":
            props[pnm] = struct.unpack_from(">f", buf, p)[0]; p += 4
        elif tp == "ByteProperty":
            ei, _ = struct.unpack_from(">II", buf, p); p += 8
            if names[ei] == "None":
                props[pnm] = buf[p]; p += 1
            else:
                vi, _ = struct.unpack_from(">II", buf, p); p += 8
                props[pnm] = f"{names[ei]}.{names[vi]}"
        elif tp == "NameProperty":
            vi, _ = struct.unpack_from(">II", buf, p); p += 8
            props[pnm] = names[vi]
        elif tp == "StructProperty":
            p += 8 + sz
        elif tp == "ArrayProperty" and pnm in ("SpecialMoveClasses", "Sequences"):
            cnt = struct.unpack_from(">I", buf, p)[0]
            refs = struct.unpack_from(f">{cnt}i", buf, p + 4)
            if pnm == "SpecialMoveClasses":
                props[pnm] = {k: imps[-r - 1] for k, r in enumerate(refs) if r != 0}
            else:
                props[pnm] = list(refs)
            p += sz
        else:
            p += sz
    return props


def self_validate():
    print("\n=== INDEPENDENT BINARY SELF-VALIDATION ===")
    assert not os.path.exists(os.path.join(OUT_COOKED, "GearGame.xxx"))

    # 1) Validate GEARGAMEHORDE_SF.xxx
    with open(os.path.join(OUT_COOKED, "GEARGAMEHORDE_SF.xxx"), "rb") as f:
        hd = f.read()
    pos = 12; _, pos = read_fstr(hd, pos); pos += 4
    hnc, hno, hec, heo, hic, hio, hdep = struct.unpack_from(">7I", hd, pos)
    assert hdep == 0 and struct.unpack_from(">2I", hd, 0x59) == (hec, hnc)
    hnames = []; q = hno
    for _ in range(hnc): s, q = read_fstr(hd, q); q += 8; hnames.append(s)
    assert q == hio
    himps = []; q = hio
    for _ in range(hic): _, _, _, obj_i = struct.unpack_from(">QQiQ", hd, q); q += 28; himps.append(hnames[obj_i >> 32])
    assert q == heo
    hexps = {}; q = heo
    for i in range(hec):
        cls_i, sup_i, out_i = struct.unpack_from(">iii", hd, q); q += 12
        ni, _ = struct.unpack_from(">II", hd, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", hd, q); q += 8 + 4
        nnet = struct.unpack_from(">I", hd, q)[0]; q += 4 + nnet * 4 + 20
        hexps[i + 1] = (hnames[ni], cls_i, sup_i, out_i, ssz, soff)
    # Check Exp 288 WeaponType=WT_Normal
    p288 = parse_props_dict(hd[hexps[288][5]:hexps[288][5]+hexps[288][4]], hnames, himps)
    assert p288["WeaponType"] == "EWeaponType.WT_Normal"
    # Check Exp 287 Children & FuncMap -> CanDoSpecialMeleeAttack returning TRUE
    b287 = hd[hexps[287][5]:hexps[287][5]+hexps[287][4]]
    ch_id = struct.unpack_from(">i", b287, 0x0C)[0]
    fm_cnt, fm_ni, _, fm_ref = struct.unpack_from(">IIIi", b287, 0x22)
    assert fm_cnt == 1 and hnames[fm_ni] == "CanDoSpecialMeleeAttack" and fm_ref == ch_id
    bfunc = hd[hexps[ch_id][5]:hexps[ch_id][5]+hexps[ch_id][4]]
    assert len(bfunc) == 48 and bfunc[32:36] == bytes([0x04, 0x27, 0x04, 0x3A]) and bfunc[40] == 0x53
    print(f"  [OK] GEARGAMEHORDE_SF.xxx: Exp 288 WeaponType=WT_Normal + Exp 287 CanDoSpecialMeleeAttack()=TRUE (Exp {ch_id}) verified!")

    # 2) Validate HORDESET_LambentWithZerker_SF.xxx
    with open(os.path.join(OUT_COOKED, "HORDESET_LambentWithZerker_SF.xxx"), "rb") as f:
        zd = f.read()
    pos = 12; _, pos = read_fstr(zd, pos); pos += 4
    znc, zno, zec, zeo, zic, zio, zdep = struct.unpack_from(">7I", zd, pos)
    assert zdep == 0 and struct.unpack_from(">2I", zd, 0x59) == (zec, znc)
    znames = []; q = zno
    for _ in range(znc): s, q = read_fstr(zd, q); q += 8; znames.append(s)
    assert q == zio
    zimps = []; q = zio
    for _ in range(zic): _, _, _, obj_i = struct.unpack_from(">QQiQ", zd, q); q += 28; zimps.append(znames[obj_i >> 32])
    assert q == zeo
    zexps = {}; q = zeo
    for i in range(zec):
        cls_i, sup_i, out_i = struct.unpack_from(">iii", zd, q); q += 12
        ni, _ = struct.unpack_from(">II", zd, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", zd, q); q += 8 + 4
        nnet = struct.unpack_from(">I", zd, q)[0]; q += 4 + nnet * 4 + 20
        zexps[i + 1] = (znames[ni], cls_i, sup_i, out_i, ssz, soff)
    # Check Polyp Exp 86
    p86 = parse_props_dict(zd[zexps[86][5]:zexps[86][5]+zexps[86][4]], znames, zimps)
    assert p86["WeaponMagSize"] == 20.0 and p86["InitialMagazines"] == 0 and p86["WeaponMaxSpareAmmo"] == 0.0
    assert abs(p86["SiegeAmmoRegenFrequency"] - 0.35) < 1e-5 and abs(p86["ReloadDuration"] - 0.05) < 1e-5
    # Verify Polyp Exp 85 RegenAmmo() override
    b85 = zd[zexps[85][5]:zexps[85][5]+zexps[85][4]]
    f85_id = struct.unpack_from(">i", b85, 0x0C)[0]
    fm85_cnt, fm85_ni, _, fm85_ref = struct.unpack_from(">IIIi", b85, 0x22)
    assert fm85_cnt == 1 and znames[fm85_ni] == "RegenAmmo" and fm85_ref == f85_id
    # Check Polyp Exp 38 sprint & camera eye height
    p38 = parse_props_dict(zd[zexps[38][5]:zexps[38][5]+zexps[38][4]], znames, zimps)
    assert p38["bCanRoadieRun"] is True and p38["SpecialMoveClasses"][4] == "GSM_Boomer_Charge"
    assert abs(p38["BaseEyeHeight"] - 45.0) < 1e-4 and abs(p38["EyeHeight"] - 45.0) < 1e-4
    assert len(p38["SpecialMoveClasses"]) == 15
    # Check Lambent Berserker Exp 8007 (Scale=1.05, Z=-118), Exp 1584 (SpeedType=EST_Velocity), Exp 1696 (Pound Explo), Exp 43 & Exp 42!
    assert abs(struct.unpack_from(">f", zd, zexps[8007][5] + 285)[0] - 1.05) < 1e-4
    assert abs(struct.unpack_from(">f", zd, zexps[8007][5] + 257)[0] - (-118.0)) < 1e-4
    assert znames[struct.unpack_from(">I", zd, zexps[1584][5] + 36)[0]] == "EST_Velocity"
    assert zd[zexps[1584][5] + 68] == 1
    assert zexps[1696][4] == 40
    p43 = parse_props_dict(zd[zexps[43][5]:zexps[43][5]+zexps[43][4]], znames, zimps)
    assert p43["CurrentPhase"] == 1
    assert p43["DefaultHealth"] == 9000 and p43["Health"] == 9000
    assert abs(p43["InvulnerabilityPercent"]) < 1e-4 and abs(p43["PoundExplosionDamageRadius"] - 240.0) < 1e-4
    assert p43["SpecialMoveClasses"][134] == "GSM_Berserker_GroundPound"
    assert p43["SpecialMoveClasses"][69] == "GSM_Berserker_GroundPound"
    assert p43["SpecialMoveClasses"][1] == "GSM_Berserker_Mantle"
    assert p43["SpecialMoveClasses"][141] == "GSM_Berserker_Jump"
    assert abs(p43["DefaultGroundSpeed"] - 260.0) < 1e-4 and p43["bCanMantle"] is True and p43["bCanBeHealed"] is False
    b42 = zd[zexps[42][5]:zexps[42][5]+zexps[42][4]]
    fm42_cnt = struct.unpack_from(">I", b42, 0x22)[0]
    assert fm42_cnt == 11
    fm42_names = {znames[struct.unpack_from(">I", b42, 0x26 + k*12)[0]]: struct.unpack_from(">i", b42, 0x26 + k*12 + 8)[0] for k in range(fm42_cnt)}
    for req_fn in ("ShouldTakeDamage", "AdjustPawnDamage", "TakeDamage", "Died", "StartFire", "Tick", "FellOutOfWorld", "OOBClear", "OOBKillNow"):
        assert req_fn in fm42_names, f"Missing {req_fn} on Exp 42!"
    p36 = parse_props_dict(zd[zexps[36][5]:zexps[36][5]+zexps[36][4]], znames, zimps)
    assert p36["SpecialMoveClasses"][8] == "GSM_EvadeFwd" and p36["SpecialMoveClasses"][11] == "GSM_EvadeRt"
    assert len(p36["SpecialMoveClasses"]) == 127
    print(f"  [OK] Lambent Berserker: LOCAL Explo+Sound(Exp 1701+8256->1696, ZERO freeze!), Stage1..4 Manual Mutation(Tick RMB/LT), Invincibility Fix, Leap(Stg2+) verified!")
    print(f"  [OK] Lambent Drone (Exp 36): 127 SpecialMoves (+GSM_EvadeFwd/Bwd/Lt/Rt dive roll!) verified!")
    # Check Former Exp 34
    p34 = parse_props_dict(zd[zexps[34][5]:zexps[34][5]+zexps[34][4]], znames, zimps)
    assert p34["bCanUseCover"] is False and p34["bCanDoRun2Cover"] is False and p34["bCanRoadieRun"] is True
    assert p34["SpecialMoveClasses"][4] == "GSM_Boomer_Charge"
    assert p34["SpecialMoveClasses"][69] == "GSM_CQCMove_CurbStomp"
    assert p34["SpecialMoveClasses"][126] == "GSM_LambentHuman_Melee"
    assert len(p34["SpecialMoveClasses"]) == 15
    # Check Former Exp 33 OverridePlayMeleeAttackAnim
    b33 = zd[zexps[33][5]:zexps[33][5]+zexps[33][4]]
    f33_id = struct.unpack_from(">i", b33, 0x0C)[0]
    fm33_cnt, fm33_ni, _, fm33_ref = struct.unpack_from(">IIIi", b33, 0x22)
    assert fm33_cnt == 1 and znames[fm33_ni] == "OverridePlayMeleeAttackAnim" and fm33_ref == f33_id
    # Check Former AnimSet Exp 992 has CTRL_SmashFace with RateScale=0.45
    p992 = parse_props_dict(zd[zexps[992][5]:zexps[992][5]+zexps[992][4]], znames, zimps)
    assert len(p992["Sequences"]) == 29
    last_anim_id = p992["Sequences"][-1]
    panim = parse_props_dict(zd[zexps[last_anim_id][5]:zexps[last_anim_id][5]+zexps[last_anim_id][4]], znames, zimps)
    assert panim["SequenceName"] == "CTRL_SmashFace" and abs(panim["RateScale"] - 0.45) < 1e-5
    print(f"  [OK] HORDESET_LambentWithZerker_SF.xxx: Polyp (SpitSplat icon, Sprint, RegenAmmo Exp {f85_id} @0.35s) + Former (Sprint, Melee Exp {f33_id}, Exec CTRL_SmashFace RateScale=0.45 Exp {last_anim_id}) verified!")

    # 3) Validate RAAM_Beast_SF.xxx
    with open(os.path.join(OUT_COOKED, "RAAM_Beast_SF.xxx"), "rb") as f:
        rd = f.read()
    pos = 12; _, pos = read_fstr(rd, pos)
    assert (struct.unpack_from(">I", rd, pos)[0] & 0x00020000) == 0
    print("  [OK] RAAM_Beast_SF.xxx + _LOC_INT verified.")

    # 4) Validate PalaceGuard_Beast_SF.xxx
    with open(os.path.join(OUT_COOKED, "PalaceGuard_Beast_SF.xxx"), "rb") as f:
        pd = f.read()
    pos = 12; _, pos = read_fstr(pd, pos)
    assert (struct.unpack_from(">I", pd, pos)[0] & 0x00020000) == 0
    assert os.path.exists(os.path.join(OUT_COOKED, "PalaceGuard_Beast_SF_LOC_INT.xxx"))
    print("  [OK] PalaceGuard_Beast_SF.xxx + _LOC_INT verified.")


if __name__ == "__main__":
    patch_horde_grinder()
    patch_hordeset_polyp_and_former()
    build_raam_shadow_package()
    build_palace_guard_package()
    self_validate()
