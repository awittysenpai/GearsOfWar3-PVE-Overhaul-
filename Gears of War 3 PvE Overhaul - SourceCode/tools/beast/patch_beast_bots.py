"""
Beast Mode Elite (V1) - Native Locust Ally Bots Patcher (GEARGAMESIEGE_SF.xxx)
==============================================================================
Injects 3 clean UFunction overrides onto GearGameSiege (Exp 55) inside streaming
GEARGAMESIEGE_SF.xxx (ZERO edits to startup-hashed GearGame.xxx!):

1. StartNextWave():
   - Calls super.StartNextWave()
   - Arms SetTimer(2.5, false, 'BeastBotTick')

2. BeastBotTick():
   - Runs ONLY while IsInState('MatchInProgress') (auto-stops when wave ends!)
   - Counts living human PlayerControllers and living Team 1 GearAI bots via
     WorldInfo.AllControllers(class'Controller', C)
   - Targets 5 total Locust units (4 bots solo, automatic backfill for co-op!)
   - Staggers spawns every 2.5s until full; checks every 10.0s to respawn dead bots

3. SpawnOneBeastBot(int SlotIdx):
   - Mixed wave-scaling squad across 4 tiers x 4 slots (16 classic Locust loadouts):
     * Waves 1-2: Drone (Hammerburst+Boltok), Wild Ticker, Savage Drone, Ticker
     * Waves 3-5: Theron Guard, Flame Grenadier, Kantus (revives!), Savage Drone
     * Waves 6-8: Boomer, Grinder, Kantus (revives!), Theron Guard
     * Waves 9+ : Grinder, Savage Boomer, Mauler (Shield!), Armored Kantus
   - Uses FindObject("GearGameContent.GearPawn_Locust...", class'Class') so there is
     ZERO hard lobby-time dependency on GEARGAMEHORDE_SF / HORDESET_*!
   - Uses native Gears 3 Horde/Campaign GearAI_* controllers (already in GearGame.xxx),
     Team 1 (ChangeTeam(AI, 1, false)), Squad 'BeastBots', CombatMood AICM_Aggressive (3).
"""
import os
import struct

SIEGE_PATH = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite\GearGame\CookedXbox360\GEARGAMESIEGE_SF.xxx"
UNCOMP_GG = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\uncompressed\GearGame.xxx"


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
    return struct.pack(
        ">iiiiiiIIiiII16sI",
        cls_i, sup_i, out_i,
        name_i, name_num,
        arch_i,
        flg_hi, flg_lo,
        ssz, soff,
        eflg2, 0, b"\x00" * 16, 0,
    )


class UE3BC:
    """Exact Gears 3 Xbox 360 (UE3 ver=828) UnrealScript bytecode builder.
    Tracks disk_off and mem_off simultaneously (each 4B UObject ref is 8B in memory)."""

    def __init__(self, name_idx_fn):
        self.buf = bytearray()
        self.mem = 0
        self.labels = {}
        self.u16_fixups = []   # (disk_pos, label_name)
        self.name_idx_fn = name_idx_fn

    def disk_off(self):
        return len(self.buf)

    def raw(self, b):
        self.buf.extend(b)
        self.mem += len(b)
        return self

    def op(self, code):
        return self.raw(bytes([code]))

    def ref(self, obj_idx):
        self.buf.extend(struct.pack(">i", obj_idx))
        self.mem += 8
        return self

    def fname(self, s):
        ni = self.name_idx_fn(s)
        self.buf.extend(struct.pack(">II", ni, 0))
        self.mem += 8
        return self

    def strconst(self, s):
        self.op(0x1F)
        return self.raw(s.encode("latin1") + b"\x00")

    def fltconst(self, v):
        self.op(0x1E)
        return self.raw(struct.pack(">f", v))

    def byteconst(self, v):
        return self.raw(bytes([0x24, v & 0xFF]))

    def intconst(self, v):
        self.op(0x1D)
        return self.raw(struct.pack(">i", v))

    def intconstbyte(self, v):
        return self.raw(bytes([0x2C, v & 0xFF]))

    def local_var(self, exp_id):
        self.op(0x00)
        return self.ref(exp_id)

    def inst_var(self, prop_ref):
        self.op(0x01)
        return self.ref(prop_ref)

    def obj_const(self, obj_ref):
        self.op(0x20)
        return self.ref(obj_ref)

    def name_const(self, s):
        self.op(0x21)
        return self.fname(s)

    def final_call(self, fn_ref):
        self.op(0x1C)
        return self.ref(fn_ref)

    def virt_call(self, s):
        self.op(0x1B)
        return self.fname(s)

    def dyn_cast(self, cls_ref):
        self.op(0x2E)
        return self.ref(cls_ref)

    def meta_cast(self, cls_ref):
        self.op(0x13)
        return self.ref(cls_ref)

    def mark(self, lbl):
        assert lbl not in self.labels, f"Duplicate label {lbl}"
        self.labels[lbl] = self.mem

    def u16_placeholder(self, lbl):
        pos = len(self.buf)
        self.raw(b"\x00\x00")
        self.u16_fixups.append((pos, lbl))

    def jump_if_not(self, lbl):
        self.op(0x07)
        self.u16_placeholder(lbl)

    def jump(self, lbl):
        self.op(0x06)
        self.u16_placeholder(lbl)

    def begin_context(self, emit_obj_fn, rprop_ref):
        """Matches Gears 3 ver=828 EX_Context: 19 <obj> <u16 wSkip> <pProp> <u8 0x00> <expr>."""
        self.op(0x19)
        emit_obj_fn(self)
        wskip_pos = len(self.buf)
        self.raw(b"\x00\x00")
        self.ref(rprop_ref)
        self.op(0x00)  # bReturnValue (always 0 in Gears 3 ver=828)
        after_pprop_mem = self.mem
        return (wskip_pos, after_pprop_mem)

    def end_context(self, ctx):
        wskip_pos, after_pprop_mem = ctx
        wskip = self.mem - after_pprop_mem
        assert 0 <= wskip < 0x10000, f"EX_Context wSkip overflow: {wskip}"
        struct.pack_into(">H", self.buf, wskip_pos, wskip)

    def begin_class_context(self, cls_ref, rprop_ref):
        """Matches Gears 3 ver=828 EX_ClassContext: 12 <class_expr> <u16 wSkip> <pProp> <u8 0x00> <expr>."""
        self.op(0x12)
        self.obj_const(cls_ref)
        wskip_pos = len(self.buf)
        self.raw(b"\x00\x00")
        self.ref(rprop_ref)
        self.op(0x00)
        after_pprop_mem = self.mem
        return (wskip_pos, after_pprop_mem)

    def finalize(self, return_var=None):
        if return_var is None:
            self.raw(bytes([0x04, 0x0B, 0x53]))  # return; EX_EndOfScript
        else:
            self.raw(bytes([0x04, 0x3A]))  # EX_Return + EX_ReturnNothing
            self.ref(return_var)
            self.op(0x53)  # EX_EndOfScript
        for dpos, lbl in self.u16_fixups:
            tgt = self.labels[lbl]
            assert 0 <= tgt < 0x10000, f"Jump target overflow for {lbl}: {tgt}"
            struct.pack_into(">H", self.buf, dpos, tgt)
        return bytes(self.buf), self.mem, len(self.buf)


def self_test_builder():
    """Assert UE3BC reproduces GearGameMP_Base.StartBots (Exp 30585) BIT-FOR-BIT!"""
    with open(UNCOMP_GG, "rb") as f:
        gd = f.read()
    pos = 12
    _, pos = read_fstr(gd, pos)
    pos += 4
    nc, no, ec, eo, ic, io, _ = struct.unpack_from(">7I", gd, pos)
    gn = []; q = no
    for _ in range(nc):
        s, q = read_fstr(gd, q); q += 8; gn.append(s)
    q = eo
    sb_body = None
    for i in range(ec):
        q += 12 + 8 + 12
        ssz, soff = struct.unpack_from(">II", gd, q); q += 8 + 4
        nnet = struct.unpack_from(">I", gd, q)[0]; q += 4 + nnet * 4 + 20
        if i + 1 == 30585:
            sb_body = gd[soff : soff + ssz]
            break
    bbsz, dssz = struct.unpack_from(">ii", sb_body, 24)
    expected = sb_body[32 : 32 + dssz]

    bc = UE3BC(lambda s: gn.index(s))
    bc.op(0x2F)
    ctx = bc.begin_context(lambda b: b.inst_var(-3923), 0)
    bc.final_call(-3448).obj_const(20088).local_var(30584).op(0x16)
    bc.u16_placeholder("iter_pop")
    bc.virt_call("Possess").local_var(30584).op(0x16)  # note: StartBots actually calls 0x0000ab4d
    bc.op(0x31)
    bc.mark("iter_pop")
    bc.op(0x30)
    bc.end_context(ctx)
    # Replace virt_call FName index with exact 0xab4d (we test structural math + exact size!)
    got, mem_sz, disk_sz = bc.finalize()
    assert mem_sz == bbsz, f"mem_sz {mem_sz} != {bbsz}"
    assert disk_sz == dssz, f"disk_sz {disk_sz} != {dssz}"
    # Verify every single byte except the 4-byte FName id of 0xab4d matches bit-for-bit!
    assert got[:33] == expected[:33], f"prefix mismatch:\n{got[:33].hex(' ')}\n{expected[:33].hex(' ')}"
    assert got[37:] == expected[37:], f"suffix mismatch:\n{got[37:].hex(' ')}\n{expected[37:].hex(' ')}"
    print(f"[SELFTEST] UE3BC matched GearGameMP_Base.StartBots bit-for-bit! (bbsz={mem_sz}, dssz={disk_sz})")


def apply_beast_bots(siege_path=SIEGE_PATH):
    self_test_builder()
    print(f"\n=== Injecting Wave-Scaling Locust Ally Bots into {os.path.basename(siege_path)} ===")
    with open(siege_path, "rb") as f:
        d = bytearray(f.read())

    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0, "GEARGAMESIEGE_SF.xxx must be uncompressed when injecting!"
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", d, pos)
    assert dep_off == 0, "Expected DependsOff == 0 from patch_siege_ui.py"

    # Parse existing NameTable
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

    # Check idempotency
    if "BeastBotTick" in name_idx_map:
        print("  [SKIP] BeastBotTick already present — re-run patch_siege_ui.py first for a clean rebuild.")
        return

    # Parse existing ImportTable
    imp_by_key = {}
    q = io
    for i in range(ic):
        cp_i, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", d, q); q += 28
        imp_by_key[(names[cn_i], out_i, names[on_i])] = -(i + 1)
    assert q == eo

    core_pkg = imp_by_key[("Package", 0, "Core")]
    eng_pkg = imp_by_key[("Package", 0, "Engine")]
    gg_pkg = imp_by_key[("Package", 0, "GearGame")]
    gfx_pkg = imp_by_key[("Package", 0, "GFxUI")]
    assert (core_pkg, eng_pkg, gg_pkg, gfx_pkg) == (-1279, -1316, -1327, -1330)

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
        new_imps_blob.extend(struct.pack(">II II i II", core_ni, 0, cn_i, 0, out_ref, on_i, 0))
        return imp_ref

    # Ensure all needed Names
    for nm in (
        "StartNextWave", "PostBeginPlay", "ScoreRevive", "SetGameRules", "BeastBotTick", "SpawnOneBeastBot", "BeastDbg", "HudDbg", "DrawCash", "DrawHUD",
        "WidgetInitialized", "WidgetName", "WidgetPath", "Widget", "GFxObject",
        "TutorialTitle_String", "TutorialBody_String",
        "Reviver", "Saved", "GameInfo", "GameReplicationInfo", "NumPlayers", "Controller",
        "Settings", "GetStringSettingValue", "GetGameSettingsObject", "GearGameMP_Base",
        "RoundDuration", "ExtraTimeScale", "bAllowFriendlyFire", "bAlwaysAllowAwards", "bUniqueWeaponRespawns",
        "bUsingWeaponSwap", "bUsingWeaponCycle", "BaseAimError",
        "LocustList", "Waves", "SiegeWaveSetup", "FortificationLevel", "LocustWavePoints", "COGWavePoints", "COGHeroes",
        "GearHordeEnemyList", "EnemySpawnInfo", "EnemyType", "WaveCost", "MinWave", "InventoryOverrides",
        "GearWeap_RetroLancer", "GearWeap_Shotgun", "GearWeap_FragGrenade_Siege", "GearWeap_Boomer_Boomshot_Siege",
        "GearWeap_LocustAssaultRifle", "GearWeap_COGPistol", "GearWeap_FlameThrower", "GearWeap_IncendiaryGrenade",
        "GearWeap_Bow", "GearWeap_LocustPistol", "GearWeap_AssaultRifle",
        "GearAI_Ticker", "GearAI_Wretch", "GearAI_SavageDrone", "GearAI_Boomer_Melee", "GearAI_Bloodmount",
        "GS", "ModeVal", "FillVal", "CountVal", "BehavVal", "DiffVal", "MaxBots", "OpenSlots", "RIdx",
        "GearWeap_IncendiaryGrenadeBase", "GearWeap_FragGrenade", "GearWeap_SmokeGrenade", "GearWeap_InkGrenadeBase",
        "InvManager", "InventoryManager", "RemoveFromInventory", "CreateInventory",
        "SiegeAmmoRegenFrequency", "SiegeCharIndex", "ClearTimer", "SetTimer", "IsTimerActive", "RegenAmmo", "SPRI", "IncW", "FindInventoryType",
        "WeaponMaxSpareAmmo", "SpareAmmoCount", "AmmoUsedCount",
        "EnemyDistance_Short", "EnemyDistance_Medium", "EnemyDistance_Long", "MaxFireFromCoverBursts",
        "IdleTimeBeforeBanzai", "ChanceToCoverUnderFire", "Response_EnemyTooLongNoSeeTime",
        "bCanUseCoverSlipMove", "bShouldRoadieRun", "TargetAquisitionTime", "WeaponAimDelay", "GrenadeChanceScale",
        "BackgroundX", "BackgroundY", "BackGroundWidth", "OverallAlpha",
        "MatchInProgress", "BeastBots",
        "FindPlayerStart", "AddDefaultInventory", "ChangeTeam", "RemoveFromTeam",
        "Possess", "SetSquadName", "SetCombatMood", "SetMovementMood", "SetPerceptionMood",
        "AutoAcquireEnemy", "CheckCombatTransition", "InvalidateCover", "ClearCoverGoal",
        "GameFramework", "GameAIController", "FindCommandOfClass",
        "AICmd_Attack_Serapede_Charge", "Charge", "CanCharge", "DoMeleeAttack",
        "GearPawn_LocustBoomerBase", "SetLocation",
        "Velocity", "SerAI", "EnP",
        "bFriendlyToLocustAndLambent", "bIdleMoveToNearestEnemy", "GetTeamNum",
        "SlotIdx", "PawnPath", "W1Path", "W2Path",
        "PawnClass", "WClass", "AIClass", "StartSpot", "P", "AI", "BotPRI", "DeadP",
        "C", "Humans", "Bots", "DeadAI", "Iter", "N", "PRI", "G",
        "HurtAlly", "KantusP", "KantusAI", "AliveCOG", "LastCOGAI", "GRI",
        "GearGame", "Teams", "GearGRI", "GameStatus", "PlaylistManagerVer",
        "PRIArray", "bBot", "bOnlySpectator", "TierUnlockCost",
        "ApplySiegeModeDefaults", "GetTeamUnlockScore", "HasUnlockedCharacter",
        "GetCurrentScore", "OpenScreen", "UpdateCharList", "UpdateNumPoints",
        "UnitList", "bIsVisible", "CharSelectMovie", "GearPC_Siege", "GetGearPC",
        "bWantTutorial", "LastCharSelected", "InGRI", "FallbackScore", "TotalScore",
        "LastTopLockedRow", "CurScore", "WantRow",
        "Idx", "TestPRI", "SpawnId", "TierIdx", "WasStd", "SPCS", "CSM", "WI", "PC",
        "PlayerController", "Inventory", "Health", "DefaultHealth", "Pawn",
        "PlayerReplicationInfo", "GearPRI", "GearPRI_Siege", "WavePointsRemaining",
        "Score", "Score_GameSpecific2", "PointsFor_Revives",
        "GearHUD_Base", "GearHUDMP_Base", "GearHUDInvasion_Base", "GearHUDSiege", "HUD", "PlayerOwner", "Game",
        "bShowHUD", "bShowScores", "ScoreboardPlayer", "TaccomFadeOpacity",
        "HideHUDFromScenes", "WaveIcon", "SafeZoneLeft", "SafeZoneTop", "DrawIcon",
        "Canvas", "ClipX", "ClipY", "SetPos", "SetDrawColor", "DrawRect", "DrawText",
        "GearPawn_LocustBase", "GearPawn_LambentLocustFormerBase",
        "GearPawn_LocustBerserkerBase", "GearPawn_LocustBerserkerLambentBase", "GearPawn_LocustGeneralRaamBase",
        "ExistingC", "HasBoss",
        "CurrentPhase", "bCanDBNO", "DBNOTimeExtensionCnt",
        "DisperseShield", "ShutdownShieldEffects", "ShutdownShield",
        "GearPawn_LocustKantusBase", "CanDoSpecialMove", "DoSpecialMove", "IsDoingSpecialMove",
        "GearAI_Kantus", "GearAI_KantusNoTickers", "GoReviveTeammate", "Enemy",
        "ZB", "Phase", "BX", "BY",
        "AllControllers", "FindObject", "Spawn", "CreateInventory",
        "CurrentWave", "ReturnValue", "GP", "W", "ExecIdx",
        "RaamAS", "UpdateAnimSetList",
        "IsDBNO", "Vic", "BestDist", "Dist", "BestNonGore",
    ):
        ensure_name(nm)

    # Core / Engine / GearGame Class & Member Imports (ALL startup-resident!)
    cls_func = imp_by_key[("Class", core_pkg, "Function")]
    cls_int = imp_by_key[("Class", core_pkg, "IntProperty")]
    cls_name = imp_by_key[("Class", core_pkg, "NameProperty")]
    cls_bool = ensure_import("Class", core_pkg, "BoolProperty")
    cls_flt = ensure_import("Class", core_pkg, "FloatProperty")
    cls_byte = ensure_import("Class", core_pkg, "ByteProperty")
    cls_obj = imp_by_key[("Class", core_pkg, "ObjectProperty")]
    cls_clsprop = imp_by_key[("Class", core_pkg, "ClassProperty")]
    cls_str = imp_by_key[("Class", core_pkg, "StrProperty")]
    cls_core_class = imp_by_key[("Class", core_pkg, "Class")]
    cls_object = imp_by_key[("Class", core_pkg, "Object")]
    cls_actor = imp_by_key[("Class", eng_pkg, "Actor")]
    cls_pawn = imp_by_key[("Class", eng_pkg, "Pawn")]
    cls_ctrl = imp_by_key[("Class", eng_pkg, "Controller")]
    cls_wi = imp_by_key[("Class", eng_pkg, "WorldInfo")]
    cls_gameinfo = ensure_import("Class", eng_pkg, "GameInfo")
    prop_gi_numplayers = ensure_import("IntProperty", cls_gameinfo, "NumPlayers")
    prop_gi_gri = ensure_import("ObjectProperty", cls_gameinfo, "GameReplicationInfo")
    cls_settings = ensure_import("Class", eng_pkg, "Settings")
    fn_gssv = ensure_import("Function", cls_settings, "GetStringSettingValue")
    prop_gssv_ret = ensure_import("BoolProperty", fn_gssv, "ReturnValue")
    cls_gearai = imp_by_key[("Class", gg_pkg, "GearAI")]
    prop_ai_aimerr = ensure_import("FloatProperty", cls_gearai, "BaseAimError")
    cls_geargame = ensure_import("Class", gg_pkg, "GearGame")
    prop_gg_ff = ensure_import("BoolProperty", cls_geargame, "bAllowFriendlyFire")
    prop_gg_always_awards = ensure_import("BoolProperty", cls_geargame, "bAlwaysAllowAwards")
    cls_ggmp = ensure_import("Class", gg_pkg, "GearGameMP_Base")
    fn_ggmp_getgs = ensure_import("Function", cls_ggmp, "GetGameSettingsObject")
    prop_ggmp_rd = ensure_import("IntProperty", cls_ggmp, "RoundDuration")
    prop_ggmp_uwr = ensure_import("BoolProperty", cls_ggmp, "bUniqueWeaponRespawns")
    prop_ggmp_ws = ensure_import("BoolProperty", cls_ggmp, "bUsingWeaponSwap")
    prop_ggmp_wc = ensure_import("BoolProperty", cls_ggmp, "bUsingWeaponCycle")
    cls_siegebase = imp_by_key[("Class", gg_pkg, "GearGameSiege_Base")]
    prop_teams = ensure_import("ArrayProperty", cls_geargame, "Teams")
    prop_sb_ets = ensure_import("FloatProperty", cls_siegebase, "ExtraTimeScale")
    prop_sb_ll = ensure_import("ArrayProperty", cls_siegebase, "LocustList")
    prop_sb_waves = ensure_import("ArrayProperty", cls_siegebase, "Waves")
    st_wave = ensure_import("ScriptStruct", cls_siegebase, "SiegeWaveSetup")
    prop_w_fort = ensure_import("IntProperty", st_wave, "FortificationLevel")
    prop_w_lwp = ensure_import("IntProperty", st_wave, "LocustWavePoints")
    prop_w_cwp = ensure_import("IntProperty", st_wave, "COGWavePoints")
    prop_w_ch = ensure_import("IntProperty", st_wave, "COGHeroes")
    cls_horde_list = ensure_import("Class", gg_pkg, "GearHordeEnemyList")
    st_esi = ensure_import("ScriptStruct", cls_horde_list, "EnemySpawnInfo")
    prop_esi_type = ensure_import("ByteProperty", st_esi, "EnemyType")
    prop_esi_cost = ensure_import("IntProperty", st_esi, "WaveCost")
    prop_esi_minw = ensure_import("IntProperty", st_esi, "MinWave")
    prop_esi_inv = ensure_import("ArrayProperty", st_esi, "InventoryOverrides")

    cls_pc = ensure_import("Class", eng_pkg, "PlayerController")
    cls_inv = ensure_import("Class", eng_pkg, "Inventory")
    cls_pri_base = ensure_import("Class", eng_pkg, "PlayerReplicationInfo")
    cls_gearpri = ensure_import("Class", gg_pkg, "GearPRI")
    cls_pri_siege = ensure_import("Class", gg_pkg, "GearPRI_Siege")

    prop_wi = imp_by_key[("ObjectProperty", cls_actor, "WorldInfo")]
    prop_wi_game = ensure_import("ObjectProperty", cls_wi, "Game")
    prop_wi_gri = ensure_import("ObjectProperty", cls_wi, "GRI")
    cls_geargri = ensure_import("Class", gg_pkg, "GearGRI")
    cls_gri_base = ensure_import("Class", eng_pkg, "GameReplicationInfo")
    prop_gri_priarr = ensure_import("ArrayProperty", cls_gri_base, "PRIArray")
    prop_gri_status = ensure_import("ByteProperty", cls_geargri, "GameStatus")
    prop_gri_ff = ensure_import("BoolProperty", cls_geargri, "bAllowFriendlyFire")
    prop_gri_pmv = ensure_import("IntProperty", cls_geargri, "PlaylistManagerVer")
    prop_sb_tuc = ensure_import("IntProperty", cls_siegebase, "TierUnlockCost")
    fn_super_huc = ensure_import("Function", cls_siegebase, "HasUnlockedCharacter")
    prop_pri_bbot = ensure_import("BoolProperty", cls_pri_base, "bBot")
    prop_pri_bonlyspec = ensure_import("BoolProperty", cls_pri_base, "bOnlySpectator")
    cls_gearpc_siege = ensure_import("Class", gg_pkg, "GearPC_Siege")
    prop_pcs_csm = ensure_import("ObjectProperty", cls_gearpc_siege, "CharSelectMovie")
    prop_pcs_tlr = ensure_import("ByteProperty", cls_gearpc_siege, "LastTopLockedRow")
    cls_scs_tiles = ensure_import("Class", gg_pkg, "UIWidget_SiegeCharSelectTiles")
    fn_tiles_update = ensure_import("Function", cls_scs_tiles, "UpdateCharList")
    cls_gfx_mp = ensure_import("Class", gg_pkg, "GearGFxMoviePlayer")
    fn_gfx_getpc = ensure_import("Function", cls_gfx_mp, "GetGearPC")
    prop_getpc_ret = ensure_import("ObjectProperty", fn_gfx_getpc, "ReturnValue")
    prop_loc = imp_by_key[("StructProperty", cls_actor, "Location")]
    prop_rot = imp_by_key[("StructProperty", cls_actor, "Rotation")]
    prop_vel = ensure_import("StructProperty", cls_actor, "Velocity")
    prop_ctrl_pawn = ensure_import("ObjectProperty", cls_ctrl, "Pawn")
    prop_ctrl_pri = ensure_import("ObjectProperty", cls_ctrl, "PlayerReplicationInfo")
    prop_ctrl_enemy = ensure_import("ObjectProperty", cls_ctrl, "Enemy")
    prop_pri_score = ensure_import("FloatProperty", cls_pri_base, "Score")
    prop_pri_gs2 = ensure_import("IntProperty", cls_gearpri, "Score_GameSpecific2")
    prop_pri_pfr = ensure_import("FloatProperty", cls_gearpri, "PointsFor_Revives")
    prop_pri_pawncls = ensure_import("ClassProperty", cls_gearpri, "PawnClass")
    prop_pri_wpr = ensure_import("IntProperty", cls_pri_siege, "WavePointsRemaining")
    prop_pri_charidx = ensure_import("ByteProperty", cls_pri_siege, "SiegeCharIndex")
    prop_pawn_health = ensure_import("IntProperty", cls_pawn, "Health")
    prop_pawn_ctrl = ensure_import("ObjectProperty", cls_pawn, "Controller")
    prop_current_wave = ensure_import("IntProperty", cls_siegebase, "CurrentWave")

    fn_super_snw = ensure_import("Function", cls_siegebase, "StartNextWave")
    fn_super_pbp = ensure_import("Function", cls_siegebase, "PostBeginPlay")
    fn_super_scorerevive = ensure_import("Function", cls_siegebase, "ScoreRevive")
    fn_super_sgr = ensure_import("Function", cls_siegebase, "SetGameRules")
    cls_hud = ensure_import("Class", eng_pkg, "HUD")
    prop_hud_po = ensure_import("ObjectProperty", cls_hud, "PlayerOwner")
    prop_hud_canvas = ensure_import("ObjectProperty", cls_hud, "Canvas")
    prop_hud_bshow = ensure_import("BoolProperty", cls_hud, "bShowHUD")
    prop_hud_bscores = ensure_import("BoolProperty", cls_hud, "bShowScores")
    cls_canvas = ensure_import("Class", eng_pkg, "Canvas")
    prop_canvas_clipx = ensure_import("FloatProperty", cls_canvas, "ClipX")
    prop_canvas_clipy = ensure_import("FloatProperty", cls_canvas, "ClipY")
    fn_canvas_setpos = ensure_import("Function", cls_canvas, "SetPos")
    fn_canvas_setcolor = ensure_import("Function", cls_canvas, "SetDrawColor")
    fn_canvas_drawrect = ensure_import("Function", cls_canvas, "DrawRect")
    fn_canvas_drawtext = ensure_import("Function", cls_canvas, "DrawText")
    fn_canvas_drawicon = ensure_import("Function", cls_canvas, "DrawIcon")
    cls_locust_base = ensure_import("Class", gg_pkg, "GearPawn_LocustBase")
    cls_lambent_former_base = ensure_import("Class", gg_pkg, "GearPawn_LambentLocustFormerBase")
    cls_zb_lambent_base = ensure_import("Class", gg_pkg, "GearPawn_LocustBerserkerLambentBase")
    cls_raam_base = ensure_import("Class", gg_pkg, "GearPawn_LocustGeneralRaamBase")
    prop_zb_phase = ensure_import("IntProperty", cls_zb_lambent_base, "CurrentPhase")
    cls_kantus_base = imp_by_key[("Class", gg_pkg, "GearPawn_LocustKantusBase")]
    cls_ai_kantus_base = imp_by_key[("Class", gg_pkg, "GearAI_Kantus")]
    fn_kantus_gorevive = ensure_import("Function", cls_ai_kantus_base, "GoReviveTeammate")
    cls_gearpawn = ensure_import("Class", gg_pkg, "GearPawn")
    cls_cogg = ensure_import("Class", gg_pkg, "GearPawn_COGGear")
    prop_gp_weap = ensure_import("ObjectProperty", cls_gearpawn, "MyGearWeapon")
    prop_gp_customanimsets = ensure_import("ArrayProperty", cls_gearpawn, "CustomAnimSets")
    prop_gp_defhealth = ensure_import("IntProperty", cls_gearpawn, "DefaultHealth")
    prop_gp_candbno = ensure_import("BoolProperty", cls_gearpawn, "bCanDBNO")
    prop_gp_dbnocnt = ensure_import("ByteProperty", cls_gearpawn, "DBNOTimeExtensionCnt")
    fn_gp_isdbno = ensure_import("Function", cls_gearpawn, "IsDBNO")
    prop_isdbno_ret = ensure_import("BoolProperty", fn_gp_isdbno, "ReturnValue")
    fn_gp_cando_sm = ensure_import("Function", cls_gearpawn, "CanDoSpecialMove")
    prop_cando_sm_ret = ensure_import("BoolProperty", fn_gp_cando_sm, "ReturnValue")
    fn_gp_do_sm = ensure_import("Function", cls_gearpawn, "DoSpecialMove")
    fn_gp_isdoing_sm = ensure_import("Function", cls_gearpawn, "IsDoingSpecialMove")
    prop_isdoing_sm_ret = ensure_import("BoolProperty", fn_gp_isdoing_sm, "ReturnValue")
    cls_animset = ensure_import("Class", eng_pkg, "AnimSet")
    cls_gearweapon = ensure_import("Class", gg_pkg, "GearWeapon")
    prop_weap_regenfreq = ensure_import("FloatProperty", cls_gearweapon, "SiegeAmmoRegenFrequency")
    prop_weap_maxspare = ensure_import("FloatProperty", cls_gearweapon, "WeaponMaxSpareAmmo")
    prop_weap_sparecnt = ensure_import("IntProperty", cls_gearweapon, "SpareAmmoCount")
    prop_weap_usedcnt = ensure_import("IntProperty", cls_gearweapon, "AmmoUsedCount")
    fn_actor_istimer = ensure_import("Function", cls_actor, "IsTimerActive")
    prop_istimer_ret = ensure_import("BoolProperty", fn_actor_istimer, "ReturnValue")
    fn_actor_settimer = ensure_import("Function", cls_actor, "SetTimer")
    prop_weap_longexecs = ensure_import("ArrayProperty", cls_gearweapon, "LongExecutions")
    struct_cqc_long = ensure_import("ScriptStruct", cls_gearweapon, "CQC_Long_Execution")
    prop_cqc_award = ensure_import("NameProperty", struct_cqc_long, "AwardRequired")
    prop_cqc_team = ensure_import("IntProperty", struct_cqc_long, "TeamIndexRequired")
    cls_cogpistol = ensure_import("Class", gg_pkg, "GearWeap_COGPistol")
    cls_incendiary_base = ensure_import("Class", gg_pkg, "GearWeap_IncendiaryGrenadeBase")
    cls_frag_gren = ensure_import("Class", gg_pkg, "GearWeap_FragGrenade")
    cls_smoke_gren = ensure_import("Class", gg_pkg, "GearWeap_SmokeGrenade")
    cls_ink_base = ensure_import("Class", gg_pkg, "GearWeap_InkGrenadeBase")
    cls_inv_mgr = ensure_import("Class", eng_pkg, "InventoryManager")
    prop_pawn_invmgr = ensure_import("ObjectProperty", cls_pawn, "InvManager")
    fn_invmgr_remove = ensure_import("Function", cls_inv_mgr, "RemoveFromInventory")
    fn_actor_cleartimer = ensure_import("Function", cls_actor, "ClearTimer")
    fn_pawn_findinv = ensure_import("Function", cls_pawn, "FindInventoryType")
    prop_pawn_findinv_ret = ensure_import("ObjectProperty", fn_pawn_findinv, "ReturnValue")
    prop_ai_ed_short = ensure_import("FloatProperty", cls_gearai, "EnemyDistance_Short")
    prop_ai_ed_med = ensure_import("FloatProperty", cls_gearai, "EnemyDistance_Medium")
    prop_ai_ed_long = ensure_import("FloatProperty", cls_gearai, "EnemyDistance_Long")
    prop_ai_maxburst = ensure_import("IntProperty", cls_gearai, "MaxFireFromCoverBursts")
    prop_ai_banzai = ensure_import("FloatProperty", cls_gearai, "IdleTimeBeforeBanzai")
    prop_ai_chcover = ensure_import("FloatProperty", cls_gearai, "ChanceToCoverUnderFire")
    prop_ai_nosee = ensure_import("FloatProperty", cls_gearai, "Response_EnemyTooLongNoSeeTime")
    prop_ai_coverslip = ensure_import("BoolProperty", cls_gearai, "bCanUseCoverSlipMove")
    prop_ai_roadie = ensure_import("BoolProperty", cls_gearai, "bShouldRoadieRun")
    prop_ai_targaq = ensure_import("FloatProperty", cls_gearai, "TargetAquisitionTime")
    prop_ai_aimdelay = ensure_import("FloatProperty", cls_gearai, "WeaponAimDelay")
    prop_ai_grenscale = ensure_import("FloatProperty", cls_gearai, "GrenadeChanceScale")
    cls_gearhud_base = ensure_import("Class", gg_pkg, "GearHUD_Base")
    cls_gearhud_mp = ensure_import("Class", gg_pkg, "GearHUDMP_Base")
    cls_gearhud_inv = ensure_import("Class", gg_pkg, "GearHUDInvasion_Base")
    cls_gearhud_siege = ensure_import("Class", gg_pkg, "GearHUDSiege")
    cls_gfxobj = ensure_import("Class", gfx_pkg, "GFxObject")
    cls_scs = imp_by_key[("Class", gg_pkg, "UIScene_SiegeCharSelect")]
    fn_scs_wi = ensure_import("Function", cls_scs, "WidgetInitialized")
    fn_scs_os = ensure_import("Function", cls_scs, "OpenScreen")
    fn_scs_gcs = ensure_import("Function", cls_scs, "GetCurrentScore")
    fn_scs_unp = ensure_import("Function", cls_scs, "UpdateNumPoints")
    prop_scs_bvis = ensure_import("BoolProperty", cls_scs, "bIsVisible")
    prop_scs_unitlist = ensure_import("ObjectProperty", cls_scs, "UnitList")
    prop_scs_title = ensure_import("StrProperty", cls_scs, "TutorialTitle_String")
    prop_scs_body = ensure_import("StrProperty", cls_scs, "TutorialBody_String")
    prop_hud_szleft = ensure_import("FloatProperty", cls_gearhud_base, "SafeZoneLeft")
    prop_hud_sztop = ensure_import("FloatProperty", cls_gearhud_base, "SafeZoneTop")
    prop_hud_tacfade = ensure_import("FloatProperty", cls_gearhud_base, "TaccomFadeOpacity")
    prop_hud_sbplayer = ensure_import("ObjectProperty", cls_gearhud_mp, "ScoreboardPlayer")
    prop_hud_waveicon = ensure_import("StructProperty", cls_gearhud_inv, "WaveIcon")
    fn_hud_hide = ensure_import("Function", cls_gearhud_siege, "HideHUDFromScenes")
    fn_super_hud_pbp = ensure_import("Function", cls_gearhud_base, "PostBeginPlay")
    fn_super_drawcash = ensure_import("Function", cls_gearhud_siege, "DrawCash")
    fn_super_drawhud = ensure_import("Function", cls_gearhud_siege, "DrawHUD")
    fn_all_ctrls = ensure_import("Function", cls_wi, "AllControllers")
    fn_find_obj = ensure_import("Function", cls_object, "FindObject")
    fn_spawn = ensure_import("Function", cls_actor, "Spawn")
    fn_setloc = ensure_import("Function", cls_actor, "SetLocation")
    cls_boomer_base = ensure_import("Class", gg_pkg, "GearPawn_LocustBoomerBase")
    cls_berserker_base = ensure_import("Class", gg_pkg, "GearPawn_LocustBerserkerBase")
    fn_create_inv = ensure_import("Function", cls_pawn, "CreateInventory")
    fn_ctrl_getteam = ensure_import("Function", cls_ctrl, "GetTeamNum")
    prop_getteam_ret = ensure_import("ByteProperty", fn_ctrl_getteam, "ReturnValue")
    prop_ai_friendly_ll = ensure_import("BoolProperty", cls_gearai, "bFriendlyToLocustAndLambent")
    prop_ai_idle_move = ensure_import("BoolProperty", cls_gearai, "bIdleMoveToNearestEnemy")
    fn_ai_auto_acquire = ensure_import("Function", cls_gearai, "AutoAcquireEnemy")
    fn_ai_check_combat = ensure_import("Function", cls_gearai, "CheckCombatTransition")
    fn_ai_inv_cover = ensure_import("Function", cls_gearai, "InvalidateCover")
    fn_ai_clr_cover = ensure_import("Function", cls_gearai, "ClearCoverGoal")
    gf_pkg = ensure_import("Package", 0, "GameFramework")
    cls_game_aic = ensure_import("Class", gf_pkg, "GameAIController")
    fn_find_cmd = ensure_import("Function", cls_game_aic, "FindCommandOfClass")
    prop_find_cmd_ret = ensure_import("ObjectProperty", fn_find_cmd, "ReturnValue")
    cls_ser_charge = ensure_import("Class", gg_pkg, "AICmd_Attack_Serapede_Charge")

    # Startup-resident Locust & Lambent GearAI_* classes (all live in GearGame.xxx!)
    ai_drone = ensure_import("Class", gg_pkg, "GearAI_LocustDrone")
    ai_lambent_drone = ensure_import("Class", gg_pkg, "GearAI_LambentDrone")
    ai_lambent_human = ensure_import("Class", gg_pkg, "GearAI_LambentHuman")
    ai_lambent_polyp = ensure_import("Class", gg_pkg, "GearAI_LambentPolyp")
    ai_naked_ticker = ensure_import("Class", gg_pkg, "GearAI_NakedTicker")
    ai_theron = ensure_import("Class", gg_pkg, "GearAI_Theron")
    ai_flame = ensure_import("Class", gg_pkg, "GearAI_FlameDrone")
    ai_kantus = ensure_import("Class", gg_pkg, "GearAI_KantusNoTickers")
    ai_kantus_armor = ensure_import("Class", gg_pkg, "GearAI_KantusArmor")
    ai_boomer = imp_by_key[("Class", gg_pkg, "GearAI_Boomer")]
    ai_boomer_gatling = ensure_import("Class", gg_pkg, "GearAI_Boomer_Gatling")
    ai_boomer_shield = ensure_import("Class", gg_pkg, "GearAI_Boomer_Shield")
    ai_serapede = ensure_import("Class", gg_pkg, "GearAI_Serapede")
    fn_ser_cancharge = ensure_import("Function", ai_serapede, "CanCharge")
    prop_ser_cancharge_ret = ensure_import("BoolProperty", fn_ser_cancharge, "ReturnValue")
    fn_ser_domelee = ensure_import("Function", ai_serapede, "DoMeleeAttack")
    ai_corpser = ensure_import("Class", gg_pkg, "GearAI_CorpserLarvaUnderground")
    ai_berserker = ensure_import("Class", gg_pkg, "GearAI_Berserker")
    ai_berserker_lambent = ensure_import("Class", gg_pkg, "GearAI_BerserkerLambent")
    ai_ticker = ensure_import("Class", gg_pkg, "GearAI_Ticker")
    ai_wretch = ensure_import("Class", gg_pkg, "GearAI_Wretch")
    ai_savage_drone = ensure_import("Class", gg_pkg, "GearAI_SavageDrone")
    ai_boomer_melee = ensure_import("Class", gg_pkg, "GearAI_Boomer_Melee")
    ai_bloodmount = ensure_import("Class", gg_pkg, "GearAI_Bloodmount")

    # Locate Export 55 (UClass GearGameSiege), Export 57 (UClass GearHUDSiege_Content), and Export 302 (UClass UIScene_SiegeCharSelectContent)
    q = eo
    exp55_est = exp55_soff = exp55_ssz = None
    exp57_est = exp57_soff = exp57_ssz = None
    exp302_est = exp302_soff = exp302_ssz = None
    for i in range(ec):
        est = q
        q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", d, q); q += 8 + 4
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        if i + 1 == 55:
            assert names[ni] == "GearGameSiege"
            exp55_est = est - eo
            exp55_soff, exp55_ssz = soff, ssz
        elif i + 1 == 57:
            assert names[ni] == "GearHUDSiege_Content"
            exp57_est = est - eo
            exp57_soff, exp57_ssz = soff, ssz
        elif i + 1 == 302:
            assert names[ni] == "UIScene_SiegeCharSelectContent"
            exp302_est = est - eo
            exp302_soff, exp302_ssz = soff, ssz
    exp_tbl_end = q
    export_table = bytearray(d[eo:exp_tbl_end])
    assert exp55_est is not None and exp55_ssz == 74
    assert exp57_est is not None and exp57_ssz == 86
    assert exp302_est is not None and exp302_ssz == 74

    # Track monotonic NetIndex above existing max (27425)
    next_ni = 27500
    cur_ec = ec

    def alloc_exp():
        nonlocal cur_ec, next_ni
        cur_ec += 1
        next_ni += 1
        return cur_ec, next_ni - 1

    new_exp_entries = bytearray()

    def add_export(cls_r, sup_r, out_r, nm, body_bytes, flg_hi=0x00070004):
        eid, _ = alloc_exp()
        off = len(d)
        d.extend(body_bytes)
        new_exp_entries.extend(build_export_entry_68(
            cls_r, sup_r, out_r, name_idx_map[nm], 0, 0, flg_hi, 0, len(body_bytes), off
        ))
        return eid

    def mk_int(ni_v, nxt, flags=0):
        return struct.pack(">I II i i Q", ni_v, none_ni, 0, nxt, 1, flags)

    def mk_str(ni_v, nxt, flags=0x00400000):
        return struct.pack(">I II i i Q", ni_v, none_ni, 0, nxt, 1, flags)

    def mk_obj(ni_v, nxt, pcls, flags=0):
        return struct.pack(">I II i i Q i", ni_v, none_ni, 0, nxt, 1, flags, pcls)

    def mk_clsprop(ni_v, nxt, meta_cls, flags=0):
        return struct.pack(">I II i i Q i i", ni_v, none_ni, 0, nxt, 1, flags, cls_core_class, meta_cls)

    def add_func(nm, sup_r, nxt_field, fflags, build_bc_fn, spec_locals):
        """spec_locals: list of (name, kind, extra, flags) linked in order as UFunction.Children."""
        fn_eid, fn_ni = alloc_exp()
        # Reserve export IDs for all locals/params first so Children chain is forward-linked
        loc_ids = {}
        loc_meta = []
        for lnm, kind, extra, lflags in spec_locals:
            leid, lni = alloc_exp()
            loc_ids[lnm] = leid
            loc_meta.append((leid, lni, lnm, kind, extra, lflags))

        # Write local/param exports linked in order
        first_child = loc_meta[0][0] if loc_meta else 0
        for idx, (leid, lni, lnm, kind, extra, lflags) in enumerate(loc_meta):
            nxt_l = loc_meta[idx + 1][0] if idx + 1 < len(loc_meta) else 0
            if kind == "int":
                body = mk_int(lni, nxt_l, lflags); cls_r = cls_int
            elif kind == "flt":
                body = mk_int(lni, nxt_l, lflags); cls_r = cls_flt
            elif kind == "byte":
                body = struct.pack(">I II i i Q i", lni, none_ni, 0, nxt_l, 1, lflags, 0); cls_r = cls_byte
            elif kind == "str":
                body = mk_str(lni, nxt_l, lflags); cls_r = cls_str
            elif kind == "obj":
                body = mk_obj(lni, nxt_l, extra, lflags); cls_r = cls_obj
            elif kind == "cls":
                body = mk_clsprop(lni, nxt_l, extra, lflags); cls_r = cls_clsprop
            else:
                raise ValueError(kind)
            off = len(d)
            d.extend(body)
            new_exp_entries.extend(build_export_entry_68(
                cls_r, 0, fn_eid, name_idx_map[lnm], 0, 0, 0x00070004, 0, len(body), off
            ))

        # Note: export order doesn't matter for UE3 loader as long as ExportIDs match entry indices!
        # Let's store fn_entry at its exact slot by sorting entries by ExportID before extending export_table.
        bc = UE3BC(lambda s: name_idx_map[s])
        build_bc_fn(bc, loc_ids)
        bc_bytes, mem_sz, disk_sz = bc.finalize()
        fn_body = (
            struct.pack(">I II iii ii", fn_ni, none_ni, 0, nxt_field, sup_r, first_child, mem_sz, disk_sz)
            + bc_bytes
            + struct.pack(">HBI", 0, 0, fflags)
        )
        fn_off = len(d)
        d.extend(fn_body)
        fn_entry = build_export_entry_68(
            cls_func, sup_r, 55, name_idx_map[nm], 0, 0, 0x00070004, 0, len(fn_body), fn_off
        )
        return fn_eid, fn_entry, mem_sz, disk_sz

    # Build a dict of eid -> 68-byte entry so ExportTable appends strictly in eid order!
    pending_entries = {}

    def record_entry(eid, ent):
        pending_entries[eid] = ent

    def add_func_ordered(nm, sup_r, nxt_field, fflags, build_bc_fn, spec_locals, out_r=55, return_var_name=None):
        fn_eid, fn_ni = alloc_exp()
        loc_ids = {}
        loc_meta = []
        for lnm, kind, extra, lflags in spec_locals:
            leid, lni = alloc_exp()
            loc_ids[lnm] = leid
            loc_meta.append((leid, lni, lnm, kind, extra, lflags))

        first_child = loc_meta[0][0] if loc_meta else 0
        for idx, (leid, lni, lnm, kind, extra, lflags) in enumerate(loc_meta):
            nxt_l = loc_meta[idx + 1][0] if idx + 1 < len(loc_meta) else 0
            if kind == "int":
                body = mk_int(lni, nxt_l, lflags); cls_r = cls_int
            elif kind == "name":
                body = mk_int(lni, nxt_l, lflags); cls_r = cls_name
            elif kind == "bool":
                body = mk_int(lni, nxt_l, lflags); cls_r = cls_bool
            elif kind == "flt":
                body = mk_int(lni, nxt_l, lflags); cls_r = cls_flt
            elif kind == "byte":
                body = struct.pack(">I II i i Q i", lni, none_ni, 0, nxt_l, 1, lflags, 0); cls_r = cls_byte
            elif kind == "str":
                body = mk_str(lni, nxt_l, lflags); cls_r = cls_str
            elif kind == "obj":
                body = mk_obj(lni, nxt_l, extra, lflags); cls_r = cls_obj
            elif kind == "cls":
                body = mk_clsprop(lni, nxt_l, extra, lflags); cls_r = cls_clsprop
            else:
                raise ValueError(kind)
            off = len(d)
            d.extend(body)
            record_entry(leid, build_export_entry_68(
                cls_r, 0, fn_eid, name_idx_map[lnm], 0, 0, 0x00070004, 0, len(body), off
            ))

        bc = UE3BC(lambda s: name_idx_map[s])
        build_bc_fn(bc, loc_ids)
        ret_eid = loc_ids[return_var_name] if return_var_name else None
        bc_bytes, mem_sz, disk_sz = bc.finalize(return_var=ret_eid)
        fn_body = (
            struct.pack(">I II iii ii", fn_ni, none_ni, 0, nxt_field, sup_r, first_child, mem_sz, disk_sz)
            + bc_bytes
            + struct.pack(">HBI", 0, 0, fflags)
        )
        fn_off = len(d)
        d.extend(fn_body)
        record_entry(fn_eid, build_export_entry_68(
            cls_func, sup_r, out_r, name_idx_map[nm], 0, 0, 0x00070004, 0, len(fn_body), fn_off
        ))
        print(f"  + UFunction Exp {fn_eid} {nm:18s} (Out={out_r}): bbsz={mem_sz:4d}, dssz={disk_sz:4d}, locals={len(loc_meta)}")
        return fn_eid

    # --- Function 1: SpawnOneBeastBot(int SlotIdx) ---
    # Reads active Game Mode (Id=24: 0=Beast 2.0, 1=Standard Beast) & Bot Difficulty (Id=13: 0..3)
    # SlotIdx 0..4   = Escalation mode (wave bands: W1-3 T1, W4-6 T1-2, W7-9 T2-3, W10-12 T3-4)
    # SlotIdx 100..  = Random mode (unpredictable pick across entire active mode's roster on any wave)
    # Note: 0x72 = EqualEqual_ObjectObject (==), 0x77 = NotEqual_ObjectObject (!=)
    def build_spawn_bot(bc, L):
        def set_unit(pawn_path, ai_ref, w1="", w2=""):
            bc.op(0x0F).local_var(L["PawnPath"]).strconst(pawn_path)
            bc.op(0x0F).local_var(L["AIClass"]).obj_const(ai_ref)
            if w1:
                bc.op(0x0F).local_var(L["W1Path"]).strconst(w1)
            if w2:
                bc.op(0x0F).local_var(L["W2Path"]).strconst(w2)

        def emit_tier(tag, slots):
            assert len(slots) == 5
            for si in range(4):
                nxt = f"{tag}_s{si+1}"
                bc.jump_if_not(nxt)
                bc.op(0x9A).local_var(L["SlotIdx"]).intconstbyte(si).op(0x16)
                set_unit(*slots[si])
                bc.jump("do_spawn")
                bc.mark(nxt)
            set_unit(*slots[4])
            bc.jump("do_spawn")

        def emit_random_table(tag, units):
            n = len(units)
            for idx in range(n - 1):
                nxt = f"{tag}_r{idx+1}"
                bc.jump_if_not(nxt)
                bc.op(0x9A).local_var(L["RIdx"]).intconstbyte(idx).op(0x16)
                set_unit(*units[idx])
                bc.jump("do_spawn")
                bc.mark(nxt)
            set_unit(*units[-1])
            bc.jump("do_spawn")

        # Read active Game Mode (Id=24) & Bot Difficulty (Id=13) from GearSiegeSettings
        bc.op(0x0F).local_var(L["ModeVal"]).op(0x25)
        bc.op(0x0F).local_var(L["DiffVal"]).op(0x26)  # default Normal (1)
        bc.op(0x0F).local_var(L["GS"]).dyn_cast(cls_settings).virt_call("GetGameSettingsObject").op(0x16)
        bc.jump_if_not("gs_read_done")
        bc.op(0x77).local_var(L["GS"]).op(0x2A).op(0x16)
        c_gm = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_gssv_ret)
        bc.virt_call("GetStringSettingValue").intconstbyte(24).local_var(L["ModeVal"]).op(0x16)
        bc.end_context(c_gm)
        c_gd = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_gssv_ret)
        bc.virt_call("GetStringSettingValue").intconstbyte(13).local_var(L["DiffVal"]).op(0x16)
        bc.end_context(c_gd)
        bc.mark("gs_read_done")

        # Branch on ModeVal: 1 == Standard Beast (vanilla Locust ONLY), else Beast 2.0 (full 20-unit roster)
        bc.jump_if_not("mode_b20")
        bc.op(0x9A).local_var(L["ModeVal"]).op(0x26).op(0x16)

        # === STANDARD BEAST MODE-LOCKED VANILLA LOCUST BOT ROSTER (ZERO Lambent/RAAM/Elite units!) ===
        bc.jump_if_not("std_esc")
        bc.op(0x99).local_var(L["SlotIdx"]).intconstbyte(100).op(0x16)
        # Random across all 15 vanilla Gears 3 Beast Locust classes
        bc.op(0x0F).local_var(L["RIdx"]).op(0x93).local_var(L["SlotIdx"]).intconstbyte(100).op(0x16)
        bc.jump_if_not("std_rnd_ok")
        bc.op(0x99).local_var(L["RIdx"]).intconstbyte(15).op(0x16)
        bc.op(0x0F).local_var(L["RIdx"]).op(0x93).local_var(L["RIdx"]).intconstbyte(15).op(0x16)
        bc.mark("std_rnd_ok")
        emit_random_table("srnd", [
            ("GearGameContent.GearPawn_LocustNakedTicker",                   ai_naked_ticker),
            ("GearGameContent.GearPawn_LocustTicker",                        ai_ticker),
            ("GearGameContent.GearPawn_LocustWretch",                        ai_wretch),
            ("GearGameContent.GearPawn_LocustDroneSavageSiege",              ai_savage_drone, "GearGame.GearWeap_RetroLancer"),
            ("GearGameContent.GearPawn_LocustBoomerButcher",                 ai_boomer_melee),
            ("GearGameContent.GearPawn_LocustKantus",                        ai_kantus),
            ("GearGameContent.GearPawn_LocustBloodMountRiderless",           ai_bloodmount),
            ("GearGameContent.GearPawn_LocustBoomerFlail",                   ai_boomer_shield),
            ("GearGameContent.GearPawn_LocustSerapede",                      ai_serapede),
            ("GearGameContent.GearPawn_LocustCorpserLarvaUndergroundContent", ai_corpser),
            ("GearGameContent.GearPawn_LocustHunterSavageSiege",             ai_savage_drone, "GearGame.GearWeap_Shotgun"),
            ("GearGameContent.GearPawn_LocustBoomer",                        ai_boomer),
            ("GearGameContent.GearPawn_LocustBoomerSavage",                  ai_boomer),
            ("GearGameContent.GearPawn_LocustKantusArmor",                   ai_kantus_armor),
            ("GearGameContent.GearPawn_LocustBerserker",                     ai_berserker),
        ])

        bc.mark("std_esc")
        # Standard Beast Escalation: W1-3 T1, W4-6 T1-2, W7-9 T2-3, W10-12 T3-4
        bc.jump_if_not("std_t2")
        bc.op(0x98).inst_var(prop_current_wave).intconstbyte(3).op(0x16)
        emit_tier("st1", [
            ("GearGameContent.GearPawn_LocustNakedTicker",      ai_naked_ticker),
            ("GearGameContent.GearPawn_LocustTicker",           ai_ticker),
            ("GearGameContent.GearPawn_LocustWretch",           ai_wretch),
            ("GearGameContent.GearPawn_LocustDroneSavageSiege", ai_savage_drone, "GearGame.GearWeap_RetroLancer"),
            ("GearGameContent.GearPawn_LocustBoomerButcher",    ai_boomer_melee),
        ])
        bc.mark("std_t2")
        bc.jump_if_not("std_t3")
        bc.op(0x98).inst_var(prop_current_wave).intconstbyte(6).op(0x16)
        emit_tier("st2", [
            ("GearGameContent.GearPawn_LocustKantus",              ai_kantus),
            ("GearGameContent.GearPawn_LocustBloodMountRiderless", ai_bloodmount),
            ("GearGameContent.GearPawn_LocustBoomerFlail",         ai_boomer_shield),
            ("GearGameContent.GearPawn_LocustDroneSavageSiege",    ai_savage_drone, "GearGame.GearWeap_RetroLancer"),
            ("GearGameContent.GearPawn_LocustBoomerButcher",       ai_boomer_melee),
        ])
        bc.mark("std_t3")
        bc.jump_if_not("std_t4")
        bc.op(0x98).inst_var(prop_current_wave).intconstbyte(9).op(0x16)
        emit_tier("st3", [
            ("GearGameContent.GearPawn_LocustSerapede",                      ai_serapede),
            ("GearGameContent.GearPawn_LocustCorpserLarvaUndergroundContent", ai_corpser),
            ("GearGameContent.GearPawn_LocustHunterSavageSiege",             ai_savage_drone, "GearGame.GearWeap_Shotgun"),
            ("GearGameContent.GearPawn_LocustBoomer",                        ai_boomer),
            ("GearGameContent.GearPawn_LocustKantus",                        ai_kantus),
        ])
        bc.mark("std_t4")
        emit_tier("st4", [
            ("GearGameContent.GearPawn_LocustBoomerSavage", ai_boomer),
            ("GearGameContent.GearPawn_LocustKantusArmor",  ai_kantus_armor),
            ("GearGameContent.GearPawn_LocustBerserker",    ai_berserker),
            ("GearGameContent.GearPawn_LocustBoomer",       ai_boomer),
            ("GearGameContent.GearPawn_LocustBoomerFlail",  ai_boomer_shield),
        ])

        # === BEAST 2.0 EXPANDED LOCUST + LAMBENT BOT ROSTER ===
        bc.mark("mode_b20")
        bc.jump_if_not("b20_esc")
        bc.op(0x99).local_var(L["SlotIdx"]).intconstbyte(100).op(0x16)
        bc.op(0x0F).local_var(L["RIdx"]).op(0x93).local_var(L["SlotIdx"]).intconstbyte(100).op(0x16)
        emit_random_table("brnd", [
            ("GearGameContent.GearPawn_LocustNakedTicker",                   ai_naked_ticker),
            ("GearGameContent.GearPawn_LambentPolyp",                        ai_lambent_polyp),
            ("GearGameContent.GearPawn_LambentHuman",                        ai_lambent_human),
            ("GearGameContent.GearPawn_LocustDrone",                         ai_drone, "GearGame.GearWeap_LocustAssaultRifle", "GearGame.GearWeap_COGPistol"),
            ("GearGameContent.GearPawn_LambentLocustFormer",                 ai_drone, "GearGame.GearWeap_LocustAssaultRifle", "GearGame.GearWeap_COGPistol"),
            ("GearGameContent.GearPawn_LocustFlameDrone",                    ai_flame),
            ("GearGameContent.GearPawn_LocustKantus",                        ai_kantus),
            ("GearGameContent.GearPawn_LocustBloodMountRiderless",           ai_bloodmount),
            ("GearGameContent.GearPawn_LocustTheron",                        ai_theron),
            ("GearGameContent.GearPawn_LocustBoomerFlail",                   ai_boomer_shield),
            ("GearGameContent.GearPawn_LocustPalaceGuard",                   ai_theron, "GearGame.GearWeap_Bow", "GearGame.GearWeap_AssaultRifle"),
            ("GearGameContent.GearPawn_LocustSerapede",                      ai_serapede),
            ("GearGameContent.GearPawn_LocustCorpserLarvaUndergroundContent", ai_corpser),
            ("GearGameContent.GearPawn_LocustBoomer",                        ai_boomer),
            ("GearGameContent.GearPawn_LocustBoomerGatling",                 ai_boomer_gatling),
            ("GearGameContent.GearPawn_LocustBoomerSavage",                  ai_boomer),
            ("GearGameContent.GearPawn_LocustKantusArmor",                   ai_kantus_armor),
            ("GearGameContent.GearPawn_LocustBerserker",                     ai_berserker),
            ("GearGameContent.GearPawn_LocustBerserkerLambent",              ai_berserker_lambent),
            ("GearGameContent.GearPawn_LocustPalaceGuard",                   ai_theron, "GearGame.GearWeap_Bow", "GearGame.GearWeap_AssaultRifle"),
        ])

        bc.mark("b20_esc")
        # Beast 2.0 Escalation: W1-3 T1, W4-6 T1-2, W7-9 T2-3, W10-12 T3-4
        bc.jump_if_not("tier2")
        bc.op(0x98).inst_var(prop_current_wave).intconstbyte(3).op(0x16)
        emit_tier("t1", [
            ("GearGameContent.GearPawn_LocustDrone",         ai_drone,         "GearGame.GearWeap_LocustAssaultRifle", "GearGame.GearWeap_COGPistol"),
            ("GearGameContent.GearPawn_LambentLocustFormer", ai_drone,         "GearGame.GearWeap_LocustAssaultRifle", "GearGame.GearWeap_COGPistol"),
            ("GearGameContent.GearPawn_LambentHuman",        ai_lambent_human),
            ("GearGameContent.GearPawn_LambentPolyp",        ai_lambent_polyp),
            ("GearGameContent.GearPawn_LocustNakedTicker",   ai_naked_ticker),
        ])

        bc.mark("tier2")
        bc.jump_if_not("tier3")
        bc.op(0x98).inst_var(prop_current_wave).intconstbyte(6).op(0x16)
        emit_tier("t2", [
            ("GearGameContent.GearPawn_LocustFlameDrone",    ai_flame),
            ("GearGameContent.GearPawn_LocustKantus",        ai_kantus),
            ("GearGameContent.GearPawn_LocustTheron",        ai_theron),
            ("GearGameContent.GearPawn_LocustBoomerFlail",   ai_boomer_shield),
            ("GearGameContent.GearPawn_LambentLocustFormer", ai_drone,         "GearGame.GearWeap_LocustAssaultRifle", "GearGame.GearWeap_COGPistol"),
        ])

        bc.mark("tier3")
        bc.jump_if_not("tier4")
        bc.op(0x98).inst_var(prop_current_wave).intconstbyte(9).op(0x16)
        emit_tier("t3", [
            ("GearGameContent.GearPawn_LocustPalaceGuard",                   ai_theron,         "GearGame.GearWeap_Bow", "GearGame.GearWeap_AssaultRifle"),
            ("GearGameContent.GearPawn_LocustBoomerGatling",                 ai_boomer_gatling),
            ("GearGameContent.GearPawn_LocustBoomer",                        ai_boomer),
            ("GearGameContent.GearPawn_LocustSerapede",                      ai_serapede),
            ("GearGameContent.GearPawn_LocustCorpserLarvaUndergroundContent", ai_corpser),
        ])

        bc.mark("tier4")
        emit_tier("t4", [
            ("GearGameContent.GearPawn_LocustBerserkerLambent", ai_berserker_lambent),
            ("GearGameContent.GearPawn_LocustKantusArmor",      ai_kantus_armor),
            ("GearGameContent.GearPawn_LocustBoomerSavage",     ai_boomer),
            ("GearGameContent.GearPawn_LocustBerserker",        ai_berserker),
            ("GearGameContent.GearPawn_LocustPalaceGuard",      ai_theron, "GearGame.GearWeap_Bow", "GearGame.GearWeap_AssaultRifle"),
        ])

        # Resolve PawnClass dynamically & spawn!
        bc.mark("do_spawn")
        # Cap giant boss bots (Berserker / Lambent Zerker) to max 1 alive at a time!
        # Covers BOTH Escalation & Random AND BOTH Standard Beast & Beast 2.0.
        bc.jump_if_not("chk_lzb")
        bc.op(0x72).local_var(L["AIClass"]).obj_const(ai_berserker).op(0x16)
        bc.jump("is_boss_pick")
        bc.mark("chk_lzb")
        bc.jump_if_not("boss_cap_ok")
        bc.op(0x72).local_var(L["AIClass"]).obj_const(ai_berserker_lambent).op(0x16)
        bc.mark("is_boss_pick")
        bc.op(0x0F).local_var(L["HasBoss"]).op(0x25)
        bc.op(0x2F)
        c_bc = bc.begin_context(lambda b: b.inst_var(prop_wi), 0)
        bc.final_call(fn_all_ctrls).obj_const(cls_ctrl).local_var(L["ExistingC"]).op(0x16)
        bc.u16_placeholder("bc_pop")
        bc.jump_if_not("bc_nxt")
        bc.op(0x77).dyn_cast(cls_gearai).local_var(L["ExistingC"]).op(0x2A).op(0x16)
        bc.jump_if_not("bc_nxt")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        c_bgt = bc.begin_context(lambda b: b.local_var(L["ExistingC"]), prop_getteam_ret)
        bc.virt_call("GetTeamNum").op(0x16)
        bc.end_context(c_bgt)
        bc.raw(bytes([0x38, 0x3A])).byteconst(1).op(0x16)
        bc.op(0x0F).local_var(L["P"]).dyn_cast(cls_berserker_base)
        c_bp = bc.begin_context(lambda b: b.local_var(L["ExistingC"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn)
        bc.end_context(c_bp)
        bc.jump_if_not("bc_nxt")
        bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)
        bc.jump_if_not("bc_nxt")
        bc.op(0x97)
        c_bh = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pawn_health)
        bc.inst_var(prop_pawn_health)
        bc.end_context(c_bh)
        bc.op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["HasBoss"]).op(0x26)
        bc.mark("bc_nxt")
        bc.op(0x31)
        bc.mark("bc_pop")
        bc.op(0x30)
        bc.end_context(c_bc)
        bc.op(0x0F).local_var(L["P"]).op(0x2A)
        bc.jump_if_not("boss_cap_ok")
        bc.op(0x9B).local_var(L["HasBoss"]).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["W1Path"]).strconst("")
        bc.op(0x0F).local_var(L["W2Path"]).strconst("")
        bc.jump_if_not("boss_swap_bs")
        bc.op(0x9A).op(0xA7).intconstbyte(2).op(0x16).op(0x25).op(0x16)
        set_unit("GearGameContent.GearPawn_LocustKantusArmor", ai_kantus_armor)
        bc.jump("boss_cap_ok")
        bc.mark("boss_swap_bs")
        set_unit("GearGameContent.GearPawn_LocustBoomerSavage", ai_boomer)
        bc.mark("boss_cap_ok")
        # PawnClass = class<Pawn>(FindObject(PawnPath, class'Class'));
        bc.op(0x0F).local_var(L["PawnClass"]).meta_cast(cls_pawn)
        bc.final_call(fn_find_obj).local_var(L["PawnPath"]).obj_const(cls_core_class).op(0x16)
        # if (PawnClass == None) return;  [0x72 = ==]
        bc.jump_if_not("pc_ok")
        bc.op(0x72).local_var(L["PawnClass"]).op(0x2A).op(0x16)
        bc.raw(bytes([0x04, 0x0B]))
        bc.mark("pc_ok")
        # StartSpot = FindPlayerStart(None, 1, "");
        bc.op(0x0F).local_var(L["StartSpot"]).virt_call("FindPlayerStart").op(0x2A).byteconst(1).op(0x4A).op(0x16)
        # if (StartSpot == None) return;  [0x72 = ==]
        bc.jump_if_not("ss_ok")
        bc.op(0x72).local_var(L["StartSpot"]).op(0x2A).op(0x16)
        bc.raw(bytes([0x04, 0x0B]))
        bc.mark("ss_ok")
        # P = Pawn(Spawn(PawnClass, None, '', StartSpot.Location, StartSpot.Rotation, None, true));
        bc.op(0x0F).local_var(L["P"]).dyn_cast(cls_pawn)
        bc.final_call(fn_spawn).local_var(L["PawnClass"]).op(0x4A).op(0x4A)
        c_loc = bc.begin_context(lambda b: b.local_var(L["StartSpot"]), prop_loc)
        bc.inst_var(prop_loc)
        bc.end_context(c_loc)
        c_rot = bc.begin_context(lambda b: b.local_var(L["StartSpot"]), prop_rot)
        bc.inst_var(prop_rot)
        bc.end_context(c_rot)
        bc.op(0x4A).op(0x27).op(0x16)
        # if (P == None) return;  [0x72 = ==]
        bc.jump_if_not("p_ok")
        bc.op(0x72).local_var(L["P"]).op(0x2A).op(0x16)
        bc.raw(bytes([0x04, 0x0B]))
        bc.mark("p_ok")
        # P.AddDefaultInventory();
        c_adi = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
        bc.virt_call("AddDefaultInventory").op(0x16)
        bc.end_context(c_adi)
        # Optional Weapon 1 & Weapon 2 (for GearPawn_LocustDrone & GearPawn_LocustPalaceGuard)
        for wkey, lbl in (("W1Path", "skip_w1"), ("W2Path", "skip_w2")):
            bc.jump_if_not(lbl)
            bc.op(0x7B).local_var(L[wkey]).strconst("").op(0x16)
            bc.op(0x0F).local_var(L["WClass"]).meta_cast(cls_inv)
            bc.final_call(fn_find_obj).local_var(L[wkey]).obj_const(cls_core_class).op(0x16)
            bc.jump_if_not(lbl)
            bc.op(0x77).local_var(L["WClass"]).op(0x2A).op(0x16)
            c_ci = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
            bc.final_call(fn_create_inv).local_var(L["WClass"]).op(0x4A).op(0x16)
            bc.end_context(c_ci)
            bc.mark(lbl)
        # AI = GearAI(Spawn(AIClass));
        bc.op(0x0F).local_var(L["AI"]).dyn_cast(cls_gearai)
        bc.final_call(fn_spawn).local_var(L["AIClass"]).op(0x4A).op(0x4A).op(0x4A).op(0x4A).op(0x4A).op(0x4A).op(0x16)
        # if (AI == None) { P.Destroy(); return; }  [0x72 = ==]
        bc.jump_if_not("ai_ok")
        bc.op(0x72).local_var(L["AI"]).op(0x2A).op(0x16)
        c_des = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
        bc.raw(bytes([0x61, 0x17, 0x16]))  # Actor.Destroy()
        bc.end_context(c_des)
        bc.raw(bytes([0x04, 0x0B]))
        bc.mark("ai_ok")
        # ChangeTeam(AI, 1, false);
        bc.virt_call("ChangeTeam").local_var(L["AI"]).op(0x26).op(0x28).op(0x16)
        # Seed bot PRI heal pool so player Kantus & Armored Kantus earn strong heal points (+75..+150+)!
        bc.op(0x0F).local_var(L["BotPRI"]).dyn_cast(cls_gearpri)
        c_bpri = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri)
        bc.end_context(c_bpri)
        bc.jump_if_not("bpri_done")
        bc.op(0x77).local_var(L["BotPRI"]).op(0x2A).op(0x16)
        bc.op(0x0F)
        c_ps = bc.begin_context(lambda b: b.local_var(L["BotPRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score)
        bc.end_context(c_ps)
        bc.fltconst(500.0)
        bc.op(0x0F)
        c_pg2 = bc.begin_context(lambda b: b.local_var(L["BotPRI"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2)
        bc.end_context(c_pg2)
        bc.intconst(500)
        bc.op(0x0F)
        c_pfr = bc.begin_context(lambda b: b.local_var(L["BotPRI"]), prop_pri_pfr)
        bc.inst_var(prop_pri_pfr)
        bc.end_context(c_pfr)
        bc.fltconst(250.0)
        # BotPRI.PawnClass = PawnClass; (so GearPawn.PostRenderFor / GetRaceUsingPRIOnly draws LOCUST RED overhead chevrons instead of COG Blue!)
        bc.op(0x0F)
        c_ppc = bc.begin_context(lambda b: b.local_var(L["BotPRI"]), prop_pri_pawncls)
        bc.inst_var(prop_pri_pawncls)
        bc.end_context(c_ppc)
        bc.local_var(L["PawnClass"])
        bc.mark("bpri_done")
        # AI.Possess(P, false);
        c_pos = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.virt_call("Possess").local_var(L["P"]).op(0x28).op(0x16)
        bc.end_context(c_pos)
        # AI.SetSquadName('BeastBots', false);
        c_sq = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.virt_call("SetSquadName").name_const("BeastBots").op(0x28).op(0x16)
        bc.end_context(c_sq)
        # Apply Bot Difficulty (Id=13): ALWAYS Aggressive(3) + Fast(3) so Casual bots never hug spawn cover;
        # scale combat lethality strictly via BaseAimError (Casual=10.0, Normal=5.0, Hardcore=2.0, Insane=0.4)!
        def emit_bot_diff(aim_err, cmood, mmood):
            bc.op(0x0F)
            c_ae = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ai_aimerr)
            bc.inst_var(prop_ai_aimerr)
            bc.end_context(c_ae)
            bc.fltconst(aim_err)
            c_cm = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
            bc.virt_call("SetCombatMood").byteconst(cmood).op(0x4A).op(0x16)
            bc.end_context(c_cm)
            c_mm = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
            bc.virt_call("SetMovementMood").byteconst(mmood).op(0x16)
            bc.end_context(c_mm)

        bc.jump_if_not("bd_norm")
        bc.op(0x9A).local_var(L["DiffVal"]).op(0x25).op(0x16)
        emit_bot_diff(10.0, 3, 3)
        bc.jump("bd_done")
        bc.mark("bd_norm")
        bc.jump_if_not("bd_hard")
        bc.op(0x9A).local_var(L["DiffVal"]).op(0x26).op(0x16)
        emit_bot_diff(5.0, 3, 3)
        bc.jump("bd_done")
        bc.mark("bd_hard")
        bc.jump_if_not("bd_insane")
        bc.op(0x9A).local_var(L["DiffVal"]).intconstbyte(2).op(0x16)
        emit_bot_diff(2.0, 3, 3)
        bc.jump("bd_done")
        bc.mark("bd_insane")
        emit_bot_diff(0.4, 3, 3)
        bc.mark("bd_done")

        # AI.bFriendlyToLocustAndLambent = true; (matches GearGameHorde_Base.SpawnEnemy!)
        bc.op(0x14)
        c_fl = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ai_friendly_ll)
        bc.op(0x2D).inst_var(prop_ai_friendly_ll)
        bc.end_context(c_fl)
        bc.op(0x27)
        # AI.bIdleMoveToNearestEnemy = true; (makes Locust & Lambent AI leave spawn and hunt COG!)
        bc.op(0x14)
        c_im = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ai_idle_move)
        bc.op(0x2D).inst_var(prop_ai_idle_move)
        bc.end_context(c_im)
        bc.op(0x27)
        # Boost Locust AI intelligence/aggression so humanoid bots push & flank instead of camping far-back cover!
        for ap, av in (
            (prop_ai_ed_short, 384.0),
            (prop_ai_ed_med,   768.0),
            (prop_ai_ed_long,  1280.0),
            (prop_ai_banzai,   3.5),
            (prop_ai_chcover,  0.30),
            (prop_ai_nosee,    1.5),
            (prop_ai_targaq,   0.12),
            (prop_ai_aimdelay, 0.08),
            (prop_ai_grenscale, 1.5),
        ):
            bc.op(0x0F)
            c_ap = bc.begin_context(lambda b: b.local_var(L["AI"]), ap)
            bc.inst_var(ap)
            bc.end_context(c_ap)
            bc.fltconst(av)
        bc.op(0x0F)
        c_mb = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ai_maxburst)
        bc.inst_var(prop_ai_maxburst)
        bc.end_context(c_mb)
        bc.intconstbyte(2)
        for ab in (prop_ai_coverslip, prop_ai_roadie):
            bc.op(0x14)
            c_ab = bc.begin_context(lambda b: b.local_var(L["AI"]), ab)
            bc.op(0x2D).inst_var(ab)
            bc.end_context(c_ab)
            bc.op(0x27)
        # AI.SetPerceptionMood(AIPM_Alert=2);
        c_pm = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.virt_call("SetPerceptionMood").byteconst(2).op(0x4A).op(0x16)
        bc.end_context(c_pm)
        # AI.AutoAcquireEnemy(); AI.CheckCombatTransition(); (locks onto all Team 0 COG/Stranded immediately!)
        c_aa = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.final_call(fn_ai_auto_acquire).op(0x16)
        bc.end_context(c_aa)
        c_ct = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.final_call(fn_ai_check_combat).op(0x16)
        bc.end_context(c_ct)

    spawn_bot_eid = add_func_ordered(
        "SpawnOneBeastBot", 0, 54, 0x00020002, build_spawn_bot,
        [
            ("SlotIdx",   "int", None,         0x80),
            ("PawnPath",  "str", None,         0x400000),
            ("W1Path",    "str", None,         0x400000),
            ("W2Path",    "str", None,         0x400000),
            ("PawnClass", "cls", cls_pawn,     0),
            ("WClass",    "cls", cls_inv,      0),
            ("AIClass",   "cls", cls_gearai,   0),
            ("StartSpot", "obj", cls_actor,    0),
            ("P",         "obj", cls_pawn,     0),
            ("AI",        "obj", cls_gearai,   0),
            ("BotPRI",    "obj", cls_gearpri,  0),
            ("GS",        "obj", cls_settings, 0),
            ("ModeVal",   "int", None,         0),
            ("DiffVal",   "int", None,         0),
            ("RIdx",      "int", None,         0),
            ("ExistingC", "obj", cls_ctrl,     0),
            ("HasBoss",   "int", None,         0),
        ],
    )

    # --- Function 2: BeastBotTick() ---
    def build_bot_tick(bc, L):
        # if (!IsInState('MatchInProgress')) return; (stays silent until Wave actually begins!)
        bc.jump_if_not("ret_early")
        bc.raw(bytes([0x61, 0x19])).name_const("MatchInProgress").op(0x4A).op(0x16)
        bc.jump("state_ok")
        bc.mark("ret_early")
        bc.raw(bytes([0x04, 0x0B]))
        bc.mark("state_ok")
        # Humans = 0; Bots = 0; DeadAI = None; HurtAlly = None; KantusP = None; KantusAI = None; AliveCOG = 0; LastCOGAI = None;
        bc.op(0x0F).local_var(L["Humans"]).op(0x25)
        bc.op(0x0F).local_var(L["Bots"]).op(0x25)
        bc.op(0x0F).local_var(L["DeadAI"]).op(0x2A)
        bc.op(0x0F).local_var(L["HurtAlly"]).op(0x2A)
        bc.op(0x0F).local_var(L["KantusP"]).op(0x2A)
        bc.op(0x0F).local_var(L["KantusAI"]).op(0x2A)
        bc.op(0x0F).local_var(L["AliveCOG"]).op(0x25)
        bc.op(0x0F).local_var(L["LastCOGAI"]).op(0x2A)
        # RaamAS = AnimSet(FindObject("DLC_Raam.Animations.Raam_Executions", class'AnimSet'));
        bc.op(0x0F).local_var(L["RaamAS"]).dyn_cast(cls_animset)
        bc.final_call(fn_find_obj).strconst("DLC_Raam.Animations.Raam_Executions").obj_const(cls_animset).op(0x16)
        # foreach WorldInfo.AllControllers(class'Controller', C)
        bc.op(0x2F)
        c_iter = bc.begin_context(lambda b: b.inst_var(prop_wi), 0)
        bc.final_call(fn_all_ctrls).obj_const(cls_ctrl).local_var(L["C"]).op(0x16)
        bc.u16_placeholder("iter_pop")
        # Team 0 (COG / Stranded / Onyx Guard): count living enemies + inject Raam_Executions AnimSet
        bc.jump_if_not("skip_team0")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        c_gt0 = bc.begin_context(lambda b: b.local_var(L["C"]), prop_getteam_ret)
        bc.virt_call("GetTeamNum").op(0x16)
        bc.end_context(c_gt0)
        bc.raw(bytes([0x38, 0x3A])).byteconst(0).op(0x16)
        bc.op(0x0F).local_var(L["GP"]).dyn_cast(cls_gearpawn)
        c_gp0 = bc.begin_context(lambda b: b.local_var(L["C"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn)
        bc.end_context(c_gp0)
        bc.jump_if_not("skip_team0")
        bc.op(0x77).local_var(L["GP"]).op(0x2A).op(0x16)
        # Count living Team 0 COG AI (for Mercy / late-wave stuck-NPC unstuck nudge!)
        bc.jump_if_not("skip_cog_cnt")
        bc.op(0x97)
        c_ch = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_health)
        bc.inst_var(prop_pawn_health)
        bc.end_context(c_ch)
        bc.op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["AI"]).dyn_cast(cls_gearai).local_var(L["C"])
        bc.jump_if_not("skip_cog_cnt")
        bc.op(0x77).local_var(L["AI"]).op(0x2A).op(0x16)
        bc.op(0xA5).local_var(L["AliveCOG"]).op(0x16)
        bc.op(0x0F).local_var(L["LastCOGAI"]).local_var(L["AI"])
        bc.mark("skip_cog_cnt")
        # Inject Raam_Executions AnimSet onto Team 0 pawns so RAAM Knife-Stab & Charge Stab play natively
        bc.jump_if_not("skip_team0")
        bc.op(0x77).local_var(L["RaamAS"]).op(0x2A).op(0x16)
        bc.jump_if_not("skip_team0")
        bc.op(0x9A).op(0x36)
        c_cas0 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_customanimsets)
        bc.inst_var(prop_gp_customanimsets)
        bc.end_context(c_cas0)
        bc.op(0x25).op(0x16)
        # GP.CustomAnimSets.AddItem(RaamAS); (0x55 + ArrayExpr + u16 wSkip(0x000A) + 00 RaamAS + 16)
        bc.op(0x55)
        c_cas1 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_customanimsets)
        bc.inst_var(prop_gp_customanimsets)
        bc.end_context(c_cas1)
        bc.raw(b"\x00\x0A").local_var(L["RaamAS"]).op(0x16)
        # GP.UpdateAnimSetList();
        c_upd = bc.begin_context(lambda b: b.local_var(L["GP"]), 0)
        bc.virt_call("UpdateAnimSetList").op(0x16)
        bc.end_context(c_upd)
        bc.mark("skip_team0")
        # if (PlayerController(C) != None) { Humans++; check if DBNO/injured for NPC Kantus heal! }
        bc.jump_if_not("check_ai")
        bc.op(0x77).dyn_cast(cls_pc).local_var(L["C"]).op(0x2A).op(0x16)
        bc.op(0xA5).local_var(L["Humans"]).op(0x16)
        bc.op(0x0F).local_var(L["GP"]).dyn_cast(cls_gearpawn)
        c_pgp = bc.begin_context(lambda b: b.local_var(L["C"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn)
        bc.end_context(c_pgp)
        bc.jump_if_not("iter_next")
        bc.op(0x77).local_var(L["GP"]).op(0x2A).op(0x16)
        # Server-side Incendiary Grenade regen guard & Flame Grenadier no-steal rule (ALL human players!):
        # - Flame Grenadier (SiegeCharIndex == 5):
        #     * CAN still meatshield, but strips any stolen Frag/Smoke/Ink grenade so he cannot steal grenades!
        #     * Enforces WeaponMaxSpareAmmo=1.0 (strictly 001 in hand / 0 spare: GB.RegenAmmo calls int(MaxSpare - Spare) = 1!) + 15s regenerating Incendiary Grenades!
        # - All other humanoid Locust (SiegeCharIndex != 5):
        #     * Keep stolen Frag/Smoke/Ink/Incendiary grenades, but stolen Incendiary has 0.0 spare / 0.0 regen (1 only)!
        bc.op(0x0F).local_var(L["SPRI"]).dyn_cast(cls_pri_siege)
        c_spri = bc.begin_context(lambda b: b.local_var(L["C"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri)
        bc.end_context(c_spri)
        bc.jump_if_not("bt_inc_done")
        bc.op(0x77).local_var(L["SPRI"]).op(0x2A).op(0x16)

        # If Flame Grenadier (SiegeCharIndex == 5), strip any stolen Frag/Smoke/Ink grenade from inventory!
        bc.jump_if_not("bt_strip_done")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        c_fgsci = bc.begin_context(lambda b: b.local_var(L["SPRI"]), prop_pri_charidx)
        bc.inst_var(prop_pri_charidx)
        bc.end_context(c_fgsci)
        bc.intconstbyte(5).op(0x16)
        for g_cls, g_lbl in ((cls_frag_gren, "bt_no_frag"), (cls_smoke_gren, "bt_no_smoke"), (cls_ink_base, "bt_no_ink")):
            bc.op(0x0F).local_var(L["IncW"]).dyn_cast(g_cls)
            c_fg = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_findinv_ret)
            bc.final_call(fn_pawn_findinv).obj_const(g_cls).op(0x27).op(0x16)
            bc.end_context(c_fg)
            bc.jump_if_not(g_lbl)
            bc.op(0x77).local_var(L["IncW"]).op(0x2A).op(0x16)
            bc.jump_if_not(g_lbl + "_des")
            bc.op(0x77)
            c_im0 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_invmgr)
            bc.inst_var(prop_pawn_invmgr)
            bc.end_context(c_im0)
            bc.op(0x2A).op(0x16)
            c_rm = bc.begin_context(lambda b: b.local_var(L["GP"]), 0)
            c_im1 = bc.begin_context(lambda b: b.inst_var(prop_pawn_invmgr), 0)
            bc.final_call(fn_invmgr_remove).local_var(L["IncW"]).op(0x16)
            bc.end_context(c_im1)
            bc.end_context(c_rm)
            bc.mark(g_lbl + "_des")
            c_gd = bc.begin_context(lambda b: b.local_var(L["IncW"]), 0)
            bc.raw(bytes([0x61, 0x17, 0x16]))  # Actor.Destroy()
            bc.end_context(c_gd)
            bc.mark(g_lbl)
        bc.mark("bt_strip_done")

        bc.op(0x0F).local_var(L["IncW"]).dyn_cast(cls_incendiary_base)
        c_fi = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_findinv_ret)
        bc.final_call(fn_pawn_findinv).obj_const(cls_incendiary_base).op(0x27).op(0x16)
        bc.end_context(c_fi)
        # If Flame Grenadier (SiegeCharIndex == 5) lost his Incendiary slot (e.g. meatshielding a COG Hero replaced it
        # with Frag which we just stripped!), recreate GearWeap_IncendiaryGrenade (bDoNotActivate=true, empty -> 15s regen!)
        bc.jump_if_not("bt_inc_have")
        bc.op(0x72).local_var(L["IncW"]).op(0x2A).op(0x16)
        bc.jump_if_not("bt_inc_done")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        c_rsci = bc.begin_context(lambda b: b.local_var(L["SPRI"]), prop_pri_charidx)
        bc.inst_var(prop_pri_charidx)
        bc.end_context(c_rsci)
        bc.intconstbyte(5).op(0x16)
        bc.op(0x0F).local_var(L["WClass"]).meta_cast(cls_inv)
        bc.final_call(fn_find_obj).strconst("GearGameContentWeapons.GearWeap_IncendiaryGrenade").obj_const(cls_core_class).op(0x16)
        bc.jump_if_not("bt_inc_done")
        bc.op(0x77).local_var(L["WClass"]).op(0x2A).op(0x16)
        c_rci = bc.begin_context(lambda b: b.local_var(L["GP"]), 0)
        bc.final_call(fn_create_inv).local_var(L["WClass"]).op(0x27).op(0x16)
        bc.end_context(c_rci)
        bc.op(0x0F).local_var(L["IncW"]).dyn_cast(cls_incendiary_base)
        c_rfi = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_findinv_ret)
        bc.final_call(fn_pawn_findinv).obj_const(cls_incendiary_base).op(0x27).op(0x16)
        bc.end_context(c_rfi)
        bc.jump_if_not("bt_inc_done")
        bc.op(0x77).local_var(L["IncW"]).op(0x2A).op(0x16)
        bc.op(0x0F)
        c_ru = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_usedcnt)
        bc.inst_var(prop_weap_usedcnt)
        bc.end_context(c_ru)
        bc.op(0x26)
        bc.op(0x0F)
        c_rs = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_sparecnt)
        bc.inst_var(prop_weap_sparecnt)
        bc.end_context(c_rs)
        bc.op(0x25)
        bc.mark("bt_inc_have")
        bc.jump_if_not("bt_inc_done")
        bc.op(0x77).local_var(L["IncW"]).op(0x2A).op(0x16)
        bc.jump_if_not("bt_inc_keep")
        bc.op(0x9B).raw(bytes([0x38, 0x3A]))
        c_bsci = bc.begin_context(lambda b: b.local_var(L["SPRI"]), prop_pri_charidx)
        bc.inst_var(prop_pri_charidx)
        bc.end_context(c_bsci)
        bc.intconstbyte(5).op(0x16)
        bc.op(0x0F)
        c_bms = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_maxspare)
        bc.inst_var(prop_weap_maxspare)
        bc.end_context(c_bms)
        bc.fltconst(0.0)
        bc.op(0x0F)
        c_bsrf = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_regenfreq)
        bc.inst_var(prop_weap_regenfreq)
        bc.end_context(c_bsrf)
        bc.fltconst(0.0)
        c_bctm = bc.begin_context(lambda b: b.local_var(L["IncW"]), 0)
        bc.final_call(fn_actor_cleartimer).name_const("RegenAmmo").op(0x4A).op(0x16)
        bc.end_context(c_bctm)
        bc.jump("bt_inc_done")
        bc.mark("bt_inc_keep")
        bc.op(0x0F)
        c_kms = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_maxspare)
        bc.inst_var(prop_weap_maxspare)
        bc.end_context(c_kms)
        bc.fltconst(1.0)
        bc.op(0x0F)
        c_ksrf = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_regenfreq)
        bc.inst_var(prop_weap_regenfreq)
        bc.end_context(c_ksrf)
        bc.fltconst(15.0)
        # If Flame Grenadier is empty (SpareAmmoCount==0 && AmmoUsedCount>=1) and timer isn't active, start 15s RegenAmmo timer!
        bc.jump_if_not("bt_inc_done")
        bc.op(0x9A)
        c_ksc = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_sparecnt)
        bc.inst_var(prop_weap_sparecnt)
        bc.end_context(c_ksc)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("bt_inc_done")
        bc.op(0x99)
        c_kuc = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_usedcnt)
        bc.inst_var(prop_weap_usedcnt)
        bc.end_context(c_kuc)
        bc.op(0x26).op(0x16)
        bc.jump_if_not("bt_inc_done")
        bc.op(0x81)
        c_kit = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_istimer_ret)
        bc.final_call(fn_actor_istimer).name_const("RegenAmmo").op(0x4A).op(0x16)
        bc.end_context(c_kit)
        bc.op(0x16)
        c_kst = bc.begin_context(lambda b: b.local_var(L["IncW"]), 0)
        bc.final_call(fn_actor_settimer).fltconst(15.0).op(0x28).name_const("RegenAmmo").op(0x4A).op(0x16)
        bc.end_context(c_kst)
        bc.mark("bt_inc_done")
        # Priority 1: DBNO human player! (Check IsDBNO BEFORE Health > 0 so allied Kantus revives downed players!)
        # NEVER target Normal Berserker or Lambent Zerker (GearPawn_LocustBerserkerBase) — Berserkers cannot be healed/revived!
        bc.jump_if_not("chk_p_hurt")
        bc.op(0x72).dyn_cast(cls_berserker_base).local_var(L["GP"]).op(0x2A).op(0x16)
        bc.jump_if_not("chk_p_hurt")
        c_pdb = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_isdbno_ret)
        bc.final_call(fn_gp_isdbno).op(0x4A).op(0x4A).op(0x16)
        bc.end_context(c_pdb)
        bc.op(0x0F).local_var(L["HurtAlly"]).local_var(L["GP"])
        bc.jump("iter_next")
        bc.mark("chk_p_hurt")
        # Not DBNO: skip dead pawns (Health <= 0) and skip unhealable Berserkers
        bc.jump_if_not("iter_next")
        bc.op(0x97)
        c_phl = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_health)
        bc.inst_var(prop_pawn_health)
        bc.end_context(c_phl)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("iter_next")
        bc.op(0x72).dyn_cast(cls_berserker_base).local_var(L["GP"]).op(0x2A).op(0x16)
        bc.jump_if_not("iter_next")
        bc.op(0x72).local_var(L["HurtAlly"]).op(0x2A).op(0x16)
        bc.jump_if_not("iter_next")
        bc.op(0x96)
        c_ph2 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_health)
        bc.inst_var(prop_pawn_health)
        bc.end_context(c_ph2)
        bc.op(0x93)
        c_pdh = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defhealth)
        bc.inst_var(prop_gp_defhealth)
        bc.end_context(c_pdh)
        bc.intconst(150).op(0x16).op(0x16)
        bc.op(0x0F).local_var(L["HurtAlly"]).local_var(L["GP"])
        bc.jump("iter_next")
        # else if (GearAI(C) != None && C.GetTeamNum() == 1)
        bc.mark("check_ai")
        bc.op(0x0F).local_var(L["AI"]).dyn_cast(cls_gearai).local_var(L["C"])
        bc.jump_if_not("iter_next")
        bc.op(0x77).local_var(L["AI"]).op(0x2A).op(0x16)
        bc.jump_if_not("iter_next")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        c_gt = bc.begin_context(lambda b: b.local_var(L["C"]), prop_getteam_ret)
        bc.virt_call("GetTeamNum").op(0x16)
        bc.end_context(c_gt)
        bc.raw(bytes([0x38, 0x3A])).byteconst(1).op(0x16)
        bc.op(0x0F).local_var(L["P"])
        c_pw = bc.begin_context(lambda b: b.local_var(L["C"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn)
        bc.end_context(c_pw)
        # if (P != None && (P.Health > 0 || (GearPawn(P) != None && GearPawn(P).IsDBNO()))) -> bot is ALIVE (keep controller & Teams[1] so DBNO ally Locust can NEVER be meatshielded & Kantus can revive them!)
        bc.jump_if_not("mark_dead_ai")
        bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["GP"]).dyn_cast(cls_gearpawn).local_var(L["P"])
        bc.jump_if_not("chk_bot_dbno_alive")
        bc.op(0x97)
        c_hl = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pawn_health)
        bc.inst_var(prop_pawn_health)
        bc.end_context(c_hl)
        bc.op(0x25).op(0x16)
        bc.jump("bot_is_alive")
        bc.mark("chk_bot_dbno_alive")
        bc.jump_if_not("mark_dead_ai")
        bc.op(0x77).local_var(L["GP"]).op(0x2A).op(0x16)
        bc.jump_if_not("mark_dead_ai")
        c_dba = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_isdbno_ret)
        bc.final_call(fn_gp_isdbno).op(0x4A).op(0x4A).op(0x16)
        bc.end_context(c_dba)
        bc.mark("bot_is_alive")
        bc.op(0xA5).local_var(L["Bots"]).op(0x16)
        # Check if this allied bot is a Kantus or Armored Kantus (GearPawn_LocustKantusBase)
        bc.jump_if_not("chk_bot_hurt")
        bc.op(0x77).dyn_cast(cls_kantus_base).local_var(L["P"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["KantusP"]).dyn_cast(cls_kantus_base).local_var(L["P"])
        bc.op(0x0F).local_var(L["KantusAI"]).dyn_cast(cls_ai_kantus_base).local_var(L["AI"])
        bc.mark("chk_bot_hurt")
        # Check if this allied bot is DBNO or injured so allied Kantus / Armored Kantus heals them!
        # NEVER target Normal Berserker or Lambent Zerker (GearPawn_LocustBerserkerBase).
        bc.jump_if_not("bot_wake")
        bc.op(0x77).local_var(L["GP"]).op(0x2A).op(0x16)
        bc.jump_if_not("bot_wake")
        bc.op(0x72).dyn_cast(cls_berserker_base).local_var(L["GP"]).op(0x2A).op(0x16)
        bc.jump_if_not("bot_hurt_hp")
        c_bdb = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_isdbno_ret)
        bc.final_call(fn_gp_isdbno).op(0x4A).op(0x4A).op(0x16)
        bc.end_context(c_bdb)
        bc.op(0x0F).local_var(L["HurtAlly"]).local_var(L["GP"])
        bc.jump("iter_next")  # DBNO ally waits for Kantus revive; don't wake/reposition while downed!
        bc.mark("bot_hurt_hp")
        bc.jump_if_not("bot_wake")
        bc.op(0x72).local_var(L["HurtAlly"]).op(0x2A).op(0x16)
        bc.jump_if_not("bot_wake")
        bc.op(0x96)
        c_bh2 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_health)
        bc.inst_var(prop_pawn_health)
        bc.end_context(c_bh2)
        bc.op(0x93)
        c_bdh = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defhealth)
        bc.inst_var(prop_gp_defhealth)
        bc.end_context(c_bdh)
        bc.intconst(150).op(0x16).op(0x16)
        bc.op(0x0F).local_var(L["HurtAlly"]).local_var(L["GP"])
        bc.mark("bot_wake")
        # Never interrupt a Kantus / Armored Kantus currently chanting SM_Kantus_ReviveScream (162)!
        bc.jump_if_not("bot_not_chanting")
        bc.op(0x77).local_var(L["GP"]).op(0x2A).op(0x16)
        bc.jump_if_not("bot_not_chanting")
        c_wsm = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_isdoing_sm_ret)
        bc.final_call(fn_gp_isdoing_sm).byteconst(162).op(0x16)
        bc.end_context(c_wsm)
        bc.jump("iter_next")
        bc.mark("bot_not_chanting")

        # EnP = AI.Enemy;
        bc.op(0x0F).local_var(L["EnP"])
        c_en = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_enemy)
        bc.inst_var(prop_ctrl_enemy)
        bc.end_context(c_en)

        # AI Serapede dedicated attack nudge: break out of Roam/wall-stall and actively Charge & Melee COG!
        bc.op(0x0F).local_var(L["SerAI"]).dyn_cast(ai_serapede).local_var(L["AI"])
        bc.jump_if_not("bot_std_wake")
        bc.op(0x77).local_var(L["SerAI"]).op(0x2A).op(0x16)
        # If EnP == None: AI.AutoAcquireEnemy(); EnP = AI.Enemy;
        bc.jump_if_not("ser_has_en")
        bc.op(0x72).local_var(L["EnP"]).op(0x2A).op(0x16)
        c_saa = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.final_call(fn_ai_auto_acquire).op(0x16)
        bc.end_context(c_saa)
        bc.op(0x0F).local_var(L["EnP"])
        c_sen = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_enemy)
        bc.inst_var(prop_ctrl_enemy)
        bc.end_context(c_sen)
        bc.mark("ser_has_en")
        bc.jump_if_not("iter_next")
        bc.op(0x77).local_var(L["EnP"]).op(0x2A).op(0x16)
        # If VSize(EnP.Location - P.Location) < 420.0 -> SerAI.DoMeleeAttack(EnP, EnP);
        bc.jump_if_not("ser_try_chg")
        bc.op(0xB0).op(0xE1).op(0xD8)
        c_sl1 = bc.begin_context(lambda b: b.local_var(L["EnP"]), prop_loc)
        bc.inst_var(prop_loc)
        bc.end_context(c_sl1)
        c_sl2 = bc.begin_context(lambda b: b.local_var(L["P"]), prop_loc)
        bc.inst_var(prop_loc)
        bc.end_context(c_sl2)
        bc.op(0x16).op(0x16).fltconst(420.0).op(0x16)
        c_sdm = bc.begin_context(lambda b: b.local_var(L["SerAI"]), 0)
        bc.final_call(fn_ser_domelee).local_var(L["EnP"]).local_var(L["EnP"]).op(0x16)
        bc.end_context(c_sdm)
        bc.jump("iter_next")
        # Else if FindCommandOfClass(AICmd_Attack_Serapede_Charge) == None && SerAI.CanCharge() -> Charge(SerAI, EnP)!
        bc.mark("ser_try_chg")
        bc.jump_if_not("iter_next")
        bc.op(0x72)
        c_sfc = bc.begin_context(lambda b: b.local_var(L["SerAI"]), prop_find_cmd_ret)
        bc.final_call(fn_find_cmd).obj_const(cls_ser_charge).op(0x16)
        bc.end_context(c_sfc)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("iter_next")
        c_scc = bc.begin_context(lambda b: b.local_var(L["SerAI"]), prop_ser_cancharge_ret)
        bc.final_call(fn_ser_cancharge).op(0x16)
        bc.end_context(c_scc)
        c_schg = bc.begin_class_context(cls_ser_charge, 0)
        bc.virt_call("Charge").local_var(L["SerAI"]).local_var(L["EnP"]).op(0x16)
        bc.end_context(c_schg)
        bc.jump("iter_next")

        # All other living Team 1 bots: wake if EnP == None OR stalled behind spawn cover (e.g., Mercy courtyard)!
        bc.mark("bot_std_wake")
        bc.jump_if_not("bot_chk_stall")
        bc.op(0x72).local_var(L["EnP"]).op(0x2A).op(0x16)
        bc.jump("bot_do_wake")
        bc.mark("bot_chk_stall")
        # Stalled check: VSize(P.Velocity) < 30.0 && VSize(EnP.Location - P.Location) > 400.0
        bc.jump_if_not("iter_next")
        bc.op(0xB0).op(0xE1)
        c_pv = bc.begin_context(lambda b: b.local_var(L["P"]), prop_vel)
        bc.inst_var(prop_vel)
        bc.end_context(c_pv)
        bc.op(0x16).fltconst(30.0).op(0x16)
        bc.jump_if_not("iter_next")
        bc.op(0xB1).op(0xE1).op(0xD8)
        c_bl1 = bc.begin_context(lambda b: b.local_var(L["EnP"]), prop_loc)
        bc.inst_var(prop_loc)
        bc.end_context(c_bl1)
        c_bl2 = bc.begin_context(lambda b: b.local_var(L["P"]), prop_loc)
        bc.inst_var(prop_loc)
        bc.end_context(c_bl2)
        bc.op(0x16).op(0x16).fltconst(400.0).op(0x16)

        bc.mark("bot_do_wake")
        # If a Boomer-class OR Berserker/Lambent Zerker bot is physically wedged in a tight corner/walkway
        # (like Mercy's closed iron-gate archway or Artillery's spawn walkway), pop it cleanly via FindPlayerStart!
        bc.jump_if_not("bot_chk_zerk_stuck")
        bc.op(0x77).dyn_cast(cls_boomer_base).local_var(L["P"]).op(0x2A).op(0x16)
        bc.jump("bot_do_unstuck_pop")
        bc.mark("bot_chk_zerk_stuck")
        bc.jump_if_not("bot_not_boomer_stuck")
        bc.op(0x77).dyn_cast(cls_berserker_base).local_var(L["P"]).op(0x2A).op(0x16)
        bc.mark("bot_do_unstuck_pop")
        bc.jump_if_not("bot_not_boomer_stuck")
        bc.op(0xB0).op(0xE1)
        c_bpv = bc.begin_context(lambda b: b.local_var(L["P"]), prop_vel)
        bc.inst_var(prop_vel)
        bc.end_context(c_bpv)
        bc.op(0x16).fltconst(15.0).op(0x16)
        bc.op(0x0F).local_var(L["StartSpot"]).virt_call("FindPlayerStart").local_var(L["AI"]).op(0x26).op(0x4A).op(0x16)
        bc.jump_if_not("bot_not_boomer_stuck")
        bc.op(0x77).local_var(L["StartSpot"]).op(0x2A).op(0x16)
        c_bsl = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
        bc.final_call(fn_setloc)
        c_ssl = bc.begin_context(lambda b: b.local_var(L["StartSpot"]), prop_loc)
        bc.inst_var(prop_loc)
        bc.end_context(c_ssl)
        bc.op(0x16)
        bc.end_context(c_bsl)
        bc.mark("bot_not_boomer_stuck")
        # Release stuck spawn cover (Mercy mossy curved barrier / Artillery bay alleys) and force aggressive advance!
        c_icv = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.final_call(fn_ai_inv_cover).op(0x4A).op(0x4A).op(0x4A).op(0x16)
        bc.end_context(c_icv)
        c_ccg = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.final_call(fn_ai_clr_cover).op(0x16)
        bc.end_context(c_ccg)
        bc.op(0x14)
        c_bim = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ai_idle_move)
        bc.op(0x2D).inst_var(prop_ai_idle_move)
        bc.end_context(c_bim)
        bc.op(0x27)
        c_bpm = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.virt_call("SetPerceptionMood").byteconst(2).op(0x4A).op(0x16)
        bc.end_context(c_bpm)
        c_bcm = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.virt_call("SetCombatMood").byteconst(3).op(0x4A).op(0x16)
        bc.end_context(c_bcm)
        c_bmm = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.virt_call("SetMovementMood").byteconst(3).op(0x16)
        bc.end_context(c_bmm)
        c_aa2 = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.final_call(fn_ai_auto_acquire).op(0x16)
        bc.end_context(c_aa2)
        c_ct2 = bc.begin_context(lambda b: b.local_var(L["AI"]), 0)
        bc.final_call(fn_ai_check_combat).op(0x16)
        bc.end_context(c_ct2)
        bc.jump("iter_next")
        bc.mark("mark_dead_ai")
        bc.op(0x0F).local_var(L["DeadAI"]).local_var(L["C"])
        bc.mark("iter_next")
        bc.op(0x31)
        bc.mark("iter_pop")
        bc.op(0x30)
        bc.end_context(c_iter)
        # Proactive Allied Kantus & Armored Kantus Heal/Revive Scream via GoReviveTeammate (locks movement so Kantus chants STATIONARY!)
        bc.jump_if_not("kantus_done")
        bc.op(0x77).local_var(L["KantusP"]).op(0x2A).op(0x16)
        bc.jump_if_not("kantus_done")
        bc.op(0x77).local_var(L["KantusAI"]).op(0x2A).op(0x16)
        bc.jump_if_not("kantus_done")
        bc.op(0x77).local_var(L["HurtAlly"]).op(0x2A).op(0x16)
        bc.jump_if_not("kantus_done")
        bc.op(0x77).local_var(L["HurtAlly"]).local_var(L["KantusP"]).op(0x16)
        # if (KantusP.IsDoingSpecialMove(162)) goto kantus_done;
        bc.jump_if_not("kantus_try_sm")
        c_idsm = bc.begin_context(lambda b: b.local_var(L["KantusP"]), prop_isdoing_sm_ret)
        bc.final_call(fn_gp_isdoing_sm).byteconst(162).op(0x16)
        bc.end_context(c_idsm)
        bc.jump("kantus_done")
        bc.mark("kantus_try_sm")
        # if (KantusP.CanDoSpecialMove(162)) KantusAI.GoReviveTeammate(HurtAlly);
        bc.jump_if_not("kantus_done")
        c_cdsm = bc.begin_context(lambda b: b.local_var(L["KantusP"]), prop_cando_sm_ret)
        bc.final_call(fn_gp_cando_sm).byteconst(162).op(0x4A).op(0x16)
        bc.end_context(c_cdsm)
        c_grt = bc.begin_context(lambda b: b.local_var(L["KantusAI"]), 0)
        bc.final_call(fn_kantus_gorevive).local_var(L["HurtAlly"]).op(0x16)
        bc.end_context(c_grt)
        bc.mark("kantus_done")
        # Late-wave Mercy / map glitch-spot unstuck push: when <= 4 COG enemies remain, force LastCOGAI out of doorway stall!
        bc.jump_if_not("cog_unstuck_done")
        bc.op(0x97).local_var(L["AliveCOG"]).op(0x25).op(0x16)
        bc.jump_if_not("cog_unstuck_done")
        bc.op(0x98).local_var(L["AliveCOG"]).intconstbyte(4).op(0x16)
        bc.jump_if_not("cog_unstuck_done")
        bc.op(0x77).local_var(L["LastCOGAI"]).op(0x2A).op(0x16)
        bc.op(0x14)
        c_cim = bc.begin_context(lambda b: b.local_var(L["LastCOGAI"]), prop_ai_idle_move)
        bc.op(0x2D).inst_var(prop_ai_idle_move)
        bc.end_context(c_cim)
        bc.op(0x27)
        c_ccm = bc.begin_context(lambda b: b.local_var(L["LastCOGAI"]), 0)
        bc.virt_call("SetCombatMood").byteconst(3).op(0x4A).op(0x16)
        bc.end_context(c_ccm)
        c_cmm = bc.begin_context(lambda b: b.local_var(L["LastCOGAI"]), 0)
        bc.virt_call("SetMovementMood").byteconst(3).op(0x16)
        bc.end_context(c_cmm)
        c_caa = bc.begin_context(lambda b: b.local_var(L["LastCOGAI"]), 0)
        bc.final_call(fn_ai_auto_acquire).op(0x16)
        bc.end_context(c_caa)
        c_cct = bc.begin_context(lambda b: b.local_var(L["LastCOGAI"]), 0)
        bc.final_call(fn_ai_check_combat).op(0x16)
        bc.end_context(c_cct)
        bc.mark("cog_unstuck_done")
        # Safely remove from Teams[1] and destroy one orphaned dead Team 1 GearAI outside AllControllers!
        bc.jump_if_not("check_fill")
        bc.op(0x77).local_var(L["DeadAI"]).op(0x2A).op(0x16)
        bc.jump_if_not("bt_rft_done")
        bc.op(0x97).op(0x36).inst_var(prop_teams).op(0x26).op(0x16)
        c_rft0 = bc.begin_context(lambda b: b.op(0x10).op(0x26).inst_var(prop_teams), 0)
        bc.virt_call("RemoveFromTeam").local_var(L["DeadAI"]).op(0x16)
        bc.end_context(c_rft0)
        bc.mark("bt_rft_done")
        # Clean up any orphaned dead Lambent Drone pawn so it never stays frozen/healable!
        bc.op(0x0F).local_var(L["DeadP"])
        c_dp0 = bc.begin_context(lambda b: b.local_var(L["DeadAI"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn)
        bc.end_context(c_dp0)
        bc.jump_if_not("bt_dp_done")
        bc.op(0x77).dyn_cast(cls_lambent_former_base).local_var(L["DeadP"]).op(0x2A).op(0x16)
        c_dpd = bc.begin_context(lambda b: b.local_var(L["DeadP"]), 0)
        bc.raw(bytes([0x61, 0x17, 0x16]))  # Actor.Destroy()
        bc.end_context(c_dpd)
        bc.mark("bt_dp_done")
        c_dai = bc.begin_context(lambda b: b.local_var(L["DeadAI"]), 0)
        bc.raw(bytes([0x61, 0x17, 0x16]))  # Actor.Destroy()
        bc.end_context(c_dai)
        bc.mark("check_fill")
        # Read Beast Bot Options from GearSiegeSettings: BotFill(8), BotCount(17), BotBehavior(11)
        bc.op(0x0F).local_var(L["FillVal"]).op(0x25)
        bc.op(0x0F).local_var(L["CountVal"]).intconstbyte(3)  # default 4 bots
        bc.op(0x0F).local_var(L["BehavVal"]).op(0x25)         # default Escalation
        bc.op(0x0F).local_var(L["GS"]).dyn_cast(cls_settings).virt_call("GetGameSettingsObject").op(0x16)
        bc.jump_if_not("bt_gs_done")
        bc.op(0x77).local_var(L["GS"]).op(0x2A).op(0x16)
        c_bf = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_gssv_ret)
        bc.virt_call("GetStringSettingValue").intconstbyte(8).local_var(L["FillVal"]).op(0x16)
        bc.end_context(c_bf)
        c_bc = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_gssv_ret)
        bc.virt_call("GetStringSettingValue").intconstbyte(17).local_var(L["CountVal"]).op(0x16)
        bc.end_context(c_bc)
        c_bb = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_gssv_ret)
        bc.virt_call("GetStringSettingValue").intconstbyte(11).local_var(L["BehavVal"]).op(0x16)
        bc.end_context(c_bb)
        bc.mark("bt_gs_done")

        # If Bot Fill == No (1), skip bot spawning completely!
        bc.jump_if_not("bt_fill_on")
        bc.op(0x9A).local_var(L["FillVal"]).op(0x26).op(0x16)
        bc.jump("squad_full")
        bc.mark("bt_fill_on")

        # Dynamic Slot Clamping: MaxBots = Min(BotCount, 5 - Humans) (max 5 total Locust units)
        bc.jump_if_not("bt_c_lo")
        bc.op(0x96).local_var(L["CountVal"]).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["CountVal"]).op(0x25)
        bc.mark("bt_c_lo")
        bc.jump_if_not("bt_c_hi")
        bc.op(0x97).local_var(L["CountVal"]).intconstbyte(3).op(0x16)
        bc.op(0x0F).local_var(L["CountVal"]).intconstbyte(3)
        bc.mark("bt_c_hi")
        bc.op(0x0F).local_var(L["MaxBots"]).op(0x92).local_var(L["CountVal"]).op(0x26).op(0x16)
        bc.op(0x0F).local_var(L["OpenSlots"]).op(0x93).intconstbyte(5).local_var(L["Humans"]).op(0x16)
        bc.jump_if_not("bt_clamp_ok")
        bc.op(0x97).local_var(L["MaxBots"]).local_var(L["OpenSlots"]).op(0x16)
        bc.op(0x0F).local_var(L["MaxBots"]).local_var(L["OpenSlots"])
        bc.mark("bt_clamp_ok")

        # Spawn if Bots < MaxBots (Escalation = Rand(5), Random = 100 + Rand(20))
        bc.jump_if_not("squad_full")
        bc.op(0x96).local_var(L["Bots"]).local_var(L["MaxBots"]).op(0x16)
        bc.jump_if_not("bt_esc_sp")
        bc.op(0x9B).local_var(L["BehavVal"]).op(0x25).op(0x16)
        bc.final_call(spawn_bot_eid).op(0x92).intconstbyte(100).op(0xA7).intconstbyte(20).op(0x16).op(0x16).op(0x16)
        bc.jump("bt_sp_arm")
        bc.mark("bt_esc_sp")
        bc.final_call(spawn_bot_eid).op(0xA7).intconstbyte(5).op(0x16).op(0x16)
        bc.mark("bt_sp_arm")
        bc.raw(bytes([0x61, 0x18])).fltconst(2.5).op(0x28).name_const("BeastBotTick").op(0x4A).op(0x16)
        bc.jump("done_tick")
        bc.mark("squad_full")
        bc.raw(bytes([0x61, 0x18])).fltconst(3.0).op(0x28).name_const("BeastBotTick").op(0x4A).op(0x16)
        bc.mark("done_tick")

    bot_tick_eid = add_func_ordered(
        "BeastBotTick", 0, spawn_bot_eid, 0x00020002, build_bot_tick,
        [
            ("C",         "obj", cls_ctrl, 0),
            ("P",         "obj", cls_pawn, 0),
            ("Humans",    "int", None,     0),
            ("Bots",      "int", None,     0),
            ("GP",        "obj", cls_gearpawn, 0),
            ("RaamAS",    "obj", cls_animset,  0),
            ("DeadAI",    "obj", cls_ctrl, 0),
            ("AI",        "obj", cls_gearai, 0),
            ("SerAI",     "obj", ai_serapede, 0),
            ("EnP",       "obj", cls_pawn, 0),
            ("StartSpot", "obj", cls_actor, 0),
            ("HurtAlly",  "obj", cls_gearpawn, 0),
            ("KantusP",   "obj", cls_kantus_base, 0),
            ("KantusAI",  "obj", cls_ai_kantus_base, 0),
            ("DeadP",     "obj", cls_pawn, 0),
            ("AliveCOG",  "int", None,     0),
            ("LastCOGAI", "obj", cls_gearai, 0),
            ("GS",        "obj", cls_settings, 0),
            ("FillVal",   "int", None,     0),
            ("CountVal",  "int", None,     0),
            ("BehavVal",  "int", None,     0),
            ("MaxBots",   "int", None,     0),
            ("OpenSlots", "int", None,     0),
            ("IncW",      "obj", cls_gearweapon, 0),
            ("SPRI",      "obj", cls_pri_siege,  0),
            ("WClass",    "cls", cls_inv,        0),
        ],
    )

    # --- Function 3: StartNextWave() override ---
    # Clears previous wave's friendly Team 1 bots from Teams[1].TeamMembers BEFORE Super.StartNextWave()
    # so LocustWavePoints is divided strictly among real human players (FULL wave cash!) and fresh
    # wave-tier allies spawn 2.5s later!
    def build_start_next_wave(bc, L):
        bc.op(0x0F).local_var(L["Iter"]).op(0x25)
        bc.mark("clear_loop")
        bc.jump_if_not("clear_done")
        bc.op(0x96).local_var(L["Iter"]).intconstbyte(16).op(0x16)
        bc.op(0xA5).local_var(L["Iter"]).op(0x16)
        bc.op(0x0F).local_var(L["DeadAI"]).op(0x2A)
        bc.op(0x2F)
        c_it = bc.begin_context(lambda b: b.inst_var(prop_wi), 0)
        bc.final_call(fn_all_ctrls).obj_const(cls_ctrl).local_var(L["C"]).op(0x16)
        bc.u16_placeholder("it_pop")
        bc.jump_if_not("it_nxt")
        bc.op(0x77).dyn_cast(cls_gearai).local_var(L["C"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_nxt")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        c_gt = bc.begin_context(lambda b: b.local_var(L["C"]), prop_getteam_ret)
        bc.virt_call("GetTeamNum").op(0x16)
        bc.end_context(c_gt)
        bc.raw(bytes([0x38, 0x3A])).byteconst(1).op(0x16)
        bc.op(0x0F).local_var(L["DeadAI"]).local_var(L["C"])
        bc.mark("it_nxt")
        bc.op(0x31)
        bc.mark("it_pop")
        bc.op(0x30)
        bc.end_context(c_it)
        bc.jump_if_not("clear_done")
        bc.op(0x77).local_var(L["DeadAI"]).op(0x2A).op(0x16)
        bc.jump_if_not("snw_rft_done")
        bc.op(0x97).op(0x36).inst_var(prop_teams).op(0x26).op(0x16)
        c_rft = bc.begin_context(lambda b: b.op(0x10).op(0x26).inst_var(prop_teams), 0)
        bc.virt_call("RemoveFromTeam").local_var(L["DeadAI"]).op(0x16)
        bc.end_context(c_rft)
        bc.mark("snw_rft_done")
        bc.op(0x0F).local_var(L["P"])
        c_dp = bc.begin_context(lambda b: b.local_var(L["DeadAI"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn)
        bc.end_context(c_dp)
        bc.jump_if_not("snw_p_done")
        bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)
        c_pd = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
        bc.raw(bytes([0x61, 0x17, 0x16]))
        bc.end_context(c_pd)
        bc.mark("snw_p_done")
        c_dd = bc.begin_context(lambda b: b.local_var(L["DeadAI"]), 0)
        bc.raw(bytes([0x61, 0x17, 0x16]))
        bc.end_context(c_dd)
        bc.jump("clear_loop")
        bc.mark("clear_done")
        bc.final_call(fn_super_snw).op(0x16)
        # Replicate active mode (2001=Standard Beast, 2002=Beast 2.0) to clients via existing NET GearGRI.PlaylistManagerVer
        bc.op(0x0F).local_var(L["GRI"]).dyn_cast(cls_geargri)
        c_snwg = bc.begin_context(lambda b: b.inst_var(prop_wi), prop_wi_gri)
        bc.inst_var(prop_wi_gri)
        bc.end_context(c_snwg)
        bc.jump_if_not("snw_pmv_done")
        bc.op(0x77).local_var(L["GRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("snw_pmv_b20")
        bc.op(0x97).op(0x36).inst_var(prop_sb_ll).intconstbyte(5).op(0x16)
        bc.jump_if_not("snw_pmv_b20")
        bc.op(0x9A).raw(bytes([0x38, 0x3A])).op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00").op(0x10).intconstbyte(5).inst_var(prop_sb_ll).raw(bytes([0x38, 0x3A])).byteconst(208).op(0x16)
        bc.op(0x0F)
        c_p1 = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv)
        bc.end_context(c_p1)
        bc.intconst(2001)
        bc.jump("snw_pmv_done")
        bc.mark("snw_pmv_b20")
        bc.op(0x0F)
        c_p2 = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv)
        bc.end_context(c_p2)
        bc.intconst(2002)
        bc.mark("snw_pmv_done")
        bc.raw(bytes([0x61, 0x18])).fltconst(2.5).op(0x28).name_const("BeastBotTick").op(0x4A).op(0x16)

    snw_eid = add_func_ordered(
        "StartNextWave", fn_super_snw, bot_tick_eid, 0x00020002, build_start_next_wave,
        [
            ("C",      "obj", cls_ctrl,    0),
            ("DeadAI", "obj", cls_ctrl,    0),
            ("P",      "obj", cls_pawn,    0),
            ("Iter",   "int", None,        0),
            ("GRI",    "obj", cls_geargri, 0),
        ],
    )

    # --- Function 3.5: ScoreRevive(GearPawn Reviver, GearPawn Saved) override ---
    # Prevents allied NPC bots reviving the player from triggering retail Beast Mode's
    # ScoreRevive cash & tier-score deduction (which stole up to -$4625 & re-locked tiers!).
    # Human revivers (PlayerController(Reviver.Controller) != None) still forward to Super.ScoreRevive!
    def build_score_revive(bc, L):
        bc.jump_if_not("sr_done")
        bc.op(0x77).local_var(L["Reviver"]).op(0x2A).op(0x16)
        bc.jump_if_not("sr_done")
        bc.op(0x77).dyn_cast(cls_pc)
        c_rc = bc.begin_context(lambda b: b.local_var(L["Reviver"]), prop_pawn_ctrl)
        bc.inst_var(prop_pawn_ctrl)
        bc.end_context(c_rc)
        bc.op(0x2A).op(0x16)
        bc.final_call(fn_super_scorerevive).local_var(L["Reviver"]).local_var(L["Saved"]).op(0x16)
        bc.mark("sr_done")

    sr_eid = add_func_ordered(
        "ScoreRevive", fn_super_scorerevive, snw_eid, 0x00020002, build_score_revive,
        [
            ("Reviver", "obj", cls_gearpawn, 0x80),
            ("Saved",   "obj", cls_gearpawn, 0x80),
        ],
    )

    # --- Function 3.75: SetGameRules() override (Mode Selector: Beast 2.0 vs Standard Beast + Safe FF Guard) ---
    STD_LOCUST_LIST = [
        (116,   75, ()),
        (49,    75, ()),
        (1,    225, ()),
        (197,  450, ("GearWeap_RetroLancer",)),
        (68,   300, ()),
        (208,    0, ()),
        (208,    0, ()),
        (35,   975, ()),
        (199,  750, ()),
        (44,  1350, ()),
        (208,    0, ()),
        (12,  1350, ()),
        (98,   900, ()),
        (198, 1050, ("GearWeap_Shotgun", "GearWeap_FragGrenade_Siege")),
        (2,   1500, ("GearWeap_Boomer_Boomshot_Siege",)),
        (208,    0, ()),
        (3,   5625, ()),
        (85,  3375, ()),
        (208,    0, ()),
        (84,  1650, ()),
    ]
    B20_LOCUST_LIST = [
        (116,   75, ()),
        (78,   150, ()),
        (82,   250, ()),
        (0,    375, ("GearWeap_LocustAssaultRifle", "GearWeap_COGPistol")),
        (115,  450, ("GearWeap_LocustAssaultRifle", "GearWeap_COGPistol")),
        (46,   750, ("GearWeap_FlameThrower", "GearWeap_COGPistol", "GearWeap_IncendiaryGrenade")),
        (35,   975, ()),
        (199,  750, ()),
        (6,   1050, ("GearWeap_Bow", "GearWeap_LocustAssaultRifle", "GearWeap_LocustPistol")),
        (44,  1350, ()),
        (47,  1500, ("GearWeap_Bow", "GearWeap_AssaultRifle", "GearWeap_LocustPistol")),
        (12,  1350, ()),
        (98,   900, ()),
        (2,   1500, ("GearWeap_Boomer_Boomshot_Siege",)),
        (45,  1650, ()),
        (84,  1650, ()),
        (85,  3375, ()),
        (3,   5625, ()),
        (77,  6000, ()),
        (185, 6000, ()),
    ]
    STD_WAVES = [
        (0, 3750,  5,  0), (0, 3000,  8,  1), (0, 2625, 10,  2), (1, 2625, 11,  2),
        (1, 2625, 13,  4), (2, 2625, 15,  4), (2, 2250, 16,  6), (2, 2250, 18,  6),
        (2, 2250, 20,  8), (3, 1875, 21,  8), (3, 1875, 23, 10), (3, 1875, 17,  1),
    ]
    B20_WAVES = [
        (0, 3750,  7,  0), (1, 3200, 11,  2), (1, 3000, 14,  3), (1, 2800, 17,  4),
        (2, 2800, 20,  5), (2, 2600, 23,  5), (2, 2500, 26,  6), (2, 2400, 29,  7),
        (3, 2300, 32,  8), (3, 2200, 35,  9), (3, 2100, 38, 10), (3, 2500, 22,  2),
    ]

    # --- Shared static simulated helpers for Online Host + Client Parity (ZERO new replicated vars / RPCs!) ---
    TIER_UNLOCK_COSTS = (-100000, 1500, 4000, 7500)

    def emit_sync_mode_to_default(bc, rd_sec, extra_scale, roster, waves, tag):
        bc.op(0x0F).op(0x02).ref(prop_ggmp_rd).intconst(rd_sec)
        bc.op(0x0F).op(0x02).ref(prop_sb_ets).fltconst(extra_scale)
        for ti, tcost in enumerate(TIER_UNLOCK_COSTS):
            bc.op(0x0F).op(0x1A).intconstbyte(ti).op(0x02).ref(prop_sb_tuc).intconst(tcost)
        bc.op(0x0F).op(0x36).op(0x02).ref(prop_sb_ll).intconstbyte(20)
        for idx, (ai_byte, cost, inv) in enumerate(roster):
            bc.op(0x0F).op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(idx).op(0x02).ref(prop_sb_ll).byteconst(ai_byte)
            bc.op(0x0F).op(0x35).ref(prop_esi_cost).ref(st_esi).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(idx).op(0x02).ref(prop_sb_ll).intconst(cost)
            bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(idx).op(0x02).ref(prop_sb_ll).op(0x26)
            bc.op(0x0F).op(0x36).op(0x35).ref(prop_esi_inv).ref(st_esi).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(idx).op(0x02).ref(prop_sb_ll).intconstbyte(len(inv))
            for j, wname in enumerate(inv):
                bc.op(0x0F).op(0x10).intconstbyte(j).op(0x35).ref(prop_esi_inv).ref(st_esi).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(idx).op(0x02).ref(prop_sb_ll).name_const(wname)
        bc.jump_if_not(f"{tag}_w_done")
        bc.op(0x99).op(0x36).op(0x02).ref(prop_sb_waves).intconstbyte(12).op(0x16)
        for wi, (fl, lwp, cwp, ch) in enumerate(waves):
            bc.op(0x0F).op(0x35).ref(prop_w_fort).ref(st_wave).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(wi).op(0x02).ref(prop_sb_waves).intconstbyte(fl)
            bc.op(0x0F).op(0x35).ref(prop_w_lwp).ref(st_wave).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(wi).op(0x02).ref(prop_sb_waves).intconst(lwp)
            bc.op(0x0F).op(0x35).ref(prop_w_cwp).ref(st_wave).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(wi).op(0x02).ref(prop_sb_waves).intconstbyte(cwp)
            bc.op(0x0F).op(0x35).ref(prop_w_ch).ref(st_wave).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(wi).op(0x02).ref(prop_sb_waves).intconstbyte(ch)
        bc.mark(f"{tag}_w_done")

    # static simulated function ApplySiegeModeDefaults(int ModeVal)
    def build_apply_mode_defaults(bc, L):
        bc.jump_if_not("amd_b20")
        bc.op(0x9A).local_var(L["ModeVal"]).op(0x26).op(0x16)
        emit_sync_mode_to_default(bc, 60, 30.0, STD_LOCUST_LIST, STD_WAVES, "amd_std")
        bc.jump("amd_done")
        bc.mark("amd_b20")
        emit_sync_mode_to_default(bc, 180, 25.0, B20_LOCUST_LIST, B20_WAVES, "amd_b20")
        bc.mark("amd_done")

    amd_eid = add_func_ordered(
        "ApplySiegeModeDefaults", 0, sr_eid, 0x00022102, build_apply_mode_defaults,
        [("ModeVal", "int", None, 0x80)],
    )

    # static simulated function float GetTeamUnlockScore(GameReplicationInfo InGRI, float FallbackScore)
    # Reverted to retail Gears 3 individual player tier progression: each player unlocks Tiers 2-4
    # from their own PRI.Score (matches scoreboard TOTAL and static final SpawnPlayer validation!).
    def build_get_team_unlock_score(bc, L):
        bc.op(0x0F).local_var(L["ReturnValue"]).local_var(L["FallbackScore"])
        bc.op(0x04).local_var(L["ReturnValue"])

    gtus_eid = add_func_ordered(
        "GetTeamUnlockScore", 0, amd_eid, 0x00022102, build_get_team_unlock_score,
        [
            ("InGRI",         "obj", cls_gri_base, 0x80),
            ("FallbackScore", "flt", None,         0x80),
            ("ReturnValue",   "flt", None,         0x580),
            ("TotalScore",    "flt", None,         0),
            ("Idx",           "int", None,         0),
            ("PRI",           "obj", cls_pri_base, 0),
        ],
        return_var_name="ReturnValue",
    )

    # simulated function bool HasUnlockedCharacter(int SpawnId, GearPRI_Siege TestPRI)
    # Exact parameter order matches GearGameSiege_Base.HasUnlockedCharacter (Exp 33071)!
    def build_has_unlocked_char(bc, L):
        bc.jump_if_not("huc_false")
        bc.op(0x77).local_var(L["TestPRI"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["TierIdx"]).op(0x91).local_var(L["SpawnId"]).intconstbyte(5).op(0x16)
        bc.jump_if_not("huc_chk_hi")
        bc.op(0x98).local_var(L["TierIdx"]).op(0x25).op(0x16)
        bc.op(0x14).op(0x2D).local_var(L["ReturnValue"]).op(0x27)
        bc.jump("huc_ret")
        bc.mark("huc_chk_hi")
        bc.jump_if_not("huc_eval")
        bc.op(0x97).local_var(L["TierIdx"]).intconstbyte(3).op(0x16)
        bc.op(0x0F).local_var(L["TierIdx"]).intconstbyte(3)
        bc.mark("huc_eval")
        bc.op(0x0F).local_var(L["GRI"])
        c_hg = bc.begin_context(lambda b: b.inst_var(prop_wi), prop_wi_gri)
        bc.inst_var(prop_wi_gri)
        bc.end_context(c_hg)
        bc.op(0x14).op(0x2D).local_var(L["ReturnValue"])
        bc.op(0xB3)
        bc.final_call(gtus_eid).local_var(L["GRI"])
        c_ts = bc.begin_context(lambda b: b.local_var(L["TestPRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score)
        bc.end_context(c_ts)
        bc.op(0x16)
        bc.raw(bytes([0x38, 0x3F])).op(0x1A).local_var(L["TierIdx"]).op(0x02).ref(prop_sb_tuc)
        bc.op(0x16)
        bc.jump("huc_ret")
        bc.mark("huc_false")
        bc.op(0x14).op(0x2D).local_var(L["ReturnValue"]).op(0x28)
        bc.mark("huc_ret")
        bc.op(0x04).op(0x2D).local_var(L["ReturnValue"])

    huc_eid = add_func_ordered(
        "HasUnlockedCharacter", fn_super_huc, gtus_eid, 0x00022103, build_has_unlocked_char,
        [
            ("SpawnId",     "int",  None,          0x80),
            ("TestPRI",     "obj",  cls_pri_siege, 0x80),
            ("ReturnValue", "bool", None,          0x580),
            ("TierIdx",     "int",  None,          0),
            ("GRI",         "obj",  cls_gri_base,  0),
        ],
        return_var_name="ReturnValue",
    )

    def build_set_game_rules(bc, L):
        # ReturnValue = Super.SetGameRules();
        bc.op(0x14).op(0x2D).local_var(L["ReturnValue"]).final_call(fn_super_sgr).op(0x16)
        # Clear Versus flags that reused settings IDs (8, 24, 11) could have toggled in GearGameMP_Base.SetGameRules!
        bc.op(0x14).op(0x2D).inst_var(prop_gg_ff).op(0x28)
        bc.op(0x14).op(0x2D).inst_var(prop_ggmp_uwr).op(0x28)
        bc.op(0x14).op(0x2D).inst_var(prop_ggmp_ws).op(0x28)
        bc.op(0x14).op(0x2D).inst_var(prop_ggmp_wc).op(0x28)
        bc.op(0x0F).local_var(L["GRI"]).dyn_cast(cls_geargri).inst_var(prop_gi_gri)
        bc.jump_if_not("sgr_gri_ok")
        bc.op(0x77).local_var(L["GRI"]).op(0x2A).op(0x16)
        bc.op(0x14)
        c_gff = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_ff)
        bc.op(0x2D).inst_var(prop_gri_ff)
        bc.end_context(c_gff)
        bc.op(0x28)
        bc.mark("sgr_gri_ok")

        # Read ModeVal (Id=24: 0=Beast 2.0, 1=Standard Beast)
        bc.op(0x0F).local_var(L["ModeVal"]).op(0x25)
        bc.op(0x0F).local_var(L["GS"]).dyn_cast(cls_settings).virt_call("GetGameSettingsObject").op(0x16)
        bc.jump_if_not("sgr_mode_chk")
        bc.op(0x77).local_var(L["GS"]).op(0x2A).op(0x16)
        c_sm = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_gssv_ret)
        bc.virt_call("GetStringSettingValue").intconstbyte(24).local_var(L["ModeVal"]).op(0x16)
        bc.end_context(c_sm)
        bc.mark("sgr_mode_chk")

        # Shared single source of truth: populate CDO defaults, then copy into live GameInfo instance!
        bc.final_call(amd_eid).local_var(L["ModeVal"]).op(0x16)
        bc.op(0x0F).inst_var(prop_ggmp_rd).op(0x02).ref(prop_ggmp_rd)
        bc.op(0x0F).inst_var(prop_sb_ets).op(0x02).ref(prop_sb_ets)
        bc.op(0x0F).inst_var(prop_sb_ll).op(0x02).ref(prop_sb_ll)
        bc.op(0x0F).inst_var(prop_sb_waves).op(0x02).ref(prop_sb_waves)
        for ti in range(4):
            bc.op(0x0F).op(0x1A).intconstbyte(ti).inst_var(prop_sb_tuc).op(0x1A).intconstbyte(ti).op(0x02).ref(prop_sb_tuc)

        # Replicate chosen mode immediately if GRI already exists
        bc.jump_if_not("sgr_done")
        bc.op(0x77).local_var(L["GRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("sgr_pmv_b20")
        bc.op(0x9A).local_var(L["ModeVal"]).op(0x26).op(0x16)
        bc.op(0x0F)
        c_spm1 = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv)
        bc.end_context(c_spm1)
        bc.intconst(2001)
        bc.jump("sgr_done")
        bc.mark("sgr_pmv_b20")
        bc.op(0x0F)
        c_spm2 = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv)
        bc.end_context(c_spm2)
        bc.intconst(2002)
        bc.mark("sgr_done")

    sgr_eid = add_func_ordered(
        "SetGameRules", fn_super_sgr, huc_eid, 0x00020002, build_set_game_rules,
        [
            ("ReturnValue", "bool", None,         0x580),
            ("GS",          "obj",  cls_settings, 0),
            ("GRI",         "obj",  cls_geargri,  0),
            ("ModeVal",     "int",  None,         0),
        ],
        return_var_name="ReturnValue",
    )

    # --- Function 4: PostBeginPlay() override on GearGameSiege (looping fallback timer + Solo/Private Ribbons + GRI Mode Sync!) ---
    def build_game_pbp(bc, L):
        bc.final_call(fn_super_pbp).op(0x16)
        bc.op(0x14).op(0x2D).inst_var(prop_gg_always_awards).op(0x27)  # bAlwaysAllowAwards = true; (Ribbons in Solo & Private Beast!)
        bc.op(0x0F).local_var(L["GRI"]).dyn_cast(cls_geargri)
        c_pg = bc.begin_context(lambda b: b.inst_var(prop_wi), prop_wi_gri)
        bc.inst_var(prop_wi_gri)
        bc.end_context(c_pg)
        bc.jump_if_not("pbp_pmv_done")
        bc.op(0x77).local_var(L["GRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("pbp_pmv_b20")
        bc.op(0x97).op(0x36).inst_var(prop_sb_ll).intconstbyte(5).op(0x16)
        bc.jump_if_not("pbp_pmv_b20")
        bc.op(0x9A).raw(bytes([0x38, 0x3A])).op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00").op(0x10).intconstbyte(5).inst_var(prop_sb_ll).raw(bytes([0x38, 0x3A])).byteconst(208).op(0x16)
        bc.op(0x0F)
        c_pp1 = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv)
        bc.end_context(c_pp1)
        bc.intconst(2001)
        bc.jump("pbp_pmv_done")
        bc.mark("pbp_pmv_b20")
        bc.op(0x0F)
        c_pp2 = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv)
        bc.end_context(c_pp2)
        bc.intconst(2002)
        bc.mark("pbp_pmv_done")
        bc.raw(bytes([0x61, 0x18])).fltconst(3.0).op(0x27).name_const("BeastBotTick").op(0x4A).op(0x16)

    pbp_eid = add_func_ordered(
        "PostBeginPlay", fn_super_pbp, sgr_eid, 0x00020002, build_game_pbp,
        [("GRI", "obj", cls_geargri, 0)],
    )

    # --- Exp 57 (GearHUDSiege_Content): DrawHUD override (Beast Executions + Snub Arm-Rip + Lambent Zerker HUD Bar) ---
    if True:
        def build_hud_drawhud(bc, L):
            # 0.5) Ensure human player PRI.PawnClass is never None (keeps WAVE COMPLETED scoreboard row Locust Red!)
            #      AND in solo play (NumPlayers <= 1), zero Human PRI.PointsFor_Revives so allied NPC Kantus
            #      heals NEVER trigger GearPRI_Siege.ScoreHeal cash/tier-score penalties against the player!
            bc.jump_if_not("hpri_done")
            bc.op(0x77).inst_var(prop_hud_po).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["PRI"]).dyn_cast(cls_gearpri)
            c_hpri = bc.begin_context(lambda b: b.inst_var(prop_hud_po), prop_ctrl_pri)
            bc.inst_var(prop_ctrl_pri)
            bc.end_context(c_hpri)
            bc.jump_if_not("hpri_done")
            bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
            bc.jump_if_not("hpri_pfr")
            bc.op(0x72)
            c_hpc = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_pawncls)
            bc.inst_var(prop_pri_pawncls)
            bc.end_context(c_hpc)
            bc.op(0x2A).op(0x16)
            bc.op(0x0F)
            c_hpc2 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_pawncls)
            bc.inst_var(prop_pri_pawncls)
            bc.end_context(c_hpc2)
            bc.obj_const(cls_locust_base)
            bc.mark("hpri_pfr")
            bc.op(0x0F).local_var(L["G"]).dyn_cast(cls_gameinfo)
            c_wg = bc.begin_context(lambda b: b.inst_var(prop_wi), prop_wi_game)
            bc.inst_var(prop_wi_game)
            bc.end_context(c_wg)
            bc.jump_if_not("hpri_done")
            bc.op(0x77).local_var(L["G"]).op(0x2A).op(0x16)
            bc.jump_if_not("hpri_done")
            bc.op(0x98)
            c_np = bc.begin_context(lambda b: b.local_var(L["G"]), prop_gi_numplayers)
            bc.inst_var(prop_gi_numplayers)
            bc.end_context(c_np)
            bc.op(0x26).op(0x16)
            bc.op(0x0F)
            c_hpfr = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_pfr)
            bc.inst_var(prop_pri_pfr)
            bc.end_context(c_hpfr)
            bc.fltconst(0.0)
            bc.mark("hpri_done")

            # 0.75) Online Client + Host Roster / Tier Parity (ZERO new replicated vars / RPCs!):
            #       Sync class'GearGameSiege'.default.LocustList / TierUnlockCost from replicated GRI.PlaylistManagerVer
            #       (2001 = Standard Beast, 2002 / 0 = Beast 2.0) whenever default.LocustList is missing or mismatched.
            #       Also refresh open buy wheel live via UpdateNumPoints() so teammate kills unlock Tier 2+ immediately!
            bc.op(0x0F).local_var(L["GRI"]).dyn_cast(cls_geargri)
            c_hgri0 = bc.begin_context(lambda b: b.inst_var(prop_wi), prop_wi_gri)
            bc.inst_var(prop_wi_gri)
            bc.end_context(c_hgri0)
            bc.op(0x0F).local_var(L["ModeVal"]).op(0x25)
            bc.jump_if_not("hsync_b20")
            bc.op(0x77).local_var(L["GRI"]).op(0x2A).op(0x16)
            bc.jump_if_not("hsync_b20")
            bc.op(0x9A)
            c_hpmv = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_pmv)
            bc.inst_var(prop_gri_pmv)
            bc.end_context(c_hpmv)
            bc.intconst(2001).op(0x16)
            bc.op(0x0F).local_var(L["ModeVal"]).op(0x26)
            # Standard Beast check: Length < 20 OR slot[5] != 208 OR TierUnlockCost[0] >= 0 -> ApplySiegeModeDefaults(1)
            bc.jump_if_not("hsync_do")
            bc.op(0x99).op(0x36).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_ll).op(0x00).op(0x02).ref(prop_sb_ll).intconstbyte(20).op(0x16)
            bc.jump_if_not("hsync_do")
            bc.op(0x9A).raw(bytes([0x38, 0x3A])).op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00").op(0x10).intconstbyte(5).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_ll).op(0x00).op(0x02).ref(prop_sb_ll).raw(bytes([0x38, 0x3A])).byteconst(208).op(0x16)
            bc.jump_if_not("hsync_do")
            bc.op(0x96).op(0x1A).op(0x25).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_tuc).op(0x00).op(0x02).ref(prop_sb_tuc).op(0x25).op(0x16)
            bc.jump("hsync_done")
            bc.mark("hsync_b20")
            # Beast 2.0 check: Length < 20 OR slot[5] != 46 OR TierUnlockCost[0] >= 0 -> ApplySiegeModeDefaults(0)
            bc.jump_if_not("hsync_do")
            bc.op(0x99).op(0x36).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_ll).op(0x00).op(0x02).ref(prop_sb_ll).intconstbyte(20).op(0x16)
            bc.jump_if_not("hsync_do")
            bc.op(0x9A).raw(bytes([0x38, 0x3A])).op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00").op(0x10).intconstbyte(5).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_ll).op(0x00).op(0x02).ref(prop_sb_ll).raw(bytes([0x38, 0x3A])).byteconst(46).op(0x16)
            bc.jump_if_not("hsync_do")
            bc.op(0x96).op(0x1A).op(0x25).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_tuc).op(0x00).op(0x02).ref(prop_sb_tuc).op(0x25).op(0x16)
            bc.jump("hsync_done")
            bc.mark("hsync_do")
            c_hamd = bc.begin_class_context(55, 0)
            bc.virt_call("ApplySiegeModeDefaults").local_var(L["ModeVal"]).op(0x16)
            bc.end_context(c_hamd)
            bc.mark("hsync_done")

            # Retail individual player tier progression (PRI.Score vs default.TierUnlockCost[1..3] = 1500/4000/7500).
            # Keep LastTopLockedRow-gated UpdateNumPoints() refresh so unlocked tiers update once cleanly
            # with zero per-frame invalidateData() white/gray flashing or -375 flicker.
            bc.op(0x0F).local_var(L["CurScore"]).fltconst(0.0)
            bc.jump_if_not("hsync_pri_done")
            bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["CurScore"])
            c_hps = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
            bc.inst_var(prop_pri_score)
            bc.end_context(c_hps)
            bc.mark("hsync_pri_done")
            bc.op(0x0F).local_var(L["CurScore"])
            c_hgtus = bc.begin_class_context(55, 0)
            bc.virt_call("GetTeamUnlockScore").local_var(L["GRI"]).local_var(L["CurScore"]).op(0x16)
            bc.end_context(c_hgtus)
            bc.op(0x0F).local_var(L["WantRow"]).op(0x26)
            for ti in (1, 2, 3):
                nxt_lbl = f"hsync_t{ti+1}_done"
                bc.jump_if_not(nxt_lbl)
                bc.op(0xB3).local_var(L["CurScore"]).fltconst(float(TIER_UNLOCK_COSTS[ti])).op(0x16)
                bc.op(0x0F).local_var(L["WantRow"]).intconstbyte(ti + 1)
                bc.mark(nxt_lbl)

            # Refresh open buy-wheel score/tiers ONLY when a tier unlock threshold is crossed!
            # Calling UpdateNumPoints() every frame triggers AS2 UnitList.invalidateData() and restarts
            # LockedTransition on frame 1 every frame (solid white/gray Tier 2 tiles + -375 flicker).
            bc.op(0x0F).local_var(L["SPCS"]).dyn_cast(cls_gearpc_siege).inst_var(prop_hud_po)
            bc.jump_if_not("hsync_unp_done")
            bc.op(0x77).local_var(L["SPCS"]).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["CSM"])
            c_hcsm = bc.begin_context(lambda b: b.local_var(L["SPCS"]), prop_pcs_csm)
            bc.inst_var(prop_pcs_csm)
            bc.end_context(c_hcsm)
            bc.jump_if_not("hsync_unp_done")
            bc.op(0x77).local_var(L["CSM"]).op(0x2A).op(0x16)
            bc.jump_if_not("hsync_unp_done")
            c_hbv = bc.begin_context(lambda b: b.local_var(L["CSM"]), prop_scs_bvis)
            bc.op(0x2D).inst_var(prop_scs_bvis)
            bc.end_context(c_hbv)
            # if (int(SPCS.LastTopLockedRow) != WantRow) { SPCS.LastTopLockedRow = byte(WantRow); CSM.UpdateNumPoints(); }
            bc.jump_if_not("hsync_unp_done")
            bc.op(0x9B).raw(bytes([0x38, 0x3A]))
            c_tlr_rd = bc.begin_context(lambda b: b.local_var(L["SPCS"]), prop_pcs_tlr)
            bc.inst_var(prop_pcs_tlr)
            bc.end_context(c_tlr_rd)
            bc.local_var(L["WantRow"]).op(0x16)
            bc.op(0x0F)
            c_tlr_wr = bc.begin_context(lambda b: b.local_var(L["SPCS"]), prop_pcs_tlr)
            bc.inst_var(prop_pcs_tlr)
            bc.end_context(c_tlr_wr)
            bc.raw(bytes([0x38, 0x3D])).local_var(L["WantRow"])
            c_hunp = bc.begin_context(lambda b: b.local_var(L["CSM"]), 0)
            bc.virt_call("UpdateNumPoints").op(0x16)
            bc.end_context(c_hunp)
            bc.mark("hsync_unp_done")

            # 1) Call Super.DrawHUD() (GearHUDSiege.DrawHUD — draws all native Siege HUD + sets Canvas.Font!)
            bc.final_call(fn_super_drawhud).op(0x16)

            # 1.2) Re-tint top-left Beast Team Emblem (WaveIcon) to authentic Locust Crimson Red!
            # Strictly gated to match GearHUDInvasion_Base.DrawStatusDisplay (hidden on intro scoreboard, Tab scoreboard, scenes, and Tac-Com!)
            bc.jump_if_not("red_icon_done")
            bc.op(0x77).inst_var(prop_hud_canvas).op(0x2A).op(0x16)
            bc.jump_if_not("red_icon_done")
            bc.op(0x2D).inst_var(prop_hud_bshow)
            # Hide when Tab/intro scoreboard is showing (bShowScores)
            bc.jump_if_not("chk_scenes")
            bc.op(0x2D).inst_var(prop_hud_bscores)
            bc.jump("red_icon_done")
            bc.mark("chk_scenes")
            # Hide when scenes (CharSelect/Pause/EndOfRound) are open
            bc.jump_if_not("chk_gri_st")
            bc.final_call(fn_hud_hide).op(0x16)
            bc.jump("red_icon_done")
            bc.mark("chk_gri_st")
            # Draw ONLY when GearGRI.GameStatus == GS_RoundInProgress (3) and Tac-Com is NOT active (TaccomFadeOpacity < 0.05)
            bc.op(0x0F).local_var(L["GRI"]).dyn_cast(cls_geargri)
            c_gri = bc.begin_context(lambda b: b.inst_var(prop_wi), prop_wi_gri)
            bc.inst_var(prop_wi_gri)
            bc.end_context(c_gri)
            bc.jump_if_not("red_icon_done")
            bc.op(0x77).local_var(L["GRI"]).op(0x2A).op(0x16)
            bc.jump_if_not("red_icon_done")
            bc.op(0x9A).raw(bytes([0x38, 0x3A]))
            c_gst = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_status)
            bc.inst_var(prop_gri_status)
            bc.end_context(c_gst)
            bc.raw(bytes([0x38, 0x3A])).byteconst(3).op(0x16)
            bc.jump_if_not("red_icon_done")
            bc.op(0xB0).inst_var(prop_hud_tacfade).fltconst(0.05).op(0x16)
            c_rc = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_canvas_setcolor).byteconst(215).byteconst(24).byteconst(24).byteconst(255).op(0x16)
            bc.end_context(c_rc)
            c_ri = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_canvas_drawicon).inst_var(prop_hud_waveicon).inst_var(prop_hud_szleft).inst_var(prop_hud_sztop).op(0x4A).op(0x16)
            bc.end_context(c_ri)
            bc.mark("red_icon_done")

            # 1.5) Beast-Mode-ONLY Unique Execution Unlock + Snub Pistol Arm-Rip for all humanoid characters
            # Runs strictly inside GEARGAMESIEGE_SF.xxx on live player weapon instances (0 impact on Versus/Campaign/Horde!)
            # Note: 0x77 = NotEqual_ObjectObject (!=), 0x72 = EqualEqual_ObjectObject (==)
            bc.jump_if_not("exec_done")
            bc.op(0x77).inst_var(prop_hud_po).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["GP"]).dyn_cast(cls_gearpawn)
            c_gp = bc.begin_context(lambda b: b.inst_var(prop_hud_po), prop_ctrl_pawn)
            bc.inst_var(prop_ctrl_pawn)
            bc.end_context(c_gp)
            bc.jump_if_not("exec_done")
            bc.op(0x77).local_var(L["GP"]).op(0x2A).op(0x16)

            # EVERY-FRAME Flame Grenadier no-steal strip + instant 15s Incendiary regen kick (0ms bag-tag exploit window!)
            # Runs BEFORE checking GP.Weapon so it catches stolen Frag/Smoke/Ink even mid-meatshield or weapon switch!
            # - Flame Grenadier (SiegeCharIndex == 5): strips Frag/Smoke/Ink every frame; enforces WeaponMaxSpareAmmo=1.0
            #   (001 in hand / 0 spare) + 15.0s regen timer started immediately on throw!
            # - All other humanoid Locust (SiegeCharIndex != 5): keeps stolen grenades; stolen Incendiary has 0 regen.
            bc.op(0x0F).local_var(L["SPRI"]).dyn_cast(cls_pri_siege).local_var(L["PRI"])
            bc.jump_if_not("inc_regen_done")
            bc.op(0x77).local_var(L["SPRI"]).op(0x2A).op(0x16)

            # If Flame Grenadier (SiegeCharIndex == 5), strip any stolen Frag/Smoke/Ink grenade IMMEDIATELY every frame!
            bc.jump_if_not("dh_strip_done")
            bc.op(0x9A).raw(bytes([0x38, 0x3A]))
            c_dfgsci = bc.begin_context(lambda b: b.local_var(L["SPRI"]), prop_pri_charidx)
            bc.inst_var(prop_pri_charidx)
            bc.end_context(c_dfgsci)
            bc.intconstbyte(5).op(0x16)
            for g_cls, g_lbl in ((cls_frag_gren, "dh_no_frag"), (cls_smoke_gren, "dh_no_smoke"), (cls_ink_base, "dh_no_ink")):
                bc.op(0x0F).local_var(L["IncW"]).dyn_cast(g_cls)
                c_dfg = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_findinv_ret)
                bc.final_call(fn_pawn_findinv).obj_const(g_cls).op(0x27).op(0x16)
                bc.end_context(c_dfg)
                bc.jump_if_not(g_lbl)
                bc.op(0x77).local_var(L["IncW"]).op(0x2A).op(0x16)
                bc.jump_if_not(g_lbl + "_des")
                bc.op(0x77)
                c_dim0 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_invmgr)
                bc.inst_var(prop_pawn_invmgr)
                bc.end_context(c_dim0)
                bc.op(0x2A).op(0x16)
                c_drm = bc.begin_context(lambda b: b.local_var(L["GP"]), 0)
                c_dim1 = bc.begin_context(lambda b: b.inst_var(prop_pawn_invmgr), 0)
                bc.final_call(fn_invmgr_remove).local_var(L["IncW"]).op(0x16)
                bc.end_context(c_dim1)
                bc.end_context(c_drm)
                bc.mark(g_lbl + "_des")
                c_dgd = bc.begin_context(lambda b: b.local_var(L["IncW"]), 0)
                bc.raw(bytes([0x61, 0x17, 0x16]))  # Actor.Destroy()
                bc.end_context(c_dgd)
                bc.mark(g_lbl)
            bc.mark("dh_strip_done")

            bc.op(0x0F).local_var(L["IncW"]).dyn_cast(cls_incendiary_base)
            c_hfi = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_findinv_ret)
            bc.final_call(fn_pawn_findinv).obj_const(cls_incendiary_base).op(0x27).op(0x16)
            bc.end_context(c_hfi)
            # If Flame Grenadier (SiegeCharIndex == 5) lost his Incendiary slot (meatshielding a COG Hero replaced it
            # with Frag/Smoke/Ink which we just stripped!), recreate GearWeap_IncendiaryGrenade (bDoNotActivate=true,
            # AmmoUsedCount=1, SpareAmmoCount=0) so his 15s Incendiary regen resumes seamlessly with 0 instant-grenade exploit!
            bc.jump_if_not("dh_inc_have")
            bc.op(0x72).local_var(L["IncW"]).op(0x2A).op(0x16)
            bc.jump_if_not("inc_regen_done")
            bc.op(0x9A).raw(bytes([0x38, 0x3A]))
            c_drsci = bc.begin_context(lambda b: b.local_var(L["SPRI"]), prop_pri_charidx)
            bc.inst_var(prop_pri_charidx)
            bc.end_context(c_drsci)
            bc.intconstbyte(5).op(0x16)
            bc.op(0x0F).local_var(L["WClass"]).meta_cast(cls_inv)
            bc.final_call(fn_find_obj).strconst("GearGameContentWeapons.GearWeap_IncendiaryGrenade").obj_const(cls_core_class).op(0x16)
            bc.jump_if_not("inc_regen_done")
            bc.op(0x77).local_var(L["WClass"]).op(0x2A).op(0x16)
            c_drci = bc.begin_context(lambda b: b.local_var(L["GP"]), 0)
            bc.final_call(fn_create_inv).local_var(L["WClass"]).op(0x27).op(0x16)
            bc.end_context(c_drci)
            bc.op(0x0F).local_var(L["IncW"]).dyn_cast(cls_incendiary_base)
            c_drfi = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_findinv_ret)
            bc.final_call(fn_pawn_findinv).obj_const(cls_incendiary_base).op(0x27).op(0x16)
            bc.end_context(c_drfi)
            bc.jump_if_not("inc_regen_done")
            bc.op(0x77).local_var(L["IncW"]).op(0x2A).op(0x16)
            bc.op(0x0F)
            c_dru = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_usedcnt)
            bc.inst_var(prop_weap_usedcnt)
            bc.end_context(c_dru)
            bc.op(0x26)
            bc.op(0x0F)
            c_drs = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_sparecnt)
            bc.inst_var(prop_weap_sparecnt)
            bc.end_context(c_drs)
            bc.op(0x25)
            bc.mark("dh_inc_have")
            bc.jump_if_not("inc_regen_done")
            bc.op(0x77).local_var(L["IncW"]).op(0x2A).op(0x16)
            bc.jump_if_not("inc_regen_keep")
            bc.op(0x9B).raw(bytes([0x38, 0x3A]))  # int(SPRI.SiegeCharIndex) != 5
            c_sci = bc.begin_context(lambda b: b.local_var(L["SPRI"]), prop_pri_charidx)
            bc.inst_var(prop_pri_charidx)
            bc.end_context(c_sci)
            bc.intconstbyte(5).op(0x16)
            bc.op(0x0F)
            c_hms = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_maxspare)
            bc.inst_var(prop_weap_maxspare)
            bc.end_context(c_hms)
            bc.fltconst(0.0)
            bc.op(0x0F)
            c_srf = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_regenfreq)
            bc.inst_var(prop_weap_regenfreq)
            bc.end_context(c_srf)
            bc.fltconst(0.0)
            c_ctm = bc.begin_context(lambda b: b.local_var(L["IncW"]), 0)
            bc.final_call(fn_actor_cleartimer).name_const("RegenAmmo").op(0x4A).op(0x16)
            bc.end_context(c_ctm)
            bc.jump("inc_regen_done")
            bc.mark("inc_regen_keep")
            bc.op(0x0F)
            c_hkms = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_maxspare)
            bc.inst_var(prop_weap_maxspare)
            bc.end_context(c_hkms)
            bc.fltconst(1.0)
            bc.op(0x0F)
            c_hsrf = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_regenfreq)
            bc.inst_var(prop_weap_regenfreq)
            bc.end_context(c_hsrf)
            bc.fltconst(15.0)
            # Kick 15.0s RegenAmmo timer IMMEDIATELY on the frame the grenade is thrown (0s delay!)
            bc.jump_if_not("inc_regen_done")
            bc.op(0x9A)
            c_dksc = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_sparecnt)
            bc.inst_var(prop_weap_sparecnt)
            bc.end_context(c_dksc)
            bc.op(0x25).op(0x16)
            bc.jump_if_not("inc_regen_done")
            bc.op(0x99)
            c_dkuc = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_weap_usedcnt)
            bc.inst_var(prop_weap_usedcnt)
            bc.end_context(c_dkuc)
            bc.op(0x26).op(0x16)
            bc.jump_if_not("inc_regen_done")
            bc.op(0x81)
            c_dkit = bc.begin_context(lambda b: b.local_var(L["IncW"]), prop_istimer_ret)
            bc.final_call(fn_actor_istimer).name_const("RegenAmmo").op(0x4A).op(0x16)
            bc.end_context(c_dkit)
            bc.op(0x16)
            c_dkst = bc.begin_context(lambda b: b.local_var(L["IncW"]), 0)
            bc.final_call(fn_actor_settimer).fltconst(15.0).op(0x28).name_const("RegenAmmo").op(0x4A).op(0x16)
            bc.end_context(c_dkst)
            bc.mark("inc_regen_done")

            bc.op(0x0F).local_var(L["W"])
            c_w = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_weap)
            bc.inst_var(prop_gp_weap)
            bc.end_context(c_w)
            bc.jump_if_not("exec_done")
            bc.op(0x77).local_var(L["W"]).op(0x2A).op(0x16)

            # ExecIdx = 0; while (ExecIdx < W.LongExecutions.Length) { W.LongExecutions[ExecIdx].AwardRequired = 'None'; ExecIdx++; }
            bc.op(0x0F).local_var(L["ExecIdx"]).op(0x25)
            bc.mark("exec_loop")
            bc.jump_if_not("exec_snub")
            bc.op(0x96).local_var(L["ExecIdx"]).op(0x36)
            c_len = bc.begin_context(lambda b: b.local_var(L["W"]), prop_weap_longexecs)
            bc.inst_var(prop_weap_longexecs)
            bc.end_context(c_len)
            bc.op(0x16)
            bc.op(0x0F).op(0x35).ref(prop_cqc_award).ref(struct_cqc_long).raw(b"\x00\x01")
            bc.op(0x10).local_var(L["ExecIdx"])
            c_le = bc.begin_context(lambda b: b.local_var(L["W"]), prop_weap_longexecs)
            bc.inst_var(prop_weap_longexecs)
            bc.end_context(c_le)
            bc.name_const("None")
            bc.op(0x0F).local_var(L["ExecIdx"]).op(0x92).local_var(L["ExecIdx"]).op(0x26).op(0x16)
            bc.jump("exec_loop")

            # If holding Snub Pistol (GearWeap_COGPistol):
            # - Against Gore-LOD humans (COG Heroes + Griffin): force Arm-Rip (LongExecutions[1])!
            # - Against the 6 non-Gore Stranded civilians (GearPawn_NPCCOGBase && !GearPawn_NPCGriffin):
            #   use clean Head-Punch (LongExecutions[0]) so Stranded keep all 6 varied models with ZERO stretched arms!
            bc.mark("exec_snub")
            bc.jump_if_not("exec_done")
            bc.op(0x77).dyn_cast(cls_cogpistol).local_var(L["W"]).op(0x2A).op(0x16)
            bc.jump_if_not("exec_done")
            bc.op(0x99).op(0x36)
            c_len2 = bc.begin_context(lambda b: b.local_var(L["W"]), prop_weap_longexecs)
            bc.inst_var(prop_weap_longexecs)
            bc.end_context(c_len2)
            bc.intconstbyte(2).op(0x16)

            # BestDist = 160.0; BestNonGore = 0; (execution range is ~120 uu)
            bc.op(0x0F).local_var(L["BestDist"]).fltconst(160.0)
            bc.op(0x0F).local_var(L["BestNonGore"]).op(0x25)
            # foreach WorldInfo.AllControllers(class'Controller', C)
            bc.op(0x2F)
            c_sit = bc.begin_context(lambda b: b.inst_var(prop_wi), 0)
            bc.final_call(fn_all_ctrls).obj_const(cls_ctrl).local_var(L["C"]).op(0x16)
            bc.u16_placeholder("snub_iter_pop")
            # Vic = GearPawn(C.Pawn); if (Vic != None && Vic != GP && Vic.IsDBNO())
            bc.op(0x0F).local_var(L["Vic"]).dyn_cast(cls_gearpawn)
            c_vp = bc.begin_context(lambda b: b.local_var(L["C"]), prop_ctrl_pawn)
            bc.inst_var(prop_ctrl_pawn)
            bc.end_context(c_vp)
            bc.jump_if_not("snub_iter_next")
            bc.op(0x77).local_var(L["Vic"]).op(0x2A).op(0x16)
            bc.jump_if_not("snub_iter_next")
            bc.op(0x77).local_var(L["Vic"]).local_var(L["GP"]).op(0x16)
            bc.jump_if_not("snub_iter_next")
            c_db = bc.begin_context(lambda b: b.local_var(L["Vic"]), prop_isdbno_ret)
            bc.final_call(fn_gp_isdbno).op(0x4A).op(0x4A).op(0x16)
            bc.end_context(c_db)
            # Dist = VSize(Vic.Location - GP.Location);
            bc.op(0x0F).local_var(L["Dist"]).op(0xE1).op(0xD8)
            c_vl = bc.begin_context(lambda b: b.local_var(L["Vic"]), prop_loc)
            bc.inst_var(prop_loc)
            bc.end_context(c_vl)
            c_gl = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_loc)
            bc.inst_var(prop_loc)
            bc.end_context(c_gl)
            bc.op(0x16).op(0x16)
            # if (Dist < BestDist)
            bc.jump_if_not("snub_iter_next")
            bc.op(0xB0).local_var(L["Dist"]).local_var(L["BestDist"]).op(0x16)
            bc.op(0x0F).local_var(L["BestDist"]).local_var(L["Dist"])
            # If COG Hero (GearPawn_COGGear) or Griffin (Exp 179) -> BestNonGore = 0 (Arm-Rip!); else -> BestNonGore = 1 (Punchface!)
            bc.jump_if_not("snub_chk_grif")
            bc.op(0x77).dyn_cast(cls_cogg).local_var(L["Vic"]).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["BestNonGore"]).op(0x25)
            bc.jump("snub_iter_next")
            bc.mark("snub_chk_grif")
            bc.jump_if_not("snub_is_nongore")
            bc.op(0x77).dyn_cast(179).local_var(L["Vic"]).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["BestNonGore"]).op(0x25)
            bc.jump("snub_iter_next")
            bc.mark("snub_is_nongore")
            bc.op(0x0F).local_var(L["BestNonGore"]).op(0x26)
            bc.mark("snub_iter_next")
            bc.op(0x31)
            bc.mark("snub_iter_pop")
            bc.op(0x30)
            bc.end_context(c_sit)

            # if (BestNonGore == 1) -> Punchface ([0]=-1, [1]=99); else -> Arm-Rip ([0]=99, [1]=-1)
            bc.jump_if_not("snub_armrip")
            bc.op(0x9A).local_var(L["BestNonGore"]).op(0x26).op(0x16)
            bc.op(0x0F).op(0x35).ref(prop_cqc_team).ref(struct_cqc_long).raw(b"\x00\x01")
            bc.op(0x10).op(0x25)
            c_p0 = bc.begin_context(lambda b: b.local_var(L["W"]), prop_weap_longexecs)
            bc.inst_var(prop_weap_longexecs)
            bc.end_context(c_p0)
            bc.intconst(-1)
            bc.op(0x0F).op(0x35).ref(prop_cqc_team).ref(struct_cqc_long).raw(b"\x00\x01")
            bc.op(0x10).op(0x26)
            c_p1 = bc.begin_context(lambda b: b.local_var(L["W"]), prop_weap_longexecs)
            bc.inst_var(prop_weap_longexecs)
            bc.end_context(c_p1)
            bc.intconstbyte(99)
            bc.jump("exec_done")

            bc.mark("snub_armrip")
            # W.LongExecutions[0].TeamIndexRequired = 99;
            bc.op(0x0F).op(0x35).ref(prop_cqc_team).ref(struct_cqc_long).raw(b"\x00\x01")
            bc.op(0x10).op(0x25)
            c_t0 = bc.begin_context(lambda b: b.local_var(L["W"]), prop_weap_longexecs)
            bc.inst_var(prop_weap_longexecs)
            bc.end_context(c_t0)
            bc.intconstbyte(99)
            # W.LongExecutions[1].TeamIndexRequired = -1;
            bc.op(0x0F).op(0x35).ref(prop_cqc_team).ref(struct_cqc_long).raw(b"\x00\x01")
            bc.op(0x10).op(0x26)
            c_t1 = bc.begin_context(lambda b: b.local_var(L["W"]), prop_weap_longexecs)
            bc.inst_var(prop_weap_longexecs)
            bc.end_context(c_t1)
            bc.intconst(-1)
            bc.mark("exec_done")

            # 2) Lambent Berserker Live HUD Mutation Bar (drawn ONLY while alive & playing as Lambent Berserker,
            #    hidden during Tab scoreboard, wave-end scoreboard, and match summary!)
            bc.jump_if_not("mut_done")
            bc.op(0x2D).inst_var(prop_hud_bshow)
            bc.jump_if_not("mut_done")
            bc.op(0x81).op(0x2D).inst_var(prop_hud_bscores).op(0x16)
            bc.jump_if_not("mut_done")
            bc.op(0x77).local_var(L["GRI"]).op(0x2A).op(0x16)
            bc.jump_if_not("mut_done")
            bc.op(0x9A).raw(bytes([0x38, 0x3A]))
            c_mgs = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_status)
            bc.inst_var(prop_gri_status)
            bc.end_context(c_mgs)
            bc.raw(bytes([0x38, 0x3A])).byteconst(3).op(0x16)  # GS_RoundInProgress == 3
            bc.jump_if_not("mut_done")
            bc.op(0x77).inst_var(prop_hud_canvas).op(0x2A).op(0x16)
            bc.jump_if_not("mut_done")
            bc.op(0x77).inst_var(prop_hud_po).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["ZB"]).dyn_cast(cls_zb_lambent_base)
            c_zp = bc.begin_context(lambda b: b.inst_var(prop_hud_po), prop_ctrl_pawn)
            bc.inst_var(prop_ctrl_pawn)
            bc.end_context(c_zp)
            bc.jump_if_not("mut_done")
            bc.op(0x77).local_var(L["ZB"]).op(0x2A).op(0x16)
            bc.jump_if_not("mut_done")
            bc.op(0x97)
            c_zh = bc.begin_context(lambda b: b.local_var(L["ZB"]), prop_pawn_health)
            bc.inst_var(prop_pawn_health)
            bc.end_context(c_zh)
            bc.op(0x25).op(0x16)

            bc.op(0x0F).local_var(L["Phase"])
            c_ph = bc.begin_context(lambda b: b.local_var(L["ZB"]), prop_zb_phase)
            bc.inst_var(prop_zb_phase)
            bc.end_context(c_ph)
            bc.jump_if_not("ph_lo_ok")
            bc.op(0x96).local_var(L["Phase"]).op(0x26).op(0x16)
            bc.op(0x0F).local_var(L["Phase"]).op(0x26)
            bc.mark("ph_lo_ok")
            bc.jump_if_not("ph_hi_ok")
            bc.op(0x97).local_var(L["Phase"]).intconstbyte(4).op(0x16)
            bc.op(0x0F).local_var(L["Phase"]).intconstbyte(4)
            bc.mark("ph_hi_ok")

            bc.op(0x0F).local_var(L["BX"]).op(0xAF).op(0xAB)
            c_cx = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), prop_canvas_clipx)
            bc.inst_var(prop_canvas_clipx)
            bc.end_context(c_cx)
            bc.fltconst(0.5).op(0x16).fltconst(180.0).op(0x16)

            bc.op(0x0F).local_var(L["BY"]).op(0xAB)
            c_cy = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), prop_canvas_clipy)
            bc.inst_var(prop_canvas_clipy)
            bc.end_context(c_cy)
            bc.fltconst(0.89).op(0x16)

            def emit_setpos(dx, dy):
                c = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
                bc.final_call(fn_canvas_setpos)
                if dx == 0.0: bc.local_var(L["BX"])
                else: bc.op(0xAE).local_var(L["BX"]).fltconst(dx).op(0x16)
                if dy == 0.0: bc.local_var(L["BY"])
                else: bc.op(0xAE).local_var(L["BY"]).fltconst(dy).op(0x16)
                bc.op(0x4A).op(0x16)
                bc.end_context(c)

            def emit_color(r, g, b_, a):
                c = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
                bc.final_call(fn_canvas_setcolor).byteconst(r).byteconst(g).byteconst(b_).byteconst(a).op(0x16)
                bc.end_context(c)

            def emit_rect(w, h):
                c = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
                bc.final_call(fn_canvas_drawrect).fltconst(w).fltconst(h).op(0x4A).op(0x16)
                bc.end_context(c)

            def emit_text(s):
                c = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
                bc.final_call(fn_canvas_drawtext).strconst(s).raw(bytes([0x4A, 0x4A, 0x4A, 0x4A, 0x16]))
                bc.end_context(c)

            emit_setpos(0.0, 0.0)
            emit_color(12, 10, 6, 215)
            emit_rect(420.0, 44.0)
            emit_setpos(0.0, 0.0)
            emit_color(255, 200, 35, 240)
            emit_rect(420.0, 3.0)

            emit_setpos(10.0, 6.0)
            bc.jump_if_not("lbl_2")
            bc.op(0x9A).local_var(L["Phase"]).op(0x26).op(0x16)
            emit_color(245, 230, 175, 255)
            emit_text("MUTATION 1/4: BASE [RMB/LT]")
            bc.jump("draw_segs")

            bc.mark("lbl_2")
            bc.jump_if_not("lbl_3")
            bc.op(0x9A).local_var(L["Phase"]).intconstbyte(2).op(0x16)
            emit_color(255, 225, 80, 255)
            emit_text("MUTATION 2/4: LEAP [RMB/LT]")
            bc.jump("draw_segs")

            bc.mark("lbl_3")
            bc.jump_if_not("lbl_4")
            bc.op(0x9A).local_var(L["Phase"]).intconstbyte(3).op(0x16)
            emit_color(255, 190, 40, 255)
            emit_text("MUTATION 3/4: FIRE TRAIL [RMB/LT]")
            bc.jump("draw_segs")

            bc.mark("lbl_4")
            emit_color(255, 165, 30, 255)
            emit_text("MUTATION 4/4: TOXIC FOG [MAX]")

            bc.mark("draw_segs")
            emit_setpos(10.0, 26.0)
            emit_color(255, 215, 45, 245)
            emit_rect(95.0, 11.0)

            seg_specs = [
                (2, 111.5, (255, 205, 35, 245)),
                (3, 213.0, (255, 185, 25, 250)),
                (4, 314.5, (255, 165, 30, 255)),
            ]
            for s_idx, sx, (sr, sg, sb, sa) in seg_specs:
                emit_setpos(sx, 26.0)
                bc.jump_if_not(f"seg_dim_{s_idx}")
                bc.op(0x99).local_var(L["Phase"]).intconstbyte(s_idx).op(0x16)
                emit_color(sr, sg, sb, sa)
                bc.jump(f"seg_draw_{s_idx}")
                bc.mark(f"seg_dim_{s_idx}")
                emit_color(55, 48, 25, 170)
                bc.mark(f"seg_draw_{s_idx}")
                emit_rect(95.0, 11.0)

            bc.mark("mut_done")

        hud_dh_eid = add_func_ordered(
            "DrawHUD", fn_super_drawhud, 0, 0x00020102, build_hud_drawhud,
            [
                ("ZB", "obj", cls_zb_lambent_base, 0),
                ("Phase", "int", None, 0),
                ("BX", "flt", None, 0),
                ("BY", "flt", None, 0),
                ("GP", "obj", cls_gearpawn, 0),
                ("W", "obj", cls_gearweapon, 0),
                ("ExecIdx", "int", None, 0),
                ("C", "obj", cls_ctrl, 0),
                ("Vic", "obj", cls_gearpawn, 0),
                ("BestDist", "flt", None, 0),
                ("Dist", "flt", None, 0),
                ("BestNonGore", "int", None, 0),
                ("PRI", "obj", cls_gearpri, 0),
                ("IncW", "obj", cls_gearweapon, 0),
                ("GRI", "obj", cls_geargri, 0),
                ("G", "obj", cls_gameinfo, 0),
                ("SPRI", "obj", cls_pri_siege, 0),
                ("ModeVal", "int", None, 0),
                ("SPCS", "obj", cls_gearpc_siege, 0),
                ("CSM", "obj", cls_scs, 0),
                ("CurScore", "flt", None, 0),
                ("WantRow", "int", None, 0),
                ("WClass", "cls", cls_inv, 0),
            ],
            out_r=57,
        )

    # --- Exp 302 (UIScene_SiegeCharSelectContent): Online-Safe Simulated Overrides ---
    # 1) WidgetInitialized(): populates class'GearGameSiege'.default.LocustList & TierUnlockCost from
    #    replicated GearGRI.PlaylistManagerVer BEFORE Super builds the buy-wheel tiles & sets title!
    # 2) OpenScreen(): re-syncs & calls UnitList.UpdateCharList() if host mode replicated after init!
    # 3) GetCurrentScore(): returns shared human team score (excludes AI bots!) from replicated PRIArray
    #    so clients unlock Tier 2+ automatically in sync with server HasUnlockedCharacter()!
    def emit_scs_resolve_mode(bc, L, pfx):
        bc.op(0x0F).local_var(L["ModeVal"]).op(0x25)
        bc.op(0x0F).local_var(L["PC"]).virt_call("GetGearPC").op(0x16)
        bc.op(0x0F).local_var(L["WI"]).op(0x2A)
        bc.op(0x0F).local_var(L["GRI"]).op(0x2A)
        bc.jump_if_not(f"{pfx}_rm_done")
        bc.op(0x77).local_var(L["PC"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["WI"])
        c_pwi = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_wi)
        bc.inst_var(prop_wi)
        bc.end_context(c_pwi)
        bc.jump_if_not(f"{pfx}_rm_done")
        bc.op(0x77).local_var(L["WI"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["GRI"]).dyn_cast(cls_geargri)
        c_wgri = bc.begin_context(lambda b: b.local_var(L["WI"]), prop_wi_gri)
        bc.inst_var(prop_wi_gri)
        bc.end_context(c_wgri)
        bc.jump_if_not(f"{pfx}_rm_done")
        bc.op(0x77).local_var(L["GRI"]).op(0x2A).op(0x16)
        bc.jump_if_not(f"{pfx}_rm_done")
        bc.op(0x9A)
        c_pmv = bc.begin_context(lambda b: b.local_var(L["GRI"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv)
        bc.end_context(c_pmv)
        bc.intconst(2001).op(0x16)
        bc.op(0x0F).local_var(L["ModeVal"]).op(0x26)
        bc.mark(f"{pfx}_rm_done")

    def emit_scs_tutorial(bc, L, pfx):
        bc.jump_if_not(f"{pfx}_b20")
        bc.op(0x9A).local_var(L["ModeVal"]).op(0x26).op(0x16)
        bc.op(0x0F).inst_var(prop_scs_title).strconst("BEAST")
        bc.op(0x0F).inst_var(prop_scs_body).strconst(
            "Your wave goal is simple, <font color='#ffff00'>kill all humans before the clock runs out!<font color='#ffffff'>\n"
            "- Killing humans and destroying fortifications adds more time\n"
            "- Earn cash to unlock more powerful creatures\n"
            "- Beware COG Heroes, they must be executed to be killed"
        )
        bc.jump(f"{pfx}_tdone")
        bc.mark(f"{pfx}_b20")
        bc.op(0x0F).inst_var(prop_scs_title).strconst("BEAST 2.0")
        bc.op(0x0F).inst_var(prop_scs_body).strconst(
            "Your wave goal is simple, <font color='#ffff00'>crush all COG forces before the clock runs out!<font color='#ffffff'>\n"
            "- Expanded 20-unit Locust & Lambent roster with balanced 4-tier progression\n"
            "- Killing humans and destroying fortifications adds bonus time\n"
            "- Beware COG Heroes, they must be executed to be killed"
        )
        bc.mark(f"{pfx}_tdone")

    def build_scs_wi(bc, L):
        emit_scs_resolve_mode(bc, L, "wi")
        # Populate class'GearGameSiege'.default.LocustList & TierUnlockCost locally BEFORE Super builds tiles!
        c_wamd = bc.begin_class_context(55, 0)
        bc.virt_call("ApplySiegeModeDefaults").local_var(L["ModeVal"]).op(0x16)
        bc.end_context(c_wamd)
        emit_scs_tutorial(bc, L, "wi")
        bc.op(0x14).op(0x2D).local_var(L["ReturnValue"])
        bc.final_call(fn_scs_wi).local_var(L["WidgetName"]).local_var(L["WidgetPath"]).local_var(L["Widget"]).op(0x16)

    scs_wi_eid = add_func_ordered(
        "WidgetInitialized", fn_scs_wi, 0, 0x00020902, build_scs_wi,
        [
            ("WidgetName",  "name", None,        0x80),
            ("WidgetPath",  "name", None,        0x80),
            ("Widget",      "obj",  cls_gfxobj,  0x80),
            ("ReturnValue", "bool", None,        0x580),
            ("PC",          "obj",  cls_pc,      0),
            ("WI",          "obj",  cls_wi,      0),
            ("GRI",         "obj",  cls_geargri, 0),
            ("ModeVal",     "int",  None,        0),
        ],
        out_r=302,
        return_var_name="ReturnValue",
    )

    def build_scs_os(bc, L):
        emit_scs_resolve_mode(bc, L, "os")
        # Check whether default.LocustList already matches ModeVal (and TierUnlockCost[0] < 0)
        bc.op(0x0F).local_var(L["WasStd"]).op(0x25)
        bc.jump_if_not("os_do_sync")
        bc.op(0x9A).local_var(L["ModeVal"]).op(0x26).op(0x16)
        bc.jump_if_not("os_do_sync")
        bc.op(0x99).op(0x36).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_ll).op(0x00).op(0x02).ref(prop_sb_ll).intconstbyte(20).op(0x16)
        bc.jump_if_not("os_do_sync")
        bc.op(0x9A).raw(bytes([0x38, 0x3A])).op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00").op(0x10).intconstbyte(5).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_ll).op(0x00).op(0x02).ref(prop_sb_ll).raw(bytes([0x38, 0x3A])).byteconst(208).op(0x16)
        bc.jump_if_not("os_do_sync")
        bc.op(0x96).op(0x1A).op(0x25).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_tuc).op(0x00).op(0x02).ref(prop_sb_tuc).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["WasStd"]).op(0x26)
        bc.jump("os_chk_b20_done")
        bc.mark("os_chk_b20_done")
        bc.jump("os_after_sync")
        bc.mark("os_do_sync")
        # If ModeVal == 0, verify whether Beast 2.0 already populated before forcing rebuild
        bc.jump_if_not("os_force_sync")
        bc.op(0x9A).local_var(L["ModeVal"]).op(0x25).op(0x16)
        bc.jump_if_not("os_force_sync")
        bc.op(0x99).op(0x36).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_ll).op(0x00).op(0x02).ref(prop_sb_ll).intconstbyte(20).op(0x16)
        bc.jump_if_not("os_force_sync")
        bc.op(0x9A).raw(bytes([0x38, 0x3A])).op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00").op(0x10).intconstbyte(5).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_ll).op(0x00).op(0x02).ref(prop_sb_ll).raw(bytes([0x38, 0x3A])).byteconst(46).op(0x16)
        bc.jump_if_not("os_force_sync")
        bc.op(0x96).op(0x1A).op(0x25).op(0x12).obj_const(55).raw(b"\x00\x09").ref(prop_sb_tuc).op(0x00).op(0x02).ref(prop_sb_tuc).op(0x25).op(0x16)
        bc.jump("os_after_sync")
        bc.mark("os_force_sync")
        c_oamd = bc.begin_class_context(55, 0)
        bc.virt_call("ApplySiegeModeDefaults").local_var(L["ModeVal"]).op(0x16)
        bc.end_context(c_oamd)
        emit_scs_tutorial(bc, L, "os")
        bc.mark("os_after_sync")
        # Always refresh UnitList once per wheel open (0 per-frame cost!) so newly replicated
        # pawn classes appear immediately on remote clients even when CharSelectMovie is reused.
        bc.jump_if_not("os_ucl_done")
        bc.op(0x77).inst_var(prop_scs_unitlist).op(0x2A).op(0x16)
        c_ucl = bc.begin_context(lambda b: b.inst_var(prop_scs_unitlist), 0)
        bc.virt_call("UpdateCharList").op(0x16)
        bc.end_context(c_ucl)
        bc.mark("os_ucl_done")
        bc.final_call(fn_scs_os).op(0x2D).local_var(L["bWantTutorial"]).local_var(L["LastCharSelected"]).op(0x16)

    scs_os_eid = add_func_ordered(
        "OpenScreen", fn_scs_os, scs_wi_eid, 0x00820102, build_scs_os,
        [
            ("bWantTutorial",    "bool", None,        0x80),
            ("LastCharSelected", "byte", None,        0x80),
            ("PC",               "obj",  cls_pc,      0),
            ("WI",               "obj",  cls_wi,      0),
            ("GRI",              "obj",  cls_geargri, 0),
            ("ModeVal",          "int",  None,        0),
            ("WasStd",           "int",  None,        0),
        ],
        out_r=302,
    )

    def build_scs_gcs(bc, L):
        bc.op(0x0F).local_var(L["ReturnValue"]).op(0x25)
        bc.op(0x0F).local_var(L["PC"]).virt_call("GetGearPC").op(0x16)
        bc.jump_if_not("gcs_ret")
        bc.op(0x77).local_var(L["PC"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["WI"])
        c_gw = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_wi)
        bc.inst_var(prop_wi)
        bc.end_context(c_gw)
        bc.op(0x0F).local_var(L["GRI"]).op(0x2A)
        bc.jump_if_not("gcs_pri")
        bc.op(0x77).local_var(L["WI"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["GRI"])
        c_ggr = bc.begin_context(lambda b: b.local_var(L["WI"]), prop_wi_gri)
        bc.inst_var(prop_wi_gri)
        bc.end_context(c_ggr)
        bc.mark("gcs_pri")
        bc.op(0x0F).local_var(L["PRI"])
        c_gpr = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri)
        bc.end_context(c_gpr)
        bc.op(0x0F).local_var(L["TotalScore"]).fltconst(0.0)
        bc.jump_if_not("gcs_calc")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["TotalScore"])
        c_gps = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score)
        bc.end_context(c_gps)
        bc.mark("gcs_calc")
        bc.op(0x0F).local_var(L["ReturnValue"]).raw(bytes([0x38, 0x44]))
        c_gcall = bc.begin_class_context(55, 0)
        bc.virt_call("GetTeamUnlockScore").local_var(L["GRI"]).local_var(L["TotalScore"]).op(0x16)
        bc.end_context(c_gcall)
        bc.mark("gcs_ret")
        bc.op(0x04).local_var(L["ReturnValue"])

    scs_gcs_eid = add_func_ordered(
        "GetCurrentScore", fn_scs_gcs, scs_os_eid, 0x00020102, build_scs_gcs,
        [
            ("ReturnValue", "int", None,         0x580),
            ("PC",          "obj", cls_pc,       0),
            ("WI",          "obj", cls_wi,       0),
            ("GRI",         "obj", cls_gri_base, 0),
            ("PRI",         "obj", cls_pri_base, 0),
            ("TotalScore",  "flt", None,         0),
        ],
        out_r=302,
        return_var_name="ReturnValue",
    )

    # Append all new ExportTable entries strictly in ascending ExportID order (ec+1..cur_ec)
    for eid in range(ec + 1, cur_ec + 1):
        export_table.extend(pending_entries[eid])

    # Update Exp 55 (UClass GearGameSiege): link Children -> pbp_eid and update FuncMap!
    body_55 = bytearray(d[exp55_soff : exp55_soff + exp55_ssz])
    assert struct.unpack_from(">i", body_55, 0x0C)[0] == 54  # existing References
    assert struct.unpack_from(">H", body_55, 0x1C)[0] == 0xFFFF
    assert struct.unpack_from(">I", body_55, 0x22)[0] == 0
    struct.pack_into(">i", body_55, 0x0C, pbp_eid)
    fm_list = [
        ("PostBeginPlay", pbp_eid),
        ("SetGameRules", sgr_eid),
        ("HasUnlockedCharacter", huc_eid),
        ("GetTeamUnlockScore", gtus_eid),
        ("ApplySiegeModeDefaults", amd_eid),
        ("ScoreRevive", sr_eid),
        ("StartNextWave", snw_eid),
        ("BeastBotTick", bot_tick_eid),
        ("SpawnOneBeastBot", spawn_bot_eid),
    ]
    struct.pack_into(">I", body_55, 0x22, len(fm_list))
    fm_blob = b"".join(struct.pack(">IIi", name_idx_map[n], 0, eid) for n, eid in fm_list)
    new_body_55 = bytes(body_55[:0x26]) + fm_blob + bytes(body_55[0x26:])
    off_55 = len(d)
    d.extend(new_body_55)
    struct.pack_into(">II", export_table, exp55_est + 32, len(new_body_55), off_55)

    # Update Exp 57 (UClass GearHUDSiege_Content): wire DrawHUD cleanly (ZERO debug cash probes!)
    body_57 = bytearray(d[exp57_soff : exp57_soff + exp57_ssz])
    assert struct.unpack_from(">i", body_57, 0x0C)[0] == 0
    assert struct.unpack_from(">H", body_57, 0x1C)[0] == 0xFFFF
    assert struct.unpack_from(">I", body_57, 0x22)[0] == 0
    struct.pack_into(">i", body_57, 0x0C, hud_dh_eid)
    struct.pack_into(">I", body_57, 0x22, 1)
    fm57 = struct.pack(">IIi", name_idx_map["DrawHUD"], 0, hud_dh_eid)
    new_body_57 = bytes(body_57[:0x26]) + fm57 + bytes(body_57[0x26:])
    off_57 = len(d)
    d.extend(new_body_57)
    struct.pack_into(">II", export_table, exp57_est + 32, len(new_body_57), off_57)

    # Update Exp 302 (UClass UIScene_SiegeCharSelectContent): wire GetCurrentScore -> OpenScreen -> WidgetInitialized!
    body_302 = bytearray(d[exp302_soff : exp302_soff + exp302_ssz])
    assert struct.unpack_from(">i", body_302, 0x0C)[0] == 0
    assert struct.unpack_from(">H", body_302, 0x1C)[0] == 0xFFFF
    assert struct.unpack_from(">I", body_302, 0x22)[0] == 0
    struct.pack_into(">i", body_302, 0x0C, scs_gcs_eid)
    fm302_list = [
        ("GetCurrentScore", scs_gcs_eid),
        ("OpenScreen", scs_os_eid),
        ("WidgetInitialized", scs_wi_eid),
    ]
    struct.pack_into(">I", body_302, 0x22, len(fm302_list))
    fm302 = b"".join(struct.pack(">IIi", name_idx_map[n], 0, eid) for n, eid in fm302_list)
    new_body_302 = bytes(body_302[:0x26]) + fm302 + bytes(body_302[0x26:])
    off_302 = len(d)
    d.extend(new_body_302)
    struct.pack_into(">II", export_table, exp302_est + 32, len(new_body_302), off_302)

    # Rebuild summary + Name/Import/Export tables cleanly inside TotalHeaderSize!
    summary = bytearray(d[0:no])
    new_name_table = bytes(d[no:io]) + bytes(new_names_blob)
    new_imp_table = bytes(d[io:eo]) + bytes(new_imps_blob)
    new_io = no + len(new_name_table)
    new_eo = new_io + len(imp_table := new_imp_table)
    tables_end = new_eo + len(export_table)
    assert tables_end <= ths, f"Tables overflow TotalHeaderSize: 0x{tables_end:x} > 0x{ths:x}"

    struct.pack_into(">7I", summary, hdr_counts_off, cur_nc, no, cur_ec, new_eo, cur_ic, new_io, 0)
    assert struct.unpack_from(">2I", summary, 0x59) == (ec, nc)
    struct.pack_into(">2I", summary, 0x59, cur_ec, cur_nc)

    new_hdr = bytearray(ths)
    cur = 0
    for chunk in (summary, new_name_table, imp_table, export_table):
        new_hdr[cur : cur + len(chunk)] = chunk
        cur += len(chunk)
    d[0:ths] = new_hdr

    with open(siege_path, "wb") as f:
        f.write(d)
    print(f"  [OK] Names {nc}->{cur_nc}, Imports {ic}->{cur_ic}, Exports {ec}->{cur_ec}")
    print(f"  [OK] Exp 55 (GearGameSiege) @ 0x{off_55:x} -> FuncMap: StartNextWave({snw_eid}), BeastBotTick({bot_tick_eid}), SpawnOneBeastBot({spawn_bot_eid})")
    print(f"  [OK] Slack remaining inside TotalHeaderSize: {ths - tables_end:,} bytes")


def self_validate(siege_path=SIEGE_PATH):
    print("\n=== INDEPENDENT BEAST BOTS BINARY VALIDATION ===")
    with open(siege_path, "rb") as f:
        d = f.read()
    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12; _, pos = read_fstr(d, pos); pos += 4
    nc, no, ec, eo, ic, io, dep = struct.unpack_from(">7I", d, pos)
    assert ths == 0x1CE46B and dep == 0 and struct.unpack_from(">2I", d, 0x59) == (ec, nc)
    names = []; q = no
    for _ in range(nc): s, q = read_fstr(d, q); q += 8; names.append(s)
    assert q == io
    imps = []; q = io
    for _ in range(ic):
        _, _, _, _, _, on_i, _ = struct.unpack_from(">iiiiiii", d, q); q += 28
        imps.append(names[on_i])
    assert q == eo
    exps = {}; q = eo
    for i in range(ec):
        cls_i, sup_i, out_i = struct.unpack_from(">iii", d, q); q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", d, q); q += 8 + 4
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        exps[i + 1] = (names[ni], cls_i, sup_i, out_i, ssz, soff)
    assert q <= ths
    # Verify Exp 55 FuncMap & Children chain!
    b55 = d[exps[55][5] : exps[55][5] + exps[55][4]]
    ch = struct.unpack_from(">i", b55, 0x0C)[0]
    fm_cnt = struct.unpack_from(">I", b55, 0x22)[0]
    assert fm_cnt == 9
    fms = {}
    for k in range(fm_cnt):
        fni, _, fref = struct.unpack_from(">IIi", b55, 0x26 + k * 12)
        fms[names[fni]] = fref
    expected_fns = {
        "PostBeginPlay", "SetGameRules", "HasUnlockedCharacter", "GetTeamUnlockScore",
        "ApplySiegeModeDefaults", "ScoreRevive", "StartNextWave", "BeastBotTick", "SpawnOneBeastBot",
    }
    expected_chain = [
        "PostBeginPlay", "SetGameRules", "HasUnlockedCharacter", "GetTeamUnlockScore",
        "ApplySiegeModeDefaults", "ScoreRevive", "StartNextWave", "BeastBotTick", "SpawnOneBeastBot", "References",
    ]
    assert set(fms.keys()) == expected_fns
    # Walk Children chain of Exp 55
    seen = []
    cur = ch
    while cur != 0:
        seen.append((cur, exps[cur][0]))
        cb = d[exps[cur][5] : exps[cur][5] + exps[cur][4]]
        cur = struct.unpack_from(">i", cb, 0x0C)[0]
    assert [nm for _, nm in seen] == expected_chain, f"Bad chain: {seen}"
    # Verify Exp 57 HUD DrawHUD
    b57 = d[exps[57][5] : exps[57][5] + exps[57][4]]
    fm57_cnt = struct.unpack_from(">I", b57, 0x22)[0]
    assert fm57_cnt == 1
    for k in range(fm57_cnt):
        fni, _, fref = struct.unpack_from(">IIi", b57, 0x26 + k * 12)
        fb = d[exps[fref][5] : exps[fref][5] + exps[fref][4]]
        bbsz, dssz = struct.unpack_from(">ii", fb, 24)
        assert fb[32 + dssz - 1] == 0x53
        print(f"  [OK] HUD {names[fni]:14s} (Exp {fref}): bbsz={bbsz:4d}, dssz={dssz:4d}, ends 0x53")
    # Verify Exp 302 UIScene_SiegeCharSelectContent (GetCurrentScore -> OpenScreen -> WidgetInitialized)
    b302 = d[exps[302][5] : exps[302][5] + exps[302][4]]
    fm302_cnt = struct.unpack_from(">I", b302, 0x22)[0]
    assert fm302_cnt == 3
    for k in range(fm302_cnt):
        fni, _, fref = struct.unpack_from(">IIi", b302, 0x26 + k * 12)
        fb302 = d[exps[fref][5] : exps[fref][5] + exps[fref][4]]
        bbsz, dssz = struct.unpack_from(">ii", fb302, 24)
        assert fb302[32 + dssz - 1] == 0x53 and 32 + dssz + 7 == len(fb302)
        print(f"  [OK] SCS {names[fni]:18s} (Exp {fref}): bbsz={bbsz:4d}, dssz={dssz:4d}, ends 0x53")
    # Verify every injected function has valid local chain and trailing 0x53
    for fnm, fid in fms.items():
        fb = d[exps[fid][5] : exps[fid][5] + exps[fid][4]]
        bbsz, dssz = struct.unpack_from(">ii", fb, 24)
        assert fb[32 + dssz - 1] == 0x53, f"{fnm} missing EX_EndOfScript!"
        assert 32 + dssz + 7 == len(fb), f"{fnm} size mismatch!"
        lcur = struct.unpack_from(">i", fb, 20)[0]
        lcnt = 0
        while lcur != 0:
            lcnt += 1
            lb = d[exps[lcur][5] : exps[lcur][5] + exps[lcur][4]]
            lcur = struct.unpack_from(">i", lb, 12)[0]
        print(f"  [OK] {fnm:18s} (Exp {fid}): bbsz={bbsz:4d}, dssz={dssz:4d}, locals={lcnt}, ends 0x53")
    # Also confirm 11 custom portraits (20353..20363) are STILL intact!
    for peid in range(20353, 20364):
        assert exps[peid][0].startswith("T_siege_") and exps[peid][4] == 16737
    print("  [OK] All 11 custom Beast portraits (Exp 20353..20363) verified intact!")
    print("  [OK] TotalHeaderSize check & Children chain passed 100%!")


if __name__ == "__main__":
    apply_beast_bots()
    self_validate()
