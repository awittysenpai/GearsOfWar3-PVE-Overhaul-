"""
COGBox Horde 2.5 (v2) - Core Game Mode, COG Bot Squad, HUD & Scoreboard Engine
==============================================================================
Patches uncompressed seekfree GEARGAMEHORDE_SF.xxx with ZERO edits to startup-hashed
GearGame.xxx!

1. Exp 18 (Default__GearGameHorde):
   - Injects `bAlwaysAllowAwards = True` so Solo & Private Horde matches earn Ribbons.

2. Exp 17 (UClass GearGameContent.GearGameHorde) - 16 Clean UFunctions:
   Helpers:
     - GetHordeSetting(int Sid, int DefVal) -> int
     - ResolveBotChar(int Slot) -> int          (Squad presets w/ human dedup + 38 Custom COG Allies!)
     - ResolveBotDiff(int Slot) -> int          (Global Casual-Insane OR Per-Bot 1-4!)
     - SculptAllLists()                         (Horde 2.5 native bIsBoss Wave 5 Mini-Bosses + RAAM,
                                                 Frenzy 4-wave Boss compression,
                                                 Classic Horde authentic Gears 2 Locust — ZERO bosses!)
     - MakeClassicPickupsFree()                 (Classic Horde: no fortifications, no challenges,
                                                 ALL weapons/grenades/ammo boxes $0 FREE!)
     - HordeBotRepairTick()                     (3.0s loop: bots spend OWN cash ONLY on Red/Yellow
                                                 fortification repairs, never Green, never buying!)
     - HordeInteractTick()                      (0.25s loop: syncs mode + bot bIsDead + non-negative
                                                 team score, human-only Y/Q 30s countdown skip vote,
                                                 and Y/Q Home Base Flag dead-bot buy-back!)
     - HordeBotSync()                           (Dynamic slot clamping 5-Humans, bot spawning/respawns,
                                                 smart player revives, Classic enforcement!)
   Virtual Overrides:
     - SetGameRules() -> bool                   (Configures all 4 modes on self & default!)
     - SetNumBots()                             (Enables 1-4 friendly COG bots in Horde!)
     - InitGame(string Options, out string Err) (Remaps AIType_GeneralRaam -> RAAM_Beast_SF,
                                                 preserves RequestedBots; defers CoreSet sculpt!)
     - PostBeginPlay()                          (Syncs mode flag, Classic free pickups, starts loops!)
     - AddBot(opt int TeamIdx, opt int CharIdx) (Unique slot 0-3, human dedup, per-bot diff, InitialCash!)
     - StartNextWave()                          (Resets skip votes, sculpts lists, spawns/respawns bots!)
     - PostLogin(PlayerController NewPlayer)    (Dynamic friend join priority -> KickExtraBots!)
     - RoundEnded()                             (Awards surviving COG bots PersonalSurvivalBonus cash,
                                                 clamps Teams[0].Score >= 0!)

3. Exp 36 (UClass GearGameContent.GearHUDInvasion) - 2 Clean UFunctions:
     - DrawCash(BGX, BGY, BGW, Alpha)           (Hides $ Cash HUD completely in Classic Horde!)
     - DrawHUD()                                (Clears Boss banner in Classic Horde, stops countdown
                                                 instantaneously on Skip Vote, draws crisp prompts:
                                                 [Y / Q] SKIP COUNTDOWN (R/N),
                                                 [Y / Q] BUY BACK <Bot> ($Cost) at Home Base Flag,
                                                 and Horde 2.5 Wave 5 Mini-Boss tactical banner!)

4. Exp 231 (UClass GearGameContent.UIScene_EndOfRound_HordeContent) - 1 Clean UFunction:
     - InitializeWidgetValues()                 (Includes Team 0 COG bots on Wave Completed scoreboard
                                                 and in Survival Bonus survivor count!)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue3_bc import UE3BC, build_export_entry_68, read_fstr, self_test_builder

ROOT = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-horde-2.5"
SRC_HORDE = os.path.join(ROOT, r"build\uncompressed\GEARGAMEHORDE_SF.xxx")
DST_HORDE = os.path.join(ROOT, r"mod_src\Horde25\GearGame\CookedXbox360\GEARGAMEHORDE_SF.xxx")

# Mapping from Menu BOT 1-4 ALLY index (0..38) -> verified TU6 ECogMPCharacter enum value!
MENU_CHAR_TO_ECMP = [
    -1,  #  0: Random
     0,  #  1: Marcus           (CMPC_Marcus)
     3,  #  2: Dom              (CMPC_Dom)
     1,  #  3: Cole             (CMPC_Cole)
     2,  #  4: Baird            (CMPC_Baird)
     8,  #  5: Anya             (CMPC_Anya)
     6,  #  6: Sam              (CMPC_Sam)
     9,  #  7: Jace             (CMPC_Jace)
     5,  #  8: Dizzy            (CMPC_Dizzy)
     4,  #  9: C. Carmine       (CMPC_Carmine)
    34,  # 10: B. Carmine       (CMPC_BCarmine)
    19,  # 11: A. Carmine       (CMPC_ACarmine)
    11,  # 12: Onyx Guard       (CMPC_OnyxGuard)
    33,  # 13: Hoffman          (CMPC_Hoffman)
    13,  # 14: Bernie           (CMPC_Bernie)
     7,  # 15: Prescott         (CMPC_Prescott)
    32,  # 16: Adam Fenix       (CMPC_AdamFenix)
    12,  # 17: Griffin          (CMPC_Griffin)
    25,  # 18: COG Gear         (CMPC_Redshirt)
    26,  # 19: Golden Gear      (CMPC_RedshirtGold)
    21,  # 20: Marcus (G2)      (CMPC_MarcusG2)
    23,  # 21: Dom (G2)         (CMPC_DomG2)
    24,  # 22: Cole (G2)        (CMPC_ColeG2)
    22,  # 23: Baird (G2)       (CMPC_BairdG2)
    14,  # 24: Commando Dom     (CMPC_DomCommando)
    17,  # 25: Barrick          (CMPC_Barrick - DLC3)
    35,  # 26: Valera           (CMPC_Valera - DLC3)
    36,  # 27: Tai              (CMPC_Tai - DLC3)
    20,  # 28: Minh             (CMPC_Minh - DLC3)
    10,  # 29: Cole Train       (CMPC_ColeThrashball)
    18,  # 30: Mechanic Baird   (CMPC_BairdWorker)
    15,  # 31: Superstar Cole   (CMPC_ColeCiv)
    16,  # 32: Unarmored Marcus (CMPC_MarcusNoArmor)
    31,  # 33: Civilian Anya    (CMPC_AnyaBackpack)
    27,  # 34: Big Rig Dizzy    (CMPC_DizzyFarmer)
    30,  # 35: Cole Train LE    (CMPC_ColeThrashballLE)
    29,  # 36: Mechanic Baird LE (CMPC_BairdWorkerLE)
    28,  # 37: Commando Dom LE  (CMPC_DomCommandoLE)
    37,  # 38: Recruit Clayton  (CMPC_ClassicCCarmine - DLC)
]

# Squad Presets (Id=9): (slot0, slot1, slot2, slot3, dedup_backup_char or -1 if intentional dupes)
SQUAD_PRESETS = {
    1: ((0,  3,  1,  2),  8),   # Delta Squad: Marcus, Dom, Cole, Baird (dedup -> Anya)
    2: ((21, 23, 24, 22), 8),   # Classic Delta: G2 Marcus, Dom, Cole, Baird (dedup -> Anya)
    3: ((8,  6,  9,  5),  0),   # Delta-Two: Anya, Sam, Jace, Dizzy (dedup -> Marcus)
    4: ((4,  34, 19, 25), 26),  # Carmine Squad: Clayton, Ben, Anthony, COG Gear (dedup -> Golden Gear)
    5: ((11, 11, 11, 11), -1),  # Onyx Guards: 4x Onyx Guard (dupes intentional)
    6: ((33, 13, 7,  32), 11),  # Old Guard: Hoffman, Bernie, Prescott, Adam Fenix (dedup -> Onyx Guard)
    7: ((17, 35, 36, 20), 9),   # Zeta Squad: Barrick, Valera, Tai, Minh (dedup -> Jace)
}

# Gears 3-only enemy types to disable in Classic Horde (Gears 2 throwback)
CLASSIC_BAN_TYPES = (
    53,   # AIType_FlyingSecurityBot
    12,   # AIType_Serapede
    98,   # AIType_CorpserLarvaUnderground
    84,   # AIType_SavageBoomer
    83,   # AIType_SavageDrone
    61,   # AIType_LocustSpeedy
    96,   # AIType_NakedTicker
    180,  # AIType_SavageTheronWithCleaver
    85,   # AIType_KantusArmored
)

MUT_HP  = "GearGame.GearMut_ExtraLocustHealth"
MUT_ACC = "GearGame.GearMut_LocustAccuracyMultiplier"
MUT_DMG = "GearGame.GearMut_COGDmgTakenMult"

# Dev Mode (M == 4) Wave 5 mini-boss test override: "GOLD", "SAVAGE", or "RANDOM" (Horde 2.5 M==0 ALWAYS rotates all 3!)
DEV_W5_TEST_BOSS = "RANDOM"
# Dev Mode (M == 4) Wave 10 boss test override: "MYRRAH", "RAAM", or "RANDOM" (Horde 2.5 M==0 is W10-40 normal/RAAM, W50 Myrrah!)
DEV_W10_TEST_BOSS = "RANDOM"


def apply_horde_core(src_path=SRC_HORDE, dst_path=DST_HORDE):
    self_test_builder()
    print(f"\n=== Patching {os.path.basename(src_path)} for COGBox Horde 2.5 (v2) ===")
    with open(src_path, "rb") as f:
        d = bytearray(f.read())

    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0, "Source GEARGAMEHORDE_SF.xxx must be uncompressed!"
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", d, pos)
    assert all(b == 0 for b in d[dep_off:ths]), "GEARGAMEHORDE_SF DependsMap unexpectedly non-empty!"

    names = []; name_flags = []; q = no
    for _ in range(nc):
        s, q = read_fstr(d, q)
        nf = struct.unpack_from(">Q", d, q)[0]; q += 8
        names.append(s); name_flags.append(nf)
    assert q == io
    name_idx_map = {s: i for i, s in enumerate(names)}
    std_nf = name_flags[name_idx_map["None"]]
    none_ni = name_idx_map["None"]

    imp_by_key = {}; q = io
    for i in range(ic):
        _, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", d, q); q += 28
        imp_by_key[(names[cn_i], out_i, names[on_i])] = -(i + 1)
    assert q == eo

    core_pkg = imp_by_key[("Package", 0, "Core")]
    eng_pkg  = imp_by_key[("Package", 0, "Engine")]
    gg_pkg   = imp_by_key[("Package", 0, "GearGame")]
    cls_obj_core = imp_by_key[("Class", core_pkg, "Object")]
    cls_actor    = imp_by_key[("Class", eng_pkg, "Actor")]
    cls_gameinfo = imp_by_key[("Class", eng_pkg, "GameInfo")]
    cls_gearai   = imp_by_key[("Class", gg_pkg, "GearAI")]
    cls_horde_b  = imp_by_key[("Class", gg_pkg, "GearGameHorde_Base")]

    core_ni = name_idx_map["Core"]
    new_names_blob = bytearray()
    new_imps_blob = bytearray()
    cur_nc = nc; cur_ic = ic

    def ensure_name(s):
        nonlocal cur_nc
        if s in name_idx_map:
            return name_idx_map[s]
        idx = cur_nc; cur_nc += 1
        name_idx_map[s] = idx
        raw = s.encode("latin1") + b"\x00"
        new_names_blob.extend(struct.pack(">i", len(raw)) + raw + struct.pack(">Q", std_nf))
        return idx

    def ensure_import(cls_nm, out_ref, obj_nm):
        nonlocal cur_ic
        key = (cls_nm, out_ref, obj_nm)
        if key in imp_by_key:
            return imp_by_key[key]
        cn_i = ensure_name(cls_nm); on_i = ensure_name(obj_nm)
        cur_ic += 1; imp_ref = -cur_ic
        imp_by_key[key] = imp_ref
        new_imps_blob.extend(struct.pack(">II II i II", core_ni, 0, cn_i, 0, out_ref, on_i, 0))
        return imp_ref

    # Ensure all FNames we need (58+ KB slack in GEARGAMEHORDE_SF.xxx!)
    for nm in (
        "bAlwaysAllowAwards",
        # Exp 17 GearGameHorde UFunctions
        "GetHordeSetting", "ResolveBotChar", "ResolveBotDiff",
        "SculptAllLists", "MakeClassicPickupsFree",
        "HordeBotRepairTick", "HordeInteractTick", "HordeVulcanTick", "HordeBotSync",
        "SetGameRules", "SetNumBots", "InitGame", "PostBeginPlay",
        "AddBot", "StartNextWave", "PostLogin", "RoundEnded", "NotifyKilled",
        # Exp 36 GearHUDInvasion & Exp 231 UIScene_EndOfRound_HordeContent UFunctions
        "DrawCash", "DrawHUD", "SignalStartofRoundOrMatch", "InitializeWidgetValues",
        # Params / Locals
        "Sid", "DefVal", "Slot", "ReturnValue", "Options", "ErrorMessage",
        "TeamIdx", "CharIdx", "NewPlayer", "CurGRI",
        "Killer", "Killed", "KilledPawn", "DamageType", "Bonus",
        "BackgroundX", "BackgroundY", "BackGroundWidth", "OverallAlpha",
        "GS", "V", "M", "I", "J", "K", "T", "S", "Cost", "WaveN", "Cnt", "Ready",
        "Pct", "XL", "YL", "DX", "DY", "Txt", "bUsed", "bRed", "bNear",
        "List", "AI", "Bot", "DeadBot", "DeadHuman", "NotifyPC", "TargetPRI", "PRI", "HPRI", "PC", "C", "GP",
        "EAI", "NewAI", "AICls",
        "WPF", "AC", "Fort", "BestFort", "Flag", "Team0", "GRIH", "G", "P",
        "B0", "B1", "B2", "B3",
        "bBought",
        # Virtual calls & FName literals
        "GetGameSettingsObject", "GetStringSettingValue", "SetFortificationPlacement",
        "RestartPlayer", "KickExtraBots", "GetConditionPct", "GetRepairCost", "Repair",
        "EndDeploymentPhase", "PlayEnemySpawnWarning", "GetGRI",
        "ClearDeathVariables", "UnPossess", "ClientPlaySound",
        "ChangeTeam", "Possess", "SetSquadName", "Horde",
        "Fortification", "CoreSet", "Queen", "Savage", "LambentWithZerker", "LambentWithGunker",
        "GearPawn_LocustGeneralRaam", "GearAI_GeneralRaam",
        "GearPawn_LocustEliteTheron", "GearAI_EliteTheron",
        "GearPawn_LocustEliteBoomerFlail", "GearAI_Boomer_Shield_Elite",
        "GearAI_Theron", "GearAI_Boomer_Shield",
        # Option A: Savage & Royal Enemy Overhaul (MPCH_* skins + loadouts!)
        "GearPawn_LocustKantusSavageMP",
        "GearPawn_LocustSavGrenEliteMP",
        "GearPawn_LocustSavMarauderMP",
        "GearPawn_SavageTheronBlackMP",
        "GearAI_Hunter",
        "GearWeap_LocustBurstPistol",
        "GearWeap_InkGrenade",
        "GearWeap_Shotgun",
        "GearWeap_FragGrenade",
        "GearWeap_LocustAssaultRifle",
        "GearWeap_Bow",
        "GearWeap_SniperRifle",
        # Option C: Queen Myrrah Boss Wave (MPCH_LocustMyrrahMP_SF)
        "GearPawn_LocustMyrrahMP",
        "GearWeap_LocustPistol",
        "GearPawn_LocustPalaceGuardRider",
        # Option B: Gold Bounty Hunters (MPCH_LocustDrone2GoldMP_SF + MPCH_LocustHunterGoldMP_SF)
        "GearPawn_LocustDrone2GoldMP",
        "GearPawn_LocustHunterGoldMP",
        # Savage & Royal Polish (MP glow strip + agility + Butcher HP)
        "GearPawn_LocustBoomerButcher",
        "SetVectorParameterValue",
        "SetScalarParameterValue",
        "SetGroundSpeedModifier",
        "EmisMult",
        "EmisColor",
        "EmissiveColor",
        "RimLightColor",
        "Emis_Intensity",
        "Res Color",
        "ResIntensity",
        "TeamColor",
        "RimColor",
        "MIC",
        "GPInf",
        "ZeroLC",
        # Vulcan Co-Op Bot Loader AI & Dev Mode test spawn
        "Pickup_Vulcan",
        "GiveTo",
        "SetMoveGoal",
        "InitAmmoBoxBehavior",
        "bHasVulcan",
        "bHumanHasMG",
        "Sync",
        "HumanGP",
        "BotGP",
        "BestBot",
        "BestDist",
        "Dist",
        "Part",
        "DP",
        "Drop",
        "SpawnLoc",
        "SetTether",
        "Fwd",
        "Right",
        "Up",
        # Client-side controller voting & mode default sync
        "PCMP",
        "GPC",
        "bVote",
        "VoteCode",
        "ConsecutiveMatchesPlayed",
        "ServerSetConsecutiveMatchesPlayed",
        "bForceNetUpdate",
        "Winner",
        "TotalScore",
        "GearTeamInfo",
        "GTeam0",
        "bPay",
    ):
        ensure_name(nm)

    # Core classes & Object members
    cls_class    = ensure_import("Class", core_pkg, "Class")
    cls_func     = ensure_import("Class", core_pkg, "Function")
    cls_int      = ensure_import("Class", core_pkg, "IntProperty")
    cls_flt      = ensure_import("Class", core_pkg, "FloatProperty")
    cls_byte     = ensure_import("Class", core_pkg, "ByteProperty")
    cls_bool     = ensure_import("Class", core_pkg, "BoolProperty")
    cls_str      = ensure_import("Class", core_pkg, "StrProperty")
    cls_objprop    = ensure_import("Class", core_pkg, "ObjectProperty")
    cls_clsprop    = ensure_import("Class", core_pkg, "ClassProperty")
    cls_structprop = ensure_import("Class", core_pkg, "StructProperty")
    prop_obj_nm    = ensure_import("NameProperty", cls_obj_core, "Name")
    prop_obj_cls   = ensure_import("ClassProperty", cls_obj_core, "Class")
    fn_findobj     = ensure_import("Function", cls_obj_core, "FindObject")
    st_qword       = ensure_import("ScriptStruct", cls_obj_core, "QWord")
    prop_qw_a      = ensure_import("IntProperty", st_qword, "A")
    st_lcolor      = ensure_import("ScriptStruct", cls_obj_core, "LinearColor")

    # Engine classes & members
    cls_engine    = ensure_import("Class", eng_pkg, "Engine")
    cls_worldinfo = ensure_import("Class", eng_pkg, "WorldInfo")
    cls_ctrl      = ensure_import("Class", eng_pkg, "Controller")
    cls_pc        = ensure_import("Class", eng_pkg, "PlayerController")
    cls_pawn      = ensure_import("Class", eng_pkg, "Pawn")
    cls_pri_eng   = ensure_import("Class", eng_pkg, "PlayerReplicationInfo")
    cls_gri_eng   = ensure_import("Class", eng_pkg, "GameReplicationInfo")
    cls_teaminfo  = ensure_import("Class", eng_pkg, "TeamInfo")
    cls_dmgtype   = ensure_import("Class", eng_pkg, "DamageType")
    cls_settings  = ensure_import("Class", eng_pkg, "Settings")
    cls_hud       = ensure_import("Class", eng_pkg, "HUD")
    cls_canvas    = ensure_import("Class", eng_pkg, "Canvas")
    cls_onlinesub = ensure_import("Class", eng_pkg, "OnlineSubsystem")
    st_uniqid     = ensure_import("ScriptStruct", cls_onlinesub, "UniqueNetId")
    prop_uid_uid  = ensure_import("StructProperty", st_uniqid, "Uid")

    fn_eng_font   = ensure_import("Function", cls_engine, "GetAdditionalFont")
    ret_eng_font  = ensure_import("ObjectProperty", fn_eng_font, "ReturnValue")

    prop_actor_wi   = ensure_import("ObjectProperty", cls_actor, "WorldInfo")
    prop_actor_loc  = ensure_import("StructProperty", cls_actor, "Location")
    prop_actor_rot  = ensure_import("StructProperty", cls_actor, "Rotation")
    prop_actor_own  = ensure_import("ObjectProperty", cls_actor, "Owner")
    prop_act_tear   = ensure_import("BoolProperty", cls_actor, "bTearOff")
    prop_act_fnu    = ensure_import("BoolProperty", cls_actor, "bForceNetUpdate")
    prop_actor_ds   = ensure_import("FloatProperty", cls_actor, "DrawScale")
    fn_actor_setds  = ensure_import("Function", cls_actor, "SetDrawScale")
    fn_settimer     = ensure_import("Function", cls_actor, "SetTimer")
    fn_cleartimer   = ensure_import("Function", cls_actor, "ClearTimer")
    fn_istimer      = ensure_import("Function", cls_actor, "IsTimerActive")
    fn_destroy      = ensure_import("Function", cls_actor, "Destroy")
    ret_destroy     = ensure_import("BoolProperty", fn_destroy, "ReturnValue")
    fn_spawn        = ensure_import("Function", cls_actor, "Spawn")

    prop_wi_time   = ensure_import("FloatProperty", cls_worldinfo, "TimeSeconds")
    prop_wi_pauser = ensure_import("ObjectProperty", cls_worldinfo, "Pauser")
    prop_wi_gri    = ensure_import("ObjectProperty", cls_worldinfo, "GRI")
    fn_allctrls    = ensure_import("Function", cls_worldinfo, "AllControllers")

    prop_gi_numbots    = ensure_import("IntProperty", cls_gameinfo, "NumBots")
    prop_gi_numplayers = ensure_import("IntProperty", cls_gameinfo, "NumPlayers")

    prop_ctrl_pawn    = ensure_import("ObjectProperty", cls_ctrl, "Pawn")
    prop_ctrl_movetgt = ensure_import("ObjectProperty", cls_ctrl, "MoveTarget")
    prop_ctrl_pri     = ensure_import("ObjectProperty", cls_ctrl, "PlayerReplicationInfo")
    prop_pc_input     = ensure_import("ObjectProperty", cls_pc, "PlayerInput")
    prop_pawn_ctrl    = ensure_import("ObjectProperty", cls_pawn, "Controller")
    prop_pawn_hp      = ensure_import("IntProperty", cls_pawn, "Health")
    prop_pawn_hpmax   = ensure_import("IntProperty", cls_pawn, "HealthMax")
    fn_dynactors      = ensure_import("Function", cls_actor, "DynamicActors")
    fn_getaxes        = ensure_import("Function", cls_obj_core, "GetAxes")
    st_vec            = ensure_import("ScriptStruct", cls_obj_core, "Vector")

    prop_pri_score = ensure_import("FloatProperty", cls_pri_eng, "Score")
    prop_pri_bbot  = ensure_import("BoolProperty", cls_pri_eng, "bBot")
    prop_pri_name  = ensure_import("StrProperty", cls_pri_eng, "PlayerName")
    prop_pri_team  = ensure_import("ObjectProperty", cls_pri_eng, "Team")
    prop_pri_uid   = ensure_import("StructProperty", cls_pri_eng, "UniqueId")

    prop_gri_pris   = ensure_import("ArrayProperty", cls_gri_eng, "PRIArray")
    prop_gri_winner = ensure_import("ObjectProperty", cls_gri_eng, "Winner")
    prop_gri_bover  = ensure_import("BoolProperty", cls_gri_eng, "bMatchIsOver")
    prop_pri_spec   = ensure_import("BoolProperty", cls_pri_eng, "bIsSpectator")
    prop_ti_score   = ensure_import("FloatProperty", cls_teaminfo, "Score")
    prop_ti_index   = ensure_import("IntProperty", cls_teaminfo, "TeamIndex")

    prop_hud_canvas = ensure_import("ObjectProperty", cls_hud, "Canvas")
    prop_hud_owner  = ensure_import("ObjectProperty", cls_hud, "PlayerOwner")

    prop_cnv_clipx = ensure_import("FloatProperty", cls_canvas, "ClipX")
    prop_cnv_clipy = ensure_import("FloatProperty", cls_canvas, "ClipY")
    prop_cnv_font  = ensure_import("ObjectProperty", cls_canvas, "Font")
    fn_cnv_setpos  = ensure_import("Function", cls_canvas, "SetPos")
    fn_cnv_color   = ensure_import("Function", cls_canvas, "SetDrawColor")
    fn_cnv_drawtxt = ensure_import("Function", cls_canvas, "DrawText")
    fn_cnv_txtsize = ensure_import("Function", cls_canvas, "TextSize")

    fn_gssv  = ensure_import("Function", cls_settings, "GetStringSettingValue")
    ret_gssv = ensure_import("BoolProperty", fn_gssv, "ReturnValue")

    # GearGame classes & members
    cls_geargame   = ensure_import("Class", gg_pkg, "GearGame")
    cls_geartypes  = ensure_import("Class", gg_pkg, "GearTypes")
    cls_gg_mp      = ensure_import("Class", gg_pkg, "GearGameMP_Base")
    cls_gri_base   = ensure_import("Class", gg_pkg, "GearGRI")
    cls_gri_mp     = ensure_import("Class", gg_pkg, "GearGRI_MP")
    cls_gri_h      = ensure_import("Class", gg_pkg, "GearGRI_Horde")
    cls_pri        = ensure_import("Class", gg_pkg, "GearPRI")
    cls_hpri       = ensure_import("Class", gg_pkg, "GearHordePRI")
    cls_gpc        = ensure_import("Class", gg_pkg, "GearPC")
    cls_pc_mp      = ensure_import("Class", gg_pkg, "GearPC_MP")
    cls_gearpawn   = ensure_import("Class", gg_pkg, "GearPawn")
    cls_gweap      = ensure_import("Class", gg_pkg, "GearWeapon")
    cls_ai_tdm     = ensure_import("Class", gg_pkg, "GearAI_TDM")
    cls_elist      = ensure_import("Class", gg_pkg, "GearHordeEnemyList")
    cls_aifact     = ensure_import("Class", gg_pkg, "SeqAct_AIFactory")
    cls_wpf        = ensure_import("Class", gg_pkg, "GearWeaponPickupFactory")
    cls_ammocase   = ensure_import("Class", gg_pkg, "GearAmmoPickup_AmmoCase")
    cls_fort       = ensure_import("Class", gg_pkg, "GearFortification")
    cls_hud_base   = ensure_import("Class", gg_pkg, "GearHUD_Base")
    cls_hud_mp     = ensure_import("Class", gg_pkg, "GearHUDMP_Base")
    cls_hud_inv    = ensure_import("Class", gg_pkg, "GearHUDInvasion_Base")
    cls_eor_cmpx   = ensure_import("Class", gg_pkg, "UIScene_EndOfRound_Complex")
    cls_eor_wave   = ensure_import("Class", gg_pkg, "UIScene_EndOfRound_Wave")

    # GearGame properties & functions
    prop_gg_diffs = ensure_import("ArrayProperty", cls_geargame, "DifficultyLevels")
    prop_gg_teams = ensure_import("ArrayProperty", cls_geargame, "Teams")
    prop_gg_baa   = ensure_import("BoolProperty", cls_geargame, "bAlwaysAllowAwards")
    fn_gg_restart = ensure_import("Function", cls_geargame, "RestartPlayer")
    fn_mp_nkilled = ensure_import("Function", cls_gg_mp, "NotifyKilled")

    # GearGameMP_Base properties & functions
    prop_mp_reqbots = ensure_import("IntProperty", cls_gg_mp, "RequestedBots")
    fn_mp_getgs     = ensure_import("Function", cls_gg_mp, "GetGameSettingsObject")
    fn_mp_addbot    = ensure_import("Function", cls_gg_mp, "AddBot")
    fn_mp_kickbots  = ensure_import("Function", cls_gg_mp, "KickExtraBots")

    # GearGameHorde_Base properties, structs & functions
    prop_h_gri       = ensure_import("ObjectProperty", cls_horde_b, "HordeGRI")
    prop_h_maxwaves  = ensure_import("IntProperty", cls_horde_b, "MaxWaves")
    prop_h_curwave   = ensure_import("IntProperty", cls_horde_b, "CurrentWave")
    prop_h_ppw       = ensure_import("IntProperty", cls_horde_b, "PointsPerWave")
    prop_h_initcash  = ensure_import("IntProperty", cls_horde_b, "InitialCash")
    prop_h_respcost  = ensure_import("IntProperty", cls_horde_b, "RespawnCost")
    prop_h_bonusint  = ensure_import("IntProperty", cls_horde_b, "BonusObjectiveInterval")
    prop_h_bonuses   = ensure_import("ArrayProperty", cls_horde_b, "BonusObjectives")
    prop_h_depdur    = ensure_import("FloatProperty", cls_horde_b, "DeploymentPhaseDuration")
    prop_h_spawntm   = ensure_import("FloatProperty", cls_horde_b, "WaveSpawningStartTime")
    prop_h_psurv     = ensure_import("IntProperty", cls_horde_b, "PersonalSurvivalBonus")
    prop_h_swapfreq  = ensure_import("IntProperty", cls_horde_b, "EnemyListSwapFrequency")
    prop_h_extwaves  = ensure_import("ArrayProperty", cls_horde_b, "ExtendedWaveList")
    prop_h_startext  = ensure_import("ArrayProperty", cls_horde_b, "StartingExtendedWaveList")
    prop_h_elists    = ensure_import("ArrayProperty", cls_horde_b, "EnemyLists")
    prop_h_echoices  = ensure_import("ArrayProperty", cls_horde_b, "EnemyListChoices")
    prop_h_curboss   = ensure_import("StructProperty", cls_horde_b, "CurrentBoss")
    prop_h_cursquad  = ensure_import("StructProperty", cls_horde_b, "CurrentSquad")
    prop_h_nxtsq     = ensure_import("IntProperty", cls_horde_b, "NextSquadEnemyIndex")
    prop_h_wprem     = ensure_import("IntProperty", cls_horde_b, "WavePointsRemaining")

    st_esel          = ensure_import("ScriptStruct", cls_geartypes, "EnemySelection")
    prop_esel_list   = ensure_import("ObjectProperty", st_esel, "List")
    prop_esel_idx    = ensure_import("IntProperty", st_esel, "Index")

    st_extwave   = ensure_import("ScriptStruct", cls_horde_b, "ExtendedWaveInfo")
    prop_ew_muts = ensure_import("ArrayProperty", st_extwave, "ExtendedMutators")
    st_extmut    = ensure_import("ScriptStruct", cls_horde_b, "ExtendedMutator")
    prop_em_cls  = ensure_import("StrProperty", st_extmut, "MutClassPath")
    prop_em_mul  = ensure_import("FloatProperty", st_extmut, "Multiplier")

    st_optel     = ensure_import("ScriptStruct", cls_horde_b, "OptionalEnemyList")
    prop_oel_nm  = ensure_import("NameProperty", st_optel, "ListName")
    prop_oel_ch  = ensure_import("IntProperty", st_optel, "Chance")

    fn_h_sgr     = ensure_import("Function", cls_horde_b, "SetGameRules")
    fn_h_snb     = ensure_import("Function", cls_horde_b, "SetNumBots")
    fn_h_init    = ensure_import("Function", cls_horde_b, "InitGame")
    fn_h_pbp     = ensure_import("Function", cls_horde_b, "PostBeginPlay")
    fn_h_snw     = ensure_import("Function", cls_horde_b, "StartNextWave")
    fn_h_plogin  = ensure_import("Function", cls_horde_b, "PostLogin")
    fn_h_rended  = ensure_import("Function", cls_horde_b, "RoundEnded")
    fn_h_enddep  = ensure_import("Function", cls_horde_b, "EndDeploymentPhase")
    fn_h_warn    = ensure_import("Function", cls_horde_b, "PlayEnemySpawnWarning")
    fn_h_respcst = ensure_import("Function", cls_horde_b, "GetRespawnCost")
    ret_h_rcst   = ensure_import("IntProperty", fn_h_respcst, "ReturnValue")

    # GearGRI_MP & GearGRI_Horde properties (replicated mode & countdown vote channel!)
    prop_grimp_team = ensure_import("IntProperty", cls_gri_mp, "CPControlTeam")
    prop_grimp_pct  = ensure_import("IntProperty", cls_gri_mp, "CPControlPct")

    prop_gri_canfort = ensure_import("BoolProperty", cls_gri_h, "bCanPlaceFortifications")
    prop_gri_hasflag = ensure_import("BoolProperty", cls_gri_h, "bHasFortificationFlags")
    prop_gri_fmarks  = ensure_import("ArrayProperty", cls_gri_h, "FortificationMarkers")
    prop_gri_fflags  = ensure_import("ArrayProperty", cls_gri_h, "FortificationMarkersFlags")
    prop_gri_forts   = ensure_import("ArrayProperty", cls_gri_h, "Fortifications")
    prop_gri_flags   = ensure_import("ArrayProperty", cls_gri_h, "FortificationFlags")
    prop_gri_actbon  = ensure_import("ObjectProperty", cls_gri_h, "ActiveBonusObjective")
    prop_gri_extcnt  = ensure_import("IntProperty", cls_gri_h, "ExtendedRestartCount")
    prop_gri_widx    = ensure_import("IntProperty", cls_gri_h, "InvasionCurrentWaveIndex")
    prop_gri_totw    = ensure_import("IntProperty", cls_gri_h, "InvasionNumTotalWaves")

    # GearPRI, GearHordePRI, GearPC, GearAI
    prop_pri_diff    = ensure_import("ClassProperty", cls_pri, "Difficulty")
    prop_pri_prefcog = ensure_import("IntProperty", cls_pri, "PreferredCOGIndex")
    prop_pri_cogtags = ensure_import("IntProperty", cls_pri, "NumberOfCOGTagsCollected")
    prop_pri_dead    = ensure_import("BoolProperty", cls_pri, "bIsDead")
    prop_pri_squad   = ensure_import("NameProperty", cls_pri, "SquadName")
    prop_pri_gs2     = ensure_import("IntProperty", cls_pri, "Score_GameSpecific2")
    prop_pri_gs3     = ensure_import("IntProperty", cls_pri, "Score_GameSpecific3")
    fn_pri_scale     = ensure_import("Function", cls_pri, "ScaleScoringValues")

    prop_hpri_spent  = ensure_import("IntProperty", cls_hpri, "CashSpent")
    prop_hpri_spentw = ensure_import("IntProperty", cls_hpri, "CashSpentThisWave")

    fn_gpc_btn       = ensure_import("Function", cls_gpc, "IsButtonActive")
    ret_gpc_btn      = ensure_import("BoolProperty", fn_gpc_btn, "ReturnValue")
    fn_gpc_buymsg    = ensure_import("Function", cls_gpc, "ClientAddHordeBuyRespawnMessage")
    prop_gpc_horn    = ensure_import("FloatProperty", cls_gpc, "LastHornPlayedTime")
    prop_gpc_poitime = ensure_import("FloatProperty", cls_gpc, "LastPoITime")
    cls_gteaminfo  = ensure_import("Class", gg_pkg, "GearTeamInfo")
    prop_gti_totsc = ensure_import("IntProperty", cls_gteaminfo, "TotalScore")
    prop_pcmp_cmp  = ensure_import("IntProperty", cls_pc_mp, "ConsecutiveMatchesPlayed")
    fn_pcmp_sscmp  = ensure_import("Function", cls_pc_mp, "ServerSetConsecutiveMatchesPlayed")

    cls_mic          = ensure_import("Class", eng_pkg, "MaterialInstanceConstant")
    cls_mc           = ensure_import("Class", eng_pkg, "MeshComponent")
    prop_pawn_mesh   = ensure_import("ComponentProperty", cls_pawn, "Mesh")
    prop_mc_mats     = ensure_import("ArrayProperty", cls_mc, "Materials")
    fn_mc_getne      = ensure_import("Function", cls_mc, "GetNumElements")
    ret_mc_getne     = ensure_import("IntProperty", fn_mc_getne, "ReturnValue")
    fn_mc_camic      = ensure_import("Function", cls_mc, "CreateAndSetMaterialInstanceConstant")
    ret_mc_camic     = ensure_import("ObjectProperty", fn_mc_camic, "ReturnValue")
    cls_gp_inf       = ensure_import("Class", gg_pkg, "GearPawn_Infantry")
    prop_gp_mprim    = ensure_import("ObjectProperty", cls_gearpawn, "MPRimShader")
    prop_gpi_attm    = ensure_import("ObjectProperty", cls_gp_inf, "AttachmentMaterials")
    prop_gp_defhp    = ensure_import("IntProperty", cls_gearpawn, "DefaultHealth")
    prop_gp_bcanrech = ensure_import("BoolProperty", cls_gearpawn, "bCanRechargeHealth")
    prop_gp_defspd   = ensure_import("FloatProperty", cls_gearpawn, "DefaultGroundSpeed")
    prop_gp_mte      = ensure_import("FloatProperty", cls_gearpawn, "MinTimeBetweenEvades")
    prop_gp_pefd     = ensure_import("FloatProperty", cls_gearpawn, "PostEvadeFireDelay")
    prop_gp_prfd     = ensure_import("FloatProperty", cls_gearpawn, "PostRoadieRunFireDelay")
    prop_gp_regdel   = ensure_import("FloatProperty", cls_gearpawn, "HealthRechargeDelay")
    prop_gp_regpct   = ensure_import("FloatProperty", cls_gearpawn, "HealthRechargePercentPerSecond")
    prop_gp_maxdn    = ensure_import("IntProperty", cls_gearpawn, "MaxDownCount")
    prop_gp_dbnoth   = ensure_import("IntProperty", cls_gearpawn, "DBNODeathThreshold")
    fn_gp_isdbno     = ensure_import("Function", cls_gearpawn, "IsDBNO")
    ret_gp_isdbno    = ensure_import("BoolProperty", fn_gp_isdbno, "ReturnValue")
    prop_gp_bimm     = ensure_import("BoolProperty", cls_gearpawn, "bImmuneToSpecialMeleeAttacks")
    prop_gp_bcsik    = ensure_import("BoolProperty", cls_gearpawn, "bShouldChainsawAttackInstantKillMe")

    # Vulcan Co-Op (GearWeap_HeavyCoopMG + AmmoBox + CoopMGSyncActor + AICmd_HoldingVulcanAmmoBox)
    cls_coop_sync    = ensure_import("Class", gg_pkg, "CoopMGSyncActor")
    prop_sync_mg     = ensure_import("ObjectProperty", cls_coop_sync, "MGActor")
    prop_sync_box    = ensure_import("ObjectProperty", cls_coop_sync, "AmmoBoxActor")
    cls_mg_base      = ensure_import("Class", gg_pkg, "GearWeap_HeavyCoopMGBase")
    cls_box_base     = ensure_import("Class", gg_pkg, "GearWeap_HeavyCoopMGAmmoBoxBase")
    cls_dp           = ensure_import("Class", gg_pkg, "GearDroppedPickup")
    cls_vulc_cmd     = ensure_import("Class", gg_pkg, "AICmd_HoldingVulcanAmmoBox")
    fn_vulc_init     = ensure_import("Function", cls_vulc_cmd, "InitAmmoBoxBehavior")
    ret_vulc_init    = ensure_import("BoolProperty", fn_vulc_init, "ReturnValue")
    prop_gp_coop     = ensure_import("ObjectProperty", cls_gearpawn, "CoopWeaponSyncActor")
    prop_gp_weap     = ensure_import("ObjectProperty", cls_gearpawn, "MyGearWeapon")
    prop_ai_mvgoal   = ensure_import("ObjectProperty", cls_gearai, "MoveGoal")
    prop_ai_roadie   = ensure_import("BoolProperty", cls_gearai, "bShouldRoadieRun")
    prop_ai_dteth    = ensure_import("BoolProperty", cls_gearai, "bDynamicTether")
    prop_ai_kteth    = ensure_import("BoolProperty", cls_gearai, "bKeepTether")
    prop_ai_dtdist   = ensure_import("FloatProperty", cls_gearai, "DesiredTetherDistance")
    prop_ai_tdist    = ensure_import("FloatProperty", cls_gearai, "TetherDistance")

    prop_ai_revive   = ensure_import("BoolProperty", cls_gearai, "bCanRevive")
    prop_ai_revdel   = ensure_import("FloatProperty", cls_gearai, "ReviveDelay")
    prop_ai_idle     = ensure_import("BoolProperty", cls_gearai, "bIdleMoveToNearestEnemy")
    prop_ai_cmood    = ensure_import("ByteProperty", cls_gearai, "CombatMood")
    prop_ai_ccov     = ensure_import("FloatProperty", cls_gearai, "ChanceToCoverUnderFire")
    prop_ai_cevd     = ensure_import("FloatProperty", cls_gearai, "ChanceToEvade")
    prop_ai_cevdg    = ensure_import("FloatProperty", cls_gearai, "ChanceToEvadeGrenade")
    prop_ai_accst    = ensure_import("FloatProperty", cls_gearai, "AI_Base_Acc_Standing")
    prop_ai_acctg    = ensure_import("FloatProperty", cls_gearai, "AI_Base_Acc_Target")
    prop_ai_aimdel   = ensure_import("FloatProperty", cls_gearai, "WeaponAimDelay")
    prop_ai_meleed   = ensure_import("FloatProperty", cls_gearai, "EnemyDistance_Melee")
    prop_ai_aratt    = ensure_import("FloatProperty", cls_gearai, "ActiveReloadAttemptPct")
    prop_ai_hitint   = ensure_import("FloatProperty", cls_gearai, "MinFullBodyHitReactionInterval")
    prop_ai_bmelee   = ensure_import("BoolProperty", cls_gearai, "bCanMelee")

    # Pickups & Fortifications
    prop_wpf_exempt  = ensure_import("BoolProperty", cls_wpf, "bPurchaseExempt")
    prop_wpf_wcls    = ensure_import("ClassProperty", cls_wpf, "WeaponPickupClass")
    fn_wpf_glow      = ensure_import("Function", cls_wpf, "CheckPurchaseGlow")
    prop_gw_hcost    = ensure_import("IntProperty", cls_gweap, "HordeCost")

    prop_ac_amts     = ensure_import("ArrayProperty", cls_ammocase, "AmmoAmounts")
    st_ami           = ensure_import("ScriptStruct", cls_ammocase, "AmmoMagInfo")
    prop_ami_cost    = ensure_import("IntProperty", st_ami, "HordeCost")

    prop_fort_crip   = ensure_import("BoolProperty", cls_fort, "bCrippled")
    fn_fort_cond     = ensure_import("Function", cls_fort, "GetConditionPct")
    ret_fort_cond    = ensure_import("FloatProperty", fn_fort_cond, "ReturnValue")
    fn_fort_rcost    = ensure_import("Function", cls_fort, "GetRepairCost")
    ret_fort_rcost   = ensure_import("IntProperty", fn_fort_rcost, "ReturnValue")

    # HUD & EOR
    prop_hb_cdend    = ensure_import("FloatProperty", cls_hud_base, "CountdownEndTime")
    prop_hb_cdstop   = ensure_import("FloatProperty", cls_hud_base, "CountdownStopTime")
    prop_hb_eorinst  = ensure_import("ObjectProperty", cls_hud_base, "EndRoundUIScenePlayerInstance")
    prop_hmp_gri     = ensure_import("ObjectProperty", cls_hud_mp, "GRI")
    prop_hi_wstart   = ensure_import("FloatProperty", cls_hud_inv, "WaveStartTime")
    prop_hi_pdelay   = ensure_import("FloatProperty", cls_hud_inv, "PoisonOpenDelayTime")
    prop_hi_title    = ensure_import("StrProperty", cls_hud_inv, "BeginWaveTitle")
    prop_hi_wmsg     = ensure_import("StrProperty", cls_hud_inv, "BeginWaveMessage")
    prop_hi_bmsg     = ensure_import("StrProperty", cls_hud_inv, "BeginBossWaveMessage")
    prop_hi_mbmsg    = ensure_import("StrProperty", cls_hud_inv, "BeginMiniBossWaveMessage")
    prop_hi_bsound   = ensure_import("ObjectProperty", cls_hud_inv, "BossWaveSound")
    prop_hi_stinger  = ensure_import("ObjectProperty", cls_hud_inv, "BeginRoundStinger")
    prop_hi_wantsb   = ensure_import("BoolProperty", cls_hud_inv, "bWantsHordeBuilderScene")
    prop_hi_bscene   = ensure_import("ObjectProperty", cls_hud_inv, "BuilderScene")
    fn_hi_closebs    = ensure_import("Function", cls_hud_inv, "CloseHordeBuilderScene")
    fn_hi_drawcash   = ensure_import("Function", cls_hud_inv, "DrawCash")
    fn_hi_drawhud    = ensure_import("Function", cls_hud_inv, "DrawHUD")
    fn_hi_sigstart   = ensure_import("Function", cls_hud_inv, "SignalStartofRoundOrMatch")

    prop_eor_title   = ensure_import("StrProperty", cls_eor_cmpx, "GameTitleString")
    prop_eor_wcomp   = ensure_import("StrProperty", cls_eor_wave, "WaveCompleteString")
    prop_eor_ftitle  = ensure_import("StrProperty", cls_eor_wave, "FanfareTitle")
    prop_eor_fopfor  = ensure_import("StrProperty", cls_eor_wave, "FanfareOpForString")
    fn_eor_init      = ensure_import("Function", cls_eor_wave, "InitializeWidgetValues")

    # GearHordeEnemyList properties & EnemySpawnInfo / EnemySquadInfo structs
    prop_el_list   = ensure_import("ArrayProperty", cls_elist, "EnemyList")
    prop_el_alive  = ensure_import("ArrayProperty", cls_elist, "EnemyListAliveCount")
    prop_el_squads = ensure_import("ArrayProperty", cls_elist, "EnemySquadList")
    st_sqi         = ensure_import("ScriptStruct", cls_elist, "EnemySquadInfo")
    prop_sqi_idxs  = ensure_import("ArrayProperty", st_sqi, "EnemyIndices")
    prop_sqi_minw  = ensure_import("IntProperty", st_sqi, "MinWave")
    prop_sqi_maxw  = ensure_import("IntProperty", st_sqi, "MaxWave")
    prop_sqi_cost  = ensure_import("IntProperty", st_sqi, "WaveCost")
    st_esi        = ensure_import("ScriptStruct", cls_elist, "EnemySpawnInfo")
    prop_esi_type = ensure_import("ByteProperty", st_esi, "EnemyType")
    prop_esi_boss = ensure_import("BoolProperty", st_esi, "bIsBoss")
    prop_esi_abs  = ensure_import("BoolProperty", st_esi, "bAbsoluteWaveRange")
    prop_esi_minw = ensure_import("IntProperty", st_esi, "MinWave")
    prop_esi_maxw = ensure_import("IntProperty", st_esi, "MaxWave")
    prop_esi_minc = ensure_import("IntProperty", st_esi, "MinCount")
    prop_esi_maxc = ensure_import("IntProperty", st_esi, "MaxCount")
    prop_esi_cost = ensure_import("IntProperty", st_esi, "WaveCost")
    prop_esi_inv  = ensure_import("ArrayProperty", st_esi, "InventoryOverrides")

    # SeqAct_AIFactory.SpawnInfo -> AITypeInfo (for General RAAM native remap!)
    prop_aif_si   = ensure_import("ArrayProperty", cls_aifact, "SpawnInfo")
    st_aiti       = ensure_import("ScriptStruct", cls_aifact, "AITypeInfo")
    prop_aiti_pwn = ensure_import("NameProperty", st_aiti, "PawnClassName")
    prop_aiti_ctl = ensure_import("NameProperty", st_aiti, "ControllerClassName")

    # Scan ExportTable for Exp 17, Exp 18, Exp 36, Exp 231
    q = eo
    exp_info = {}
    for i in range(ec):
        est = q; q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 20
        ssz, soff = struct.unpack_from(">II", d, q); q += 12
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        if (i + 1) in (17, 18, 36, 231):
            exp_info[i + 1] = (names[ni], est - eo, soff, ssz)
    exp_tbl_end = q
    assert exp_tbl_end == dep_off
    export_table = bytearray(d[eo:exp_tbl_end])
    assert exp_info[17][0] == "GearGameHorde" and exp_info[17][3] == 74
    assert exp_info[18][0] == "Default__GearGameHorde"
    assert exp_info[36][0] == "GearHUDInvasion" and exp_info[36][3] == 86
    assert exp_info[231][0] == "UIScene_EndOfRound_HordeContent" and exp_info[231][3] == 74

    # Patch Exp 18 (Default__GearGameHorde): inject bAlwaysAllowAwards = True before trailing None!
    bool_ni = name_idx_map["BoolProperty"]
    baa_ni = name_idx_map["bAlwaysAllowAwards"]
    _, e18_est, e18_soff, e18_ssz = exp_info[18]
    body_18 = bytes(d[e18_soff : e18_soff + e18_ssz])
    assert struct.unpack_from(">II", body_18, len(body_18) - 8) == (none_ni, 0)
    prop_baa = struct.pack(">IIIIIIB", baa_ni, 0, bool_ni, 0, 0, 0, 1)
    new_body_18 = body_18[:-8] + prop_baa + body_18[-8:]
    off_18 = len(d); d.extend(new_body_18)
    struct.pack_into(">II", export_table, e18_est + 32, len(new_body_18), off_18)
    print(f"  + Default__GearGameHorde (Exp 18): bAlwaysAllowAwards = True")

    next_ni = 40000
    cur_ec = ec
    pending_entries = {}

    def alloc_exp():
        nonlocal cur_ec, next_ni
        cur_ec += 1; next_ni += 1
        return cur_ec, next_ni - 1

    def mk_prop_body(kind, lni, nxt_l, extra, lflags):
        if kind in ("int", "flt", "bool", "str"):
            cls_map = {"int": cls_int, "flt": cls_flt, "bool": cls_bool, "str": cls_str}
            return struct.pack(">I II i i Q", lni, none_ni, 0, nxt_l, 1, lflags), cls_map[kind]
        elif kind == "byte":
            return struct.pack(">I II i i Q i", lni, none_ni, 0, nxt_l, 1, lflags, 0), cls_byte
        elif kind == "obj":
            return struct.pack(">I II i i Q i", lni, none_ni, 0, nxt_l, 1, lflags, extra), cls_objprop
        elif kind == "cls":
            return struct.pack(">I II i i Q i i", lni, none_ni, 0, nxt_l, 1, lflags, cls_class, extra), cls_clsprop
        elif kind == "struct":
            return struct.pack(">I II i i Q i", lni, none_ni, 0, nxt_l, 1, lflags, extra), cls_structprop
        raise ValueError(kind)

    class_funcs = {17: [], 36: [], 231: []}
    class_prev  = {17: 0,  36: 0,  231: 0}

    def reg_fn(out_cls_eid, nm, sup_r, fflags, build_bc_fn, spec_locals, return_var_name=None):
        fn_eid, fn_ni = alloc_exp()
        loc_ids = {}; loc_meta = []
        for lnm, kind, extra, lflags in spec_locals:
            leid, lni = alloc_exp()
            loc_ids[lnm] = leid
            loc_meta.append((leid, lni, lnm, kind, extra, lflags))

        first_child = loc_meta[0][0] if loc_meta else 0
        for idx, (leid, lni, lnm, kind, extra, lflags) in enumerate(loc_meta):
            nxt_l = loc_meta[idx + 1][0] if idx + 1 < len(loc_meta) else 0
            body, cls_r = mk_prop_body(kind, lni, nxt_l, extra, lflags)
            off = len(d); d.extend(body)
            pending_entries[leid] = build_export_entry_68(
                cls_r, 0, fn_eid, name_idx_map[lnm], 0, 0, 0x00070004, 0, len(body), off
            )

        bc = UE3BC(lambda s: name_idx_map[s])
        build_bc_fn(bc, loc_ids)
        ret_eid = loc_ids[return_var_name] if return_var_name else None
        bc_bytes, mem_sz, disk_sz = bc.finalize(return_var=ret_eid)
        fn_body = (
            struct.pack(">I II iii ii", fn_ni, none_ni, 0, class_prev[out_cls_eid], sup_r, first_child, mem_sz, disk_sz)
            + bc_bytes + struct.pack(">HBI", 0, 0, fflags)
        )
        fn_off = len(d); d.extend(fn_body)
        pending_entries[fn_eid] = build_export_entry_68(
            cls_func, sup_r, out_cls_eid, name_idx_map[nm], 0, 0, 0x00070004, 0, len(fn_body), fn_off
        )
        class_funcs[out_cls_eid].append((nm, fn_eid))
        class_prev[out_cls_eid] = fn_eid
        print(f"  + [{exp_info[out_cls_eid][0]:30s}] Exp {fn_eid:5d} {nm:24s}: bbsz={mem_sz:5d}, dssz={disk_sz:5d}, locals={len(loc_meta)}")
        return fn_eid

    def reg_f17(nm, sup_r, fflags, build_bc_fn, spec_locals, return_var_name=None):
        return reg_fn(17, nm, sup_r, fflags, build_bc_fn, spec_locals, return_var_name)

    # =========================================================================
    # EXP 17: GearGameHorde
    # =========================================================================

    # 1. GetHordeSetting(int Sid, int DefVal) -> int
    def build_get_setting(bc, L):
        bc.op(0x0F).local_var(L["V"]).local_var(L["DefVal"])
        bc.op(0x0F).local_var(L["GS"]).final_call(fn_mp_getgs).op(0x16)
        bc.jump_if_not("gs_ret")
        bc.op(0x77).local_var(L["GS"]).op(0x2A).op(0x16)
        bc.jump_if_not("gs_def")
        c_g = bc.begin_context(lambda b: b.local_var(L["GS"]), ret_gssv)
        bc.virt_call("GetStringSettingValue").local_var(L["Sid"]).local_var(L["V"]).op(0x16)
        bc.end_context(c_g)
        bc.jump("gs_ret")
        bc.mark("gs_def")
        bc.op(0x0F).local_var(L["V"]).local_var(L["DefVal"])
        bc.mark("gs_ret")
        # Public release clamp: if stale save/INI holds HM=4 (removed Dev Mode), force Horde 2.5 (0)!
        bc.jump_if_not("gs_done")
        bc.op(0x9A).local_var(L["Sid"]).intconstbyte(20).op(0x16)
        bc.jump_if_not("gs_done")
        bc.op(0x97).local_var(L["V"]).intconstbyte(3).op(0x16)
        bc.op(0x0F).local_var(L["V"]).op(0x25)
        bc.mark("gs_done")
        bc.op(0x0F).local_var(L["ReturnValue"]).local_var(L["V"])
        bc.op(0x04).local_var(L["ReturnValue"])

    fn_get_set = reg_f17(
        "GetHordeSetting", 0, 0x00020002, build_get_setting,
        [
            ("Sid",         "int", None,         0x80),
            ("DefVal",      "int", None,         0x80),
            ("ReturnValue", "int", None,         0x580),
            ("GS",          "obj", cls_settings, 0),
            ("V",           "int", None,         0),
        ],
        return_var_name="ReturnValue",
    )

    # 2. ResolveBotChar(int Slot) -> int (with human-player deduplication on presets!)
    def build_resolve_char(bc, L):
        bc.op(0x0F).local_var(L["M"]).final_call(fn_get_set).intconstbyte(9).op(0x26).op(0x16)
        bc.op(0x0F).local_var(L["ReturnValue"]).intconst(-1)
        bc.op(0x0F).local_var(L["T"]).intconst(-1)  # dedup backup char (-1 = no dedup)

        # M == 0 (Random) -> return -1
        bc.jump_if_not("rc_presets")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.op(0x04).local_var(L["ReturnValue"])

        bc.mark("rc_presets")
        for sq_id, (slots_tuple, backup_char) in SQUAD_PRESETS.items():
            nxt_sq = f"rc_sq_{sq_id+1}"
            bc.jump_if_not(nxt_sq)
            bc.op(0x9A).local_var(L["M"]).intconstbyte(sq_id).op(0x16)
            if backup_char >= 0:
                bc.op(0x0F).local_var(L["T"]).intconstbyte(backup_char)
            for sl_i, ecmp_val in enumerate(slots_tuple):
                nxt_sl = f"rc_sq{sq_id}_sl{sl_i+1}"
                if sl_i < 3:
                    bc.jump_if_not(nxt_sl)
                    bc.op(0x9A).local_var(L["Slot"]).intconstbyte(sl_i).op(0x16)
                bc.op(0x0F).local_var(L["ReturnValue"]).intconstbyte(ecmp_val)
                bc.jump("rc_dedup")
                if sl_i < 3:
                    bc.mark(nxt_sl)
            bc.mark(nxt_sq)

        # M == 8 (Custom): read Id = (19, 16, 15, 23)[Slot] -> V (0..38) (NO dedup — user picks freely!)
        bc.jump_if_not("rc_done")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(8).op(0x16)
        bc.op(0x0F).local_var(L["V"]).op(0x25)
        for sl_i, sid in enumerate((19, 16, 15, 23)):
            nxt_c = f"rc_cs_{sl_i+1}"
            if sl_i < 3:
                bc.jump_if_not(nxt_c)
                bc.op(0x9A).local_var(L["Slot"]).intconstbyte(sl_i).op(0x16)
            bc.op(0x0F).local_var(L["V"]).final_call(fn_get_set).intconstbyte(sid).op(0x25).op(0x16)
            bc.jump("rc_map")
            if sl_i < 3:
                bc.mark(nxt_c)

        bc.mark("rc_map")
        for menu_i in range(1, len(MENU_CHAR_TO_ECMP)):
            ecmp_val = MENU_CHAR_TO_ECMP[menu_i]
            nxt_m = f"rc_m_{menu_i+1}"
            bc.jump_if_not(nxt_m)
            bc.op(0x9A).local_var(L["V"]).intconstbyte(menu_i).op(0x16)
            bc.op(0x0F).local_var(L["ReturnValue"]).intconstbyte(ecmp_val)
            bc.op(0x04).local_var(L["ReturnValue"])
            bc.mark(nxt_m)
        bc.jump("rc_done")

        # Human character deduplication for presets with T >= 0
        bc.mark("rc_dedup")
        bc.jump_if_not("rc_done")
        bc.op(0x99).local_var(L["T"]).op(0x25).op(0x16)
        bc.op(0x2F)
        c_it = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_pc).local_var(L["PC"]).op(0x16)
        bc.u16_placeholder("rc_it_pop")
        bc.op(0x0F).local_var(L["PRI"]).dyn_cast(cls_pri)
        c_pr = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_pr)
        bc.jump_if_not("rc_it_next")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("rc_it_next")
        bc.op(0x9A)
        c_pc = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_prefcog)
        bc.inst_var(prop_pri_prefcog); bc.end_context(c_pc)
        bc.local_var(L["ReturnValue"]).op(0x16)
        # Match! Substitute T (backup char) so we don't duplicate the human player's hero!
        bc.op(0x0F).local_var(L["ReturnValue"]).local_var(L["T"])
        bc.mark("rc_it_next")
        bc.op(0x31)
        bc.mark("rc_it_pop")
        bc.op(0x30)
        bc.end_context(c_it)

        bc.mark("rc_done")
        bc.op(0x04).local_var(L["ReturnValue"])

    fn_res_char = reg_f17(
        "ResolveBotChar", 0, 0x00020002, build_resolve_char,
        [
            ("Slot",        "int", None,    0x80),
            ("ReturnValue", "int", None,    0x580),
            ("M",           "int", None,    0),
            ("V",           "int", None,    0),
            ("T",           "int", None,    0),
            ("PC",          "obj", cls_pc,  0),
            ("PRI",         "obj", cls_pri, 0),
        ],
        return_var_name="ReturnValue",
    )

    # 3. ResolveBotDiff(int Slot) -> int (0..3: Casual..Insane)
    def build_resolve_diff(bc, L):
        bc.op(0x0F).local_var(L["M"]).final_call(fn_get_set).intconstbyte(10).op(0x26).op(0x16)
        bc.op(0x0F).local_var(L["V"]).local_var(L["M"])
        bc.jump_if_not("rd_clamp")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)
        for sl_i, sid in enumerate((13, 22, 11, 21)):
            nxt_d = f"rd_s_{sl_i+1}"
            if sl_i < 3:
                bc.jump_if_not(nxt_d)
                bc.op(0x9A).local_var(L["Slot"]).intconstbyte(sl_i).op(0x16)
            bc.op(0x0F).local_var(L["V"]).final_call(fn_get_set).intconstbyte(sid).op(0x26).op(0x16)
            bc.jump("rd_clamp")
            if sl_i < 3:
                bc.mark(nxt_d)

        bc.mark("rd_clamp")
        bc.jump_if_not("rd_hi")
        bc.op(0x96).local_var(L["V"]).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["V"]).op(0x26)
        bc.mark("rd_hi")
        bc.jump_if_not("rd_ret")
        bc.op(0x97).local_var(L["V"]).intconstbyte(3).op(0x16)
        bc.op(0x0F).local_var(L["V"]).intconstbyte(3)
        bc.mark("rd_ret")
        bc.op(0x0F).local_var(L["ReturnValue"]).local_var(L["V"])
        bc.op(0x04).local_var(L["ReturnValue"])

    fn_res_diff = reg_f17(
        "ResolveBotDiff", 0, 0x00020002, build_resolve_diff,
        [
            ("Slot",        "int", None, 0x80),
            ("ReturnValue", "int", None, 0x580),
            ("M",           "int", None, 0),
            ("V",           "int", None, 0),
        ],
        return_var_name="ReturnValue",
    )

    # 4. SculptAllLists() - Horde 2.5 native bIsBoss Wave 5 Mini-Bosses + RAAM,
    #    Frenzy 4-wave Bosses, Classic Horde pure Gears 2 Locust (ZERO Bosses!)
    def build_sculpt_lists(bc, L):
        bc.op(0x0F).local_var(L["M"]).final_call(fn_get_set).intconstbyte(20).op(0x25).op(0x16)
        bc.jump_if_not("sc_go")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(3).op(0x16)
        bc.jump("sc_ret")
        bc.mark("sc_go")

        def emit_el_field(field_prop, idx_var, is_write=True):
            bc.op(0x35).ref(field_prop).ref(st_esi).raw(b"\x00\x01" if is_write else b"\x00\x00")
            bc.op(0x10).local_var(L[idx_var])
            c_el = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
            bc.inst_var(prop_el_list); bc.end_context(c_el)

        def emit_append_enemy(etype, minw, maxw, minc, maxc, cost, is_boss, is_abs, inv_list=None):
            bc.op(0x0F).local_var(L["K"]).op(0x36)
            c_len = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
            bc.inst_var(prop_el_list); bc.end_context(c_len)

            bc.op(0x0F).op(0x36)
            c_set = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
            bc.inst_var(prop_el_list); bc.end_context(c_set)
            bc.op(0x92).local_var(L["K"]).op(0x26).op(0x16)

            bc.op(0x0F); emit_el_field(prop_esi_type, "K"); bc.byteconst(etype)
            bc.op(0x0F); emit_el_field(prop_esi_minw, "K"); bc.intconstbyte(minw)
            bc.op(0x0F); emit_el_field(prop_esi_maxw, "K"); bc.intconstbyte(maxw)
            bc.op(0x0F); emit_el_field(prop_esi_minc, "K"); bc.intconstbyte(minc)
            bc.op(0x0F); emit_el_field(prop_esi_maxc, "K"); bc.intconstbyte(maxc)
            bc.op(0x0F); emit_el_field(prop_esi_cost, "K")
            if cost < 256: bc.intconstbyte(cost)
            else: bc.intconst(cost)
            bc.op(0x14); emit_el_field(prop_esi_boss, "K"); bc.op(0x27 if is_boss else 0x28)
            bc.op(0x14); emit_el_field(prop_esi_abs,  "K"); bc.op(0x27 if is_abs else 0x28)
            if inv_list:
                bc.op(0x0F).op(0x36); emit_el_field(prop_esi_inv, "K"); bc.intconstbyte(len(inv_list))
                for wi, wnm in enumerate(inv_list):
                    bc.op(0x0F).op(0x10).intconstbyte(wi); emit_el_field(prop_esi_inv, "K"); bc.name_const(wnm)

        def emit_append_guarded(cls_full, skip_lbl, etype, minw, maxw, minc, maxc, cost, is_boss, is_abs, inv_list=None):
            bc.jump_if_not(skip_lbl)
            bc.op(0x77).final_call(fn_findobj).strconst(cls_full).obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
            emit_append_enemy(etype, minw, maxw, minc, maxc, cost, is_boss, is_abs, inv_list=inv_list)
            bc.mark(skip_lbl)

        def emit_check_list_name(lname, skip_lbl):
            bc.jump_if_not(skip_lbl)
            bc.op(0xFE)
            c_nm = bc.begin_context(lambda b: b.local_var(L["List"]), prop_obj_nm)
            bc.inst_var(prop_obj_nm); bc.end_context(c_nm)
            bc.name_const(lname).op(0x16)

        bc.op(0x0F).local_var(L["I"]).op(0x25)
        bc.mark("sc_iloop")
        bc.jump_if_not("sc_ret")
        bc.op(0x96).local_var(L["I"]).op(0x36).inst_var(prop_h_elists).op(0x16)

        bc.op(0x0F).local_var(L["List"]).op(0x10).local_var(L["I"]).inst_var(prop_h_elists)
        bc.jump_if_not("sc_inext")
        bc.op(0x77).local_var(L["List"]).op(0x2A).op(0x16)

        bc.op(0x0F).local_var(L["K"]).op(0x36)
        c_k0 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_k0)
        bc.jump_if_not("sc_inext")
        bc.op(0x97).local_var(L["K"]).op(0x25).op(0x16)

        # Sentinel check: WaveCost == 999 -> already sculpted!
        bc.op(0x0F).local_var(L["J"]).op(0x93).local_var(L["K"]).op(0x26).op(0x16)
        bc.jump_if_not("sc_do")
        bc.op(0x9A); emit_el_field(prop_esi_cost, "J", False); bc.intconst(999).op(0x16)
        bc.jump("sc_inext")

        bc.mark("sc_do")
        # ==================== MODE 0: HORDE 2.5 & MODE 4: DEV MODE ====================
        # Dev Mode (M == 4) strips ALL pre-existing Wave 10 bosses (including CoreSet's Brumak/Berserker/Reaver!)
        # BEFORE appending General RAAM, guaranteeing RAAM's Elite Squad 100% of the time on Wave 10/20/30/40/50!
        bc.jump_if_not("sc_m0_ok")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.jump("sc_m0_body")
        bc.mark("sc_m0_ok")
        bc.jump_if_not("sc_m1")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)

        # Dev Mode (M == 4): strip ALL pre-existing bIsBoss entries on EVERY list (CoreSet, Queen, Savage, Lambent*)!
        bc.op(0x0F).local_var(L["J"]).op(0x25)
        bc.mark("sc_m4_jloop")
        bc.jump_if_not("sc_m0_body")
        bc.op(0x96).local_var(L["J"]).local_var(L["K"]).op(0x16)
        bc.jump_if_not("sc_m4_jnext")
        bc.op(0x2D); emit_el_field(prop_esi_boss, "J", False)
        bc.op(0x0F); emit_el_field(prop_esi_minw, "J"); bc.intconstbyte(99)
        bc.op(0x0F); emit_el_field(prop_esi_maxw, "J"); bc.intconstbyte(99)
        bc.op(0x14); emit_el_field(prop_esi_boss, "J"); bc.op(0x28)
        bc.mark("sc_m4_jnext")
        bc.op(0x0F).local_var(L["J"]).op(0x92).local_var(L["J"]).op(0x26).op(0x16)
        bc.jump("sc_m4_jloop")

        bc.mark("sc_m0_body")
        emit_check_list_name("CoreSet", "sc_m0_queen")
        # Horde 2.5 (M == 0) Wave 5: Heavy Boomer escorts + Royal Palace Guard Squad Mini-Boss.
        # Dev Mode (M == 4) skips those so Wave 5 is reserved for the guaranteed Savage & Royal Test Wave!
        bc.jump_if_not("sc_m0_cs_high")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        emit_append_enemy(45, 5, 5, 1, 2, 12, False, True)  # AIType_BoomerGatling (Grinder)
        emit_append_enemy(44, 5, 5, 1, 2, 12, False, True)  # AIType_BoomerFlail (Mauler)

        # Palace Guard Squad: bIsBoss=TRUE on Wave 5 triggers native "MINI-BOSS WAVE:" banner + stinger!
        bc.jump_if_not("sc_m0_cs_high")
        bc.op(0x77).final_call(fn_findobj).strconst("GearGameContent.GearPawn_LocustPalaceGuard").obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
        emit_append_enemy(47, 5,  5, 3, 4,  8, True,  True)   # WAVE 5 MINI-BOSS: Royal Palace Guard Squad!

        bc.mark("sc_m0_cs_high")
        bc.jump_if_not("sc_m0_raam")
        bc.op(0x77).final_call(fn_findobj).strconst("GearGameContent.GearPawn_LocustPalaceGuard").obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
        emit_append_enemy(47, 8, 10, 1, 3,  8, False, False)  # High-wave Royal Bodyguards
        emit_append_enemy(70, 8, 10, 1, 2, 14, False, False)  # Bloodmount w/ Palace Guard

        def emit_attach_raam_squad(boss_wave):
            """Append SINGLE RAAM Boss (WaveCost=80, matches Brumak!) + dormant Mauler Elite (204) & Theron Elite (187)
            + dormant EnemySquadList[0] = [MaulerElite, MaulerElite, TheronElite]!
            Only fires when SpawnEnemy rolls General RAAM (185) as CurrentBoss."""
            emit_append_enemy(185, boss_wave, boss_wave, 1, 1, 80, True, True)
            # Dormant escorts (MinWave=99 -> NEVER picked on non-RAAM waves; spawned via CurrentSquad!)
            emit_append_enemy(204, 99, 99, 0, 2, 12, False, True)  # Mauler Elite (index in K -> save to V)
            bc.op(0x0F).local_var(L["V"]).local_var(L["K"])
            emit_append_enemy(187, 99, 99, 0, 1, 16, False, True)  # Theron Elite (index in K -> save to T)
            bc.op(0x0F).local_var(L["T"]).local_var(L["K"])

            # CoreSet.EnemySquadList.Length = 1 (slot 0 = [Mauler, Mauler, Theron], dormant MinWave=99!)
            bc.op(0x0F).op(0x36)
            c_sqlen = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
            bc.inst_var(prop_el_squads); bc.end_context(c_sqlen)
            bc.op(0x26)

            def emit_sq0_field(fprop):
                bc.op(0x35).ref(fprop).ref(st_sqi).raw(b"\x00\x01")
                bc.op(0x10).op(0x25)
                csq = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
                bc.inst_var(prop_el_squads); bc.end_context(csq)

            bc.op(0x0F); emit_sq0_field(prop_sqi_minw); bc.intconstbyte(99)
            bc.op(0x0F); emit_sq0_field(prop_sqi_maxw); bc.intconstbyte(99)
            bc.op(0x0F); emit_sq0_field(prop_sqi_cost); bc.intconstbyte(10)

            bc.op(0x0F).op(0x36); emit_sq0_field(prop_sqi_idxs); bc.intconstbyte(3)
            for si, var_k in enumerate(("V", "V", "T")):
                bc.op(0x0F).op(0x10).intconstbyte(si); emit_sq0_field(prop_sqi_idxs); bc.local_var(L[var_k])

        # General RAAM + Elite Squad (2x Mauler Elites + 1x Theron Elite): dedicated Boss Wave roll on W10/20/30/40/50!
        bc.mark("sc_m0_raam")
        # Option A: Savage & Royal MP-skin elites in Horde 2.5 CoreSet (Dev Mode spawns ALL 8 guaranteed on Wave 5!)
        bc.jump_if_not("sc_m0_raam_att")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        emit_append_guarded("GearGameContent.GearPawn_LocustSavGrenEliteMP", "sc_m0_cs_75",  75,  6, 10, 0, 1,  8, False, False, ("GearWeap_Shotgun", "GearWeap_FragGrenade"))
        emit_append_guarded("GearGameContent.GearPawn_LocustSavMarauderMP",  "sc_m0_cs_86",  86,  7, 10, 0, 1,  9, False, False, ("GearWeap_LocustAssaultRifle", "GearWeap_Shotgun"))
        # Onyx Savage Theron (202) is strictly a W5/15/25/35/45 mini-boss (sc_m4_w5_202) — NO ambient CoreSet leak!
        bc.mark("sc_m0_raam_att")
        if DEV_W10_TEST_BOSS == "MYRRAH":
            # Temporarily reserve Dev Mode (M == 4) Wave 10 for Queen Myrrah testing; Horde 2.5 (M == 0) keeps BOTH!
            bc.jump_if_not("sc_m4_w5_sq")
            bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.jump_if_not("sc_m4_w5_sq")
        bc.op(0x77).final_call(fn_findobj).strconst("GearGameContent.GearPawn_LocustGeneralRaam").obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
        emit_attach_raam_squad(10)

        # Horde 2.5 (M == 0, random Wave 5/15/25/35/45 mini-boss!) & Dev Mode (M == 4, guaranteed Wave 5!):
        #   - Wave 5 Boss (bIsBoss=True): Onyx Savage Theron (202 = AIType_RedshirtDLC, unused in Beast!, WaveCost=12)
        #   - CoreSet.EnemySquadList[1] (dormant MinWave=99, MaxWave=99; triggered once by HordeInteractTick on W5):
        #     Savage Kantus (41), Savage Grenadier Elite (75), Savage Marauder (86),
        #     Beast Rider (60), Bloodmount w/ Palace Guard (70), Savage Sniper (83 + Longshot), Butcher (68).
        bc.mark("sc_m4_w5_sq")
        bc.jump_if_not("sc_m4_w5_chk4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)  # M == 0 (Horde 2.5)
        bc.jump("sc_m4_w5_go")
        bc.mark("sc_m4_w5_chk4")
        bc.jump_if_not("sc_sentinel")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)  # M == 4 (Dev Mode)
        bc.mark("sc_m4_w5_go")

        if DEV_W5_TEST_BOSS == "GOLD":
            # Temporarily reserve Dev Mode (M == 4) Wave 5 for Gold Bounty testing; Horde 2.5 (M == 0) keeps ALL 3!
            bc.jump_if_not("sc_m4_sq1_init_chk")
            bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        emit_append_guarded(
            "GearGameContent.GearPawn_SavageTheronBlackMP", "sc_m4_w5_202",
            202, 5, 5, 1, 1, 12, True, True,
            ("GearWeap_Bow", "GearWeap_LocustAssaultRifle"),
        )
        bc.mark("sc_m4_sq1_init_chk")
        # Ensure EnemySquadList.Length >= 2 so slot [1] always exists cleanly
        bc.jump_if_not("sc_m4_sq1_init")
        bc.op(0x96).op(0x36)
        c_s2len = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_s2len)
        bc.intconstbyte(2).op(0x16)
        bc.op(0x0F).op(0x36)
        c_s2set = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_s2set)
        bc.intconstbyte(2)

        def emit_sq1_field(fprop, is_write=True):
            bc.op(0x35).ref(fprop).ref(st_sqi).raw(b"\x00\x01" if is_write else b"\x00\x00")
            bc.op(0x10).op(0x26)  # index 1 (EX_IntOne)
            csq1 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
            bc.inst_var(prop_el_squads); bc.end_context(csq1)

        def emit_sq1_push_last():
            bc.op(0x0F).local_var(L["V"]).op(0x36); emit_sq1_field(prop_sqi_idxs, False)
            bc.op(0x0F).op(0x36); emit_sq1_field(prop_sqi_idxs, True); bc.op(0x92).local_var(L["V"]).op(0x26).op(0x16)
            bc.op(0x0F).op(0x10).local_var(L["V"]); emit_sq1_field(prop_sqi_idxs, True); bc.local_var(L["K"])

        def emit_sq1_add_guarded(cls_full, skip_lbl, etype, inv_list=None, count=1):
            bc.jump_if_not(skip_lbl)
            bc.op(0x77).final_call(fn_findobj).strconst(cls_full).obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
            emit_append_enemy(etype, 99, 99, 0, count, 8, False, True, inv_list=inv_list)
            for _ in range(count):
                emit_sq1_push_last()
            bc.mark(skip_lbl)

        bc.mark("sc_m4_sq1_init")
        bc.op(0x0F); emit_sq1_field(prop_sqi_minw); bc.intconstbyte(99)
        bc.op(0x0F); emit_sq1_field(prop_sqi_maxw); bc.intconstbyte(99)
        bc.op(0x0F); emit_sq1_field(prop_sqi_cost); bc.intconstbyte(8)
        bc.op(0x0F).op(0x36); emit_sq1_field(prop_sqi_idxs); bc.op(0x25)

        emit_sq1_add_guarded("GearGameContent.GearPawn_LocustKantusSavageMP",            "sc_m4_s1_41", 41, ("GearWeap_LocustBurstPistol", "GearWeap_InkGrenade"), count=2)
        emit_sq1_add_guarded("GearGameContent.GearPawn_LocustSavGrenEliteMP",            "sc_m4_s1_75", 75, ("GearWeap_Shotgun", "GearWeap_FragGrenade"))
        emit_sq1_add_guarded("GearGameContent.GearPawn_LocustSavMarauderMP",             "sc_m4_s1_86", 86, ("GearWeap_LocustAssaultRifle", "GearWeap_Shotgun"))
        emit_sq1_add_guarded("GearGameContent.GearPawn_LocustBeastRider",                "sc_m4_s1_60", 60)
        emit_sq1_add_guarded("GearGameContent.GearPawn_LocustBloodMountWithPalaceGuard", "sc_m4_s1_70", 70)
        emit_append_enemy(83, 99, 99, 0, 1, 8, False, True, inv_list=("GearWeap_SniperRifle",))
        emit_sq1_push_last()
        emit_append_enemy(68, 99, 99, 0, 1, 8, False, True)
        emit_sq1_push_last()

        # Option C: Queen Myrrah's Final Stand (Wave 50 finale in Horde 2.5 M==0; Wave 10/50 in Dev Mode M==4!)
        #   - Horde 2.5 (M==0): appended DORMANT (99..99); StartNextWave arms & locks her on Wave 50 ONLY
        #     (ExtendedRestartCount==4 && InvasionCurrentWaveIndex==10) while disarming all other Wave 50 bosses!
        #   - Dev Mode (M==4): armed at 10..10 so DEV_W10_TEST_BOSS=="MYRRAH" stays testable on Wave 10 (and 50).
        #   - CoreSet.EnemySquadList[2] (dormant MinWave=99, MaxWave=99; triggered once when CurrentBoss==203):
        #     2x Royal Palace Guard (47, WaveCost=8/$280), 2x Armored Kantus (85, WaveCost=12/$420),
        #     1x Bloodmount w/ Palace Guard (70, WaveCost=14/$490). Total cost = 54 <= 60 floor.
        bc.mark("sc_m0_qm_sq")
        bc.jump_if_not("sc_m0_qm_chk4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)  # M == 0 (Horde 2.5)
        bc.jump("sc_m0_qm_go")
        bc.mark("sc_m0_qm_chk4")
        bc.jump_if_not("sc_sentinel")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)  # M == 4 (Dev Mode)
        bc.mark("sc_m0_qm_go")
        bc.jump_if_not("sc_m0_gb_sq")
        bc.op(0x77).final_call(fn_findobj).strconst("GearGameContent.GearPawn_LocustMyrrahMP").obj_const(cls_class).op(0x16).op(0x2A).op(0x16)

        bc.jump_if_not("sc_m0_qm_d4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)  # M == 0 -> dormant 99..99 until Wave 50!
        emit_append_enemy(203, 99, 99, 1, 1, 12, True, True, inv_list=("GearWeap_Bow", "GearWeap_LocustPistol"))
        bc.jump("sc_m0_qm_sq_mk")
        bc.mark("sc_m0_qm_d4")
        emit_append_enemy(203, 10, 10, 1, 1, 12, True, True, inv_list=("GearWeap_Bow", "GearWeap_LocustPistol"))
        bc.mark("sc_m0_qm_sq_mk")

        # Ensure EnemySquadList.Length >= 3 so slot [2] always exists cleanly
        bc.jump_if_not("sc_m0_sq2_init")
        bc.op(0x96).op(0x36)
        c_s3len = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_s3len)
        bc.intconstbyte(3).op(0x16)
        bc.op(0x0F).op(0x36)
        c_s3set = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_s3set)
        bc.intconstbyte(3)

        def emit_sq2_field(fprop, is_write=True):
            bc.op(0x35).ref(fprop).ref(st_sqi).raw(b"\x00\x01" if is_write else b"\x00\x00")
            bc.op(0x10).intconstbyte(2)  # index 2
            csq2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
            bc.inst_var(prop_el_squads); bc.end_context(csq2)

        def emit_sq2_push_last():
            bc.op(0x0F).local_var(L["V"]).op(0x36); emit_sq2_field(prop_sqi_idxs, False)
            bc.op(0x0F).op(0x36); emit_sq2_field(prop_sqi_idxs, True); bc.op(0x92).local_var(L["V"]).op(0x26).op(0x16)
            bc.op(0x0F).op(0x10).local_var(L["V"]); emit_sq2_field(prop_sqi_idxs, True); bc.local_var(L["K"])

        def emit_sq2_add_guarded(cls_full, skip_lbl, etype, count=1, wave_cost=8):
            bc.jump_if_not(skip_lbl)
            bc.op(0x77).final_call(fn_findobj).strconst(cls_full).obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
            emit_append_enemy(etype, 99, 99, 0, count, wave_cost, False, True)
            for _ in range(count):
                emit_sq2_push_last()
            bc.mark(skip_lbl)

        bc.mark("sc_m0_sq2_init")
        bc.op(0x0F); emit_sq2_field(prop_sqi_minw); bc.intconstbyte(99)
        bc.op(0x0F); emit_sq2_field(prop_sqi_maxw); bc.intconstbyte(99)
        bc.op(0x0F); emit_sq2_field(prop_sqi_cost); bc.intconstbyte(8)
        bc.op(0x0F).op(0x36); emit_sq2_field(prop_sqi_idxs); bc.op(0x25)

        emit_sq2_add_guarded("GearGameContent.GearPawn_LocustPalaceGuard",            "sc_m0_s2_47", 47, count=2, wave_cost=8)
        emit_sq2_add_guarded("GearGameContent.GearPawn_LocustKantusArmor",            "sc_m0_s2_85", 85, count=2, wave_cost=12)
        emit_sq2_add_guarded("GearGameContent.GearPawn_LocustBloodMountWithPalaceGuard", "sc_m0_s2_70", 70, count=1, wave_cost=14)

        # Option B: Gold Bounty Hunters (Golden Miner 194 = $700 + Golden Hunter 196 = $875!)
        #   - Horde 2.5 (M==0): STRICTLY W5/15/25/35/45 Mini-Boss roll (196, bIsBoss=True, cost=12) w/ EnemySquadList[3]!
        #   - Dev Mode (M==4): Wave 5 Gold Bounty Wave (196, bIsBoss=True, cost=12) w/ EnemySquadList[3]!
        #   - CoreSet.EnemySquadList[3] = [2x Golden Miner (194), 1x Golden Hunter (196)] (cost=24 <= 60 floor).
        #   (Zero ambient leaks onto W1-4, W6-9, or Wave 50 Queen Myrrah!)
        bc.mark("sc_m0_gb_sq")
        bc.jump_if_not("sc_m0_gb_boss4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)  # M == 0 (Horde 2.5)
        emit_append_guarded(
            "GearGameContent.GearPawn_LocustHunterGoldMP", "sc_m0_gb_b5",
            196, 5, 5, 1, 1, 12, True, True,
            ("GearWeap_SniperRifle", "GearWeap_LocustPistol", "GearWeap_InkGrenade"),
        )
        bc.jump("sc_m0_gb_sq3")
        bc.mark("sc_m0_gb_boss4")
        if DEV_W5_TEST_BOSS != "SAVAGE":
            emit_append_guarded(
                "GearGameContent.GearPawn_LocustHunterGoldMP", "sc_m0_gb_b3",
                196, 5, 5, 1, 1, 12, True, True,
                ("GearWeap_SniperRifle", "GearWeap_LocustPistol", "GearWeap_InkGrenade"),
            )

        bc.mark("sc_m0_gb_sq3")
        bc.jump_if_not("sc_m0_sq3_init")
        bc.op(0x96).op(0x36)
        c_s4len = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_s4len)
        bc.intconstbyte(4).op(0x16)
        bc.op(0x0F).op(0x36)
        c_s4set = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_s4set)
        bc.intconstbyte(4)

        def emit_sq3_field(fprop, is_write=True):
            bc.op(0x35).ref(fprop).ref(st_sqi).raw(b"\x00\x01" if is_write else b"\x00\x00")
            bc.op(0x10).intconstbyte(3)  # index 3
            csq3 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
            bc.inst_var(prop_el_squads); bc.end_context(csq3)

        def emit_sq3_push_last():
            bc.op(0x0F).local_var(L["V"]).op(0x36); emit_sq3_field(prop_sqi_idxs, False)
            bc.op(0x0F).op(0x36); emit_sq3_field(prop_sqi_idxs, True); bc.op(0x92).local_var(L["V"]).op(0x26).op(0x16)
            bc.op(0x0F).op(0x10).local_var(L["V"]); emit_sq3_field(prop_sqi_idxs, True); bc.local_var(L["K"])

        def emit_sq3_add_guarded(cls_full, skip_lbl, etype, inv_list, count=1, wave_cost=8):
            bc.jump_if_not(skip_lbl)
            bc.op(0x77).final_call(fn_findobj).strconst(cls_full).obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
            emit_append_enemy(etype, 99, 99, 0, count, wave_cost, False, True, inv_list=inv_list)
            for _ in range(count):
                emit_sq3_push_last()
            bc.mark(skip_lbl)

        bc.mark("sc_m0_sq3_init")
        bc.op(0x0F); emit_sq3_field(prop_sqi_minw); bc.intconstbyte(99)
        bc.op(0x0F); emit_sq3_field(prop_sqi_maxw); bc.intconstbyte(99)
        bc.op(0x0F); emit_sq3_field(prop_sqi_cost); bc.intconstbyte(8)
        bc.op(0x0F).op(0x36); emit_sq3_field(prop_sqi_idxs); bc.op(0x25)

        emit_sq3_add_guarded("GearGameContent.GearPawn_LocustDrone2GoldMP", "sc_m0_s3_194", 194, ("GearWeap_Shotgun", "GearWeap_FragGrenade"), count=2, wave_cost=8)
        emit_sq3_add_guarded("GearGameContent.GearPawn_LocustHunterGoldMP", "sc_m0_s3_196", 196, ("GearWeap_SniperRifle", "GearWeap_LocustPistol", "GearWeap_InkGrenade"), count=1, wave_cost=8)
        bc.jump("sc_sentinel")

        # Queen: Wave 5 heavy escorts (bIsBoss=False so W5 Mini-Boss slot stays 100% signature Vanguard/Savage/Gold!)
        bc.mark("sc_m0_queen")
        emit_check_list_name("Queen", "sc_m0_sav")
        emit_append_enemy(85, 5, 5, 2, 3, 12, False, True)  # Armored Kantus escort
        emit_append_enemy(50, 5, 5, 1, 2, 10, False, True)  # Bloodmount escort
        emit_append_guarded("GearGameContent.GearPawn_LocustBeastRider",            "sc_m0_qn_60", 60, 5, 10, 0, 2,  9, False, False)
        emit_append_guarded("GearGameContent.GearPawn_LocustSavMarauderMP",         "sc_m0_qn_86", 86, 6, 10, 0, 1,  9, False, False, ("GearWeap_LocustAssaultRifle", "GearWeap_Shotgun"))
        emit_append_guarded("GearGameContent.GearPawn_LocustBloodMountWithPalaceGuard", "sc_m0_qn_70", 70, 8, 10, 0, 1, 14, False, False)
        bc.jump("sc_sentinel")

        # Savage: Wave 5 heavy escorts + FULL Savage Elite Roster!
        bc.mark("sc_m0_sav")
        emit_check_list_name("Savage", "sc_m0_lamb")
        emit_append_enemy(84, 5, 5, 2, 3, 10, False, True)  # Savage Boomer escort
        emit_append_enemy(12, 5, 5, 1, 2, 12, False, True)  # Serapede escort
        emit_append_enemy(83, 3, 10, 0, 2,  7, False, False, ("GearWeap_SniperRifle",))  # Savage Sniper (Longshot)
        emit_append_enemy(68, 5, 10, 1, 2, 10, False, False)                              # Butcher (promoted to W5-10!)
        emit_append_guarded("GearGameContent.GearPawn_LocustSavGrenEliteMP", "sc_m0_sv_75",  75,  4, 10, 0, 2,  8, False, False, ("GearWeap_Shotgun", "GearWeap_FragGrenade"))
        emit_append_guarded("GearGameContent.GearPawn_LocustSavMarauderMP",  "sc_m0_sv_86",  86,  5, 10, 0, 2,  9, False, False, ("GearWeap_LocustAssaultRifle", "GearWeap_Shotgun"))
        # Onyx Savage Theron (202) is strictly a W5/15/25/35/45 mini-boss (sc_m4_w5_202) — NO ambient Savage leak!
        bc.jump("sc_sentinel")

        # LambentWithZerker / LambentWithGunker: Wave 5 heavy escort (bIsBoss=False so W5 Mini-Boss stays signature!)
        bc.mark("sc_m0_lamb")
        emit_append_enemy(114, 5, 5, 2, 3, 12, False, True)  # Lambent Drudge Mutant escort
        bc.jump("sc_sentinel")

        # ==================== MODE 1: HORDE FRENZY (4-WAVE BOSS CYCLES) ====================
        bc.mark("sc_m1")
        bc.jump_if_not("sc_m2")
        bc.op(0x9A).local_var(L["M"]).op(0x26).op(0x16)

        bc.op(0x0F).local_var(L["J"]).op(0x25)
        bc.mark("sc_m1_jloop")
        bc.jump_if_not("sc_m1_add")
        bc.op(0x96).local_var(L["J"]).local_var(L["K"]).op(0x16)

        bc.jump_if_not("sc_m1_norm")
        bc.op(0x2D); emit_el_field(prop_esi_boss, "J", False)
        bc.op(0x0F); emit_el_field(prop_esi_minw, "J"); bc.intconstbyte(4)
        bc.op(0x0F); emit_el_field(prop_esi_maxw, "J"); bc.intconstbyte(4)
        bc.op(0x14); emit_el_field(prop_esi_abs,  "J"); bc.op(0x27)
        bc.jump("sc_m1_jnext")

        bc.mark("sc_m1_norm")
        bc.op(0x0F).local_var(L["V"]); emit_el_field(prop_esi_minw, "J", False)
        bc.op(0x0F).local_var(L["T"]); emit_el_field(prop_esi_maxw, "J", False)
        bc.jump_if_not("sc_m1_w2")
        bc.op(0x98).local_var(L["V"]).intconstbyte(3).op(0x16)
        bc.op(0x0F); emit_el_field(prop_esi_minw, "J"); bc.op(0x26)
        bc.jump("sc_m1_mw")
        bc.mark("sc_m1_w2")
        bc.jump_if_not("sc_m1_w3")
        bc.op(0x98).local_var(L["V"]).intconstbyte(6).op(0x16)
        bc.op(0x0F); emit_el_field(prop_esi_minw, "J"); bc.intconstbyte(2)
        bc.jump("sc_m1_mw")
        bc.mark("sc_m1_w3")
        bc.op(0x0F); emit_el_field(prop_esi_minw, "J"); bc.intconstbyte(3)

        bc.mark("sc_m1_mw")
        bc.jump_if_not("sc_m1_mw4")
        bc.op(0x97).local_var(L["T"]).op(0x25).op(0x16)
        bc.jump_if_not("sc_m1_mw4")
        bc.op(0x98).local_var(L["T"]).intconstbyte(4).op(0x16)
        bc.op(0x0F); emit_el_field(prop_esi_maxw, "J"); bc.intconstbyte(2)
        bc.jump("sc_m1_jnext")
        bc.mark("sc_m1_mw4")
        bc.op(0x0F); emit_el_field(prop_esi_maxw, "J"); bc.intconstbyte(4)

        bc.mark("sc_m1_jnext")
        bc.op(0x0F).local_var(L["J"]).op(0x92).local_var(L["J"]).op(0x26).op(0x16)
        bc.jump("sc_m1_jloop")

        bc.mark("sc_m1_add")
        emit_check_list_name("CoreSet", "sc_sentinel")
        bc.jump_if_not("sc_m1_raam")
        bc.op(0x77).final_call(fn_findobj).strconst("GearGameContent.GearPawn_LocustPalaceGuard").obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
        emit_append_enemy(47, 3, 4, 1, 2, 8, False, False)
        bc.mark("sc_m1_raam")
        emit_append_guarded("GearGameContent.GearPawn_LocustSavGrenEliteMP", "sc_m1_cs_75",  75,  2, 4, 0, 1,  8, False, False, ("GearWeap_Shotgun", "GearWeap_FragGrenade"))
        emit_append_guarded("GearGameContent.GearPawn_LocustSavMarauderMP",  "sc_m1_cs_86",  86,  2, 4, 0, 1,  9, False, False, ("GearWeap_LocustAssaultRifle", "GearWeap_Shotgun"))
        emit_append_guarded("GearGameContent.GearPawn_LocustKantusSavageMP", "sc_m1_cs_41",  41,  4, 4, 0, 1, 14, False, True, ("GearWeap_LocustBurstPistol", "GearWeap_InkGrenade"))
        emit_append_guarded("GearGameContent.GearPawn_SavageTheronBlackMP",  "sc_m1_cs_202", 202, 4, 4, 0, 1, 12, False, True, ("GearWeap_Bow", "GearWeap_LocustAssaultRifle"))
        bc.jump_if_not("sc_sentinel")
        bc.op(0x77).final_call(fn_findobj).strconst("GearGameContent.GearPawn_LocustGeneralRaam").obj_const(cls_class).op(0x16).op(0x2A).op(0x16)
        emit_attach_raam_squad(4)
        bc.jump("sc_sentinel")

        # ==================== MODE 2: CLASSIC HORDE (AUTHENTIC GEARS 2!) ====================
        # NO bosses (disables ALL bIsBoss entries!), NO Gears 3-only enemies!
        # Queen already has Wretches, Hunters, Flame Boomers, Lancer Guards, & non-boss Bloodmounts!
        bc.mark("sc_m2")
        bc.jump_if_not("sc_sentinel")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(2).op(0x16)

        bc.op(0x0F).local_var(L["J"]).op(0x25)
        bc.mark("sc_m2_jloop")
        bc.jump_if_not("sc_m2_squads")
        bc.op(0x96).local_var(L["J"]).local_var(L["K"]).op(0x16)

        # First: strip ALL bosses (Brumak, Berserker, Reaver, Corpser, etc.)!
        bc.jump_if_not("sc_m2_chktype")
        bc.op(0x2D); emit_el_field(prop_esi_boss, "J", False)
        bc.op(0x0F); emit_el_field(prop_esi_minw, "J"); bc.intconstbyte(99)
        bc.op(0x0F); emit_el_field(prop_esi_maxw, "J"); bc.intconstbyte(99)
        bc.op(0x14); emit_el_field(prop_esi_boss, "J"); bc.op(0x28)
        bc.jump("sc_m2_jnext")

        # Second: strip ALL Gears 3-only enemies
        bc.mark("sc_m2_chktype")
        bc.op(0x0F).local_var(L["T"]).raw(bytes([0x38, 0x3A])); emit_el_field(prop_esi_type, "J", False)
        for bi, btype in enumerate(CLASSIC_BAN_TYPES):
            nxt_b = f"sc_m2_b{bi+1}"
            bc.jump_if_not(nxt_b)
            bc.op(0x9A).local_var(L["T"]).intconstbyte(btype).op(0x16)
            bc.op(0x0F); emit_el_field(prop_esi_minw, "J"); bc.intconstbyte(99)
            bc.op(0x0F); emit_el_field(prop_esi_maxw, "J"); bc.intconstbyte(99)
            bc.op(0x14); emit_el_field(prop_esi_boss, "J"); bc.op(0x28)
            bc.jump("sc_m2_jnext")
            bc.mark(nxt_b)

        bc.mark("sc_m2_jnext")
        bc.op(0x0F).local_var(L["J"]).op(0x92).local_var(L["J"]).op(0x26).op(0x16)
        bc.jump("sc_m2_jloop")

        # Third: strip Queen.EnemySquadList[1] (4-Shrieker FlyingSecurityBot squad!) while keeping Wretch squad [0]!
        bc.mark("sc_m2_squads")
        emit_check_list_name("Queen", "sc_sentinel")
        bc.jump_if_not("sc_sentinel")
        bc.op(0x97).op(0x36)
        c_sql0 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sql0)
        bc.op(0x26).op(0x16)
        bc.op(0x0F).op(0x36)
        c_sql1 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sql1)
        bc.op(0x26)

        # Append disabled sentinel (WaveCost=999) + sync EnemyListAliveCount
        bc.mark("sc_sentinel")
        emit_append_enemy(0, 99, 99, 0, 0, 999, False, True)
        bc.op(0x0F).op(0x36)
        c_al_set = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_alive)
        bc.inst_var(prop_el_alive); bc.end_context(c_al_set)
        bc.op(0x36)
        c_el_len = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_el_len)

        bc.mark("sc_inext")
        bc.op(0x0F).local_var(L["I"]).op(0x92).local_var(L["I"]).op(0x26).op(0x16)
        bc.jump("sc_iloop")
        bc.mark("sc_ret")

    fn_sculpt = reg_f17(
        "SculptAllLists", 0, 0x00020002, build_sculpt_lists,
        [
            ("M",    "int", None,      0),
            ("I",    "int", None,      0),
            ("J",    "int", None,      0),
            ("K",    "int", None,      0),
            ("V",    "int", None,      0),
            ("T",    "int", None,      0),
            ("List", "obj", cls_elist, 0),
        ],
    )

    # 5. MakeClassicPickupsFree() - Classic Horde: no fortifications, no challenges,
    #    ALL map weapons, grenades & ammo boxes $0 FREE!
    def build_classic_free(bc, L):
        bc.jump_if_not("cf_ret")
        bc.op(0x9A).final_call(fn_get_set).intconstbyte(20).op(0x25).op(0x16).intconstbyte(2).op(0x16)

        # Enforce no fortifications & destroy any active Bonus Objective!
        bc.jump_if_not("cf_wpf")
        bc.op(0x77).inst_var(prop_h_gri).op(0x2A).op(0x16)
        bc.let_bool_ctx(lambda b: b.inst_var(prop_h_gri), prop_gri_canfort, False)
        bc.let_bool_ctx(lambda b: b.inst_var(prop_h_gri), prop_gri_hasflag, False)
        bc.op(0x0F).op(0x36)
        c3 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_fmarks)
        bc.inst_var(prop_gri_fmarks); bc.end_context(c3); bc.op(0x25)
        bc.op(0x0F).op(0x36)
        c4 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_fflags)
        bc.inst_var(prop_gri_fflags); bc.end_context(c4); bc.op(0x25)
        c5 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), 0)
        bc.virt_call("SetFortificationPlacement").op(0x28).op(0x16); bc.end_context(c5)

        # Destroy ActiveBonusObjective if somehow present
        bc.jump_if_not("cf_wpf")
        bc.op(0x77)
        c_ab = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_actbon)
        bc.inst_var(prop_gri_actbon); bc.end_context(c_ab)
        bc.op(0x2A).op(0x16)
        c_ds = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_gri_actbon), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.inst_var(prop_h_gri), prop_gri_actbon)
            ),
            ret_destroy,
        )
        bc.raw(bytes([0x61, 0x17, 0x16])); bc.end_context(c_ds)
        bc.op(0x0F)
        c_ab2 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_actbon)
        bc.inst_var(prop_gri_actbon); bc.end_context(c_ab2); bc.op(0x2A)

        # AllActors(class'GearWeaponPickupFactory', WPF) -> bPurchaseExempt=true, WeaponPickupClass.default.HordeCost=0, CheckPurchaseGlow()!
        bc.mark("cf_wpf")
        bc.op(0x2F).raw(bytes([0x61, 0x30])).obj_const(cls_wpf).local_var(L["WPF"]).op(0x4A).op(0x16)
        bc.u16_placeholder("cf_wpf_pop")
        bc.let_bool_ctx(lambda b: b.local_var(L["WPF"]), prop_wpf_exempt, True)
        bc.jump_if_not("cf_wpf_gl")
        bc.op(0x77)
        c_wc0 = bc.begin_context(lambda b: b.local_var(L["WPF"]), prop_wpf_wcls)
        bc.inst_var(prop_wpf_wcls); bc.end_context(c_wc0)
        bc.op(0x2A).op(0x16)
        # Zero WeaponPickupClass.default.HordeCost = 0 so weapons stay $0 FREE even after pickup/respawn!
        bc.op(0x0F).op(0x12)
        c_wc1 = bc.begin_context(lambda b: b.local_var(L["WPF"]), prop_wpf_wcls)
        bc.inst_var(prop_wpf_wcls); bc.end_context(c_wc1)
        wskip_wc = len(bc.buf)
        bc.raw(b"\x00\x00").ref(prop_gw_hcost).op(0x00)
        after_wc = bc.mem
        bc.op(0x02).ref(prop_gw_hcost)
        struct.pack_into(">H", bc.buf, wskip_wc, bc.mem - after_wc)
        bc.op(0x25)
        bc.mark("cf_wpf_gl")
        c_gl = bc.begin_context(lambda b: b.local_var(L["WPF"]), 0)
        bc.final_call(fn_wpf_glow).op(0x16); bc.end_context(c_gl)
        bc.op(0x31)
        bc.mark("cf_wpf_pop")
        bc.op(0x30)

        # AllActors(class'GearAmmoPickup_AmmoCase', AC) -> zero all AmmoAmounts[J].HordeCost!
        bc.op(0x2F).raw(bytes([0x61, 0x30])).obj_const(cls_ammocase).local_var(L["AC"]).op(0x4A).op(0x16)
        bc.u16_placeholder("cf_ac_pop")
        bc.op(0x0F).local_var(L["J"]).op(0x25)
        bc.mark("cf_ac_jloop")
        bc.jump_if_not("cf_ac_next")
        bc.op(0x96).local_var(L["J"]).op(0x36)
        c_al = bc.begin_context(lambda b: b.local_var(L["AC"]), prop_ac_amts)
        bc.inst_var(prop_ac_amts); bc.end_context(c_al)
        bc.op(0x16)
        bc.op(0x0F).op(0x35).ref(prop_ami_cost).ref(st_ami).raw(b"\x00\x01")
        bc.op(0x10).local_var(L["J"])
        c_am = bc.begin_context(lambda b: b.local_var(L["AC"]), prop_ac_amts)
        bc.inst_var(prop_ac_amts); bc.end_context(c_am)
        bc.op(0x25)
        bc.op(0x0F).local_var(L["J"]).op(0x92).local_var(L["J"]).op(0x26).op(0x16)
        bc.jump("cf_ac_jloop")
        bc.mark("cf_ac_next")
        bc.op(0x31)
        bc.mark("cf_ac_pop")
        bc.op(0x30)

        bc.mark("cf_ret")

    fn_classic_free = reg_f17(
        "MakeClassicPickupsFree", 0, 0x00020002, build_classic_free,
        [
            ("J",   "int", None,         0),
            ("WPF", "obj", cls_wpf,      0),
            ("AC",  "obj", cls_ammocase, 0),
        ],
    )

    # 6. HordeBotRepairTick() - 3.0s loop: Friendly COG bots spend OWN cash ONLY on
    #    Red (bCrippled or < 35% HP) and Yellow (< 70% HP) fortification repairs!
    def build_bot_repair(bc, L):
        # Skip Classic Horde (M == 2) or if no fortifications built
        bc.jump_if_not("br_chk_gri")
        bc.op(0x9A).final_call(fn_get_set).intconstbyte(20).op(0x25).op(0x16).intconstbyte(2).op(0x16)
        bc.jump("br_ret")

        bc.mark("br_chk_gri")
        bc.jump_if_not("br_ret")
        bc.op(0x77).inst_var(prop_h_gri).op(0x2A).op(0x16)
        bc.jump_if_not("br_ret")
        bc.op(0x97).op(0x36)
        c_fl = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_forts)
        bc.inst_var(prop_gri_forts); bc.end_context(c_fl)
        bc.op(0x25).op(0x16)

        # For each living GearAI_TDM bot with cash > 0
        bc.op(0x2F)
        c_it = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_ai_tdm).local_var(L["AI"]).op(0x16)
        bc.u16_placeholder("br_it_pop")

        # Guard AI.Pawn != None && AI.Pawn.Health > 0
        bc.jump_if_not("br_it_next")
        bc.op(0x77)
        c_p = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_p)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("br_it_next")
        bc.op(0x97)
        c_hp = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["AI"]), prop_ctrl_pawn)
            ),
            prop_pawn_hp,
        )
        bc.inst_var(prop_pawn_hp); bc.end_context(c_hp)
        bc.op(0x25).op(0x16)

        # Guard HPRI = GearHordePRI(AI.PlayerReplicationInfo); HPRI != None && HPRI.Score > 0.0
        bc.op(0x0F).local_var(L["HPRI"]).dyn_cast(cls_hpri)
        c_pr = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_pr)
        bc.jump_if_not("br_it_next")
        bc.op(0x77).local_var(L["HPRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("br_it_next")
        bc.op(0xB1)
        c_sc0 = bc.begin_context(lambda b: b.local_var(L["HPRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_sc0)
        bc.fltconst(0.0).op(0x16)

        # Scan HordeGRI.Fortifications for best nearby (<= 900 uu) Red or Yellow affordable fort!
        bc.op(0x0F).local_var(L["BestFort"]).op(0x2A)
        bc.let_bool_local(L["bRed"], False)
        bc.op(0x0F).local_var(L["I"]).op(0x25)
        bc.mark("br_floop")
        bc.jump_if_not("br_do_rep")
        bc.op(0x96).local_var(L["I"]).op(0x36)
        c_fl2 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_forts)
        bc.inst_var(prop_gri_forts); bc.end_context(c_fl2)
        bc.op(0x16)

        bc.op(0x0F).local_var(L["Fort"]).op(0x10).local_var(L["I"])
        c_fe = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_forts)
        bc.inst_var(prop_gri_forts); bc.end_context(c_fe)
        bc.jump_if_not("br_fnext")
        bc.op(0x77).local_var(L["Fort"]).op(0x2A).op(0x16)

        # Check distance <= 900.0 uu: VSize(AI.Pawn.Location - Fort.Location) <= 900.0
        bc.jump_if_not("br_fnext")
        bc.op(0xB2).op(0xE1).op(0xD8)
        c_aloc = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["AI"]), prop_ctrl_pawn)
            ),
            prop_actor_loc,
        )
        bc.inst_var(prop_actor_loc); bc.end_context(c_aloc)
        c_floc = bc.begin_context(lambda b: b.local_var(L["Fort"]), prop_actor_loc)
        bc.inst_var(prop_actor_loc); bc.end_context(c_floc)
        bc.op(0x16).op(0x16).fltconst(900.0).op(0x16)

        # Cost = Fort.GetRepairCost(); if (Cost <= 0 || HPRI.Score < float(Cost)) continue;
        bc.op(0x0F).local_var(L["Cost"])
        c_rc = bc.begin_context(lambda b: b.local_var(L["Fort"]), ret_fort_rcost)
        bc.virt_call("GetRepairCost").op(0x16); bc.end_context(c_rc)
        bc.jump_if_not("br_fnext")
        bc.op(0x97).local_var(L["Cost"]).op(0x25).op(0x16)
        bc.jump_if_not("br_fnext")
        bc.op(0xB3)
        c_sc1 = bc.begin_context(lambda b: b.local_var(L["HPRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_sc1)
        bc.raw(bytes([0x38, 0x3F])).local_var(L["Cost"]).op(0x16)

        # Pct = Fort.GetConditionPct(); RED = bCrippled || Pct < 0.35; YELLOW = Pct < 0.70 (NEVER GREEN!)
        bc.op(0x0F).local_var(L["Pct"])
        c_cp = bc.begin_context(lambda b: b.local_var(L["Fort"]), ret_fort_cond)
        bc.virt_call("GetConditionPct").op(0x16); bc.end_context(c_cp)

        # Check Red first (Fort.bCrippled || Pct < 0.35)
        bc.jump_if_not("br_chk_red2")
        bc.read_bool_ctx(lambda b: b.local_var(L["Fort"]), prop_fort_crip)
        bc.jump("br_take_red")
        bc.mark("br_chk_red2")
        bc.jump_if_not("br_chk_yel")
        bc.op(0xB0).local_var(L["Pct"]).fltconst(0.35).op(0x16)
        bc.mark("br_take_red")
        bc.op(0x0F).local_var(L["BestFort"]).local_var(L["Fort"])
        bc.let_bool_local(L["bRed"], True)
        bc.jump("br_do_rep")  # Immediately repair Red!

        # Check Yellow (Pct < 0.70) only if we haven't found a Red/Yellow candidate yet
        bc.mark("br_chk_yel")
        bc.jump_if_not("br_fnext")
        bc.op(0xB0).local_var(L["Pct"]).fltconst(0.70).op(0x16)
        bc.jump_if_not("br_fnext")
        bc.op(0x72).local_var(L["BestFort"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["BestFort"]).local_var(L["Fort"])

        bc.mark("br_fnext")
        bc.op(0x0F).local_var(L["I"]).op(0x92).local_var(L["I"]).op(0x26).op(0x16)
        bc.jump("br_floop")

        bc.mark("br_do_rep")
        bc.jump_if_not("br_it_next")
        bc.op(0x77).local_var(L["BestFort"]).op(0x2A).op(0x16)
        # Virtual Repair(AI, 1.0) handles both normal & Crippled states and deducts AI's OWN cash!
        c_rp = bc.begin_context(lambda b: b.local_var(L["BestFort"]), 0)
        bc.virt_call("Repair").local_var(L["AI"]).fltconst(1.0).op(0x16); bc.end_context(c_rp)

        bc.mark("br_it_next")
        bc.op(0x31)
        bc.mark("br_it_pop")
        bc.op(0x30)
        bc.end_context(c_it)
        bc.mark("br_ret")

    fn_bot_repair = reg_f17(
        "HordeBotRepairTick", 0, 0x00020002, build_bot_repair,
        [
            ("I",        "int",  None,     0),
            ("Cost",     "int",  None,     0),
            ("Pct",      "flt",  None,     0),
            ("bRed",     "bool", None,     0),
            ("AI",       "obj",  cls_ai_tdm, 0),
            ("HPRI",     "obj",  cls_hpri, 0),
            ("Fort",     "obj",  cls_fort, 0),
            ("BestFort", "obj",  cls_fort, 0),
        ],
    )

    # 7a. HordeVulcanTick(int M) — Dev Mode Vulcan+AmmoBox spawn & COG Bot co-op helper!
    #   - Dev Mode (M == 4): if no CoopMGSyncActor exists, spawn official Horde AirDrop Vulcan + Ammo Box beside player.
    #   - All modes: if a human holds either the Vulcan OR Ammo Box, nearest COG bot fetches the matching piece
    #     (via SetMoveGoal + GiveTo), pushes AICmd_HoldingVulcanAmmoBox when bot carries the box, and stays close!
    def build_vulcan_tick(bc, L):
        # ---- Part 1: Dev Mode (M == 4) spawn linked Vulcan + Ammo Box beside first living human ----
        bc.jump_if_not("vt_coop")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)

        bc.let_bool_local(L["bHasVulcan"], False)
        bc.op(0x2F)
        bc.final_call(fn_dynactors).obj_const(cls_coop_sync).local_var(L["Sync"]).op(0x4A).op(0x16)
        bc.u16_placeholder("vt_da_pop")
        bc.let_bool_local(L["bHasVulcan"], True)
        bc.jump("vt_da_pop")
        bc.op(0x31)
        bc.mark("vt_da_pop")
        bc.op(0x30)

        bc.jump_if_not("vt_coop")
        bc.op(0x81).op(0x2D).local_var(L["bHasVulcan"]).op(0x16)

        bc.op(0x2F)
        c_sp_it = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_gpc).local_var(L["PC"]).op(0x16)
        bc.u16_placeholder("vt_sp_pop")
        bc.op(0x0F).local_var(L["HumanGP"]).dyn_cast(cls_gearpawn)
        c_sp_p = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_sp_p)
        bc.jump_if_not("vt_sp_next")
        bc.op(0x77).local_var(L["HumanGP"]).op(0x2A).op(0x16)
        bc.jump_if_not("vt_sp_next")
        bc.op(0x97)
        c_sp_hp = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_pawn_hp)
        bc.inst_var(prop_pawn_hp); bc.end_context(c_sp_hp)
        bc.op(0x25).op(0x16)

        # GetAxes(HumanGP.Rotation, Fwd, Right, Up) -> spawn right IN FRONT of player's facing direction!
        bc.final_call(fn_getaxes)
        c_srot = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_actor_rot)
        bc.inst_var(prop_actor_rot); bc.end_context(c_srot)
        bc.local_var(L["Fwd"]).local_var(L["Right"]).local_var(L["Up"]).op(0x16)
        bc.op(0x0F).local_var(L["SpawnLoc"]).op(0xD7).op(0xD7)
        c_sp_loc = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_actor_loc)
        bc.inst_var(prop_actor_loc); bc.end_context(c_sp_loc)
        bc.op(0xD4).local_var(L["Fwd"]).fltconst(115.0).op(0x16).op(0x16)
        bc.op(0x23).raw(struct.pack(">fff", 0.0, 0.0, 30.0)).op(0x16)

        # Spawn GearHordeAirDrop_Content (Exp 32), invoke native Pickup_Vulcan (Exp 31), Destroy drop marker!
        bc.op(0x0F).local_var(L["Drop"]).dyn_cast(32)
        bc.final_call(fn_spawn).obj_const(32).op(0x2A).op(0x4A).local_var(L["SpawnLoc"]).op(0x4A).op(0x4A).op(0x27).op(0x16)
        bc.jump_if_not("vt_sp_pop")
        bc.op(0x77).local_var(L["Drop"]).op(0x2A).op(0x16)
        c_pv = bc.begin_context(lambda b: b.local_var(L["Drop"]), 0)
        bc.virt_call("Pickup_Vulcan").local_var(L["HumanGP"]).op(0x16); bc.end_context(c_pv)
        c_dd = bc.begin_context(lambda b: b.local_var(L["Drop"]), ret_destroy)
        bc.final_call(fn_destroy).op(0x16); bc.end_context(c_dd)
        bc.jump("vt_sp_pop")

        bc.mark("vt_sp_next")
        bc.op(0x31)
        bc.mark("vt_sp_pop")
        bc.op(0x30)
        bc.end_context(c_sp_it)

        # ---- Part 2: Co-op Vulcan / Ammo Box COG bot responder ----
        def emit_dist_assign(a_key, b_key):
            bc.op(0x0F).local_var(L["Dist"]).op(0xE1).op(0xD8)
            c_al = bc.begin_context(lambda b: b.local_var(L[a_key]), prop_actor_loc)
            bc.inst_var(prop_actor_loc); bc.end_context(c_al)
            c_bl = bc.begin_context(lambda b: b.local_var(L[b_key]), prop_actor_loc)
            bc.inst_var(prop_actor_loc); bc.end_context(c_bl)
            bc.op(0x16).op(0x16)

        def emit_dist_to_loc(a_key, loc_key):
            bc.op(0x0F).local_var(L["Dist"]).op(0xE1).op(0xD8)
            c_al = bc.begin_context(lambda b: b.local_var(L[a_key]), prop_actor_loc)
            bc.inst_var(prop_actor_loc); bc.end_context(c_al)
            bc.local_var(L[loc_key]).op(0x16).op(0x16)

        def emit_set_movegoal(bot_key, tgt_key, off_dist):
            c_mg = bc.begin_context(lambda b: b.local_var(L[bot_key]), 0)
            bc.virt_call("SetMoveGoal").local_var(L[tgt_key]).op(0x2A).op(0x27).fltconst(off_dist).op(0x28).op(0x27).op(0x27).op(0x27).op(0x27).op(0x16)
            bc.end_context(c_mg)

        def emit_set_tether(bot_key, loc_key, teth_dist):
            c_st = bc.begin_context(lambda b: b.local_var(L[bot_key]), 0)
            bc.virt_call("SetTether").local_var(L[loc_key]).op(0x2A).fltconst(teth_dist).op(0x27).fltconst(0.75).op(0x27).op(0x28).op(0x16)
            bc.end_context(c_st)

        def emit_init_ammobox(bot_key, gun_key):
            cc_vb = bc.begin_class_context(cls_vulc_cmd, ret_vulc_init)
            bc.final_call(fn_vulc_init).local_var(L[bot_key]).local_var(L[gun_key]).op(0x16)
            bc.end_context(cc_vb)

        bc.mark("vt_coop")
        bc.op(0x2F)
        c_h_it = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_gpc).local_var(L["PC"]).op(0x16)
        bc.u16_placeholder("vt_h_pop")

        bc.op(0x0F).local_var(L["HumanGP"]).dyn_cast(cls_gearpawn)
        c_hp = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_hp)
        bc.jump_if_not("vt_h_next")
        bc.op(0x77).local_var(L["HumanGP"]).op(0x2A).op(0x16)
        bc.jump_if_not("vt_h_next")
        bc.op(0x97)
        c_hhp = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_pawn_hp)
        bc.inst_var(prop_pawn_hp); bc.end_context(c_hhp)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("vt_h_next")
        bc.op(0x81)
        c_hdb = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), ret_gp_isdbno)
        bc.final_call(fn_gp_isdbno).op(0x4A).op(0x4A).op(0x16); bc.end_context(c_hdb)
        bc.op(0x16)

        bc.op(0x0F).local_var(L["Sync"]).dyn_cast(cls_coop_sync)
        c_hsy = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_gp_coop)
        bc.inst_var(prop_gp_coop); bc.end_context(c_hsy)
        bc.jump_if_not("vt_h_next")
        bc.op(0x77).local_var(L["Sync"]).op(0x2A).op(0x16)

        # Determine if human holds Vulcan MG (bHumanHasMG=True) or Ammo Box (False); skip if neither!
        bc.jump_if_not("vt_chk_box")
        bc.op(0x77).dyn_cast(cls_mg_base)
        c_w1 = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_gp_weap)
        bc.inst_var(prop_gp_weap); bc.end_context(c_w1)
        bc.op(0x2A).op(0x16)
        bc.let_bool_local(L["bHumanHasMG"], True)
        bc.op(0x0F).local_var(L["Part"])
        c_pb = bc.begin_context(lambda b: b.local_var(L["Sync"]), prop_sync_box)
        bc.inst_var(prop_sync_box); bc.end_context(c_pb)
        bc.jump("vt_have_part")

        bc.mark("vt_chk_box")
        bc.jump_if_not("vt_h_next")
        bc.op(0x77).dyn_cast(cls_box_base)
        c_w2 = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_gp_weap)
        bc.inst_var(prop_gp_weap); bc.end_context(c_w2)
        bc.op(0x2A).op(0x16)
        bc.let_bool_local(L["bHumanHasMG"], False)
        bc.op(0x0F).local_var(L["Part"])
        c_pm = bc.begin_context(lambda b: b.local_var(L["Sync"]), prop_sync_mg)
        bc.inst_var(prop_sync_mg); bc.end_context(c_pm)

        bc.mark("vt_have_part")
        bc.jump_if_not("vt_h_next")
        bc.op(0x77).local_var(L["Part"]).op(0x2A).op(0x16)

        # Subcase 1: Partner piece is already held by a friendly COG bot (GearPawn controlled by GearAI_TDM)
        bc.op(0x0F).local_var(L["BotGP"]).dyn_cast(cls_gearpawn).local_var(L["Part"])
        bc.jump_if_not("vt_try_dp")
        bc.op(0x77).local_var(L["BotGP"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["Bot"]).dyn_cast(cls_ai_tdm)
        c_bc = bc.begin_context(lambda b: b.local_var(L["BotGP"]), prop_pawn_ctrl)
        bc.inst_var(prop_pawn_ctrl); bc.end_context(c_bc)
        bc.jump_if_not("vt_h_next")
        bc.op(0x77).local_var(L["Bot"]).op(0x2A).op(0x16)
        bc.jump_if_not("vt_h_next")
        bc.op(0x97)
        c_bhp = bc.begin_context(lambda b: b.local_var(L["BotGP"]), prop_pawn_hp)
        bc.inst_var(prop_pawn_hp); bc.end_context(c_bhp)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("vt_h_next")
        bc.op(0x81)
        c_bdb = bc.begin_context(lambda b: b.local_var(L["BotGP"]), ret_gp_isdbno)
        bc.final_call(fn_gp_isdbno).op(0x4A).op(0x4A).op(0x16); bc.end_context(c_bdb)
        bc.op(0x16)

        # If human holds the Vulcan, ensure bot runs native AICmd_HoldingVulcanAmmoBox loader behavior!
        bc.jump_if_not("vt_b1_move")
        bc.op(0x2D).local_var(L["bHumanHasMG"])
        emit_init_ammobox("Bot", "HumanGP")

        # Anchor bot to human's shoulder so YOU lead and the bot stays tucked tightly beside/behind you!
        #   Case A (Human=Vulcan, Bot=AmmoBox): GoalLoc = Human - Fwd*65 + Right*50 (rear-right shoulder!)
        #   Case B (Human=AmmoBox, Bot=Vulcan): GoalLoc = Human + Fwd*35 + Right*65 (tight right-side arc, no off-screen drift!)
        bc.mark("vt_b1_move")
        bc.final_call(fn_getaxes)
        c_hrot = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_actor_rot)
        bc.inst_var(prop_actor_rot); bc.end_context(c_hrot)
        bc.local_var(L["Fwd"]).local_var(L["Right"]).local_var(L["Up"]).op(0x16)

        bc.jump_if_not("vt_b1_caseb")
        bc.op(0x2D).local_var(L["bHumanHasMG"])
        # Case A goal: Human.Location - Fwd*65 + Right*50
        bc.op(0x0F).local_var(L["SpawnLoc"]).op(0xD7).op(0xD8)
        c_la = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_actor_loc)
        bc.inst_var(prop_actor_loc); bc.end_context(c_la)
        bc.op(0xD4).local_var(L["Fwd"]).fltconst(65.0).op(0x16).op(0x16)
        bc.op(0xD4).local_var(L["Right"]).fltconst(50.0).op(0x16).op(0x16)
        bc.op(0x0F)
        c_da = bc.begin_context(lambda b: b.local_var(L["Bot"]), prop_ai_dtdist)
        bc.inst_var(prop_ai_dtdist); bc.end_context(c_da); bc.fltconst(55.0)
        bc.op(0x0F)
        c_ta = bc.begin_context(lambda b: b.local_var(L["Bot"]), prop_ai_tdist)
        bc.inst_var(prop_ai_tdist); bc.end_context(c_ta); bc.fltconst(75.0)
        bc.jump("vt_b1_apply")

        bc.mark("vt_b1_caseb")
        # Case B goal: Human.Location + Fwd*35 + Right*65
        bc.op(0x0F).local_var(L["SpawnLoc"]).op(0xD7).op(0xD7)
        c_lb = bc.begin_context(lambda b: b.local_var(L["HumanGP"]), prop_actor_loc)
        bc.inst_var(prop_actor_loc); bc.end_context(c_lb)
        bc.op(0xD4).local_var(L["Fwd"]).fltconst(35.0).op(0x16).op(0x16)
        bc.op(0xD4).local_var(L["Right"]).fltconst(65.0).op(0x16).op(0x16)
        bc.op(0x0F)
        c_db = bc.begin_context(lambda b: b.local_var(L["Bot"]), prop_ai_dtdist)
        bc.inst_var(prop_ai_dtdist); bc.end_context(c_db); bc.fltconst(45.0)
        bc.op(0x0F)
        c_tb = bc.begin_context(lambda b: b.local_var(L["Bot"]), prop_ai_tdist)
        bc.inst_var(prop_ai_tdist); bc.end_context(c_tb); bc.fltconst(60.0)

        bc.mark("vt_b1_apply")
        bc.let_bool_ctx(lambda b: b.local_var(L["Bot"]), prop_ai_dteth, True)
        bc.let_bool_ctx(lambda b: b.local_var(L["Bot"]), prop_ai_kteth, True)
        emit_dist_to_loc("BotGP", "SpawnLoc")
        # Roadie-run whenever > 125 uu behind your shoulder so bot keeps pace effortlessly!
        bc.jump_if_not("vt_b1_walk")
        bc.op(0xB1).local_var(L["Dist"]).fltconst(125.0).op(0x16)
        bc.let_bool_ctx(lambda b: b.local_var(L["Bot"]), prop_ai_roadie, True)
        bc.jump("vt_b1_teth")
        bc.mark("vt_b1_walk")
        bc.let_bool_ctx(lambda b: b.local_var(L["Bot"]), prop_ai_roadie, False)

        bc.mark("vt_b1_teth")
        bc.jump_if_not("vt_h_next")
        bc.op(0xB1).local_var(L["Dist"]).fltconst(65.0).op(0x16)
        emit_set_tether("Bot", "SpawnLoc", 55.0)
        bc.jump_if_not("vt_h_next")
        bc.op(0xB1).local_var(L["Dist"]).fltconst(115.0).op(0x16)
        bc.jump_if_not("vt_h_next")
        bc.op(0x77)
        c_mt1 = bc.begin_context(lambda b: b.local_var(L["Bot"]), prop_ai_mvgoal)
        bc.inst_var(prop_ai_mvgoal); bc.end_context(c_mt1)
        bc.local_var(L["HumanGP"]).op(0x16)
        emit_set_movegoal("Bot", "HumanGP", 55.0)
        bc.jump("vt_h_next")

        # Subcase 2: Partner piece is sitting on the floor (GearDroppedPickup) -> send nearest free COG bot!
        bc.mark("vt_try_dp")
        bc.op(0x0F).local_var(L["DP"]).dyn_cast(cls_dp).local_var(L["Part"])
        bc.jump_if_not("vt_h_next")
        bc.op(0x77).local_var(L["DP"]).op(0x2A).op(0x16)

        bc.op(0x0F).local_var(L["BestBot"]).op(0x2A)
        bc.op(0x0F).local_var(L["BestDist"]).fltconst(999999.0)

        bc.op(0x2F)
        c_b_it = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_ai_tdm).local_var(L["Bot"]).op(0x16)
        bc.u16_placeholder("vt_b_pop")

        bc.op(0x0F).local_var(L["BotGP"]).dyn_cast(cls_gearpawn)
        c_bp2 = bc.begin_context(lambda b: b.local_var(L["Bot"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_bp2)
        bc.jump_if_not("vt_b_next")
        bc.op(0x77).local_var(L["BotGP"]).op(0x2A).op(0x16)
        bc.jump_if_not("vt_b_next")
        bc.op(0x97)
        c_bhp2 = bc.begin_context(lambda b: b.local_var(L["BotGP"]), prop_pawn_hp)
        bc.inst_var(prop_pawn_hp); bc.end_context(c_bhp2)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("vt_b_next")
        bc.op(0x81)
        c_bdb2 = bc.begin_context(lambda b: b.local_var(L["BotGP"]), ret_gp_isdbno)
        bc.final_call(fn_gp_isdbno).op(0x4A).op(0x4A).op(0x16); bc.end_context(c_bdb2)
        bc.op(0x16)
        # Skip bots already linked to a Vulcan/Ammo Box
        bc.jump_if_not("vt_b_next")
        bc.op(0x72)
        c_bsy = bc.begin_context(lambda b: b.local_var(L["BotGP"]), prop_gp_coop)
        bc.inst_var(prop_gp_coop); bc.end_context(c_bsy)
        bc.op(0x2A).op(0x16)

        emit_dist_assign("BotGP", "DP")
        bc.jump_if_not("vt_b_next")
        bc.op(0xB0).local_var(L["Dist"]).local_var(L["BestDist"]).op(0x16)
        bc.op(0x0F).local_var(L["BestDist"]).local_var(L["Dist"])
        bc.op(0x0F).local_var(L["BestBot"]).local_var(L["Bot"])

        bc.mark("vt_b_next")
        bc.op(0x31)
        bc.mark("vt_b_pop")
        bc.op(0x30)
        bc.end_context(c_b_it)

        bc.jump_if_not("vt_h_next")
        bc.op(0x77).local_var(L["BestBot"]).op(0x2A).op(0x16)
        bc.jump_if_not("vt_dp_run")
        bc.op(0xB2).local_var(L["BestDist"]).fltconst(260.0).op(0x16)
        # Close enough -> pick up the counterpart via GiveTo(BestBot.Pawn)!
        bc.op(0x0F).local_var(L["BotGP"]).dyn_cast(cls_gearpawn)
        c_bbp = bc.begin_context(lambda b: b.local_var(L["BestBot"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_bbp)
        bc.jump_if_not("vt_h_next")
        bc.op(0x77).local_var(L["BotGP"]).op(0x2A).op(0x16)
        c_gv = bc.begin_context(lambda b: b.local_var(L["DP"]), 0)
        bc.virt_call("GiveTo").local_var(L["BotGP"]).op(0x16); bc.end_context(c_gv)
        bc.jump_if_not("vt_h_next")
        bc.op(0x2D).local_var(L["bHumanHasMG"])
        emit_init_ammobox("BestBot", "HumanGP")
        bc.jump("vt_h_next")

        bc.mark("vt_dp_run")
        bc.let_bool_ctx(lambda b: b.local_var(L["BestBot"]), prop_ai_roadie, True)
        bc.jump_if_not("vt_h_next")
        bc.op(0x77)
        c_mt2 = bc.begin_context(lambda b: b.local_var(L["BestBot"]), prop_ai_mvgoal)
        bc.inst_var(prop_ai_mvgoal); bc.end_context(c_mt2)
        bc.local_var(L["DP"]).op(0x16)
        emit_set_movegoal("BestBot", "DP", 35.0)

        bc.mark("vt_h_next")
        bc.op(0x31)
        bc.mark("vt_h_pop")
        bc.op(0x30)
        bc.end_context(c_h_it)

    fn_vulcan_tick = reg_f17(
        "HordeVulcanTick", 0, 0x00020002, build_vulcan_tick,
        [
            ("M",           "int",    None,          0x80),
            ("bHasVulcan",  "bool",   None,          0),
            ("bHumanHasMG", "bool",   None,          0),
            ("Dist",        "flt",    None,          0),
            ("BestDist",    "flt",    None,          0),
            ("SpawnLoc",    "struct", st_vec,        0),
            ("Fwd",         "struct", st_vec,        0),
            ("Right",       "struct", st_vec,        0),
            ("Up",          "struct", st_vec,        0),
            ("PC",          "obj",    cls_gpc,       0),
            ("HumanGP",     "obj",    cls_gearpawn,  0),
            ("BotGP",       "obj",    cls_gearpawn,  0),
            ("Bot",         "obj",    cls_ai_tdm,    0),
            ("BestBot",     "obj",    cls_ai_tdm,    0),
            ("Sync",        "obj",    cls_coop_sync, 0),
            ("Part",        "obj",    cls_actor,     0),
            ("DP",          "obj",    cls_dp,        0),
            ("Drop",        "obj",    32,            0),
        ],
    )

    # 7. HordeInteractTick() - 0.25s loop:
    #    (a) Syncs HordeGRI.CPControlTeam = M + 10 & clamps Teams[0].Score >= 0.0
    #    (b) Syncs bot PRI.bIsDead & locates first DeadBot
    #    (c) Human-only [Y / Q] Skip 30s Countdown Vote (instant launch when all humans ready!)
    #    (d) [Y / Q] Buy Back Dead COG Bot at Home Base Command Post Flag (normal respawn cost scaling!)
    def build_interact_tick(bc, L):
        bc.jump_if_not("it_ret")
        bc.op(0x77).inst_var(prop_h_gri).op(0x2A).op(0x16)

        bc.op(0x0F).local_var(L["M"]).final_call(fn_get_set).intconstbyte(20).op(0x25).op(0x16)
        # Replicate active mode to clients/HUD: CPControlTeam = M + 10 (upgraded to M + 20 when RAAM Boss Wave triggers!)
        bc.op(0x0F)
        c_mt = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_mt)
        bc.op(0x92).local_var(L["M"]).intconstbyte(10).op(0x16)

        # Keep async-loaded HORDESET_* enemy lists sculpted within 0.25s (fast WaveCost==999 sentinel skip!)
        bc.final_call(fn_sculpt).op(0x16)
        # Dev Mode Vulcan test spawn + COG Bot co-op Vulcan/Ammo Box responder!
        bc.final_call(fn_vulcan_tick).local_var(L["M"]).op(0x16)

        # ---- WAVE 50 HARD-LOCK ENFORCER (Horde 2.5 M == 0, Ext == 4, WaveIdx == 10) ----
        # Guarantees ONLY Queen Myrrah (203) can EVER hold CurrentBoss on Wave 50, even if an async
        # HORDESET_* finished loading AFTER StartNextWave()! Skips if CurrentBoss is already 203
        # so NotifyKilled's single-Myrrah lock is preserved after she dies.
        bc.jump_if_not("it_w50_done")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.jump_if_not("it_w50_done")
        bc.op(0x9A)
        c_w5e = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_w5e)
        bc.intconstbyte(4).op(0x16)
        bc.jump_if_not("it_w50_done")
        bc.op(0x9A)
        c_w5w = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w5w)
        bc.intconstbyte(10).op(0x16)
        # Check if CurrentBoss is already Queen Myrrah (203) -> skip!
        bc.op(0x0F).local_var(L["List"]).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x00").inst_var(prop_h_curboss)
        bc.jump_if_not("it_w50_lock")
        bc.op(0x77).local_var(L["List"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["K"]).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x00").inst_var(prop_h_curboss)
        bc.jump_if_not("it_w50_lock")
        bc.op(0x99).local_var(L["K"]).op(0x25).op(0x16)
        bc.jump_if_not("it_w50_lock")
        bc.op(0x96).local_var(L["K"]).op(0x36)
        c_w5cl = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5cl)
        bc.op(0x16)
        bc.jump_if_not("it_w50_lock")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_w5ct = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5ct)
        bc.intconstbyte(203).op(0x16)
        bc.jump("it_w50_done")

        bc.mark("it_w50_lock")
        bc.op(0x0F).local_var(L["Cnt"]).op(0x25)
        bc.mark("it_w50_l")
        bc.jump_if_not("it_w50_done")
        bc.op(0x96).local_var(L["Cnt"]).op(0x36).inst_var(prop_h_elists).op(0x16)
        bc.op(0x0F).local_var(L["List"]).op(0x10).local_var(L["Cnt"]).inst_var(prop_h_elists)
        bc.jump_if_not("it_w50_n")
        bc.op(0x77).local_var(L["List"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["K"]).op(0x25)
        bc.mark("it_w50_k")
        bc.jump_if_not("it_w50_n")
        bc.op(0x96).local_var(L["K"]).op(0x36)
        c_w5kl = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5kl)
        bc.op(0x16)
        bc.jump_if_not("it_w50_kn")
        bc.op(0x2D)
        bc.op(0x35).ref(prop_esi_boss).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_w5kb = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5kb)
        bc.jump_if_not("it_w50_dis")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_w5kt = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5kt)
        bc.intconstbyte(203).op(0x16)
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["K"])
        c_w5qn = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5qn)
        bc.intconstbyte(10)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["K"])
        c_w5qx = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5qx)
        bc.intconstbyte(10)
        bc.op(0x0F).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_curboss).local_var(L["List"])
        bc.op(0x0F).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_curboss).local_var(L["K"])
        bc.jump("it_w50_kn")
        bc.mark("it_w50_dis")
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["K"])
        c_w5dn = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5dn)
        bc.intconstbyte(99)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["K"])
        c_w5dx = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5dx)
        bc.intconstbyte(99)
        bc.mark("it_w50_kn")
        bc.op(0x0F).local_var(L["K"]).op(0x92).local_var(L["K"]).op(0x26).op(0x16)
        bc.jump("it_w50_k")
        bc.mark("it_w50_n")
        bc.op(0x0F).local_var(L["Cnt"]).op(0x92).local_var(L["Cnt"]).op(0x26).op(0x16)
        bc.jump("it_w50_l")
        bc.mark("it_w50_done")

        # ---- RAAM'S ELITE SQUAD BOSS WAVE TRIGGER (Horde 2.5 M==0, Frenzy M==1, or Dev Mode M==4) ----
        # When SpawnEnemy rolls General RAAM (185) as CurrentBoss, queue CoreSet.EnemySquadList[0]
        # ([Mauler Elite, Mauler Elite, Theron Elite]) into CurrentSquad ONCE for this wave!
        bc.jump_if_not("it_raam_chk4")
        bc.op(0x98).local_var(L["M"]).op(0x26).op(0x16)  # M <= 1 (Horde 2.5 or Frenzy)
        bc.jump("it_raam_go")
        bc.mark("it_raam_chk4")
        bc.jump_if_not("it_teams")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)  # M == 4 (Dev Mode)
        bc.mark("it_raam_go")
        bc.op(0x0F).local_var(L["List"]).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x00").inst_var(prop_h_curboss)
        bc.jump_if_not("it_teams")
        bc.op(0x77).local_var(L["List"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["K"]).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x00").inst_var(prop_h_curboss)
        bc.jump_if_not("it_teams")
        bc.op(0x99).local_var(L["K"]).op(0x25).op(0x16)
        bc.jump_if_not("it_teams")
        bc.op(0x96).local_var(L["K"]).op(0x36)
        c_rlen = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rlen)
        bc.op(0x16)
        # Verify CurrentBoss.List.EnemyList[K].EnemyType == 185 (AIType_GeneralRaam)!
        # In Dev Mode (M == 4), clear any non-RAAM CurrentBoss so General RAAM ALWAYS claims the boss slot!
        bc.jump_if_not("it_raam_not")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_ret = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_ret)
        bc.intconstbyte(185).op(0x16)
        bc.jump("it_raam_hit")

        bc.mark("it_raam_not")
        bc.jump_if_not("it_rn_chk4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)  # M == 0 (Horde 2.5)
        bc.jump("it_rn_go")
        bc.mark("it_rn_chk4")
        bc.jump_if_not("it_ret_boss")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)  # M == 4 (Dev Mode); M == 1 (Frenzy) jumps to it_ret_boss!
        bc.mark("it_rn_go")
        # Horde 2.5 (M==0) Wave 50 (Ext==4 && WaveIdx==10) OR Dev Mode (M==4) Wave 10/50: Queen Myrrah (203) + Royal Guard squad [2]!
        bc.jump_if_not("it_chk_sr5")
        bc.op(0x9A)
        c_qw10 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_qw10)
        bc.intconstbyte(10).op(0x16)
        # If M == 0 (Horde 2.5), require ExtendedRestartCount == 4 (Wave 50 Finale ONLY)!
        bc.jump_if_not("it_qm_chk_ec")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.jump_if_not("it_chk_sr5")
        bc.op(0x9A)
        c_qec = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_qec)
        bc.intconstbyte(4).op(0x16)
        bc.mark("it_qm_chk_ec")
        bc.jump_if_not("it_chk_sr5")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_qret = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_qret)
        bc.intconstbyte(203).op(0x16)

        # Banner timing: CPControlTeam = M + 50 (50=Horde 2.5 W50, 54=Dev Mode W10/W50) strictly in [6.5s, 11.5s]!
        bc.jump_if_not("it_qm_sq")
        bc.op(0xB3).op(0xAF)
        c_qwt1 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_qwt1)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(6.5).op(0x16)
        bc.jump_if_not("it_qm_sq")
        bc.op(0xB0).op(0xAF)
        c_qwt2 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_qwt2)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(11.5).op(0x16)
        bc.op(0x0F)
        c_mtq = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_mtq)
        bc.op(0x92).local_var(L["M"]).intconstbyte(50).op(0x16)

        bc.mark("it_qm_sq")
        bc.jump_if_not("it_raam_ai")
        bc.op(0x97).op(0x36)
        c_qqc = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_qqc)
        bc.intconstbyte(2).op(0x16)  # EnemySquadList.Length > 2
        bc.jump_if_not("it_raam_ai")
        bc.op(0x9A)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x00")
        bc.op(0x10).intconstbyte(2)
        c_qqm = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_qqm)
        bc.intconstbyte(99).op(0x16)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(2)
        c_qqm2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_qqm2)
        bc.op(0x25)  # MaxWave = 0 (hard-locked until next StartNextWave!)
        bc.jump_if_not("it_qm_q")
        bc.op(0x96).inst_var(prop_h_wprem).intconstbyte(60).op(0x16)
        bc.op(0x0F).inst_var(prop_h_wprem).intconstbyte(60)
        bc.mark("it_qm_q")
        bc.op(0x0F).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_cursquad).local_var(L["List"])
        bc.op(0x0F).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_cursquad).intconstbyte(2)
        bc.op(0x0F).inst_var(prop_h_nxtsq).op(0x25)
        bc.jump("it_raam_ai")

        # Horde 2.5 (M==0) & Dev Mode (M==4) Wave 5/15/25/35/45: Gold Bounty Hunters (196) + squad [3]!
        bc.mark("it_chk_sr5")
        bc.jump_if_not("it_gb_chk4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.jump_if_not("it_gb_chk4")
        bc.op(0x9A)
        c_gw5 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_gw5)
        bc.intconstbyte(5).op(0x16)
        bc.jump("it_gb_type")
        bc.mark("it_gb_chk4")
        bc.jump_if_not("it_chk_sr5_b")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)
        bc.jump_if_not("it_chk_sr5_b")
        bc.op(0x9A)
        c_gw3 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_gw3)
        bc.intconstbyte(5).op(0x16)
        bc.mark("it_gb_type")
        bc.jump_if_not("it_chk_sr5_b")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_gret = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_gret)
        bc.intconstbyte(196).op(0x16)

        # Banner timing: CPControlTeam = M + 60 (60=Horde 2.5 W5, 64=Dev Mode W5) strictly in [6.5s, 11.5s]!
        bc.jump_if_not("it_gb_hide")
        bc.op(0xB3).op(0xAF)
        c_gwt1 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_gwt1)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(6.5).op(0x16)
        bc.jump_if_not("it_gb_hide")
        bc.op(0xB0).op(0xAF)
        c_gwt2 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_gwt2)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(11.5).op(0x16)
        bc.op(0x0F)
        c_mtg = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_mtg)
        bc.op(0x92).local_var(L["M"]).intconstbyte(60).op(0x16)
        bc.jump("it_gb_sq")
        bc.mark("it_gb_hide")
        bc.jump_if_not("it_gb_sq")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.op(0x0F)
        c_mtg0 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_mtg0)
        bc.intconstbyte(40)

        bc.mark("it_gb_sq")
        bc.jump_if_not("it_raam_ai")
        bc.op(0x97).op(0x36)
        c_gqc = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_gqc)
        bc.intconstbyte(3).op(0x16)  # EnemySquadList.Length > 3
        bc.jump_if_not("it_raam_ai")
        bc.op(0x9A)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x00")
        bc.op(0x10).intconstbyte(3)
        c_gqm = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_gqm)
        bc.intconstbyte(99).op(0x16)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(3)
        c_gqm2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_gqm2)
        bc.op(0x25)  # MaxWave = 0 (hard-locked until next StartNextWave!)
        bc.jump_if_not("it_gb_q")
        bc.op(0x96).inst_var(prop_h_wprem).intconstbyte(60).op(0x16)
        bc.op(0x0F).inst_var(prop_h_wprem).intconstbyte(60)
        bc.mark("it_gb_q")
        bc.op(0x0F).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_cursquad).local_var(L["List"])
        bc.op(0x0F).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_cursquad).intconstbyte(3)
        bc.op(0x0F).inst_var(prop_h_nxtsq).op(0x25)
        bc.jump("it_raam_ai")

        # Horde 2.5 (M==0) & Dev Mode (M==4) Wave 5: allow Onyx Savage Theron (202) + trigger Savage & Royal squad [1]!
        bc.mark("it_chk_sr5_b")
        bc.jump_if_not("it_dev_clr")
        bc.op(0x9A)
        c_dw5 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_dw5)
        bc.intconstbyte(5).op(0x16)
        bc.jump_if_not("it_dev_clr")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_ret5 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_ret5)
        bc.intconstbyte(202).op(0x16)

        # Banner timing: CPControlTeam = M + 30 (30=Horde 2.5, 34=Dev Mode) strictly in [6.5s, 11.5s]!
        bc.jump_if_not("it_dw5_hide")
        bc.op(0xB3).op(0xAF)
        c_dwt1 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_dwt1)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(6.5).op(0x16)
        bc.jump_if_not("it_dw5_hide")
        bc.op(0xB0).op(0xAF)
        c_dwt2 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_dwt2)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(11.5).op(0x16)
        bc.op(0x0F)
        c_mtd = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_mtd)
        bc.op(0x92).local_var(L["M"]).intconstbyte(30).op(0x16)
        bc.jump("it_dw5_sq")
        bc.mark("it_dw5_hide")
        bc.jump_if_not("it_dw5_sq")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.op(0x0F)
        c_mtd0 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_mtd0)
        bc.intconstbyte(40)

        # Fire dormant EnemySquadList[1] (7 remaining Savage & Royal units) ONCE when MaxWave == 99!
        # Lock to (MinWave=99, MaxWave=0) on trigger so Horde NEVER re-rolls it mid-wave (99 <= W <= 0 is false)!
        bc.mark("it_dw5_sq")
        bc.jump_if_not("it_raam_ai")
        bc.op(0x97).op(0x36)
        c_dqc = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_dqc)
        bc.op(0x26).op(0x16)  # EnemySquadList.Length > 1
        bc.jump_if_not("it_raam_ai")
        bc.op(0x9A)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x00")
        bc.op(0x10).op(0x26)
        c_dqm = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_dqm)
        bc.intconstbyte(99).op(0x16)

        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).op(0x26)
        c_dqm2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_dqm2)
        bc.op(0x25)  # MaxWave = 0 (hard-locked until next StartNextWave!)
        bc.jump_if_not("it_dw5_q")
        bc.op(0x96).inst_var(prop_h_wprem).intconstbyte(72).op(0x16)
        bc.op(0x0F).inst_var(prop_h_wprem).intconstbyte(72)
        bc.mark("it_dw5_q")
        bc.op(0x0F).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_cursquad).local_var(L["List"])
        bc.op(0x0F).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_cursquad).op(0x26)
        bc.op(0x0F).inst_var(prop_h_nxtsq).op(0x25)
        bc.jump("it_raam_ai")

        bc.mark("it_dev_clr")
        bc.jump_if_not("it_ret_boss")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)
        bc.op(0x0F).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_curboss).op(0x2A)
        bc.op(0x0F).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_curboss).intconst(-1)
        bc.jump("it_teams")

        # ---- Palace Guard Mini-Boss (47 -> 70) + Retail Gears 3 Horde Boss Wave Notifications (100..154) ----
        # CPControlTeam = base + M strictly in [6.5s, 11.5s] after WaveSpawningStartTime (cleanly AFTER vanilla text clears!):
        #   70=Palace Guard Vanguard(47), 100=Brumak(43), 110=Berserkers(3), 120=Reavers(31),
        #   130=Savage Corpsers(98), 140=Lambent Zerker(77), 150=Lambent Gunkers(79)
        bc.mark("it_ret_boss")
        bc.jump_if_not("it_teams")
        bc.op(0x98).local_var(L["M"]).op(0x26).op(0x16)
        bc.jump_if_not("it_teams")
        bc.op(0xB3).op(0xAF)
        c_rb1 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_rb1)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(6.5).op(0x16)
        bc.jump_if_not("it_teams")
        bc.op(0xB0).op(0xAF)
        c_rb2 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_rb2)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(11.5).op(0x16)
        bc.op(0x0F).local_var(L["V"]).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_rb_t = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rb_t)
        ret_boss_table = (
            (47,  70),  # AIType_PalaceGuard (W5 Mini-Boss: THE QUEEN'S VANGUARD!)
            (43, 100),  # AIType_Brumak
            (3,  110),  # AIType_Berserker
            (31, 120),  # AIType_ReaverWithTheron
            (98, 130),  # AIType_CorpserLarvaUnderground
            (77, 140),  # AIType_LambentZerker
            (79, 150),  # AIType_LambentGunk
        )
        for bi, (etype_id, code_base) in enumerate(ret_boss_table):
            nxt_rb = f"it_rb_{bi+1}" if bi + 1 < len(ret_boss_table) else "it_teams"
            bc.jump_if_not(nxt_rb)
            bc.op(0x9A).local_var(L["V"]).intconstbyte(etype_id).op(0x16)
            bc.op(0x0F)
            c_mtrb = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
            bc.inst_var(prop_grimp_team); bc.end_context(c_mtrb)
            bc.op(0x92).local_var(L["M"]).intconstbyte(code_base).op(0x16)
            bc.jump("it_teams")
            if nxt_rb != "it_teams":
                bc.mark(nxt_rb)

        bc.mark("it_raam_hit")

        # RAAM Boss Wave confirmed! Signal HUD (CPControlTeam = M + 20) ONLY while t in [6.5s, 11.5s]
        # AFTER WaveSpawningStartTime (combat start!) so red banner appears cleanly right after
        # vanilla "HORDE 2.5 / PREPARE FOR BOSS WAVE: 10" clears — zero overlap!
        bc.jump_if_not("it_raam_sq")
        bc.op(0xB3).op(0xAF)
        c_rwt1 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_rwt1)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(6.5).op(0x16)
        bc.jump_if_not("it_raam_sq")
        bc.op(0xB0).op(0xAF)
        c_rwt2 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_rwt2)
        bc.inst_var(prop_h_spawntm).op(0x16).fltconst(11.5).op(0x16)
        bc.op(0x0F)
        c_mtr = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_mtr)
        bc.op(0x92).local_var(L["M"]).intconstbyte(20).op(0x16)

        # Fire dormant EnemySquadList[0] ([2x Mauler Elites + 1x Theron Elite]) ONCE when MaxWave == 99!
        # Lock to (MinWave=99, MaxWave=0) so GetValidSquadChoices can NEVER re-roll it mid-wave (matching [1]/[2]/[3])!
        bc.mark("it_raam_sq")
        bc.jump_if_not("it_raam_ai")
        bc.op(0x97).op(0x36)
        c_sqc = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqc)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("it_raam_ai")
        bc.op(0x9A)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x00")
        bc.op(0x10).op(0x25)
        c_sqm = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqm)
        bc.intconstbyte(99).op(0x16)

        # Mark triggered (MaxWave = 0, hard-locked until next StartNextWave!), guarantee WavePointsRemaining >= 60, and queue CurrentSquad = (List, 0)!
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).op(0x25)
        c_sqm2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqm2)
        bc.op(0x25)
        bc.jump_if_not("it_raam_q")
        bc.op(0x96).inst_var(prop_h_wprem).intconstbyte(60).op(0x16)
        bc.op(0x0F).inst_var(prop_h_wprem).intconstbyte(60)
        bc.mark("it_raam_q")
        bc.op(0x0F).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_cursquad).local_var(L["List"])
        bc.op(0x0F).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_cursquad).op(0x25)
        bc.op(0x0F).inst_var(prop_h_nxtsq).op(0x25)

        # Upgrade RAAM, Mauler Elites, and Theron Elite from placeholder GearGame.* AI to their TRUE DLC3 AI controllers!
        # (SpawnEnemy only finds GearGame.* controllers; this upgrades each spawned boss/elite to GearGameDLC.GearAI_*!)
        bc.mark("it_raam_ai")
        bc.op(0x2F)
        c_eai = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_gearai).local_var(L["EAI"]).op(0x16)
        bc.u16_placeholder("it_eai_pop")
        bc.op(0x0F).local_var(L["GP"]).dyn_cast(cls_gearpawn)
        c_epw = bc.begin_context(lambda b: b.local_var(L["EAI"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_epw)
        bc.jump_if_not("it_eai_next")
        bc.op(0x77).local_var(L["GP"]).op(0x2A).op(0x16)

        # Apply NATIVE GearPRI.ScaleScoringValues(Mult) on RAAM, Mauler Elite, and Theron Elite!
        # Idempotent (always reads Game.PointsFor_* * Mult), so Killfeed, Floating Popups, HUD Cash,
        # INCOME, TOTAL, HORDE SCORE, TEAM TOTAL, and TOTAL SCORE all match 100% natively!
        #   - General RAAM:  8.6x -> ~$1505 solo kill
        #   - Mauler Elite:  4.0x ->  $700  solo kill (exact!)
        #   - Theron Elite:  3.0x ->  $525  solo kill / $480 down+exec
        bc.op(0x0F).local_var(L["PRI"]).dyn_cast(cls_pri)
        c_epr = bc.begin_context(lambda b: b.local_var(L["EAI"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_epr)
        bc.jump_if_not("it_eai_dlc")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)

        def emit_scale_pri(pawn_nm, mult_f, nxt_lbl):
            bc.jump_if_not(nxt_lbl)
            bc.op(0xFE)
            c_spn = bc.begin_context(
                lambda b: (lambda ctx: (b.inst_var(prop_obj_cls), b.end_context(ctx)))(
                    b.begin_context(lambda b2: b2.local_var(L["GP"]), prop_obj_cls)
                ),
                prop_obj_nm,
            )
            bc.inst_var(prop_obj_nm); bc.end_context(c_spn)
            bc.name_const(pawn_nm).op(0x16)
            c_ssv = bc.begin_context(lambda b: b.local_var(L["PRI"]), 0)
            bc.final_call(fn_pri_scale).fltconst(mult_f).op(0x16); bc.end_context(c_ssv)
            bc.jump("it_eai_dlc")
            if nxt_lbl != "it_eai_dlc":
                bc.mark(nxt_lbl)

        emit_scale_pri("GearPawn_LocustGeneralRaam",      8.6, "it_sc_m2")
        emit_scale_pri("GearPawn_LocustEliteBoomerFlail", 4.0, "it_sc_m3")
        emit_scale_pri("GearPawn_LocustEliteTheron",      3.0, "it_sc_sk")
        emit_scale_pri("GearPawn_LocustKantusSavageMP",   2.4, "it_sc_ot")
        # Override Horde's native ~16x boss multiplier on Onyx Savage Theron (197): 3.6x -> $630 exact integer (no .5 truncation)!
        emit_scale_pri("GearPawn_SavageTheronBlackMP",    3.6, "it_sc_qm")
        # Queen Myrrah (198): 8.0x -> $1400 exact solo kill ($400 down, $880 finish)!
        emit_scale_pri("GearPawn_LocustMyrrahMP",         8.0, "it_sc_pgr")
        # Dismounted Palace Guard rider (spawned by Bloodmount outside SpawnEnemy): unify to 1.6x ($280) to match standalone Palace Guard!
        emit_scale_pri("GearPawn_LocustPalaceGuardRider", 1.6, "it_sc_gm")
        # Option B: Gold Bounty Hunters!
        #   - Golden Miner (194):  4.0x -> $700 exact solo kill ($200 down, $440 finish)!
        #   - Golden Hunter (196): 5.0x -> $875 exact solo kill ($250 down, $550 finish)!
        emit_scale_pri("GearPawn_LocustDrone2GoldMP",     4.0, "it_sc_gh")
        emit_scale_pri("GearPawn_LocustHunterGoldMP",     5.0, "it_eai_dlc")

        bc.mark("it_eai_dlc")

        def emit_chk_gp_cls(pawn_nm, skip_lbl):
            bc.jump_if_not(skip_lbl)
            bc.op(0xFE)
            c_gn = bc.begin_context(
                lambda b: (lambda ctx: (b.inst_var(prop_obj_cls), b.end_context(ctx)))(
                    b.begin_context(lambda b2: b2.local_var(L["GP"]), prop_obj_cls)
                ),
                prop_obj_nm,
            )
            bc.inst_var(prop_obj_nm); bc.end_context(c_gn)
            bc.name_const(pawn_nm).op(0x16)

        def emit_set_gp_hp_once(target_hp, skip_lbl, no_rech=False):
            # One-shot per spawn (guarded by DefaultHealth != target_hp so wounded enemies are never healed!)
            bc.jump_if_not(skip_lbl)
            bc.op(0x9B)
            c_dhk = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defhp)
            bc.inst_var(prop_gp_defhp); bc.end_context(c_dhk)
            bc.intconst(target_hp).op(0x16)
            bc.op(0x0F)
            c_dhw = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defhp)
            bc.inst_var(prop_gp_defhp); bc.end_context(c_dhw)
            bc.intconst(target_hp)
            bc.op(0x0F)
            c_hmw = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_hpmax)
            bc.inst_var(prop_pawn_hpmax); bc.end_context(c_hmw)
            bc.intconst(target_hp)
            bc.op(0x0F)
            c_hpw = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_hp)
            bc.inst_var(prop_pawn_hp); bc.end_context(c_hpw)
            bc.intconst(target_hp)
            if no_rech:
                bc.let_bool_ctx(lambda b: b.local_var(L["GP"]), prop_gp_bcanrech, False)

        def emit_zero_mic_glow(mic_lbl):
            bc.jump_if_not(mic_lbl)
            bc.op(0x77).local_var(L["MIC"]).op(0x2A).op(0x16)
            for pnm in ("EmisMult", "TeamColor", "RimColor", "EmisColor", "EmissiveColor", "RimLightColor", "Res Color"):
                c_sv = bc.begin_context(lambda b: b.local_var(L["MIC"]), 0)
                bc.virt_call("SetVectorParameterValue").name_const(pnm).local_var(L["ZeroLC"]).op(0x16)
                bc.end_context(c_sv)
            for spnm in ("Emis_Intensity", "EmisMult", "ResIntensity"):
                c_ss = bc.begin_context(lambda b: b.local_var(L["MIC"]), 0)
                bc.virt_call("SetScalarParameterValue").name_const(spnm).fltconst(0.0).op(0x16)
                bc.end_context(c_ss)
            bc.mark(mic_lbl)

        # ---- Savage Kantus: 1.25x height, 1800 HP, FAST & AGILE flanking speed + quick evades ----
        emit_chk_gp_cls("GearPawn_LocustKantusSavageMP", "it_tune_ot")
        bc.jump_if_not("it_sk_hp")
        bc.op(0xB0)
        c_sds = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_actor_ds)
        bc.inst_var(prop_actor_ds); bc.end_context(c_sds)
        bc.fltconst(1.20).op(0x16)
        c_setds = bc.begin_context(lambda b: b.local_var(L["GP"]), 0)
        bc.final_call(fn_actor_setds).fltconst(1.25).op(0x16); bc.end_context(c_setds)
        bc.mark("it_sk_hp")
        emit_set_gp_hp_once(1800, "it_sk_spd", no_rech=True)
        bc.op(0x0F)
        c_skdgs = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defspd)
        bc.inst_var(prop_gp_defspd); bc.end_context(c_skdgs); bc.fltconst(440.0)
        bc.op(0x0F)
        c_skmte = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_mte)
        bc.inst_var(prop_gp_mte); bc.end_context(c_skmte); bc.fltconst(0.30)
        bc.op(0x0F)
        c_skpe = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_pefd)
        bc.inst_var(prop_gp_pefd); bc.end_context(c_skpe); bc.fltconst(0.08)
        bc.op(0x0F)
        c_skpr = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_prfd)
        bc.inst_var(prop_gp_prfd); bc.end_context(c_skpr); bc.fltconst(0.08)
        c_sksm = bc.begin_context(lambda b: b.local_var(L["GP"]), 0)
        bc.virt_call("SetGroundSpeedModifier").fltconst(1.30).op(0x16); bc.end_context(c_sksm)
        bc.mark("it_sk_spd")
        bc.jump("it_strip_rim")

        def emit_standing_melee_immunity(pfx):
            # Standing-only special-melee / chainsaw immunity (updates every 0.25s tick):
            # blocks chainsaw, Retro-charge, and cleaver instant kills while standing,
            # then re-enables execution/chainsaw finishers once the player earns the DBNO down!
            bc.jump_if_not(f"{pfx}_stand")
            c_idb = bc.begin_context(lambda b: b.local_var(L["GP"]), ret_gp_isdbno)
            bc.final_call(fn_gp_isdbno).op(0x4A).op(0x4A).op(0x16)
            bc.end_context(c_idb)
            bc.let_bool_ctx(lambda b: b.local_var(L["GP"]), prop_gp_bimm, False)
            bc.let_bool_ctx(lambda b: b.local_var(L["GP"]), prop_gp_bcsik, True)
            bc.jump(f"{pfx}_imm_done")
            bc.mark(f"{pfx}_stand")
            bc.let_bool_ctx(lambda b: b.local_var(L["GP"]), prop_gp_bimm, True)
            bc.let_bool_ctx(lambda b: b.local_var(L["GP"]), prop_gp_bcsik, False)
            bc.mark(f"{pfx}_imm_done")

        # ---- Onyx Savage Theron: tough mini-boss (3800 HP, faster, quick evade, no recharge, standing chainsaw-immune!) ----
        bc.mark("it_tune_ot")
        emit_chk_gp_cls("GearPawn_SavageTheronBlackMP", "it_tune_ge")
        emit_standing_melee_immunity("it_ot")
        emit_set_gp_hp_once(3800, "it_ot_done", no_rech=True)
        bc.op(0x0F)
        c_otdgs = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defspd)
        bc.inst_var(prop_gp_defspd); bc.end_context(c_otdgs); bc.fltconst(340.0)
        bc.op(0x0F)
        c_otmte = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_mte)
        bc.inst_var(prop_gp_mte); bc.end_context(c_otmte); bc.fltconst(0.50)
        bc.op(0x0F)
        c_otpe = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_pefd)
        bc.inst_var(prop_gp_pefd); bc.end_context(c_otpe); bc.fltconst(0.15)
        bc.mark("it_ot_done")
        bc.jump("it_strip_rim")

        # ---- Savage Grenadier Elite (1400 HP real Horde tuning) ----
        bc.mark("it_tune_ge")
        emit_chk_gp_cls("GearPawn_LocustSavGrenEliteMP", "it_tune_sm")
        emit_set_gp_hp_once(1400, "it_ge_done")
        bc.op(0x0F)
        c_gedgs = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defspd)
        bc.inst_var(prop_gp_defspd); bc.end_context(c_gedgs); bc.fltconst(315.0)
        bc.mark("it_ge_done")
        bc.jump("it_strip_rim")

        # ---- Savage Marauder (1600 HP real Horde tuning) ----
        bc.mark("it_tune_sm")
        emit_chk_gp_cls("GearPawn_LocustSavMarauderMP", "it_tune_gm")
        emit_set_gp_hp_once(1600, "it_sm_done")
        bc.op(0x0F)
        c_smdgs = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defspd)
        bc.inst_var(prop_gp_defspd); bc.end_context(c_smdgs); bc.fltconst(315.0)
        bc.mark("it_sm_done")
        bc.jump("it_strip_rim")

        # ---- Golden Miner (2600 HP, fast close-quarters bounty rusher, standing chainsaw-immune, strip red MP glow!) ----
        bc.mark("it_tune_gm")
        emit_chk_gp_cls("GearPawn_LocustDrone2GoldMP", "it_tune_gh")
        emit_standing_melee_immunity("it_gm")
        emit_set_gp_hp_once(2600, "it_gm_done", no_rech=True)
        bc.op(0x0F)
        c_gmdgs = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defspd)
        bc.inst_var(prop_gp_defspd); bc.end_context(c_gmdgs); bc.fltconst(370.0)
        bc.op(0x0F)
        c_gmmte = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_mte)
        bc.inst_var(prop_gp_mte); bc.end_context(c_gmmte); bc.fltconst(0.40)
        bc.op(0x0F)
        c_gmpe = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_pefd)
        bc.inst_var(prop_gp_pefd); bc.end_context(c_gmpe); bc.fltconst(0.10)
        bc.op(0x0F)
        c_gmpr = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_prfd)
        bc.inst_var(prop_gp_prfd); bc.end_context(c_gmpr); bc.fltconst(0.10)
        bc.mark("it_gm_done")
        bc.jump("it_strip_rim")

        # ---- Golden Hunter (3200 HP, agile sniper flanker, standing chainsaw-immune, tightened AI, strip red MP glow!) ----
        bc.mark("it_tune_gh")
        emit_chk_gp_cls("GearPawn_LocustHunterGoldMP", "it_tune_qm")
        emit_standing_melee_immunity("it_gh")
        emit_set_gp_hp_once(3200, "it_gh_done", no_rech=True)
        bc.op(0x0F)
        c_ghdgs = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defspd)
        bc.inst_var(prop_gp_defspd); bc.end_context(c_ghdgs); bc.fltconst(360.0)
        bc.op(0x0F)
        c_ghmte = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_mte)
        bc.inst_var(prop_gp_mte); bc.end_context(c_ghmte); bc.fltconst(0.35)
        bc.op(0x0F)
        c_ghpe = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_pefd)
        bc.inst_var(prop_gp_pefd); bc.end_context(c_ghpe); bc.fltconst(0.10)
        bc.op(0x0F)
        c_ghpr = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_prfd)
        bc.inst_var(prop_gp_prfd); bc.end_context(c_ghpr); bc.fltconst(0.10)
        for _aprop, _aval in (
            (prop_ai_ccov,   0.60),   # ChanceToCoverUnderFire (stronger cover discipline)
            (prop_ai_cevd,   0.35),   # ChanceToEvade
            (prop_ai_cevdg,  0.75),   # ChanceToEvadeGrenade
            (prop_ai_accst,  0.45),   # AI_Base_Acc_Standing
            (prop_ai_acctg,  0.35),   # AI_Base_Acc_Target
            (prop_ai_aimdel, 0.14),   # WeaponAimDelay
            (prop_ai_hitint, 8.0),    # MinFullBodyHitReactionInterval
        ):
            bc.op(0x0F)
            _ca = bc.begin_context(lambda b: b.local_var(L["EAI"]), _aprop)
            bc.inst_var(_aprop); bc.end_context(_ca); bc.fltconst(_aval)
        bc.mark("it_gh_done")
        bc.jump("it_strip_rim")

        # ---- Queen Myrrah (5500 HP boss, no recharge, standing chainsaw-immune, aggressive AI + brisk movement, strip red MP glow!) ----
        bc.mark("it_tune_qm")
        emit_chk_gp_cls("GearPawn_LocustMyrrahMP", "it_tune_bu")
        emit_standing_melee_immunity("it_qm")
        emit_set_gp_hp_once(5500, "it_qm_done", no_rech=True)
        bc.op(0x0F)
        c_qmdgs = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defspd)
        bc.inst_var(prop_gp_defspd); bc.end_context(c_qmdgs); bc.fltconst(360.0)
        bc.op(0x0F)
        c_qmmte = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_mte)
        bc.inst_var(prop_gp_mte); bc.end_context(c_qmmte); bc.fltconst(0.35)
        bc.op(0x0F)
        c_qmpe = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_pefd)
        bc.inst_var(prop_gp_pefd); bc.end_context(c_qmpe); bc.fltconst(0.10)
        bc.op(0x0F)
        c_qmpr = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_prfd)
        bc.inst_var(prop_gp_prfd); bc.end_context(c_qmpr); bc.fltconst(0.10)
        c_qmsm = bc.begin_context(lambda b: b.local_var(L["GP"]), 0)
        bc.virt_call("SetGroundSpeedModifier").fltconst(1.15).op(0x16); bc.end_context(c_qmsm)
        # Tighten GearAI_Theron combat pressure (EAI): aggressive mood, cover-under-fire, combat rolls, snappy aim, counter-melee!
        bc.op(0x0F)
        c_qcm = bc.begin_context(lambda b: b.local_var(L["EAI"]), prop_ai_cmood)
        bc.inst_var(prop_ai_cmood); bc.end_context(c_qcm); bc.byteconst(3)  # AICM_Aggressive
        for _aprop, _aval in (
            (prop_ai_ccov,   0.55),   # ChanceToCoverUnderFire (was 0.15)
            (prop_ai_cevd,   0.35),   # ChanceToEvade (was 0.005!)
            (prop_ai_cevdg,  0.80),   # ChanceToEvadeGrenade (was 0.35)
            (prop_ai_accst,  0.45),   # AI_Base_Acc_Standing (was 0.20 on Theron)
            (prop_ai_acctg,  0.35),   # AI_Base_Acc_Target (was 0.10 on Theron)
            (prop_ai_aimdel, 0.15),   # WeaponAimDelay
            (prop_ai_meleed, 320.0),  # EnemyDistance_Melee (was 256.0)
            (prop_ai_aratt,  0.75),   # ActiveReloadAttemptPct (was 0.50)
            (prop_ai_hitint, 10.0),   # MinFullBodyHitReactionInterval (was 5.0)
        ):
            bc.op(0x0F)
            _ca = bc.begin_context(lambda b: b.local_var(L["EAI"]), _aprop)
            bc.inst_var(_aprop); bc.end_context(_ca); bc.fltconst(_aval)
        bc.let_bool_ctx(lambda b: b.local_var(L["EAI"]), prop_ai_bmelee, True)
        bc.mark("it_qm_done")

        # ---- Strip red MP team/rim glow on all 7 MPCH_* units (Horde-only; Versus untouched!) ----
        bc.mark("it_strip_rim")
        # 1) Slot-0 MPRimShader (per-pawn MIC)
        bc.op(0x0F).local_var(L["MIC"]).dyn_cast(cls_mic)
        c_mpr = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_mprim)
        bc.inst_var(prop_gp_mprim); bc.end_context(c_mpr)
        emit_zero_mic_glow("it_sr_mesh")
        # 2) ALL SkeletalMesh material slots 0..3 (create per-pawn MIC once if empty so Versus assets stay clean!)
        bc.jump_if_not("it_sr_att")
        bc.op(0x77)
        c_mn = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_mesh)
        bc.inst_var(prop_pawn_mesh); bc.end_context(c_mn)
        bc.op(0x2A).op(0x16)
        def _emit_gp_mesh(b):
            cm = b.begin_context(lambda b2: b2.local_var(L["GP"]), prop_pawn_mesh)
            b.inst_var(prop_pawn_mesh); b.end_context(cm)
        bc.op(0x0F).local_var(L["K"])
        c_gne = bc.begin_context(_emit_gp_mesh, ret_mc_getne)
        bc.final_call(fn_mc_getne).op(0x16); bc.end_context(c_gne)
        bc.jump_if_not("it_sr_mloop_init")
        bc.op(0x97).local_var(L["K"]).intconstbyte(4).op(0x16)
        bc.op(0x0F).local_var(L["K"]).intconstbyte(4)
        bc.mark("it_sr_mloop_init")
        bc.op(0x0F).local_var(L["V"]).op(0x25)
        bc.mark("it_sr_mloop")
        bc.jump_if_not("it_sr_att")
        bc.op(0x96).local_var(L["V"]).local_var(L["K"]).op(0x16)
        # If V >= Mesh.Materials.Length -> create per-pawn MIC; else read Mesh.Materials[V] and create if None!
        bc.jump_if_not("it_sr_m_cre")
        bc.op(0x96).local_var(L["V"]).op(0x36)
        c_mml = bc.begin_context(_emit_gp_mesh, prop_mc_mats)
        bc.inst_var(prop_mc_mats); bc.end_context(c_mml)
        bc.op(0x16)
        bc.op(0x0F).local_var(L["MIC"]).dyn_cast(cls_mic).op(0x10).local_var(L["V"])
        c_mme = bc.begin_context(_emit_gp_mesh, prop_mc_mats)
        bc.inst_var(prop_mc_mats); bc.end_context(c_mme)
        bc.jump_if_not("it_sr_m_cre")
        bc.op(0x77).local_var(L["MIC"]).op(0x2A).op(0x16)
        bc.jump("it_sr_m_zero")
        bc.mark("it_sr_m_cre")
        bc.op(0x0F).local_var(L["MIC"]).dyn_cast(cls_mic)
        c_cmc = bc.begin_context(_emit_gp_mesh, ret_mc_camic)
        bc.final_call(fn_mc_camic).local_var(L["V"]).op(0x16); bc.end_context(c_cmc)
        bc.mark("it_sr_m_zero")
        emit_zero_mic_glow("it_sr_m_next")
        bc.op(0x0F).local_var(L["V"]).op(0x92).local_var(L["V"]).op(0x26).op(0x16)
        bc.jump("it_sr_mloop")
        # 3) All 4 AttachmentMaterials (helmet, shoulders, armor attachments)
        bc.mark("it_sr_att")
        bc.op(0x0F).local_var(L["GPInf"]).dyn_cast(cls_gp_inf).local_var(L["GP"])
        bc.jump_if_not("it_eai_dlc2")
        bc.op(0x77).local_var(L["GPInf"]).op(0x2A).op(0x16)
        for ai in range(4):
            bc.op(0x0F).local_var(L["MIC"]).dyn_cast(cls_mic).op(0x1A).intconstbyte(ai)
            c_am = bc.begin_context(lambda b: b.local_var(L["GPInf"]), prop_gpi_attm)
            bc.inst_var(prop_gpi_attm); bc.end_context(c_am)
            emit_zero_mic_glow(f"it_sr_a{ai}")
        bc.jump("it_eai_dlc2")

        # ---- General RAAM: enforce full 8000 HP once per spawn (even on Casual where PhaseMult=0.5!), no recharge ----
        bc.mark("it_tune_bu")
        emit_chk_gp_cls("GearPawn_LocustGeneralRaam", "it_tune_bu2")
        emit_set_gp_hp_once(8000, "it_eai_dlc2", no_rech=True)
        bc.jump("it_eai_dlc2")

        # ---- Butcher: bump low HP (2200) so he feels like a proper cleaver brute ----
        bc.mark("it_tune_bu2")
        emit_chk_gp_cls("GearPawn_LocustBoomerButcher", "it_eai_dlc2")
        emit_set_gp_hp_once(2200, "it_eai_dlc2")

        bc.mark("it_eai_dlc2")
        bc.op(0x0F).local_var(L["AICls"]).op(0x2A)

        def emit_chk_dlc_ai(pawn_nm, ai_nm, ai_full_str, nxt_lbl):
            bc.jump_if_not(nxt_lbl)
            bc.op(0xFE)
            c_pn = bc.begin_context(
                lambda b: (lambda ctx: (b.inst_var(prop_obj_cls), b.end_context(ctx)))(
                    b.begin_context(lambda b2: b2.local_var(L["GP"]), prop_obj_cls)
                ),
                prop_obj_nm,
            )
            bc.inst_var(prop_obj_nm); bc.end_context(c_pn)
            bc.name_const(pawn_nm).op(0x16)
            bc.jump_if_not("it_eai_next")
            bc.op(0xFF)
            c_an = bc.begin_context(
                lambda b: (lambda ctx: (b.inst_var(prop_obj_cls), b.end_context(ctx)))(
                    b.begin_context(lambda b2: b2.local_var(L["EAI"]), prop_obj_cls)
                ),
                prop_obj_nm,
            )
            bc.inst_var(prop_obj_nm); bc.end_context(c_an)
            bc.name_const(ai_nm).op(0x16)
            bc.op(0x0F).local_var(L["AICls"]).op(0x13).ref(cls_gearai)
            bc.final_call(fn_findobj).strconst(ai_full_str).obj_const(cls_class).op(0x16)
            bc.jump("it_eai_swap")
            if nxt_lbl != "it_eai_next":
                bc.mark(nxt_lbl)

        # Upgrade Mauler Elites & Theron Elite to their TRUE DLC3 AI controllers!
        # Keep General RAAM on GearAI_Theron (native Horde combat AI: constant return fire, aggressive pushing,
        # NO campaign-tether freezing, NO MinTimeBetweenFire=5s / MaxTimeBetweenMoves=60s stalls!)
        # RAAM's Kryll Shield lives on GearPawn_LocustGeneralRaam itself, so it stays 100% active!
        emit_chk_dlc_ai("GearPawn_LocustEliteBoomerFlail", "GearAI_Boomer_Shield_Elite", "GearGameDLC.GearAI_Boomer_Shield_Elite", "it_eai_c3")
        emit_chk_dlc_ai("GearPawn_LocustEliteTheron",      "GearAI_EliteTheron",         "GearGameDLC.GearAI_EliteTheron",         "it_eai_next")

        bc.mark("it_eai_swap")
        bc.jump_if_not("it_eai_next")
        bc.op(0x77).local_var(L["AICls"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["NewAI"]).dyn_cast(cls_gearai)
        bc.final_call(fn_spawn).local_var(L["AICls"]).op(0x4A).op(0x4A).op(0x4A).op(0x4A).op(0x4A).op(0x4A).op(0x16)
        bc.jump_if_not("it_eai_next")
        bc.op(0x77).local_var(L["NewAI"]).op(0x2A).op(0x16)
        c_uold = bc.begin_context(lambda b: b.local_var(L["EAI"]), 0)
        bc.virt_call("UnPossess").op(0x16); bc.end_context(c_uold)
        bc.virt_call("ChangeTeam").local_var(L["NewAI"]).op(0x26).op(0x28).op(0x16)
        c_pnew = bc.begin_context(lambda b: b.local_var(L["NewAI"]), 0)
        bc.virt_call("Possess").local_var(L["GP"]).op(0x28).op(0x16); bc.end_context(c_pnew)
        c_snew = bc.begin_context(lambda b: b.local_var(L["NewAI"]), 0)
        bc.virt_call("SetSquadName").name_const("Horde").op(0x27).op(0x16); bc.end_context(c_snew)
        bc.let_bool_ctx(lambda b: b.local_var(L["NewAI"]), prop_ai_idle, True)
        c_dold = bc.begin_context(lambda b: b.local_var(L["EAI"]), ret_destroy)
        bc.raw(bytes([0x61, 0x17, 0x16])); bc.end_context(c_dold)

        bc.mark("it_eai_next")
        bc.op(0x31)
        bc.mark("it_eai_pop")
        bc.op(0x30)
        bc.end_context(c_eai)

        # Clamp Teams[0].Score >= 0.0 (prevents negative HUD SCORE from bot downs!)
        bc.mark("it_teams")
        bc.jump_if_not("it_bots")
        bc.op(0x97).op(0x36).inst_var(prop_gg_teams).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["Team0"]).op(0x10).op(0x25).inst_var(prop_gg_teams)
        bc.jump_if_not("it_bots")
        bc.op(0x77).local_var(L["Team0"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_bots")
        bc.op(0xB0)
        c_ts0 = bc.begin_context(lambda b: b.local_var(L["Team0"]), prop_ti_score)
        bc.inst_var(prop_ti_score); bc.end_context(c_ts0)
        bc.fltconst(0.0).op(0x16)
        bc.op(0x0F)
        c_ts1 = bc.begin_context(lambda b: b.local_var(L["Team0"]), prop_ti_score)
        bc.inst_var(prop_ti_score); bc.end_context(c_ts1)
        bc.fltconst(0.0)

        # Sync PRI.bIsDead on all COG bots & capture first DeadBot
        bc.mark("it_bots")
        bc.op(0x0F).local_var(L["DeadBot"]).op(0x2A)
        bc.op(0x2F)
        c_bi = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_ai_tdm).local_var(L["AI"]).op(0x16)
        bc.u16_placeholder("it_bi_pop")
        bc.op(0x0F).local_var(L["PRI"]).dyn_cast(cls_pri)
        c_bp = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_bp)

        # Check truly alive (or revivable DBNO): AI.Pawn != None && !AI.Pawn.bTearOff!
        # (Dead bots detach Pawn == None or set bTearOff == true; DBNO bots stay revivable on foot!)
        bc.jump_if_not("it_bot_dead")
        bc.op(0x77)
        c_bpw = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_bpw)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("it_bot_dead")
        bc.op(0x81)
        bc.read_bool_ctx(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["AI"]), prop_ctrl_pawn)
            ),
            prop_act_tear,
        )
        bc.op(0x16)

        # Alive (or DBNO)! Clear PRI.bIsDead and apply once-per-spawn COG Bot HP & Survivability buff!
        bc.jump_if_not("it_bot_buff")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        bc.let_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_pri_dead, False)

        bc.mark("it_bot_buff")
        bc.op(0x0F).local_var(L["GP"]).dyn_cast(cls_gearpawn)
        c_bgp = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_bgp)
        bc.jump_if_not("it_bi_next")
        bc.op(0x77).local_var(L["GP"]).op(0x2A).op(0x16)

        # Resolve bot slot (0..3) from PRI.NumberOfCOGTagsCollected - 1 -> Bot Difficulty K (0..3) -> TargetHP WaveN
        bc.op(0x0F).local_var(L["V"]).op(0x25)
        bc.jump_if_not("it_bf_d")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["V"]).op(0x93)
        c_bsl = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_cogtags)
        bc.inst_var(prop_pri_cogtags); bc.end_context(c_bsl)
        bc.op(0x26).op(0x16)
        bc.jump_if_not("it_bf_d")
        bc.op(0x96).local_var(L["V"]).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["V"]).op(0x25)
        bc.mark("it_bf_d")
        bc.op(0x0F).local_var(L["K"]).final_call(fn_res_diff).local_var(L["V"]).op(0x16)
        # Scale Bot HP by Bot Difficulty: Casual=1200, Normal=1500, Hardcore=1800, Insane=2200 (vs vanilla 600!)
        bc.op(0x0F).local_var(L["WaveN"]).intconst(1200)
        for dv, thp in ((1, 1500), (2, 1800), (3, 2200)):
            nxt_hp = f"it_hp_{dv}"
            bc.jump_if_not(nxt_hp)
            bc.op(0x9A).local_var(L["K"]).intconstbyte(dv).op(0x16)
            bc.op(0x0F).local_var(L["WaveN"]).intconst(thp)
            bc.mark(nxt_hp)

        # Apply ONCE per spawn/respawn (guarded by GP.DefaultHealth < TargetHP — never heals wounded bots mid-fight!)
        bc.jump_if_not("it_bi_next")
        bc.op(0x96)
        c_dh0 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defhp)
        bc.inst_var(prop_gp_defhp); bc.end_context(c_dh0)
        bc.local_var(L["WaveN"]).op(0x16)

        bc.op(0x0F)
        c_dh1 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_defhp)
        bc.inst_var(prop_gp_defhp); bc.end_context(c_dh1)
        bc.local_var(L["WaveN"])
        bc.op(0x0F)
        c_hm1 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_hpmax)
        bc.inst_var(prop_pawn_hpmax); bc.end_context(c_hm1)
        bc.local_var(L["WaveN"])
        bc.op(0x0F)
        c_hp1 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_pawn_hp)
        bc.inst_var(prop_pawn_hp); bc.end_context(c_hp1)
        bc.local_var(L["WaveN"])
        bc.op(0x0F)
        c_rd1 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_regdel)
        bc.inst_var(prop_gp_regdel); bc.end_context(c_rd1)
        bc.fltconst(2.0)
        bc.op(0x0F)
        c_rp1 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_regpct)
        bc.inst_var(prop_gp_regpct); bc.end_context(c_rp1)
        bc.fltconst(0.35)
        bc.op(0x0F)
        c_md1 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_maxdn)
        bc.inst_var(prop_gp_maxdn); bc.end_context(c_md1)
        bc.intconstbyte(8)
        bc.op(0x0F)
        c_db1 = bc.begin_context(lambda b: b.local_var(L["GP"]), prop_gp_dbnoth)
        bc.inst_var(prop_gp_dbnoth); bc.end_context(c_db1)
        bc.intconst(-800)
        bc.jump("it_bi_next")

        bc.mark("it_bot_dead")
        bc.jump_if_not("it_bot_rec")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        bc.let_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_pri_dead, True)
        bc.mark("it_bot_rec")
        bc.jump_if_not("it_bi_next")
        bc.op(0x72).local_var(L["DeadBot"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["DeadBot"]).local_var(L["AI"])

        bc.mark("it_bi_next")
        # Clamp bot PRI.Score / Income (GS2) / Total (GS3) >= 0 so dead bots never show -$37 / -$77 on scoreboard!
        bc.jump_if_not("it_bi_cstep")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_bi_c2")
        bc.op(0xB0)
        c_bsc0 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_bsc0)
        bc.fltconst(0.0).op(0x16)
        bc.op(0x0F)
        c_bsc1 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_bsc1)
        bc.fltconst(0.0)
        bc.mark("it_bi_c2")
        bc.jump_if_not("it_bi_c3")
        bc.op(0x96)
        c_bg20 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2); bc.end_context(c_bg20)
        bc.op(0x25).op(0x16)
        bc.op(0x0F)
        c_bg21 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2); bc.end_context(c_bg21)
        bc.op(0x25)
        bc.mark("it_bi_c3")
        bc.jump_if_not("it_bi_cstep")
        bc.op(0x96)
        c_bg30 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs3)
        bc.inst_var(prop_pri_gs3); bc.end_context(c_bg30)
        bc.op(0x25).op(0x16)
        bc.op(0x0F)
        c_bg31 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs3)
        bc.inst_var(prop_pri_gs3); bc.end_context(c_bg31)
        bc.op(0x25)
        bc.mark("it_bi_cstep")
        bc.op(0x31)
        bc.mark("it_bi_pop")
        bc.op(0x30)
        bc.end_context(c_bi)

        # Match DrawHUD's forward PRIArray scan for BOTH dead HUMAN teammates (DeadHuman) and dead COG bots (DeadBot)!
        # Human teammates are always prioritized over bots when both are down!
        bc.op(0x0F).local_var(L["DeadHuman"]).op(0x2A)
        bc.op(0x0F).local_var(L["DeadBot"]).op(0x2A)
        bc.op(0x0F).local_var(L["TargetPRI"]).op(0x2A)
        bc.let_bool_local(L["bBought"], False)
        bc.op(0x0F).local_var(L["K"]).op(0x25)
        bc.mark("it_db_loop")
        bc.jump_if_not("it_db_done")
        bc.op(0x96).local_var(L["K"]).op(0x36)
        c_dbl = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_pris)
        bc.inst_var(prop_gri_pris); bc.end_context(c_dbl)
        bc.op(0x16)
        bc.op(0x0F).local_var(L["PRI"]).dyn_cast(cls_pri).op(0x10).local_var(L["K"])
        c_dbe = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_pris)
        bc.inst_var(prop_gri_pris); bc.end_context(c_dbe)
        bc.jump_if_not("it_db_next")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_db_next")
        bc.read_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_pri_dead)
        bc.jump_if_not("it_db_next")
        bc.op(0x81)
        bc.read_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_pri_spec)
        bc.op(0x16)
        bc.jump_if_not("it_db_next")
        bc.op(0x77)
        c_dbtm = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_team)
        bc.inst_var(prop_pri_team); bc.end_context(c_dbtm)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("it_db_next")
        bc.op(0x9A)
        c_dbti = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_pri_team), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["PRI"]), prop_pri_team)
            ),
            prop_ti_index,
        )
        bc.inst_var(prop_ti_index); bc.end_context(c_dbti)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("it_db_next")
        bc.op(0xFF)
        c_dbsq = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_squad)
        bc.inst_var(prop_pri_squad); bc.end_context(c_dbsq)
        bc.name_const("Fortification").op(0x16)
        # Branch: Bot vs Human teammate!
        bc.jump_if_not("it_db_hum")
        bc.read_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_pri_bbot)
        bc.jump_if_not("it_db_next")
        bc.op(0x72).local_var(L["DeadBot"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["AI"]).dyn_cast(cls_ai_tdm)
        c_dbo = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_actor_own)
        bc.inst_var(prop_actor_own); bc.end_context(c_dbo)
        bc.jump_if_not("it_db_next")
        bc.op(0x77).local_var(L["AI"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["DeadBot"]).local_var(L["AI"])
        bc.jump("it_db_next")
        bc.mark("it_db_hum")
        bc.jump_if_not("it_db_next")
        bc.op(0x72).local_var(L["DeadHuman"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["PC"]).dyn_cast(cls_gpc)
        c_dbho = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_actor_own)
        bc.inst_var(prop_actor_own); bc.end_context(c_dbho)
        bc.jump_if_not("it_db_next")
        bc.op(0x77).local_var(L["PC"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["DeadHuman"]).local_var(L["PC"])
        bc.mark("it_db_next")
        bc.op(0x0F).local_var(L["K"]).op(0x92).local_var(L["K"]).op(0x26).op(0x16)
        bc.jump("it_db_loop")
        bc.mark("it_db_done")

        # Classic Horde (M == 2): no countdown skip & no buy-back
        bc.jump_if_not("it_chk_dep")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(2).op(0x16)
        bc.op(0x0F)
        c_cp0 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_pct)
        bc.inst_var(prop_grimp_pct); bc.end_context(c_cp0); bc.op(0x25)
        bc.jump("it_ret")

        # -------- PART B: SKIP 30-SECOND COUNTDOWN VOTE (HUMAN PLAYERS ONLY!) --------
        # Uses PC.LastPoITime == WaveSpawningStartTime (never touches bHostIsReady!)
        # 1.5s grace period at wave start before accepting Y/Q press so held buttons never misfire!
        bc.mark("it_chk_dep")
        bc.jump_if_not("it_no_dep")
        bc.final_call(fn_istimer).name_const("EndDeploymentPhase").op(0x4A).op(0x16)

        # Compute unique per-wave skip vote token matching DrawHUD(): 770000 + Ext * 100 + WaveIdx
        bc.op(0x0F).local_var(L["VoteCode"]).op(0x92).op(0x92).intconst(770000).op(0x90)
        c_vec = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_vec)
        bc.intconstbyte(100).op(0x16).op(0x16)
        c_vwi = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_vwi)
        bc.op(0x16)

        bc.op(0x0F).local_var(L["Cnt"]).op(0x25)
        bc.op(0x0F).local_var(L["Ready"]).op(0x25)
        bc.op(0x2F)
        c_pc1 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_gpc).local_var(L["PC"]).op(0x16)
        bc.u16_placeholder("it_pc1_pop")
        bc.op(0x0F).local_var(L["Cnt"]).op(0x92).local_var(L["Cnt"]).op(0x26).op(0x16)

        # Grace period check: accept L3 / C vote once TimeSeconds >= WaveSpawningStartTime - DeploymentPhaseDuration - 3.5
        bc.jump_if_not("it_pc1_chk")
        bc.op(0xB3)
        c_wtg = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_wtg)
        bc.op(0xAF).op(0xAF).inst_var(prop_h_spawntm).inst_var(prop_h_depdur).op(0x16).fltconst(3.5).op(0x16).op(0x16)
        # Accept remote/local reliable RPC vote (770000 <= ConsecutiveMatchesPlayed < 780000) — immune to WaveIdx replication lag!
        # Falls back to direct host PC.IsButtonActive(14, true/false) if DrawHUD has not latched yet.
        bc.op(0x0F).local_var(L["PCMP"]).dyn_cast(cls_pc_mp).local_var(L["PC"])
        bc.jump_if_not("it_pc1_loc")
        bc.op(0x77).local_var(L["PCMP"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_pc1_loc")
        bc.op(0x99)
        c_cmp1a = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_cmp1a)
        bc.intconst(770000).op(0x16)
        bc.jump_if_not("it_pc1_loc")
        bc.op(0x96)
        c_cmp1b = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_cmp1b)
        bc.intconst(780000).op(0x16)
        bc.op(0x0F)
        c_pt1r = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_gpc_poitime)
        bc.inst_var(prop_gpc_poitime); bc.end_context(c_pt1r)
        bc.inst_var(prop_h_spawntm)
        bc.jump("it_pc1_chk")
        bc.mark("it_pc1_loc")
        bc.jump_if_not("it_pc1_chk")
        bc.op(0x77)
        c_in1 = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_pc_input)
        bc.inst_var(prop_pc_input); bc.end_context(c_in1)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("it_pc1_b0")
        c_bt1 = bc.begin_context(lambda b: b.local_var(L["PC"]), ret_gpc_btn)
        bc.final_call(fn_gpc_btn).byteconst(14).op(0x27).op(0x16); bc.end_context(c_bt1)
        bc.jump("it_pc1_hit")
        bc.mark("it_pc1_b0")
        bc.jump_if_not("it_pc1_chk")
        c_bt1f = bc.begin_context(lambda b: b.local_var(L["PC"]), ret_gpc_btn)
        bc.final_call(fn_gpc_btn).byteconst(14).op(0x28).op(0x16); bc.end_context(c_bt1f)
        bc.mark("it_pc1_hit")
        bc.op(0x0F)
        c_pt1 = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_gpc_poitime)
        bc.inst_var(prop_gpc_poitime); bc.end_context(c_pt1)
        bc.inst_var(prop_h_spawntm)

        bc.mark("it_pc1_chk")
        bc.jump_if_not("it_pc1_next")
        bc.op(0xB4)
        c_pt2 = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_gpc_poitime)
        bc.inst_var(prop_gpc_poitime); bc.end_context(c_pt2)
        bc.inst_var(prop_h_spawntm).op(0x16)
        bc.op(0x0F).local_var(L["Ready"]).op(0x92).local_var(L["Ready"]).op(0x26).op(0x16)

        bc.mark("it_pc1_next")
        bc.op(0x31)
        bc.mark("it_pc1_pop")
        bc.op(0x30)
        bc.end_context(c_pc1)

        # Replicate live vote count: CPControlPct = 100 + Ready * 10 + Cnt (force net update when changed!)
        bc.op(0x0F).local_var(L["V"]).op(0x92).op(0x92).intconstbyte(100).op(0x90).local_var(L["Ready"]).intconstbyte(10).op(0x16).op(0x16).local_var(L["Cnt"]).op(0x16)
        bc.jump_if_not("it_cp_chk")
        bc.op(0x9B)
        c_cp0c = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_pct)
        bc.inst_var(prop_grimp_pct); bc.end_context(c_cp0c)
        bc.local_var(L["V"]).op(0x16)
        bc.op(0x0F)
        c_cp1 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_pct)
        bc.inst_var(prop_grimp_pct); bc.end_context(c_cp1)
        bc.local_var(L["V"])
        bc.let_bool_ctx(lambda b: b.inst_var(prop_h_gri), prop_act_fnu, True)
        bc.mark("it_cp_chk")

        # If Cnt > 0 && Ready >= Cnt -> SKIP COUNTDOWN IMMEDIATELY!
        bc.jump_if_not("it_ret")
        bc.op(0x97).local_var(L["Cnt"]).op(0x25).op(0x16)
        bc.jump_if_not("it_ret")
        bc.op(0x99).local_var(L["Ready"]).local_var(L["Cnt"]).op(0x16)

        # Clear CPControlPct = 0 and launch wave immediately (force net update!)
        bc.op(0x0F)
        c_cp2 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_pct)
        bc.inst_var(prop_grimp_pct); bc.end_context(c_cp2); bc.op(0x25)
        bc.let_bool_ctx(lambda b: b.inst_var(prop_h_gri), prop_act_fnu, True)

        bc.op(0x0F).inst_var(prop_h_spawntm).op(0xAE)
        c_wt = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_wt)
        bc.fltconst(1.5).op(0x16)
        bc.final_call(fn_cleartimer).name_const("EndDeploymentPhase").op(0x4A).op(0x16)
        bc.final_call(fn_cleartimer).name_const("PlayEnemySpawnWarning").op(0x4A).op(0x16)
        bc.virt_call("EndDeploymentPhase").op(0x16)
        bc.final_call(fn_h_warn).op(0x16)
        bc.jump("it_ret")

        # -------- PART C: BUY BACK DEAD COG BOT AT HOME BASE FLAG (COMBAT ACTIVE!) --------
        bc.mark("it_no_dep")
        bc.jump_if_not("it_nd_clr")
        bc.op(0x9B)
        c_cp3c = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_pct)
        bc.inst_var(prop_grimp_pct); bc.end_context(c_cp3c)
        bc.op(0x25).op(0x16)
        bc.op(0x0F)
        c_cp3 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_pct)
        bc.inst_var(prop_grimp_pct); bc.end_context(c_cp3); bc.op(0x25)
        bc.let_bool_ctx(lambda b: b.inst_var(prop_h_gri), prop_act_fnu, True)

        # Always clear stale skip-vote tokens (770000..779999) outside deployment, and stale 880000 if no dead bot!
        bc.mark("it_nd_clr")
        bc.op(0x2F)
        c_pcc = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_gpc).local_var(L["PC"]).op(0x16)
        bc.u16_placeholder("it_pcc_pop")
        bc.op(0x0F).local_var(L["PCMP"]).dyn_cast(cls_pc_mp).local_var(L["PC"])
        bc.jump_if_not("it_pcc_next")
        bc.op(0x77).local_var(L["PCMP"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_pcc_bb")
        bc.op(0x99)
        c_csca = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_csca)
        bc.intconst(770000).op(0x16)
        bc.jump_if_not("it_pcc_bb")
        bc.op(0x96)
        c_cscb = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_cscb)
        bc.intconst(780000).op(0x16)
        bc.op(0x0F)
        c_csc0 = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_csc0)
        bc.op(0x25)
        bc.jump("it_pcc_next")
        bc.mark("it_pcc_bb")
        bc.jump_if_not("it_pcc_next")
        bc.op(0x72).local_var(L["DeadBot"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_pcc_next")
        bc.op(0x72).local_var(L["DeadHuman"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_pcc_next")
        bc.op(0x9A)
        c_cbbs = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_cbbs)
        bc.intconst(880000).op(0x16)
        bc.op(0x0F)
        c_cbb0 = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_cbb0)
        bc.op(0x25)
        bc.mark("it_pcc_next")
        bc.op(0x31)
        bc.mark("it_pcc_pop")
        bc.op(0x30)
        bc.end_context(c_pcc)

        # Gate buy-back to active combat ONLY (no post-wave waste when Beat the Boss Wave! fires!)
        bc.jump_if_not("it_ret")
        bc.op(0x72)
        c_gw0 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_winner)
        bc.inst_var(prop_gri_winner); bc.end_context(c_gw0)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("it_ret")
        bc.op(0x81)
        bc.read_bool_ctx(lambda b: b.inst_var(prop_h_gri), prop_gri_bover)
        bc.op(0x16)
        # Require at least one dead HUMAN or dead BOT teammate
        bc.jump_if_not("it_has_dt")
        bc.op(0x77).local_var(L["DeadHuman"]).op(0x2A).op(0x16)
        bc.jump("it_chk_fg")
        bc.mark("it_has_dt")
        bc.jump_if_not("it_ret")
        bc.op(0x77).local_var(L["DeadBot"]).op(0x2A).op(0x16)
        bc.mark("it_chk_fg")
        bc.jump_if_not("it_ret")
        bc.op(0x97).op(0x36)
        c_fgl = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_flags)
        bc.inst_var(prop_gri_flags); bc.end_context(c_fgl)
        bc.op(0x25).op(0x16)

        # Compute exact native RespawnCost via GearGameHorde_Base.static (100% matches HUD $1000 / $1500!)
        bc.op(0x0F).local_var(L["WaveN"]).op(0x92).op(0x90)
        c_ec = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_ec)
        bc.inst_var(prop_h_maxwaves).op(0x16)
        c_wi = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_wi)
        bc.op(0x16)
        bc.op(0x0F).local_var(L["Cost"])
        cc_rcs = bc.begin_class_context(cls_horde_b, ret_h_rcst)
        bc.final_call(fn_h_respcst).local_var(L["WaveN"]).op(0x16); bc.end_context(cc_rcs)

        # Check every living human GearPC pressing L3 / C within 280 uu of any built Base Flag!
        bc.op(0x2F)
        c_pc3 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_gpc).local_var(L["PC"]).op(0x16)
        bc.u16_placeholder("it_pc3_pop")

        bc.jump_if_not("it_pc3_next")
        bc.op(0x77)
        c_p3p = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_p3p)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("it_pc3_next")
        bc.op(0x97)
        c_p3h = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["PC"]), prop_ctrl_pawn)
            ),
            prop_pawn_hp,
        )
        bc.inst_var(prop_pawn_hp); bc.end_context(c_p3h)
        bc.op(0x25).op(0x16)

        # Accept remote/local RPC buy-back (ConsecutiveMatchesPlayed == 880000) — consume immediately so stale tokens never stick!
        bc.op(0x0F).local_var(L["PCMP"]).dyn_cast(cls_pc_mp).local_var(L["PC"])
        bc.jump_if_not("it_pc3_loc")
        bc.op(0x77).local_var(L["PCMP"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_pc3_loc")
        bc.op(0x9A)
        c_cmp3 = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_cmp3)
        bc.intconst(880000).op(0x16)
        bc.op(0x0F)
        c_cmp3c = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_cmp3c)
        bc.op(0x25)
        bc.jump("it_pc3_deb")
        bc.mark("it_pc3_loc")
        bc.jump_if_not("it_pc3_next")
        bc.op(0x77)
        c_in3 = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_pc_input)
        bc.inst_var(prop_pc_input); bc.end_context(c_in3)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("it_pc3_b0")
        c_bt3 = bc.begin_context(lambda b: b.local_var(L["PC"]), ret_gpc_btn)
        bc.final_call(fn_gpc_btn).byteconst(14).op(0x27).op(0x16); bc.end_context(c_bt3)
        bc.jump("it_pc3_deb")
        bc.mark("it_pc3_b0")
        bc.jump_if_not("it_pc3_next")
        c_bt3f = bc.begin_context(lambda b: b.local_var(L["PC"]), ret_gpc_btn)
        bc.final_call(fn_gpc_btn).byteconst(14).op(0x28).op(0x16); bc.end_context(c_bt3f)
        bc.mark("it_pc3_deb")

        # 2.5s debounce via PC.LastHornPlayedTime (prevents accidental double buy-back / double -$1000 charge!)
        bc.jump_if_not("it_pc3_next")
        bc.op(0xB3).op(0xAF)
        c_wt2 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_wt2)
        c_hrn = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_gpc_horn)
        bc.inst_var(prop_gpc_horn); bc.end_context(c_hrn)
        bc.op(0x16).fltconst(2.5).op(0x16)

        # Must have enough cash in GearHordePRI.Score
        bc.op(0x0F).local_var(L["HPRI"]).dyn_cast(cls_hpri)
        c_hp3 = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_hp3)
        bc.jump_if_not("it_pc3_next")
        bc.op(0x77).local_var(L["HPRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_pc3_next")
        bc.op(0xB3)
        c_sc3 = bc.begin_context(lambda b: b.local_var(L["HPRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_sc3)
        bc.raw(bytes([0x38, 0x3F])).local_var(L["Cost"]).op(0x16)

        # Check distance to any Home Base Flag in HordeGRI.FortificationFlags (<= 280.0 uu)
        bc.op(0x0F).local_var(L["K"]).op(0x25)
        bc.mark("it_flg_loop")
        bc.jump_if_not("it_pc3_next")
        bc.op(0x96).local_var(L["K"]).op(0x36)
        c_fgl2 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_flags)
        bc.inst_var(prop_gri_flags); bc.end_context(c_fgl2)
        bc.op(0x16)

        bc.op(0x0F).local_var(L["Flag"]).op(0x10).local_var(L["K"])
        c_fge = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_flags)
        bc.inst_var(prop_gri_flags); bc.end_context(c_fge)
        bc.jump_if_not("it_flg_next")
        bc.op(0x77).local_var(L["Flag"]).op(0x2A).op(0x16)

        bc.jump_if_not("it_flg_next")
        bc.op(0xB2).op(0xE1).op(0xD8)
        c_ploc = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["PC"]), prop_ctrl_pawn)
            ),
            prop_actor_loc,
        )
        bc.inst_var(prop_actor_loc); bc.end_context(c_ploc)
        c_gloc = bc.begin_context(lambda b: b.local_var(L["Flag"]), prop_actor_loc)
        bc.inst_var(prop_actor_loc); bc.end_context(c_gloc)
        bc.op(0x16).op(0x16).fltconst(280.0).op(0x16)

        # Ensure there is a valid target other than the buyer (DeadHuman prioritized over DeadBot!)
        bc.jump_if_not("it_tgt_bot")
        bc.op(0x77).local_var(L["DeadHuman"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_tgt_bot")
        bc.op(0x77).local_var(L["DeadHuman"]).local_var(L["PC"]).op(0x16)
        bc.jump("it_bb_pay")
        bc.mark("it_tgt_bot")
        bc.jump_if_not("it_pc3_next")
        bc.op(0x77).local_var(L["DeadBot"]).op(0x2A).op(0x16)

        # BUY BACK DEAD SQUAD MATE (HUMAN OR BOT) RIGHT NOW!
        bc.mark("it_bb_pay")
        bc.op(0xB9)
        c_sub = bc.begin_context(lambda b: b.local_var(L["HPRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_sub)
        bc.raw(bytes([0x38, 0x3F])).local_var(L["Cost"]).op(0x16)

        bc.op(0x0F)
        c_cs1 = bc.begin_context(lambda b: b.local_var(L["HPRI"]), prop_hpri_spent)
        bc.inst_var(prop_hpri_spent); bc.end_context(c_cs1)
        bc.op(0x92)
        c_cs2 = bc.begin_context(lambda b: b.local_var(L["HPRI"]), prop_hpri_spent)
        bc.inst_var(prop_hpri_spent); bc.end_context(c_cs2)
        bc.local_var(L["Cost"]).op(0x16)

        bc.op(0x0F)
        c_cw1 = bc.begin_context(lambda b: b.local_var(L["HPRI"]), prop_hpri_spentw)
        bc.inst_var(prop_hpri_spentw); bc.end_context(c_cw1)
        bc.op(0x92)
        c_cw2 = bc.begin_context(lambda b: b.local_var(L["HPRI"]), prop_hpri_spentw)
        bc.inst_var(prop_hpri_spentw); bc.end_context(c_cw2)
        bc.local_var(L["Cost"]).op(0x16)

        bc.op(0x0F)
        c_hrn2 = bc.begin_context(lambda b: b.local_var(L["PC"]), prop_gpc_horn)
        bc.inst_var(prop_gpc_horn); bc.end_context(c_hrn2)
        c_wt3 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_wt3)

        # Priority 1: Buy back dead HUMAN teammate (GearPC) if available and != buyer!
        bc.jump_if_not("it_bb_bot")
        bc.op(0x77).local_var(L["DeadHuman"]).op(0x2A).op(0x16)
        bc.jump_if_not("it_bb_bot")
        bc.op(0x77).local_var(L["DeadHuman"]).local_var(L["PC"]).op(0x16)
        # Detach lingering corpse Pawn if still attached
        bc.jump_if_not("it_bh_clr")
        bc.op(0x77)
        c_dhp = bc.begin_context(lambda b: b.local_var(L["DeadHuman"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_dhp)
        bc.op(0x2A).op(0x16)
        c_unh = bc.begin_context(lambda b: b.local_var(L["DeadHuman"]), 0)
        bc.virt_call("UnPossess").op(0x16); bc.end_context(c_unh)
        bc.mark("it_bh_clr")
        bc.op(0x0F).local_var(L["TargetPRI"]).dyn_cast(cls_pri)
        c_dhpr = bc.begin_context(lambda b: b.local_var(L["DeadHuman"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_dhpr)
        bc.jump_if_not("it_bh_rsp")
        bc.op(0x77).local_var(L["TargetPRI"]).op(0x2A).op(0x16)
        c_cdvh = bc.begin_context(lambda b: b.local_var(L["TargetPRI"]), 0)
        bc.virt_call("ClearDeathVariables").op(0x16); bc.end_context(c_cdvh)
        bc.let_bool_ctx(lambda b: b.local_var(L["TargetPRI"]), prop_pri_dead, False)
        bc.let_bool_ctx(lambda b: b.local_var(L["TargetPRI"]), prop_act_fnu, True)
        bc.mark("it_bh_rsp")
        bc.final_call(fn_gg_restart).local_var(L["DeadHuman"]).op(0x16)
        bc.op(0x0F).local_var(L["DeadHuman"]).op(0x2A)
        bc.jump("it_bb_fin")

        # Priority 2: Buy back dead COG BOT (GearAI_TDM)
        bc.mark("it_bb_bot")
        bc.jump_if_not("it_bb_clr")
        bc.op(0x77)
        c_dbp = bc.begin_context(lambda b: b.local_var(L["DeadBot"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_dbp)
        bc.op(0x2A).op(0x16)
        c_unp = bc.begin_context(lambda b: b.local_var(L["DeadBot"]), 0)
        bc.virt_call("UnPossess").op(0x16); bc.end_context(c_unp)

        # Clear death flags (matches retail GearGameHorde_Base.MatchInProgress.BuyRespawn!)
        bc.mark("it_bb_clr")
        bc.op(0x0F).local_var(L["TargetPRI"]).dyn_cast(cls_pri)
        c_dpr = bc.begin_context(lambda b: b.local_var(L["DeadBot"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_dpr)
        bc.jump_if_not("it_bb_rsp")
        bc.op(0x77).local_var(L["TargetPRI"]).op(0x2A).op(0x16)
        c_cdv = bc.begin_context(lambda b: b.local_var(L["TargetPRI"]), 0)
        bc.virt_call("ClearDeathVariables").op(0x16); bc.end_context(c_cdv)
        bc.let_bool_ctx(lambda b: b.local_var(L["TargetPRI"]), prop_pri_dead, False)
        bc.let_bool_ctx(lambda b: b.local_var(L["TargetPRI"]), prop_act_fnu, True)

        # Spawn fresh bot pawn!
        bc.mark("it_bb_rsp")
        bc.final_call(fn_gg_restart).local_var(L["DeadBot"]).op(0x16)
        bc.op(0x0F).local_var(L["DeadBot"]).op(0x2A)  # Done for this press!

        # Play cash spend sound on buyer and exit iterator cleanly before broadcasting notification!
        bc.mark("it_bb_fin")
        c_snd = bc.begin_context(lambda b: b.local_var(L["PC"]), 0)
        bc.virt_call("ClientPlaySound").obj_const(13639).op(0x16); bc.end_context(c_snd)
        bc.let_bool_local(L["bBought"], True)
        bc.jump("it_pc3_pop")

        bc.mark("it_flg_next")
        bc.op(0x0F).local_var(L["K"]).op(0x92).local_var(L["K"]).op(0x26).op(0x16)
        bc.jump("it_flg_loop")

        bc.mark("it_pc3_next")
        bc.op(0x31)
        bc.mark("it_pc3_pop")
        bc.op(0x30)
        bc.end_context(c_pc3)

        # Broadcast native Horde Buy Respawn message to ALL human GearPCs (matches retail MatchInProgress.BuyRespawn!)
        bc.jump_if_not("it_ret")
        bc.op(0x2D).local_var(L["bBought"])
        bc.jump_if_not("it_ret")
        bc.op(0x77).local_var(L["TargetPRI"]).op(0x2A).op(0x16)
        bc.op(0x2F)
        c_npc = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_gpc).local_var(L["NotifyPC"]).op(0x16)
        bc.u16_placeholder("it_npc_pop")
        c_bmg = bc.begin_context(lambda b: b.local_var(L["NotifyPC"]), 0)
        bc.final_call(fn_gpc_buymsg).local_var(L["TargetPRI"]).op(0x16); bc.end_context(c_bmg)
        bc.op(0x31)
        bc.mark("it_npc_pop")
        bc.op(0x30)
        bc.end_context(c_npc)

        bc.mark("it_ret")

    fn_interact = reg_f17(
        "HordeInteractTick", 0, 0x00020002, build_interact_tick,
        [
            ("M",       "int", None,         0),
            ("V",       "int", None,         0),
            ("K",       "int", None,         0),
            ("Cnt",     "int", None,         0),
            ("Ready",   "int", None,         0),
            ("WaveN",   "int", None,         0),
            ("Cost",    "int", None,         0),
            ("Team0",     "obj", cls_teaminfo, 0),
            ("AI",        "obj", cls_ai_tdm,   0),
            ("DeadBot",   "obj", cls_ai_tdm,   0),
            ("DeadHuman", "obj", cls_gpc,      0),
            ("NotifyPC",  "obj", cls_gpc,      0),
            ("TargetPRI", "obj", cls_pri,      0),
            ("PC",        "obj", cls_gpc,      0),
            ("bBought",   "bool",None,         0),
            ("PCMP",    "obj", cls_pc_mp,    0),
            ("VoteCode","int", None,         0),
            ("PRI",     "obj", cls_pri,      0),
            ("HPRI",    "obj", cls_hpri,     0),
            ("Flag",    "obj", cls_fort,     0),
            ("GP",      "obj", cls_gearpawn, 0),
            ("List",    "obj", cls_elist,    0),
            ("EAI",     "obj", cls_gearai,   0),
            ("NewAI",   "obj",    cls_gearai,   0),
            ("AICls",   "cls",    cls_gearai,   0),
            ("MIC",     "obj",    cls_mic,      0),
            ("GPInf",   "obj",    cls_gp_inf,   0),
            ("ZeroLC",  "struct", st_lcolor,    0),
        ],
    )

    # 8. SetNumBots() - Dynamic Bot Fill clamped to Min(BotCount, 5 - NumPlayers)
    def build_set_num_bots(bc, L):
        bc.op(0x0F).local_var(L["M"]).final_call(fn_get_set).intconstbyte(8).op(0x25).op(0x16)
        bc.jump_if_not("snb_yes")
        bc.op(0x9A).local_var(L["M"]).op(0x26).op(0x16)
        bc.op(0x0F).inst_var(prop_mp_reqbots).op(0x25)
        bc.jump("snb_ret")

        bc.mark("snb_yes")
        bc.op(0x0F).local_var(L["V"]).op(0x92).final_call(fn_get_set).intconstbyte(17).intconstbyte(3).op(0x16).op(0x26).op(0x16)
        bc.op(0x0F).local_var(L["T"]).op(0x93).intconstbyte(5).inst_var(prop_gi_numplayers).op(0x16)
        bc.jump_if_not("snb_t_ok")
        bc.op(0x96).local_var(L["T"]).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["T"]).op(0x25)
        bc.mark("snb_t_ok")
        bc.jump_if_not("snb_v_ok")
        bc.op(0x97).local_var(L["V"]).local_var(L["T"]).op(0x16)
        bc.op(0x0F).local_var(L["V"]).local_var(L["T"])
        bc.mark("snb_v_ok")
        bc.jump_if_not("snb_set")
        bc.op(0x96).local_var(L["V"]).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["V"]).op(0x25)
        bc.mark("snb_set")
        bc.op(0x0F).inst_var(prop_mp_reqbots).local_var(L["V"])
        bc.mark("snb_ret")

    fn_set_num_bots = reg_f17(
        "SetNumBots", fn_h_snb, 0x00020002, build_set_num_bots,
        [("M", "int", None, 0), ("V", "int", None, 0), ("T", "int", None, 0)],
    )

    # 9. AddBot(opt int TeamIdx, opt int CharIdx) -> GearAI_TDM
    #    Unique slot 0..3 via PRI.NumberOfCOGTagsCollected (1..4), human dedup,
    #    smart revives, per-bot difficulty, AND grants InitialCash!
    def build_add_bot(bc, L):
        # Find first unused slot V in 0..3 (not held in any existing bot's PRI.NumberOfCOGTagsCollected == V + 1)
        bc.op(0x0F).local_var(L["V"]).op(0x25)
        bc.op(0x0F).local_var(L["S"]).op(0x25)
        bc.mark("ab_sloop")
        bc.jump_if_not("ab_call")
        bc.op(0x96).local_var(L["S"]).intconstbyte(4).op(0x16)
        bc.let_bool_local(L["bUsed"], False)
        bc.op(0x2F)
        c_ai = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_ai_tdm).local_var(L["AI"]).op(0x16)
        bc.u16_placeholder("ab_ai_pop")
        bc.op(0x0F).local_var(L["PRI"]).dyn_cast(cls_pri)
        c_ap = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_ap)
        bc.jump_if_not("ab_ai_next")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        bc.jump_if_not("ab_ai_next")
        bc.op(0x9A)
        c_ct = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_cogtags)
        bc.inst_var(prop_pri_cogtags); bc.end_context(c_ct)
        bc.op(0x92).local_var(L["S"]).op(0x26).op(0x16).op(0x16)
        bc.let_bool_local(L["bUsed"], True)
        bc.mark("ab_ai_next")
        bc.op(0x31)
        bc.mark("ab_ai_pop")
        bc.op(0x30)
        bc.end_context(c_ai)
        bc.jump_if_not("ab_s_found")
        bc.op(0x2D).local_var(L["bUsed"])
        bc.op(0x0F).local_var(L["S"]).op(0x92).local_var(L["S"]).op(0x26).op(0x16)
        bc.jump("ab_sloop")
        bc.mark("ab_s_found")
        bc.op(0x0F).local_var(L["V"]).local_var(L["S"])

        bc.mark("ab_call")
        bc.op(0x0F).local_var(L["T"]).final_call(fn_res_char).local_var(L["V"]).op(0x16)
        bc.op(0x0F).local_var(L["Bot"]).final_call(fn_mp_addbot).op(0x25).local_var(L["T"]).op(0x16)

        bc.jump_if_not("ab_ret")
        bc.op(0x77).local_var(L["Bot"]).op(0x2A).op(0x16)

        # Smart player revives
        bc.let_bool_ctx(lambda b: b.local_var(L["Bot"]), prop_ai_revive, True)
        bc.op(0x0F)
        c_rd = bc.begin_context(lambda b: b.local_var(L["Bot"]), prop_ai_revdel)
        bc.inst_var(prop_ai_revdel); bc.end_context(c_rd); bc.fltconst(0.25)

        bc.op(0x0F).local_var(L["PRI"]).dyn_cast(cls_pri)
        c_pr = bc.begin_context(lambda b: b.local_var(L["Bot"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_pr)
        bc.jump_if_not("ab_ret")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)

        # Record unique slot marker (Slot + 1) in NumberOfCOGTagsCollected
        bc.op(0x0F)
        c_sm = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_cogtags)
        bc.inst_var(prop_pri_cogtags); bc.end_context(c_sm)
        bc.op(0x92).local_var(L["V"]).op(0x26).op(0x16)

        # Assign synthetic non-zero UniqueId (1001..1004) so Post-Match MATCH SUMMARY populates bot CASH SPENT & TOTAL!
        bc.op(0x0F)
        bc.op(0x35).ref(prop_qw_a).ref(st_qword).raw(b"\x00\x01")
        bc.op(0x35).ref(prop_uid_uid).ref(st_uniqid).raw(b"\x00\x01")
        c_uid = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_uid)
        bc.inst_var(prop_pri_uid); bc.end_context(c_uid)
        bc.op(0x92).intconst(1001).local_var(L["V"]).op(0x16)

        # Give InitialCash in non-Classic modes so bots can fund Red/Yellow repairs!
        bc.jump_if_not("ab_diff")
        bc.op(0x97).inst_var(prop_h_initcash).op(0x25).op(0x16)
        bc.jump_if_not("ab_diff")
        bc.op(0xB2)
        c_sc0 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_sc0)
        bc.fltconst(0.0).op(0x16)
        bc.op(0x0F)
        c_sc1 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_sc1)
        bc.raw(bytes([0x38, 0x3F])).inst_var(prop_h_initcash)

        # Per-Bot Difficulty
        bc.mark("ab_diff")
        bc.op(0x0F).local_var(L["T"]).final_call(fn_res_diff).local_var(L["V"]).op(0x16)
        bc.jump_if_not("ab_ret")
        bc.op(0x96).local_var(L["T"]).op(0x36).inst_var(prop_gg_diffs).op(0x16)
        bc.op(0x0F)
        c_df = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_diff)
        bc.inst_var(prop_pri_diff); bc.end_context(c_df)
        bc.op(0x10).local_var(L["T"]).inst_var(prop_gg_diffs)

        bc.mark("ab_ret")
        bc.op(0x0F).local_var(L["ReturnValue"]).local_var(L["Bot"])
        bc.op(0x04).local_var(L["ReturnValue"])

    fn_add_bot = reg_f17(
        "AddBot", fn_mp_addbot, 0x00024202, build_add_bot,
        [
            ("TeamIdx",     "int",  None,       0x90),
            ("CharIdx",     "int",  None,       0x90),
            ("ReturnValue", "obj",  cls_ai_tdm, 0x580),
            ("Bot",         "obj",  cls_ai_tdm, 0),
            ("AI",          "obj",  cls_ai_tdm, 0),
            ("PRI",         "obj",  cls_pri,    0),
            ("V",           "int",  None,       0),
            ("S",           "int",  None,       0),
            ("T",           "int",  None,       0),
            ("bUsed",       "bool", None,       0),
        ],
        return_var_name="ReturnValue",
    )

    # 10. HordeBotSync() - Sculpt lists, Classic free pickups, spawn/respawn bots!
    def build_bot_sync(bc, L):
        bc.final_call(fn_sculpt).op(0x16)
        bc.final_call(fn_classic_free).op(0x16)
        bc.final_call(fn_set_num_bots).op(0x16)

        bc.jump_if_not("bs_spawn_init")
        bc.op(0x97).inst_var(prop_gi_numbots).inst_var(prop_mp_reqbots).op(0x16)
        bc.final_call(fn_mp_kickbots).op(0x16)

        bc.mark("bs_spawn_init")
        bc.op(0x0F).local_var(L["I"]).op(0x25)
        bc.mark("bs_spawn_loop")
        bc.jump_if_not("bs_respawn")
        bc.op(0x96).inst_var(prop_gi_numbots).inst_var(prop_mp_reqbots).op(0x16)
        bc.jump_if_not("bs_respawn")
        bc.op(0x96).local_var(L["I"]).intconstbyte(4).op(0x16)
        bc.final_call(fn_add_bot).op(0x25).intconst(-1).op(0x16)
        bc.op(0x0F).local_var(L["I"]).op(0x92).local_var(L["I"]).op(0x26).op(0x16)
        bc.jump("bs_spawn_loop")

        bc.mark("bs_respawn")
        bc.op(0x2F)
        c_it = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_ai_tdm).local_var(L["AI"]).op(0x16)
        bc.u16_placeholder("bs_it_pop")
        bc.let_bool_ctx(lambda b: b.local_var(L["AI"]), prop_ai_revive, True)
        bc.jump_if_not("bs_chk_hp")
        bc.op(0x72)
        c_p0 = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_p0)
        bc.op(0x2A).op(0x16)
        bc.jump("bs_do_resp")
        bc.mark("bs_chk_hp")
        bc.jump_if_not("bs_it_next")
        bc.op(0x98)
        c_hp = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["AI"]), prop_ctrl_pawn)
            ),
            prop_pawn_hp,
        )
        bc.inst_var(prop_pawn_hp); bc.end_context(c_hp)
        bc.op(0x25).op(0x16)
        bc.mark("bs_do_resp")
        bc.final_call(fn_gg_restart).local_var(L["AI"]).op(0x16)
        bc.mark("bs_it_next")
        bc.op(0x31)
        bc.mark("bs_it_pop")
        bc.op(0x30)
        bc.end_context(c_it)

    fn_bot_sync = reg_f17(
        "HordeBotSync", 0, 0x00020002, build_bot_sync,
        [("I", "int", None, 0), ("AI", "obj", cls_ai_tdm, 0)],
    )

    # 11. SetGameRules() -> bool
    def build_set_game_rules(bc, L):
        bc.op(0x14).op(0x2D).local_var(L["ReturnValue"]).final_call(fn_h_sgr).op(0x16)
        bc.op(0x0F).local_var(L["M"]).final_call(fn_get_set).intconstbyte(20).op(0x25).op(0x16)

        def emit_set_mut_list(target_kind, waves_spec):
            # target_kind: 0=self.ExtendedWaveList, 1=default.ExtendedWaveList, 2=self.StartingExtendedWaveList
            def emit_ewl():
                if target_kind == 1:
                    cc = bc.begin_class_context(cls_horde_b, prop_h_extwaves)
                    bc.op(0x02).ref(prop_h_extwaves); bc.end_context(cc)
                elif target_kind == 2:
                    bc.inst_var(prop_h_startext)
                else:
                    bc.inst_var(prop_h_extwaves)

            bc.op(0x0F).op(0x36); emit_ewl(); bc.intconstbyte(len(waves_spec))
            for wi, muts in enumerate(waves_spec):
                bc.op(0x0F).op(0x36).op(0x35).ref(prop_ew_muts).ref(st_extwave).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(wi); emit_ewl(); bc.intconstbyte(len(muts))
                for mi, (mpath, mmult) in enumerate(muts):
                    bc.op(0x0F).op(0x35).ref(prop_em_cls).ref(st_extmut).raw(b"\x00\x01")
                    bc.op(0x10).intconstbyte(mi)
                    bc.op(0x35).ref(prop_ew_muts).ref(st_extwave).raw(b"\x00\x01")
                    bc.op(0x10).intconstbyte(wi); emit_ewl()
                    bc.strconst(mpath)

                    bc.op(0x0F).op(0x35).ref(prop_em_mul).ref(st_extmut).raw(b"\x00\x01")
                    bc.op(0x10).intconstbyte(mi)
                    bc.op(0x35).ref(prop_ew_muts).ref(st_extwave).raw(b"\x00\x01")
                    bc.op(0x10).intconstbyte(wi); emit_ewl()
                    bc.fltconst(mmult)

        def emit_set_core_ints(maxw, swapf, ppw, icash, rcost, bint, depdur):
            bc.op(0x0F).inst_var(prop_h_maxwaves).intconstbyte(maxw)
            bc.op(0x0F)
            cc_mw = bc.begin_class_context(cls_horde_b, prop_h_maxwaves)
            bc.op(0x02).ref(prop_h_maxwaves); bc.end_context(cc_mw)
            bc.intconstbyte(maxw)
            bc.op(0x0F)
            cc_mw2 = bc.begin_class_context(17, prop_h_maxwaves)
            bc.op(0x02).ref(prop_h_maxwaves); bc.end_context(cc_mw2)
            bc.intconstbyte(maxw)

            bc.op(0x0F).inst_var(prop_h_swapfreq).intconstbyte(swapf)
            bc.op(0x0F)
            cc_sf = bc.begin_class_context(cls_horde_b, prop_h_swapfreq)
            bc.op(0x02).ref(prop_h_swapfreq); bc.end_context(cc_sf)
            bc.intconstbyte(swapf)
            bc.op(0x0F)
            cc_sf2 = bc.begin_class_context(17, prop_h_swapfreq)
            bc.op(0x02).ref(prop_h_swapfreq); bc.end_context(cc_sf2)
            bc.intconstbyte(swapf)

            bc.op(0x0F).inst_var(prop_h_ppw).intconstbyte(ppw)
            bc.op(0x0F).inst_var(prop_h_initcash).intconst(icash)

            # Set self, GearGameHorde_Base.default, AND GearGameHorde.default (Exp 17)!
            bc.op(0x0F).inst_var(prop_h_respcost).intconst(rcost)
            bc.op(0x0F)
            cc_rc = bc.begin_class_context(cls_horde_b, prop_h_respcost)
            bc.op(0x02).ref(prop_h_respcost); bc.end_context(cc_rc)
            bc.intconst(rcost)
            bc.op(0x0F)
            cc_rc2 = bc.begin_class_context(17, prop_h_respcost)
            bc.op(0x02).ref(prop_h_respcost); bc.end_context(cc_rc2)
            bc.intconst(rcost)

            bc.op(0x0F).inst_var(prop_h_bonusint)
            if bint < 256: bc.intconstbyte(bint)
            else: bc.intconst(bint)
            bc.op(0x0F)
            cc_bi = bc.begin_class_context(cls_horde_b, prop_h_bonusint)
            bc.op(0x02).ref(prop_h_bonusint); bc.end_context(cc_bi)
            if bint < 256: bc.intconstbyte(bint)
            else: bc.intconst(bint)
            bc.op(0x0F)
            cc_bi2 = bc.begin_class_context(17, prop_h_bonusint)
            bc.op(0x02).ref(prop_h_bonusint); bc.end_context(cc_bi2)
            if bint < 256: bc.intconstbyte(bint)
            else: bc.intconst(bint)

            # UIScene_HordeBuilder.CalculateTimerValue reads class<GearGameHorde_Base>(GRI.GameClass).default.DeploymentPhaseDuration
            # which resolves to Default__GearGameHorde (Exp 17)!
            bc.op(0x0F).inst_var(prop_h_depdur).fltconst(depdur)
            bc.op(0x0F)
            cc_dd = bc.begin_class_context(cls_horde_b, prop_h_depdur)
            bc.op(0x02).ref(prop_h_depdur); bc.end_context(cc_dd)
            bc.fltconst(depdur)
            bc.op(0x0F)
            cc_dd2 = bc.begin_class_context(17, prop_h_depdur)
            bc.op(0x02).ref(prop_h_depdur); bc.end_context(cc_dd2)
            bc.fltconst(depdur)

        def emit_set_choices(names_list):
            bc.op(0x0F).op(0x36).inst_var(prop_h_echoices).intconstbyte(len(names_list))
            for ci, cnm in enumerate(names_list):
                bc.op(0x0F).op(0x35).ref(prop_oel_nm).ref(st_optel).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(ci).inst_var(prop_h_echoices).name_const(cnm)
                bc.op(0x0F).op(0x35).ref(prop_oel_ch).ref(st_optel).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(ci).inst_var(prop_h_echoices).intconstbyte(2)

        all4_sets = ("Queen", "Savage", "LambentWithZerker", "LambentWithGunker")
        classic_sets = ("Queen",)  # Authentic Gears 2 Locust roster (Wretches, Hunters, Flame Boomers, Lancer Guards, Bloodmounts + CoreSet!)

        muts_h25 = [
            [(MUT_HP, 1.5)],
            [(MUT_ACC, 2.0)],
            [(MUT_DMG, 1.6)],
            [(MUT_HP, 2.0), (MUT_DMG, 2.2), (MUT_ACC, 2.5)],
        ]
        muts_frenzy = [
            [(MUT_HP, 1.25), (MUT_DMG, 1.25), (MUT_ACC, 1.25)],
            [(MUT_HP, 1.5),  (MUT_DMG, 1.5),  (MUT_ACC, 1.5)],
        ]
        muts_std = [
            [(MUT_HP, 2.0)],
            [(MUT_ACC, 2.0)],
            [(MUT_DMG, 2.0)],
            [(MUT_HP, 2.5), (MUT_DMG, 2.5), (MUT_ACC, 2.5)],
        ]

        # Mode 0: Horde 2.5
        bc.jump_if_not("sgr_m1")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        emit_set_core_ints(10, 10, 23, 2500, 1000, 3, 30.0)
        emit_set_choices(all4_sets)
        for tk in (0, 1, 2): emit_set_mut_list(tk, muts_h25)
        bc.jump("sgr_done")

        # Mode 1: Horde Frenzy (12 waves = 3x4, bosses 4/8/12)
        bc.mark("sgr_m1")
        bc.jump_if_not("sgr_m2")
        bc.op(0x9A).local_var(L["M"]).op(0x26).op(0x16)
        emit_set_core_ints(4, 4, 32, 2500, 1000, 3, 25.0)
        emit_set_choices(all4_sets)
        for tk in (0, 1, 2): emit_set_mut_list(tk, muts_frenzy)
        bc.jump_if_not("sgr_done")
        bc.op(0x97).inst_var(prop_h_curwave).intconstbyte(11).op(0x16)
        bc.op(0x0F).inst_var(prop_h_curwave).op(0x25)
        bc.jump("sgr_done")

        # Mode 2: Classic Horde (Authentic Gears 2: NO cash, NO fortifications, NO challenges, NO bosses!)
        bc.mark("sgr_m2")
        bc.jump_if_not("sgr_m3")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(2).op(0x16)
        emit_set_core_ints(10, 10, 23, 0, 999999, 999, 0.0)
        bc.op(0x0F).op(0x36).inst_var(prop_h_bonuses).op(0x25)  # BonusObjectives.Length = 0!
        emit_set_choices(classic_sets)
        for tk in (0, 1, 2): emit_set_mut_list(tk, muts_std)
        bc.jump("sgr_done")

        # Mode 3: Standard Horde
        bc.mark("sgr_m3")
        bc.jump_if_not("sgr_m4")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(3).op(0x16)
        emit_set_core_ints(10, 10, 23, 1000, 1500, 4, 30.0)
        emit_set_choices(all4_sets)
        for tk in (0, 1, 2): emit_set_mut_list(tk, muts_std)
        bc.jump("sgr_done")

        # Mode 4: Dev Mode (Test sandbox: $99,999 start cash, 20s deploy, W5 Mini-Bosses, GUARANTEED RAAM Elite Squad W10!)
        # EnemyListChoices.Length = 0 keeps ONLY CoreSet active so NO async HORDESET_* (LambentZerker/Gunker) can hijack CurrentBoss!
        bc.mark("sgr_m4")
        emit_set_core_ints(10, 10, 23, 99999, 1000, 3, 20.0)
        bc.op(0x0F).op(0x36).inst_var(prop_h_echoices).op(0x25)
        for tk in (0, 1, 2): emit_set_mut_list(tk, muts_h25)

        bc.mark("sgr_done")
        bc.op(0x04).op(0x2D).local_var(L["ReturnValue"])

    reg_f17(
        "SetGameRules", fn_h_sgr, 0x00020002, build_set_game_rules,
        [("ReturnValue", "bool", None, 0x580), ("M", "int", None, 0)],
        return_var_name="ReturnValue",
    )

    # 12. InitGame(string Options, out string ErrorMessage)
    #     Remaps AIType_GeneralRaam (185), AIType_EliteTheron (187), and AIType_EliteMauler (204)
    #     to their true DLC3 (RAAM's Shadow) Pawn & AI Controller classes in RAAM_Beast_SF.xxx!
    def build_init_game(bc, L):
        bc.jump_if_not("ig_super")
        bc.op(0x97).op(0x36)
        cc_l = bc.begin_class_context(cls_aifact, prop_aif_si)
        bc.op(0x02).ref(prop_aif_si); bc.end_context(cc_l)
        bc.intconstbyte(204).op(0x16)

        # Use GearGame.* placeholder controllers so SpawnEnemy ALWAYS succeeds (SpawnEnemy only searches GearGame.*!),
        # then HordeInteractTick upgrades Mauler Elites & Theron Elite to their true GearGameDLC.GearAI_* controllers!
        # Option A: Also register 4 MP-skin Savage/Royal Locust elites into empty/Siege-only SpawnInfo slots!
        for aitype_idx, pawn_nm, ctrl_nm in (
            (185, "GearPawn_LocustGeneralRaam",       "GearAI_Theron"),
            (187, "GearPawn_LocustEliteTheron",       "GearAI_Theron"),
            (204, "GearPawn_LocustEliteBoomerFlail",  "GearAI_Boomer_Shield"),
            ( 41, "GearPawn_LocustKantusSavageMP",    "GearAI_Theron"),
            ( 75, "GearPawn_LocustSavGrenEliteMP",    "GearAI_Hunter"),
            ( 86, "GearPawn_LocustSavMarauderMP",     "GearAI_Hunter"),
            (202, "GearPawn_SavageTheronBlackMP",     "GearAI_Theron"),
            (203, "GearPawn_LocustMyrrahMP",          "GearAI_Theron"),
            (194, "GearPawn_LocustDrone2GoldMP",      "GearAI_Hunter"),
            (196, "GearPawn_LocustHunterGoldMP",      "GearAI_Hunter"),
        ):
            bc.op(0x0F).op(0x35).ref(prop_aiti_pwn).ref(st_aiti).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(aitype_idx)
            cc_p = bc.begin_class_context(cls_aifact, prop_aif_si)
            bc.op(0x02).ref(prop_aif_si); bc.end_context(cc_p)
            bc.name_const(pawn_nm)

            bc.op(0x0F).op(0x35).ref(prop_aiti_ctl).ref(st_aiti).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(aitype_idx)
            cc_c = bc.begin_class_context(cls_aifact, prop_aif_si)
            bc.op(0x02).ref(prop_aif_si); bc.end_context(cc_c)
            bc.name_const(ctrl_nm)

        bc.mark("ig_super")
        bc.final_call(fn_h_init).local_var(L["Options"]).local_var(L["ErrorMessage"]).op(0x16)
        bc.final_call(fn_set_num_bots).op(0x16)

    reg_f17(
        "InitGame", fn_h_init, 0x00420802, build_init_game,
        [("Options", "str", None, 0x400080), ("ErrorMessage", "str", None, 0x400180)],
    )

    # 13. PostBeginPlay() - Replicate mode flag, Classic free pickups, start interactive & repair timers!
    def build_pbp(bc, L):
        bc.final_call(fn_h_pbp).op(0x16)
        bc.op(0x0F).local_var(L["M"]).final_call(fn_get_set).intconstbyte(20).op(0x25).op(0x16)
        bc.jump_if_not("pbp_timers")
        bc.op(0x77).inst_var(prop_h_gri).op(0x2A).op(0x16)
        bc.op(0x0F)
        c_mt = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_mt)
        bc.op(0x92).local_var(L["M"]).intconstbyte(10).op(0x16)

        bc.mark("pbp_timers")
        bc.final_call(fn_classic_free).op(0x16)
        # Start looping 0.25s interaction/skip/buy-back tick & 3.0s Red/Yellow bot repair tick!
        bc.final_call(fn_settimer).fltconst(0.25).op(0x27).name_const("HordeInteractTick").op(0x4A).op(0x16)
        bc.final_call(fn_settimer).fltconst(3.0).op(0x27).name_const("HordeBotRepairTick").op(0x4A).op(0x16)

    reg_f17("PostBeginPlay", fn_h_pbp, 0x00020802, build_pbp, [("M", "int", None, 0)])

    # 14. StartNextWave() - Sculpt lists, re-arm RAAM & Elite Squad triggers, launch wave, spawn/respawn bots!
    def build_snw(bc, L):
        bc.final_call(fn_sculpt).op(0x16)
        bc.op(0x0F).local_var(L["M"]).final_call(fn_get_set).intconstbyte(20).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["K"]).intconstbyte(10)
        bc.jump_if_not("snw_bw_ok")
        bc.op(0x9A).local_var(L["M"]).op(0x26).op(0x16)  # Frenzy -> Boss wave 4!
        bc.op(0x0F).local_var(L["K"]).intconstbyte(4)
        bc.mark("snw_bw_ok")
        # Re-arm CoreSet.EnemySquadList[0] (MinWave=99, MaxWave=99) AND General RAAM (185) MinWave/MaxWave = K before every wave!
        bc.op(0x0F).local_var(L["I"]).op(0x25)
        bc.mark("snw_loop")
        bc.jump_if_not("snw_go")
        bc.op(0x96).local_var(L["I"]).op(0x36).inst_var(prop_h_elists).op(0x16)
        bc.op(0x0F).local_var(L["List"]).op(0x10).local_var(L["I"]).inst_var(prop_h_elists)
        bc.jump_if_not("snw_next")
        bc.op(0x77).local_var(L["List"]).op(0x2A).op(0x16)
        bc.jump_if_not("snw_next")
        bc.op(0xFE)
        c_snm = bc.begin_context(lambda b: b.local_var(L["List"]), prop_obj_nm)
        bc.inst_var(prop_obj_nm); bc.end_context(c_snm)
        bc.name_const("CoreSet").op(0x16)
        bc.jump_if_not("snw_rearm_raam")
        bc.op(0x97).op(0x36)
        c_sql = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sql)
        bc.op(0x25).op(0x16)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_minw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).op(0x25)
        c_sqm = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqm)
        bc.intconstbyte(99)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).op(0x25)
        c_sqx0 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqx0)
        bc.intconstbyte(99)
        bc.jump_if_not("snw_rearm_raam")
        bc.op(0x97).op(0x36)
        c_sql1 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sql1)
        bc.op(0x26).op(0x16)  # EnemySquadList.Length > 1 (Dev Mode Wave 5 Savage & Royal squad!)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_minw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).op(0x26)
        c_sqm1 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqm1)
        bc.intconstbyte(99)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).op(0x26)
        c_sqx1 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqx1)
        bc.intconstbyte(99)
        bc.jump_if_not("snw_rearm_raam")
        bc.op(0x97).op(0x36)
        c_sql2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sql2)
        bc.intconstbyte(2).op(0x16)  # EnemySquadList.Length > 2 (Queen Myrrah Royal Guard squad!)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_minw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(2)
        c_sqm2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqm2)
        bc.intconstbyte(99)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(2)
        c_sqx2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqx2)
        bc.intconstbyte(99)
        bc.jump_if_not("snw_rearm_raam")
        bc.op(0x97).op(0x36)
        c_sql3 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sql3)
        bc.intconstbyte(3).op(0x16)  # EnemySquadList.Length > 3 (Gold Bounty Hunters squad!)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_minw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(3)
        c_sqm3 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqm3)
        bc.intconstbyte(99)
        bc.op(0x0F)
        bc.op(0x35).ref(prop_sqi_maxw).ref(st_sqi).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(3)
        c_sqx3 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_squads)
        bc.inst_var(prop_el_squads); bc.end_context(c_sqx3)
        bc.intconstbyte(99)

        bc.mark("snw_rearm_raam")
        bc.op(0x0F).local_var(L["J"]).op(0x25)
        bc.mark("snw_rj")
        bc.jump_if_not("snw_next")
        bc.op(0x96).local_var(L["J"]).op(0x36)
        c_rjl = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rjl)
        bc.op(0x16)
        bc.jump_if_not("snw_rj_qm")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_rjt = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rjt)
        bc.intconstbyte(185).op(0x16)
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rmn = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rmn)
        bc.local_var(L["K"])
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rmx = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rmx)
        bc.local_var(L["K"])
        bc.jump("snw_rjn")

        # Queen Myrrah (203, bIsBoss=True): disarm on Horde 2.5 (M==0) Waves 1-49 (Wave 50 locks her AFTER fn_h_snw!),
        # keep armed at K..K (10..10) on Dev Mode (M==4) so W10/W50 testing stays instant!
        bc.mark("snw_rj_qm")
        bc.jump_if_not("snw_rj_ot")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_rjq = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rjq)
        bc.intconstbyte(203).op(0x16)
        bc.jump_if_not("snw_rj_ot")
        bc.op(0x2D)
        bc.op(0x35).ref(prop_esi_boss).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_rjqb = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rjqb)
        bc.jump_if_not("snw_q_m4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)  # M == 0 -> disarm to 99..99 before fn_h_snw
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rqmn0 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rqmn0)
        bc.intconstbyte(99)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rqmx0 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rqmx0)
        bc.intconstbyte(99)
        bc.jump("snw_rjn")
        bc.mark("snw_q_m4")
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rqmn = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rqmn)
        bc.local_var(L["K"])
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rqmx = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rqmx)
        bc.local_var(L["K"])
        bc.jump("snw_rjn")

        # Horde 2.5 (M == 0) & Dev Mode (M == 4): re-arm Onyx Savage Theron (202, bIsBoss=True) back to Wave 5..5!
        bc.mark("snw_rj_ot")
        bc.jump_if_not("snw_rj_ot4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.jump("snw_rj_ot_go")
        bc.mark("snw_rj_ot4")
        bc.jump_if_not("snw_rjn")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(4).op(0x16)
        bc.mark("snw_rj_ot_go")
        bc.jump_if_not("snw_rj_gb")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_rjo = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rjo)
        bc.intconstbyte(202).op(0x16)
        bc.jump_if_not("snw_rj_gb")
        bc.op(0x2D)
        bc.op(0x35).ref(prop_esi_boss).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_rjob = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rjob)
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_romn = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_romn)
        bc.intconstbyte(5)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_romx = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_romx)
        bc.intconstbyte(5)
        bc.jump("snw_rjn")

        # Golden Hunter (196, bIsBoss=True ONLY): re-arm back to Wave 5..5 (M==0 and M==4)!
        bc.mark("snw_rj_gb")
        bc.jump_if_not("snw_rjn")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_rjg = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rjg)
        bc.intconstbyte(196).op(0x16)
        bc.jump_if_not("snw_rjn")
        bc.op(0x2D)
        bc.op(0x35).ref(prop_esi_boss).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_rjgb = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rjgb)
        bc.jump_if_not("snw_gb_m4")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)  # M == 0 -> Wave 5
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rgmn0 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rgmn0)
        bc.intconstbyte(5)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rgmx0 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rgmx0)
        bc.intconstbyte(5)
        bc.jump("snw_rjn")
        bc.mark("snw_gb_m4")
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rgmn4 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rgmn4)
        bc.intconstbyte(5)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_rgmx4 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_rgmx4)
        bc.intconstbyte(5)
        bc.mark("snw_rjn")
        bc.op(0x0F).local_var(L["J"]).op(0x92).local_var(L["J"]).op(0x26).op(0x16)
        bc.jump("snw_rj")

        bc.mark("snw_next")
        bc.op(0x0F).local_var(L["I"]).op(0x92).local_var(L["I"]).op(0x26).op(0x16)
        bc.jump("snw_loop")

        bc.mark("snw_go")
        bc.final_call(fn_h_snw).op(0x16)
        # Horde 2.5 (M == 0) WAVE 50 FINALE ("MYRRAH'S FINAL STAND!"):
        # After fn_h_snw advances ExtendedRestartCount & InvasionCurrentWaveIndex, if we are on
        # Wave 50 (Ext == 4 && WaveIdx == 10), disarm every non-198 bIsBoss entry across ALL EnemyLists,
        # arm Queen Myrrah (198) at 10..10, and lock CurrentBoss = (CoreSet, J)!
        bc.jump_if_not("snw_sync")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.jump_if_not("snw_sync")
        bc.op(0x77).inst_var(prop_h_gri).op(0x2A).op(0x16)
        bc.jump_if_not("snw_sync")
        bc.op(0x9A)
        c_s5e = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_s5e)
        bc.intconstbyte(4).op(0x16)
        bc.jump_if_not("snw_sync")
        bc.op(0x9A)
        c_s5w = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_s5w)
        bc.intconstbyte(10).op(0x16)

        bc.op(0x0F).local_var(L["I"]).op(0x25)
        bc.mark("snw_w50_l")
        bc.jump_if_not("snw_sync")
        bc.op(0x96).local_var(L["I"]).op(0x36).inst_var(prop_h_elists).op(0x16)
        bc.op(0x0F).local_var(L["List"]).op(0x10).local_var(L["I"]).inst_var(prop_h_elists)
        bc.jump_if_not("snw_w50_n")
        bc.op(0x77).local_var(L["List"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["J"]).op(0x25)
        bc.mark("snw_w50_j")
        bc.jump_if_not("snw_w50_n")
        bc.op(0x96).local_var(L["J"]).op(0x36)
        c_w5l = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5l)
        bc.op(0x16)
        bc.jump_if_not("snw_w50_jn")
        bc.op(0x2D)
        bc.op(0x35).ref(prop_esi_boss).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_w5b = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5b)
        bc.jump_if_not("snw_w50_dis")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["J"])
        c_w5t = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5t)
        bc.intconstbyte(203).op(0x16)
        # Guarantee Queen Myrrah (203) is armed 10..10 and locked as CurrentBoss!
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_w5qn = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5qn)
        bc.intconstbyte(10)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_w5qx = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5qx)
        bc.intconstbyte(10)
        bc.op(0x0F).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_curboss).local_var(L["List"])
        bc.op(0x0F).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x01").inst_var(prop_h_curboss).local_var(L["J"])
        bc.jump("snw_w50_jn")
        bc.mark("snw_w50_dis")
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_w5dn = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5dn)
        bc.intconstbyte(99)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["J"])
        c_w5dx = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_w5dx)
        bc.intconstbyte(99)
        bc.mark("snw_w50_jn")
        bc.op(0x0F).local_var(L["J"]).op(0x92).local_var(L["J"]).op(0x26).op(0x16)
        bc.jump("snw_w50_j")
        bc.mark("snw_w50_n")
        bc.op(0x0F).local_var(L["I"]).op(0x92).local_var(L["I"]).op(0x26).op(0x16)
        bc.jump("snw_w50_l")

        bc.mark("snw_sync")
        # Reset stale vote tokens on all human players at the start of every new wave
        bc.op(0x2F)
        c_snpc = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_pc_mp).local_var(L["PCMP"]).op(0x16)
        bc.u16_placeholder("snw_pc_pop")
        bc.jump_if_not("snw_pc_n")
        bc.op(0x99)
        c_spca = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_spca)
        bc.intconst(770000).op(0x16)
        bc.op(0x0F)
        c_spc0 = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_spc0)
        bc.op(0x25)
        bc.mark("snw_pc_n")
        bc.op(0x31)
        bc.mark("snw_pc_pop")
        bc.op(0x30)
        bc.end_context(c_snpc)
        bc.final_call(fn_bot_sync).op(0x16)
        bc.final_call(fn_settimer).fltconst(2.5).op(0x28).name_const("HordeBotSync").op(0x4A).op(0x16)

    reg_f17(
        "StartNextWave", fn_h_snw, 0x00020002, build_snw,
        [("I", "int", None, 0), ("J", "int", None, 0), ("M", "int", None, 0), ("K", "int", None, 0), ("List", "obj", cls_elist, 0), ("PCMP", "obj", cls_pc_mp, 0)],
    )

    # 15. PostLogin(PlayerController NewPlayer)
    def build_plogin(bc, L):
        bc.final_call(fn_h_plogin).local_var(L["NewPlayer"]).op(0x16)
        bc.final_call(fn_set_num_bots).op(0x16)
        bc.jump_if_not("pl_done")
        bc.op(0x97).inst_var(prop_gi_numbots).inst_var(prop_mp_reqbots).op(0x16)
        bc.final_call(fn_mp_kickbots).op(0x16)
        bc.mark("pl_done")

    reg_f17(
        "PostLogin", fn_h_plogin, 0x00020002, build_plogin,
        [("NewPlayer", "obj", cls_pc, 0x80)],
    )

    # 16. RoundEnded() - Clamp bot scores >= 0 unconditionally, award winning-round PersonalSurvivalBonus
    #     to surviving COG bots AND sync Team0.Score / GearTeamInfo.TotalScore (+ bForceNetUpdate!)
    def build_round_ended(bc, L):
        bc.final_call(fn_h_rended).op(0x16)

        # Fetch Team0 and clamp Teams[0].Score >= 0.0
        bc.op(0x0F).local_var(L["Team0"]).op(0x2A)
        bc.jump_if_not("re_bots")
        bc.op(0x97).op(0x36).inst_var(prop_gg_teams).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["Team0"]).op(0x10).op(0x25).inst_var(prop_gg_teams)
        bc.jump_if_not("re_bots")
        bc.op(0x77).local_var(L["Team0"]).op(0x2A).op(0x16)
        bc.jump_if_not("re_bots")
        bc.op(0xB0)
        c_ts0 = bc.begin_context(lambda b: b.local_var(L["Team0"]), prop_ti_score)
        bc.inst_var(prop_ti_score); bc.end_context(c_ts0)
        bc.fltconst(0.0).op(0x16)
        bc.op(0x0F)
        c_ts1 = bc.begin_context(lambda b: b.local_var(L["Team0"]), prop_ti_score)
        bc.inst_var(prop_ti_score); bc.end_context(c_ts1)
        bc.fltconst(0.0)
        bc.let_bool_ctx(lambda b: b.local_var(L["Team0"]), prop_act_fnu, True)

        # Always clamp dead/living bot PRI.Score / Income (GS2) / Total (GS3) >= 0 (even on defeat / Classic!),
        # and award PersonalSurvivalBonus ONLY when Team 0 actually won the wave in non-Classic modes!
        bc.mark("re_bots")
        bc.let_bool_local(L["bPay"], False)
        bc.jump_if_not("re_loop_go")
        bc.op(0x9B).final_call(fn_get_set).intconstbyte(20).op(0x25).op(0x16).intconstbyte(2).op(0x16)
        bc.jump_if_not("re_loop_go")
        bc.op(0x97).inst_var(prop_h_psurv).op(0x25).op(0x16)
        bc.jump_if_not("re_loop_go")
        bc.op(0x77).inst_var(prop_h_gri).op(0x2A).op(0x16)
        bc.jump_if_not("re_loop_go")
        bc.op(0x77)
        c_w0 = bc.begin_context(lambda b: b.inst_var(prop_h_gri), prop_gri_winner)
        bc.inst_var(prop_gri_winner); bc.end_context(c_w0)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("re_loop_go")
        bc.op(0x9A)
        c_wi0 = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_gri_winner), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.inst_var(prop_h_gri), prop_gri_winner)
            ),
            prop_ti_index,
        )
        bc.inst_var(prop_ti_index); bc.end_context(c_wi0)
        bc.op(0x25).op(0x16)
        bc.let_bool_local(L["bPay"], True)

        bc.mark("re_loop_go")
        bc.op(0x2F)
        c_it = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), 0)
        bc.final_call(fn_allctrls).obj_const(cls_ai_tdm).local_var(L["AI"]).op(0x16)
        bc.u16_placeholder("re_it_pop")
        bc.op(0x0F).local_var(L["PRI"]).dyn_cast(cls_pri)
        c_pr = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_pr)
        bc.jump_if_not("re_it_next")
        bc.op(0x77).local_var(L["PRI"]).op(0x2A).op(0x16)
        # Always clamp dead OR living bot PRI.Score / Income (GS2) / Total (GS3) >= 0 before scoreboard renders!
        bc.jump_if_not("re_cl_2")
        bc.op(0xB0)
        c_rsc0 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_rsc0)
        bc.fltconst(0.0).op(0x16)
        bc.op(0x0F)
        c_rsc1 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_rsc1)
        bc.fltconst(0.0)
        bc.let_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_act_fnu, True)
        bc.mark("re_cl_2")
        bc.jump_if_not("re_cl_3")
        bc.op(0x96)
        c_rg20 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2); bc.end_context(c_rg20)
        bc.op(0x25).op(0x16)
        bc.op(0x0F)
        c_rg21 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2); bc.end_context(c_rg21)
        bc.op(0x25)
        bc.let_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_act_fnu, True)
        bc.mark("re_cl_3")
        bc.jump_if_not("re_srv")
        bc.op(0x96)
        c_rg30 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs3)
        bc.inst_var(prop_pri_gs3); bc.end_context(c_rg30)
        bc.op(0x25).op(0x16)
        bc.op(0x0F)
        c_rg31 = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs3)
        bc.inst_var(prop_pri_gs3); bc.end_context(c_rg31)
        bc.op(0x25)
        bc.let_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_act_fnu, True)
        bc.mark("re_srv")
        bc.jump_if_not("re_it_next")
        bc.op(0x2D).local_var(L["bPay"])
        bc.jump_if_not("re_it_next")
        bc.op(0x77)
        c_p = bc.begin_context(lambda b: b.local_var(L["AI"]), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_p)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("re_it_next")
        bc.op(0x97)
        c_hp = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["AI"]), prop_ctrl_pawn)
            ),
            prop_pawn_hp,
        )
        bc.inst_var(prop_pawn_hp); bc.end_context(c_hp)
        bc.op(0x25).op(0x16)
        bc.op(0xB8)
        c_sc = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_sc)
        bc.raw(bytes([0x38, 0x3F])).inst_var(prop_h_psurv).op(0x16)
        # Also credit Wave Income (Score_GameSpecific2) & Total Cash Earned (Score_GameSpecific3)
        bc.op(0x0F)
        c_g2w = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2); bc.end_context(c_g2w)
        bc.op(0x92)
        c_g2r = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2); bc.end_context(c_g2r)
        bc.inst_var(prop_h_psurv).op(0x16)
        bc.op(0x0F)
        c_g3w = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs3)
        bc.inst_var(prop_pri_gs3); bc.end_context(c_g3w)
        bc.op(0x92)
        c_g3r = bc.begin_context(lambda b: b.local_var(L["PRI"]), prop_pri_gs3)
        bc.inst_var(prop_pri_gs3); bc.end_context(c_g3r)
        bc.inst_var(prop_h_psurv).op(0x16)
        bc.let_bool_ctx(lambda b: b.local_var(L["PRI"]), prop_act_fnu, True)
        # Sync Team0.Score ONLY (NOT GTeam0.TotalScore — RoundOver.BeginState() calls AwardEORTeamScore()
        # AFTER RoundEnded(), which automatically adds Team0.Score + SurvivalBonus into TotalScore once!)
        bc.jump_if_not("re_it_next")
        bc.op(0x77).local_var(L["Team0"]).op(0x2A).op(0x16)
        bc.op(0xB8)
        c_tsb = bc.begin_context(lambda b: b.local_var(L["Team0"]), prop_ti_score)
        bc.inst_var(prop_ti_score); bc.end_context(c_tsb)
        bc.raw(bytes([0x38, 0x3F])).inst_var(prop_h_psurv).op(0x16)
        bc.let_bool_ctx(lambda b: b.local_var(L["Team0"]), prop_act_fnu, True)
        bc.mark("re_it_next")
        bc.op(0x31)
        bc.mark("re_it_pop")
        bc.op(0x30)
        bc.end_context(c_it)

    reg_f17(
        "RoundEnded", fn_h_rended, 0x00020002, build_round_ended,
        [("Team0", "obj", cls_teaminfo, 0), ("GTeam0", "obj", cls_gteaminfo, 0), ("AI", "obj", cls_ai_tdm, 0), ("PRI", "obj", cls_pri, 0), ("bPay", "bool", None, 0)],
    )

    # 17. NotifyKilled(Controller Killer, Controller Killed, Pawn KilledPawn, class<DamageType> DamageType)
    #     Locks General RAAM's CurrentBoss entry (MinWave=MaxWave=99) on death so NO 2nd RAAM can ever spawn
    #     in the same wave! (Boss/Elite scoring is now 100% native via GearPRI.ScaleScoringValues in HordeInteractTick!)
    def build_notify_killed(bc, L):
        bc.final_call(fn_mp_nkilled).local_var(L["Killer"]).local_var(L["Killed"]).local_var(L["KilledPawn"]).local_var(L["DamageType"]).op(0x16)
        bc.jump_if_not("kl_ret")
        bc.op(0x77).local_var(L["KilledPawn"]).op(0x2A).op(0x16)
        bc.jump_if_not("kl_chk_ot")
        bc.op(0xFE)
        c_kn = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_obj_cls), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["KilledPawn"]), prop_obj_cls)
            ),
            prop_obj_nm,
        )
        bc.inst_var(prop_obj_nm); bc.end_context(c_kn)
        bc.name_const("GearPawn_LocustGeneralRaam").op(0x16)
        bc.jump("kl_lock_cur")

        bc.mark("kl_chk_ot")
        bc.jump_if_not("kl_chk_qm")
        bc.op(0xFE)
        c_kno = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_obj_cls), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["KilledPawn"]), prop_obj_cls)
            ),
            prop_obj_nm,
        )
        bc.inst_var(prop_obj_nm); bc.end_context(c_kno)
        bc.name_const("GearPawn_SavageTheronBlackMP").op(0x16)
        bc.jump("kl_lock_cur")

        bc.mark("kl_chk_qm")
        bc.jump_if_not("kl_chk_gh")
        bc.op(0xFE)
        c_knq = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_obj_cls), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["KilledPawn"]), prop_obj_cls)
            ),
            prop_obj_nm,
        )
        bc.inst_var(prop_obj_nm); bc.end_context(c_knq)
        bc.name_const("GearPawn_LocustMyrrahMP").op(0x16)
        bc.jump("kl_lock_cur")

        bc.mark("kl_chk_gh")
        bc.jump_if_not("kl_ret")
        bc.op(0xFE)
        c_kng = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_obj_cls), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["KilledPawn"]), prop_obj_cls)
            ),
            prop_obj_nm,
        )
        bc.inst_var(prop_obj_nm); bc.end_context(c_kng)
        bc.name_const("GearPawn_LocustHunterGoldMP").op(0x16)

        # Lock CurrentBoss (EnemyType 185 RAAM, 196 Golden Hunter, 202 Onyx Savage Theron, or 203 Queen Myrrah)!
        bc.mark("kl_lock_cur")
        bc.op(0x0F).local_var(L["List"]).op(0x35).ref(prop_esel_list).ref(st_esel).raw(b"\x00\x00").inst_var(prop_h_curboss)
        bc.op(0x0F).local_var(L["K"]).op(0x35).ref(prop_esel_idx).ref(st_esel).raw(b"\x00\x00").inst_var(prop_h_curboss)
        bc.jump_if_not("kl_ret")
        bc.op(0x77).local_var(L["List"]).op(0x2A).op(0x16)
        bc.jump_if_not("kl_ret")
        bc.op(0x99).local_var(L["K"]).op(0x25).op(0x16)
        bc.jump_if_not("kl_ret")
        bc.op(0x96).local_var(L["K"]).op(0x36)
        c_kll = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_kll)
        bc.op(0x16)
        bc.jump_if_not("kl_chk_196")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_klt = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_klt)
        bc.intconstbyte(185).op(0x16)
        bc.jump("kl_do_lock")
        bc.mark("kl_chk_196")
        bc.jump_if_not("kl_chk_202")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_kltg = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_kltg)
        bc.intconstbyte(196).op(0x16)
        bc.jump("kl_do_lock")
        bc.mark("kl_chk_202")
        bc.jump_if_not("kl_chk_203")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_klt2 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_klt2)
        bc.intconstbyte(202).op(0x16)
        bc.jump("kl_do_lock")
        bc.mark("kl_chk_203")
        bc.jump_if_not("kl_ret")
        bc.op(0x9A).raw(bytes([0x38, 0x3A]))
        bc.op(0x35).ref(prop_esi_type).ref(st_esi).raw(b"\x00\x00")
        bc.op(0x10).local_var(L["K"])
        c_klt3 = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_klt3)
        bc.intconstbyte(203).op(0x16)
        bc.mark("kl_do_lock")
        bc.op(0x0F).op(0x35).ref(prop_esi_minw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["K"])
        c_kmn = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_kmn)
        bc.intconstbyte(99)
        bc.op(0x0F).op(0x35).ref(prop_esi_maxw).ref(st_esi).raw(b"\x00\x01").op(0x10).local_var(L["K"])
        c_kmx = bc.begin_context(lambda b: b.local_var(L["List"]), prop_el_list)
        bc.inst_var(prop_el_list); bc.end_context(c_kmx)
        bc.intconstbyte(99)
        bc.mark("kl_ret")

    reg_f17(
        "NotifyKilled", fn_mp_nkilled, 0x00020002, build_notify_killed,
        [
            ("Killer",     "obj", cls_ctrl,    0x80),
            ("Killed",     "obj", cls_ctrl,    0x80),
            ("KilledPawn", "obj", cls_pawn,    0x80),
            ("DamageType", "cls", cls_dmgtype, 0x80),
            ("K",          "int", None,        0),
            ("List",       "obj", cls_elist,   0),
        ],
    )

    # Shared helper: sync client-side GearGameHorde_Base/GearGameHorde defaults from replicated mode M (10..14)!
    # Fixes Horde Frenzy client showing WAVE 24 (2*10+4), $4500 buy-back, AND missing Victory Fanfare crest (IsFinalWave=False)!
    def emit_sync_client_defaults(bc, L, grih_fn, m_var, pfx):
        def _emit_set_def(cls_r, prop_r, val_fn):
            bc.op(0x0F)
            cc = bc.begin_class_context(cls_r, prop_r)
            bc.op(0x02).ref(prop_r); bc.end_context(cc)
            val_fn(bc)

        def _emit_mode_cfg(tag, maxw, swapf, ewlen, rcost, bint, depdur):
            # Sync class'GearGameHorde_Base'.default + Exp 17 default + GRIH.InvasionNumTotalWaves
            bc.jump_if_not(f"{pfx}_{tag}_s")
            bc.op(0x9B)
            cc_chk = bc.begin_class_context(cls_horde_b, prop_h_maxwaves)
            bc.op(0x02).ref(prop_h_maxwaves); bc.end_context(cc_chk)
            bc.intconstbyte(maxw).op(0x16)
            for cr in (cls_horde_b, 17):
                _emit_set_def(cr, prop_h_maxwaves, lambda b, _v=maxw: b.intconstbyte(_v))
                _emit_set_def(cr, prop_h_swapfreq, lambda b, _v=swapf: b.intconstbyte(_v))
                _emit_set_def(cr, prop_h_respcost, lambda b, _v=rcost: b.intconst(_v))
                _emit_set_def(cr, prop_h_bonusint, lambda b, _v=bint: b.intconstbyte(_v) if _v < 256 else b.intconst(_v))
                _emit_set_def(cr, prop_h_depdur,   lambda b, _v=depdur: b.fltconst(_v))
            bc.mark(f"{pfx}_{tag}_s")
            bc.jump_if_not(f"{pfx}_{tag}_w")
            bc.op(0x9B).op(0x36)
            cc_ew0 = bc.begin_class_context(cls_horde_b, prop_h_extwaves)
            bc.op(0x02).ref(prop_h_extwaves); bc.end_context(cc_ew0)
            bc.intconstbyte(ewlen).op(0x16)
            bc.op(0x0F).op(0x36)
            cc_ew1 = bc.begin_class_context(cls_horde_b, prop_h_extwaves)
            bc.op(0x02).ref(prop_h_extwaves); bc.end_context(cc_ew1)
            bc.intconstbyte(ewlen)
            bc.mark(f"{pfx}_{tag}_w")
            bc.jump_if_not(f"{pfx}_done")
            bc.op(0x9B)
            c_tw0 = bc.begin_context(grih_fn, prop_gri_totw)
            bc.inst_var(prop_gri_totw); bc.end_context(c_tw0)
            bc.intconstbyte(maxw).op(0x16)
            bc.op(0x0F)
            c_tw1 = bc.begin_context(grih_fn, prop_gri_totw)
            bc.inst_var(prop_gri_totw); bc.end_context(c_tw1)
            bc.intconstbyte(maxw)
            bc.jump(f"{pfx}_done")

        # Always guarantee client-side bAlwaysAllowAwards = True on BOTH GearGameHorde_Base & GearGameHorde defaults!
        for cr_ba in (cls_horde_b, 17):
            bc.op(0x14)
            cc_ba = bc.begin_class_context(cr_ba, prop_gg_baa)
            bc.op(0x02).ref(prop_gg_baa); bc.end_context(cc_ba)
            bc.op(0x27)

        bc.jump_if_not(f"{pfx}_c10")
        bc.op(0x9A).local_var(L[m_var]).intconstbyte(11).op(0x16)  # Horde Frenzy (12 waves = 3x4)!
        _emit_mode_cfg("m11", 4, 4, 2, 1000, 3, 25.0)

        bc.mark(f"{pfx}_c10")
        bc.jump_if_not(f"{pfx}_c12")
        bc.op(0x9A).local_var(L[m_var]).intconstbyte(10).op(0x16)  # Horde 2.5 (50 waves = 5x10)
        _emit_mode_cfg("m10", 10, 10, 4, 1000, 3, 30.0)

        bc.mark(f"{pfx}_c12")
        bc.jump_if_not(f"{pfx}_c13")
        bc.op(0x9A).local_var(L[m_var]).intconstbyte(12).op(0x16)  # Classic Horde
        _emit_mode_cfg("m12", 10, 10, 4, 999999, 999, 0.0)

        bc.mark(f"{pfx}_c13")
        bc.jump_if_not(f"{pfx}_c14")
        bc.op(0x9A).local_var(L[m_var]).intconstbyte(13).op(0x16)  # Standard Horde
        _emit_mode_cfg("m13", 10, 10, 4, 1500, 4, 30.0)

        bc.mark(f"{pfx}_c14")
        bc.jump_if_not(f"{pfx}_done")
        bc.op(0x9A).local_var(L[m_var]).intconstbyte(14).op(0x16)  # Dev Mode (50 waves, 20s deploy)
        _emit_mode_cfg("m14", 10, 10, 4, 1000, 3, 20.0)

        bc.mark(f"{pfx}_done")

    # =========================================================================
    # EXP 36: GearHUDInvasion (Classic No-Cash + No-Boss Banner, Instant Countdown
    #         Skip UI, Home Base Bot Buy-Back Prompt, Wave 5 Mini-Boss Explanation!)
    # =========================================================================

    # 36.1 DrawCash(float BackgroundX, float BackgroundY, float BackGroundWidth, byte OverallAlpha)
    def build_hud_drawcash(bc, L):
        bc.op(0x0F).local_var(L["GRIH"]).dyn_cast(cls_gri_h).inst_var(prop_hmp_gri)
        bc.jump_if_not("dc_super")
        bc.op(0x77).local_var(L["GRIH"]).op(0x2A).op(0x16)
        bc.jump_if_not("dc_super")
        bc.op(0x9A)
        c_m = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m)
        bc.intconstbyte(12).op(0x16)
        bc.jump("dc_ret")  # Classic Horde (12): completely hide $ Cash HUD!
        bc.mark("dc_super")
        bc.final_call(fn_hi_drawcash).local_var(L["BackgroundX"]).local_var(L["BackgroundY"]).local_var(L["BackGroundWidth"]).local_var(L["OverallAlpha"]).op(0x16)
        bc.mark("dc_ret")

    reg_fn(
        36, "DrawCash", fn_hi_drawcash, 0x00020002, build_hud_drawcash,
        [
            ("BackgroundX",     "flt",  None,      0x80),
            ("BackgroundY",     "flt",  None,      0x80),
            ("BackGroundWidth", "flt",  None,      0x80),
            ("OverallAlpha",    "byte", None,      0x80),
            ("GRIH",            "obj",  cls_gri_h, 0),
        ],
    )

    # 36.2 DrawHUD()
    def build_hud_drawhud(bc, L):
        bc.op(0x0F).local_var(L["GRIH"]).dyn_cast(cls_gri_h).inst_var(prop_hmp_gri)

        # Sync client-side mode defaults (MaxWaves/ExtendedWaveList/InvasionNumTotalWaves/bAlwaysAllowAwards) from CPControlTeam!
        bc.jump_if_not("hd_chk_cd")
        bc.op(0x77).local_var(L["GRIH"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["M"])
        c_hm0 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_hm0)
        bc.mark("hd_mnorm")
        bc.jump_if_not("hd_msync")
        bc.op(0x99).local_var(L["M"]).intconstbyte(20).op(0x16)
        bc.op(0x0F).local_var(L["M"]).op(0x93).local_var(L["M"]).intconstbyte(10).op(0x16)
        bc.jump("hd_mnorm")
        bc.mark("hd_msync")
        emit_sync_client_defaults(bc, L, lambda b: b.local_var(L["GRIH"]), "M", "hds")

        # Before Super.DrawHUD(): Classic Horde removes "BOSS WAVE:" banner & zeroes client ammo costs!
        bc.jump_if_not("hd_chk_cd")
        bc.op(0x77).local_var(L["GRIH"]).op(0x2A).op(0x16)
        bc.jump_if_not("hd_chk_cd")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(12).op(0x16)
        bc.op(0x0F).inst_var(prop_hi_bmsg).inst_var(prop_hi_wmsg)
        bc.op(0x0F).inst_var(prop_hi_mbmsg).inst_var(prop_hi_wmsg)
        # One-shot client-side AmmoCase & WeaponPickupFactory free zeroing for remote co-op clients (guarded by PoisonOpenDelayTime > -50.0)
        bc.jump_if_not("hd_chk_cd")
        bc.op(0xB1).inst_var(prop_hi_pdelay).fltconst(-50.0).op(0x16)
        bc.op(0x0F).inst_var(prop_hi_pdelay).fltconst(-99.0)
        bc.op(0x2F).raw(bytes([0x61, 0x30])).obj_const(cls_wpf).local_var(L["WPF"]).op(0x4A).op(0x16)
        bc.u16_placeholder("hd_wpf_pop")
        bc.let_bool_ctx(lambda b: b.local_var(L["WPF"]), prop_wpf_exempt, True)
        bc.jump_if_not("hd_wpf_next")
        bc.op(0x77)
        c_hwc0 = bc.begin_context(lambda b: b.local_var(L["WPF"]), prop_wpf_wcls)
        bc.inst_var(prop_wpf_wcls); bc.end_context(c_hwc0)
        bc.op(0x2A).op(0x16)
        bc.op(0x0F).op(0x12)
        c_hwc1 = bc.begin_context(lambda b: b.local_var(L["WPF"]), prop_wpf_wcls)
        bc.inst_var(prop_wpf_wcls); bc.end_context(c_hwc1)
        wskip_hwc = len(bc.buf)
        bc.raw(b"\x00\x00").ref(prop_gw_hcost).op(0x00)
        after_hwc = bc.mem
        bc.op(0x02).ref(prop_gw_hcost)
        struct.pack_into(">H", bc.buf, wskip_hwc, bc.mem - after_hwc)
        bc.op(0x25)
        bc.mark("hd_wpf_next")
        bc.op(0x31)
        bc.mark("hd_wpf_pop")
        bc.op(0x30)
        bc.op(0x2F).raw(bytes([0x61, 0x30])).obj_const(cls_ammocase).local_var(L["AC"]).op(0x4A).op(0x16)
        bc.u16_placeholder("hd_ac_pop")
        bc.op(0x0F).local_var(L["J"]).op(0x25)
        bc.mark("hd_ac_jloop")
        bc.jump_if_not("hd_ac_next")
        bc.op(0x96).local_var(L["J"]).op(0x36)
        c_acl = bc.begin_context(lambda b: b.local_var(L["AC"]), prop_ac_amts)
        bc.inst_var(prop_ac_amts); bc.end_context(c_acl)
        bc.op(0x16)
        bc.op(0x0F).op(0x35).ref(prop_ami_cost).ref(st_ami).raw(b"\x00\x01")
        bc.op(0x10).local_var(L["J"])
        c_acm = bc.begin_context(lambda b: b.local_var(L["AC"]), prop_ac_amts)
        bc.inst_var(prop_ac_amts); bc.end_context(c_acm)
        bc.op(0x25)
        bc.op(0x0F).local_var(L["J"]).op(0x92).local_var(L["J"]).op(0x26).op(0x16)
        bc.jump("hd_ac_jloop")
        bc.mark("hd_ac_next")
        bc.op(0x31)
        bc.mark("hd_ac_pop")
        bc.op(0x30)

        # If server cleared 30s countdown early via Skip Vote, clear HUD countdown & close Fortification Builder immediately!
        bc.mark("hd_chk_cd")
        bc.jump_if_not("hd_super")
        bc.op(0x77).local_var(L["GRIH"]).op(0x2A).op(0x16)
        bc.jump_if_not("hd_super")
        bc.op(0x9A)
        c_pct0 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_pct)
        bc.inst_var(prop_grimp_pct); bc.end_context(c_pct0)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("hd_super")
        bc.op(0x81)
        bc.read_bool_ctx(lambda b: b.local_var(L["GRIH"]), prop_gri_canfort)
        bc.op(0x16)
        bc.jump_if_not("hd_chk_bs")
        bc.op(0xB1).inst_var(prop_hb_cdend)
        c_wt0 = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_wt0)
        bc.op(0x16)
        bc.op(0x0F).inst_var(prop_hb_cdend).fltconst(0.0)
        bc.op(0x0F).inst_var(prop_hb_cdstop).fltconst(0.0)
        bc.mark("hd_chk_bs")
        bc.let_bool_inst(prop_hi_wantsb, False)
        bc.jump_if_not("hd_super")
        bc.op(0x77).inst_var(prop_hi_bscene).op(0x2A).op(0x16)
        bc.final_call(fn_hi_closebs).op(0x27).op(0x16)

        bc.mark("hd_super")
        bc.final_call(fn_hi_drawhud).op(0x16)

        # Guard Canvas, GRIH, PlayerOwner, no EndOfRound overlay open, AND game not paused!
        bc.jump_if_not("hd_ret")
        bc.op(0x77).inst_var(prop_hud_canvas).op(0x2A).op(0x16)
        bc.jump_if_not("hd_ret")
        bc.op(0x77).local_var(L["GRIH"]).op(0x2A).op(0x16)
        bc.jump_if_not("hd_ret")
        bc.op(0x77).inst_var(prop_hud_owner).op(0x2A).op(0x16)
        bc.jump_if_not("hd_ret")
        bc.op(0x72).inst_var(prop_hb_eorinst).op(0x2A).op(0x16)
        bc.jump_if_not("hd_ret")
        bc.op(0x72)
        c_ps = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_pauser)
        bc.inst_var(prop_wi_pauser); bc.end_context(c_ps)
        bc.op(0x2A).op(0x16)

        # Helper to draw centered shadowed text (Txt at Y = ClipY * y_frac, RGB, scale)
        def emit_draw_centered(y_frac, r, g, b_col, scale):
            # Canvas.Font = class'Engine'.static.GetAdditionalFont(0);
            bc.op(0x0F)
            c_fn = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), prop_cnv_font)
            bc.inst_var(prop_cnv_font); bc.end_context(c_fn)
            cc_f = bc.begin_class_context(cls_engine, ret_eng_font)
            bc.final_call(fn_eng_font).op(0x25).op(0x16); bc.end_context(cc_f)

            # Canvas.TextSize(Txt, XL, YL);
            c_ts = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_cnv_txtsize).local_var(L["Txt"]).local_var(L["XL"]).local_var(L["YL"]).op(0x16)
            bc.end_context(c_ts)

            # DX = (Canvas.ClipX - XL * scale) * 0.5; DY = Canvas.ClipY * y_frac;
            bc.op(0x0F).local_var(L["DX"]).op(0xAB).op(0xAF)
            c_cx = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), prop_cnv_clipx)
            bc.inst_var(prop_cnv_clipx); bc.end_context(c_cx)
            bc.op(0xAB).local_var(L["XL"]).fltconst(scale).op(0x16).op(0x16).fltconst(0.5).op(0x16)

            bc.op(0x0F).local_var(L["DY"]).op(0xAB)
            c_cy = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), prop_cnv_clipy)
            bc.inst_var(prop_cnv_clipy); bc.end_context(c_cy)
            bc.fltconst(y_frac).op(0x16)

            # Black drop shadow (+2, +2)
            c_p0 = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_cnv_setpos).op(0xAE).local_var(L["DX"]).fltconst(2.0).op(0x16).op(0xAE).local_var(L["DY"]).fltconst(2.0).op(0x16).op(0x4A).op(0x16)
            bc.end_context(c_p0)
            c_c0 = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_cnv_color).byteconst(0).byteconst(0).byteconst(0).byteconst(220).op(0x16)
            bc.end_context(c_c0)
            c_d0 = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_cnv_drawtxt).local_var(L["Txt"]).op(0x28).fltconst(scale).fltconst(scale).op(0x4A).op(0x16)
            bc.end_context(c_d0)

            # Foreground crisp color
            c_p1 = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_cnv_setpos).local_var(L["DX"]).local_var(L["DY"]).op(0x4A).op(0x16)
            bc.end_context(c_p1)
            c_c1 = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_cnv_color).byteconst(r).byteconst(g).byteconst(b_col).byteconst(255).op(0x16)
            bc.end_context(c_c1)
            c_d1 = bc.begin_context(lambda b: b.inst_var(prop_hud_canvas), 0)
            bc.final_call(fn_cnv_drawtxt).local_var(L["Txt"]).op(0x28).fltconst(scale).fltconst(scale).op(0x4A).op(0x16)
            bc.end_context(c_d1)

        # Local controller L3 / C input detector (works identically on HOST & REMOTE CLIENT, Controller & KB/M!)
        bc.let_bool_local(L["bVote"], False)
        bc.op(0x0F).local_var(L["GPC"]).dyn_cast(cls_gpc).inst_var(prop_hud_owner)
        bc.op(0x0F).local_var(L["PCMP"]).dyn_cast(cls_pc_mp).inst_var(prop_hud_owner)
        bc.jump_if_not("hd_v_end")
        bc.op(0x77).local_var(L["GPC"]).op(0x2A).op(0x16)
        bc.jump_if_not("hd_v_end")
        bc.op(0x77)
        c_vin = bc.begin_context(lambda b: b.local_var(L["GPC"]), prop_pc_input)
        bc.inst_var(prop_pc_input); bc.end_context(c_vin)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("hd_v_f")
        c_vbt = bc.begin_context(lambda b: b.local_var(L["GPC"]), ret_gpc_btn)
        bc.final_call(fn_gpc_btn).byteconst(14).op(0x27).op(0x16); bc.end_context(c_vbt)
        bc.let_bool_local(L["bVote"], True)
        bc.jump("hd_v_end")
        bc.mark("hd_v_f")
        bc.jump_if_not("hd_v_end")
        c_vbf = bc.begin_context(lambda b: b.local_var(L["GPC"]), ret_gpc_btn)
        bc.final_call(fn_gpc_btn).byteconst(14).op(0x28).op(0x16); bc.end_context(c_vbf)
        bc.let_bool_local(L["bVote"], True)
        bc.mark("hd_v_end")

        # ---- PROMPT 1: SKIP 30s COUNTDOWN VOTE (GRIH.CPControlPct >= 100) ----
        bc.op(0x0F).local_var(L["V"])
        c_pv = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_pct)
        bc.inst_var(prop_grimp_pct); bc.end_context(c_pv)
        bc.jump_if_not("hd_p2")
        bc.op(0x99).local_var(L["V"]).intconstbyte(100).op(0x16)
        # If local player pressed L3 / C during countdown, send zero-side-effect reliable ServerSetConsecutiveMatchesPlayed(VoteCode)!
        bc.jump_if_not("hd_p1_draw")
        bc.op(0x2D).local_var(L["bVote"])
        bc.jump_if_not("hd_p1_draw")
        bc.op(0x77).local_var(L["PCMP"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["VoteCode"]).op(0x92).op(0x92).intconst(770000).op(0x90)
        c_p1ec = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_p1ec)
        bc.intconstbyte(100).op(0x16).op(0x16)
        c_p1wi = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_p1wi)
        bc.op(0x16)
        bc.jump_if_not("hd_p1_draw")
        bc.op(0x9B)
        c_p1hc = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_p1hc)
        bc.local_var(L["VoteCode"]).op(0x16)
        bc.op(0x0F)
        c_p1hw = bc.begin_context(lambda b: b.local_var(L["PCMP"]), prop_pcmp_cmp)
        bc.inst_var(prop_pcmp_cmp); bc.end_context(c_p1hw)
        bc.local_var(L["VoteCode"])
        c_p1rpc = bc.begin_context(lambda b: b.local_var(L["PCMP"]), 0)
        bc.final_call(fn_pcmp_sscmp).local_var(L["VoteCode"]).op(0x16); bc.end_context(c_p1rpc)

        bc.mark("hd_p1_draw")
        # V = V - 100; Ready = V / 10; Cnt = V - Ready * 10
        bc.op(0x0F).local_var(L["V"]).op(0x93).local_var(L["V"]).intconstbyte(100).op(0x16)
        bc.op(0x0F).local_var(L["Ready"]).op(0x91).local_var(L["V"]).intconstbyte(10).op(0x16)
        bc.op(0x0F).local_var(L["Cnt"]).op(0x93).local_var(L["V"]).op(0x90).local_var(L["Ready"]).intconstbyte(10).op(0x16).op(0x16)
        # Txt = "[L3 / C] SKIP COUNTDOWN (" $ Ready $ "/" $ Cnt $ ")" at top-center Y=0.16 (zero overlap!)
        bc.op(0x0F).local_var(L["Txt"]).op(0x70).op(0x70).op(0x70).op(0x70).strconst("[L3 / C] SKIP COUNTDOWN (").raw(bytes([0x38, 0x53])).local_var(L["Ready"]).op(0x16).strconst("/").op(0x16).raw(bytes([0x38, 0x53])).local_var(L["Cnt"]).op(0x16).strconst(")").op(0x16)
        emit_draw_centered(0.16, 255, 220, 90, 1.00)

        # ---- PROMPT 2: BUY BACK DEAD BOT AT HOME BASE FLAG ----
        bc.mark("hd_p2")
        bc.jump_if_not("hd_p3")
        bc.op(0x96).local_var(L["V"]).intconstbyte(100).op(0x16)
        bc.jump_if_not("hd_p3")
        bc.op(0x9B)
        c_m2 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m2)
        bc.intconstbyte(12).op(0x16)
        # Hide prompt instantly once wave/match finishes (prevents post-wave waste!)
        bc.jump_if_not("hd_p3")
        bc.op(0x72)
        c_hgw = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_winner)
        bc.inst_var(prop_gri_winner); bc.end_context(c_hgw)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("hd_p3")
        bc.op(0x81)
        bc.read_bool_ctx(lambda b: b.local_var(L["GRIH"]), prop_gri_bover)
        bc.op(0x16)
        # Player must be alive
        bc.jump_if_not("hd_p3")
        bc.op(0x77)
        c_op = bc.begin_context(lambda b: b.inst_var(prop_hud_owner), prop_ctrl_pawn)
        bc.inst_var(prop_ctrl_pawn); bc.end_context(c_op)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("hd_p3")
        bc.op(0x97)
        c_oh = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.inst_var(prop_hud_owner), prop_ctrl_pawn)
            ),
            prop_pawn_hp,
        )
        bc.inst_var(prop_pawn_hp); bc.end_context(c_oh)
        bc.op(0x25).op(0x16)

        # Check if standing within 280 uu of any Base Flag in GRIH.FortificationFlags
        bc.let_bool_local(L["bNear"], False)
        bc.op(0x0F).local_var(L["K"]).op(0x25)
        bc.mark("hd_floop")
        bc.jump_if_not("hd_chk_near")
        bc.op(0x96).local_var(L["K"]).op(0x36)
        c_hfl = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_flags)
        bc.inst_var(prop_gri_flags); bc.end_context(c_hfl)
        bc.op(0x16)
        bc.op(0x0F).local_var(L["Flag"]).op(0x10).local_var(L["K"])
        c_hfe = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_flags)
        bc.inst_var(prop_gri_flags); bc.end_context(c_hfe)
        bc.jump_if_not("hd_fnext")
        bc.op(0x77).local_var(L["Flag"]).op(0x2A).op(0x16)
        bc.jump_if_not("hd_fnext")
        bc.op(0xB2).op(0xE1).op(0xD8)
        c_oloc = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pawn), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.inst_var(prop_hud_owner), prop_ctrl_pawn)
            ),
            prop_actor_loc,
        )
        bc.inst_var(prop_actor_loc); bc.end_context(c_oloc)
        c_floc = bc.begin_context(lambda b: b.local_var(L["Flag"]), prop_actor_loc)
        bc.inst_var(prop_actor_loc); bc.end_context(c_floc)
        bc.op(0x16).op(0x16).fltconst(280.0).op(0x16)
        bc.let_bool_local(L["bNear"], True)
        bc.jump("hd_chk_near")
        bc.mark("hd_fnext")
        bc.op(0x0F).local_var(L["K"]).op(0x92).local_var(L["K"]).op(0x26).op(0x16)
        bc.jump("hd_floop")

        bc.mark("hd_chk_near")
        bc.jump_if_not("hd_p3")
        bc.op(0x2D).local_var(L["bNear"])

        # Count ALL dead Team 0 non-Spectator non-Fortification teammates (BOTH humans & bots!)
        # Note: Do NOT check PRI.bBot or PRI.Owner (remote clients have Owner==None for other human players!).
        bc.op(0x0F).local_var(L["Cnt"]).op(0x25)
        bc.op(0x0F).local_var(L["I"]).op(0x25)
        bc.mark("hd_ploop")
        bc.jump_if_not("hd_bb_show")
        bc.op(0x96).local_var(L["I"]).op(0x36)
        c_pal = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_pris)
        bc.inst_var(prop_gri_pris); bc.end_context(c_pal)
        bc.op(0x16)
        bc.op(0x0F).local_var(L["P"]).dyn_cast(cls_pri).op(0x10).local_var(L["I"])
        c_pae = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_pris)
        bc.inst_var(prop_gri_pris); bc.end_context(c_pae)
        bc.jump_if_not("hd_pnext")
        bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)
        bc.jump_if_not("hd_pnext")
        bc.op(0x77).local_var(L["P"])
        c_opn = bc.begin_context(lambda b: b.inst_var(prop_hud_owner), prop_ctrl_pri)
        bc.inst_var(prop_ctrl_pri); bc.end_context(c_opn)
        bc.op(0x16)
        bc.jump_if_not("hd_pnext")
        bc.read_bool_ctx(lambda b: b.local_var(L["P"]), prop_pri_dead)
        bc.jump_if_not("hd_pnext")
        bc.op(0x81)
        bc.read_bool_ctx(lambda b: b.local_var(L["P"]), prop_pri_spec)
        bc.op(0x16)
        bc.jump_if_not("hd_pnext")
        bc.op(0x77)
        c_ptm = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_team)
        bc.inst_var(prop_pri_team); bc.end_context(c_ptm)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("hd_pnext")
        bc.op(0x9A)
        c_pti = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_pri_team), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["P"]), prop_pri_team)
            ),
            prop_ti_index,
        )
        bc.inst_var(prop_ti_index); bc.end_context(c_pti)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("hd_pnext")
        bc.op(0xFF)
        c_psq = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_squad)
        bc.inst_var(prop_pri_squad); bc.end_context(c_psq)
        bc.name_const("Fortification").op(0x16)
        bc.op(0x0F).local_var(L["Cnt"]).op(0x92).local_var(L["Cnt"]).op(0x26).op(0x16)
        bc.mark("hd_pnext")
        bc.op(0x0F).local_var(L["I"]).op(0x92).local_var(L["I"]).op(0x26).op(0x16)
        bc.jump("hd_ploop")

        bc.mark("hd_bb_show")
        bc.jump_if_not("hd_p3")
        bc.op(0x97).local_var(L["Cnt"]).op(0x25).op(0x16)

        # Found Cnt > 0 dead bot(s)! Compute Cost = class'GearGameHorde_Base'.static.GetRespawnCost(WaveN)
        # WaveN = GRIH.ExtendedRestartCount * GRIH.InvasionNumTotalWaves + GRIH.InvasionCurrentWaveIndex (1-based!)
        bc.op(0x0F).local_var(L["WaveN"]).op(0x92).op(0x90)
        c_ec2 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_ec2)
        c_tw2 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_totw)
        bc.inst_var(prop_gri_totw); bc.end_context(c_tw2)
        bc.op(0x16)
        c_wi2 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_wi2)
        bc.op(0x16)

        bc.op(0x0F).local_var(L["Cost"])
        cc_rc = bc.begin_class_context(cls_horde_b, ret_h_rcst)
        bc.final_call(fn_h_respcst).local_var(L["WaveN"]).op(0x16); bc.end_context(cc_rc)

        def emit_append_down_count(lbl_skip):
            bc.jump_if_not(lbl_skip)
            bc.op(0x97).local_var(L["Cnt"]).op(0x26).op(0x16)
            bc.op(0x0F).local_var(L["Txt"]).op(0x70).op(0x70).op(0x70).local_var(L["Txt"]).strconst(" [").op(0x16).raw(bytes([0x38, 0x53])).local_var(L["Cnt"]).op(0x16).strconst(" DOWN]").op(0x16)
            bc.mark(lbl_skip)

        # Check affordable: PlayerOwner.PlayerReplicationInfo.Score >= float(Cost)
        bc.jump_if_not("hd_bb_red")
        bc.op(0xB3)
        c_osc = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_ctrl_pri), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.inst_var(prop_hud_owner), prop_ctrl_pri)
            ),
            prop_pri_score,
        )
        bc.inst_var(prop_pri_score); bc.end_context(c_osc)
        bc.raw(bytes([0x38, 0x3F])).local_var(L["Cost"]).op(0x16)

        # Affordable (Gold): "[L3 / C] BUY BACK SQUAD MATE ($Cost)" [+ " [X DOWN]" if >1] at Y=0.70!
        # Send zero-side-effect reliable ServerSetConsecutiveMatchesPlayed(880000) when L3 / C pressed!
        bc.jump_if_not("hd_bb_draw_a")
        bc.op(0x2D).local_var(L["bVote"])
        bc.jump_if_not("hd_bb_draw_a")
        bc.op(0x77).local_var(L["PCMP"]).op(0x2A).op(0x16)
        bc.jump_if_not("hd_bb_draw_a")
        bc.op(0xB3).op(0xAF)
        c_bwt = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_bwt)
        c_bhr = bc.begin_context(lambda b: b.local_var(L["GPC"]), prop_gpc_horn)
        bc.inst_var(prop_gpc_horn); bc.end_context(c_bhr)
        bc.op(0x16).fltconst(2.5).op(0x16)
        bc.op(0x0F)
        c_bhrw = bc.begin_context(lambda b: b.local_var(L["GPC"]), prop_gpc_horn)
        bc.inst_var(prop_gpc_horn); bc.end_context(c_bhrw)
        c_bwtw = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_time)
        bc.inst_var(prop_wi_time); bc.end_context(c_bwtw)
        c_bbrpc = bc.begin_context(lambda b: b.local_var(L["PCMP"]), 0)
        bc.final_call(fn_pcmp_sscmp).intconst(880000).op(0x16); bc.end_context(c_bbrpc)

        bc.mark("hd_bb_draw_a")
        bc.op(0x0F).local_var(L["Txt"]).op(0x70).op(0x70).strconst("[L3 / C] BUY BACK SQUAD MATE ($").raw(bytes([0x38, 0x53])).local_var(L["Cost"]).op(0x16).strconst(")").op(0x16)
        emit_append_down_count("hd_bb_a1")
        emit_draw_centered(0.70, 255, 220, 90, 1.00)
        bc.jump("hd_p3")

        # Cannot afford (Red): "BUY BACK SQUAD MATE - NEED $Cost" [+ " [X DOWN]" if >1]
        bc.mark("hd_bb_red")
        bc.op(0x0F).local_var(L["Txt"]).op(0x70).strconst("BUY BACK SQUAD MATE - NEED $").raw(bytes([0x38, 0x53])).local_var(L["Cost"]).op(0x16)
        emit_append_down_count("hd_bb_r1")
        emit_draw_centered(0.70, 255, 85, 85, 1.00)
        bc.jump("hd_p3")

        # ---- PROMPT 3: HORDE 2.5 WAVE 5/15/25/35/45 MINI-BOSS CALLOUT (PALACE GUARD SQUAD ONLY!) ----
        # Strictly server-gated via CPControlTeam == 70 during [6.5s, 11.5s] after WaveSpawningStartTime!
        # NEVER fires during 0:30 deploy and NEVER misfires on Savage/Gold waves!
        bc.mark("hd_p3")
        bc.jump_if_not("hd_p4")
        bc.op(0x9A)
        c_m3 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m3)
        bc.intconstbyte(70).op(0x16)
        bc.jump_if_not("hd_p4")
        bc.op(0x9A)
        c_w5 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w5)
        bc.intconstbyte(5).op(0x16)

        bc.op(0x0F).local_var(L["Txt"]).strconst("THE QUEEN'S VANGUARD!")
        emit_draw_centered(0.28, 255, 200, 60, 0.95)
        bc.jump("hd_dev_tag")

        # ---- PROMPT 4: SAVAGE & ROYAL W5 (30=Horde 2.5, 34=Dev Mode) + RAAM'S ELITE SQUAD (20..24) ----
        bc.mark("hd_p4")
        bc.jump_if_not("hd_p4_dev5")
        bc.op(0x9A)
        c_m30 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m30)
        bc.intconstbyte(30).op(0x16)
        bc.jump_if_not("hd_p4_dev5")
        bc.op(0x9A)
        c_w5h = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w5h)
        bc.intconstbyte(5).op(0x16)
        bc.op(0x0F).local_var(L["Txt"]).strconst("SAVAGE RECKONING!")
        emit_draw_centered(0.28, 255, 200, 60, 0.95)
        bc.jump("hd_dev_tag")

        bc.mark("hd_p4_dev5")
        bc.jump_if_not("hd_p4_raam")
        bc.op(0x9A)
        c_m34 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m34)
        bc.intconstbyte(34).op(0x16)
        bc.jump_if_not("hd_p4_raam")
        bc.op(0x9A)
        c_w5d = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w5d)
        bc.intconstbyte(5).op(0x16)
        bc.op(0x0F).local_var(L["Txt"]).strconst("SAVAGE RECKONING!")
        emit_draw_centered(0.28, 255, 200, 60, 0.95)
        bc.jump("hd_dev_tag")

        bc.mark("hd_p4_raam")
        bc.jump_if_not("hd_p4_gb64")
        bc.op(0x9A)
        c_m60 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m60)
        bc.intconstbyte(60).op(0x16)
        bc.jump_if_not("hd_p4_gb64")
        bc.op(0x9A)
        c_w5g = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w5g)
        bc.intconstbyte(5).op(0x16)
        bc.op(0x0F).local_var(L["Txt"]).strconst("GILDED HEADHUNTERS!")
        emit_draw_centered(0.28, 255, 215, 45, 0.96)
        bc.jump("hd_dev_tag")

        bc.mark("hd_p4_gb64")
        bc.jump_if_not("hd_p4_qm50")
        bc.op(0x9A)
        c_m64 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m64)
        bc.intconstbyte(64).op(0x16)
        bc.jump_if_not("hd_p4_qm50")
        bc.op(0x9A)
        c_w3g = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w3g)
        bc.intconstbyte(5).op(0x16)
        bc.op(0x0F).local_var(L["Txt"]).strconst("GILDED HEADHUNTERS!")
        emit_draw_centered(0.28, 255, 215, 45, 0.96)
        bc.jump("hd_dev_tag")

        bc.mark("hd_p4_qm50")
        bc.jump_if_not("hd_p4_qm54")
        bc.op(0x9A)
        c_m50 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m50)
        bc.intconstbyte(50).op(0x16)
        bc.jump("hd_p4_qm_w10")
        bc.mark("hd_p4_qm54")
        bc.jump_if_not("hd_p4_raam2")
        bc.op(0x9A)
        c_m54 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m54)
        bc.intconstbyte(54).op(0x16)
        bc.mark("hd_p4_qm_w10")
        bc.jump_if_not("hd_p4_raam2")
        bc.op(0x9A)
        c_w10q = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w10q)
        bc.intconstbyte(10).op(0x16)
        bc.op(0x0F).local_var(L["Txt"]).strconst("MYRRAH'S FINAL STAND!")
        emit_draw_centered(0.28, 225, 110, 255, 0.95)
        bc.jump("hd_dev_tag")

        bc.mark("hd_p4_raam2")
        bc.jump_if_not("hd_p4_ret")
        bc.op(0x99)
        c_m4 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m4)
        bc.intconstbyte(20).op(0x16)
        bc.jump_if_not("hd_p4_ret")
        bc.op(0x96)
        c_m4hi = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m4hi)
        bc.intconstbyte(30).op(0x16)
        bc.jump_if_not("hd_p4_w10")
        bc.op(0x9A)
        c_m4f = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_m4f)
        bc.intconstbyte(21).op(0x16)
        bc.jump_if_not("hd_dev_tag")
        bc.op(0x9A)
        c_w4f = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w4f)
        bc.intconstbyte(4).op(0x16)
        bc.jump("hd_p4_tm")
        bc.mark("hd_p4_w10")
        bc.jump_if_not("hd_dev_tag")
        bc.op(0x9A)
        c_w10r = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w10r)
        bc.intconstbyte(10).op(0x16)
        # Server HordeInteractTick already gates CPControlTeam = M + 20 strictly to [4.0s, 8.5s] after combat start!
        bc.mark("hd_p4_tm")
        bc.op(0x0F).local_var(L["Txt"]).strconst("FOR THE HORDE: GENERAL RAAM!")
        emit_draw_centered(0.28, 255, 85, 65, 0.95)
        bc.jump("hd_dev_tag")

        # ---- Retail Gears 3 Horde Boss Wave Notifications (100..154) ----
        bc.mark("hd_p4_ret")
        bc.op(0x0F).local_var(L["V"])
        c_rbv = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_rbv)
        bc.jump_if_not("hd_dev_tag")
        bc.op(0x99).local_var(L["V"]).intconstbyte(100).op(0x16)
        for ri, (lo, hi, label_txt, rr, gg, bb) in enumerate((
            (100, 105, "RELEASE THE BRUMAK!",       255, 110,  45),
            (110, 115, "BLIND RAGE: BERSERKERS!",   255,  70,  70),
            (120, 125, "DEATH FROM ABOVE: REAVERS!",255, 155,  65),
            (130, 135, "THEY RISE FROM BELOW!",     255, 135,  55),
            (140, 145, "THE GLOWING ABOMINATION!",  255, 230,  60),
            (150, 155, "IMMULSION ARTILLERY!",      235, 235,  70),
        )):
            nxt_r = f"hd_rb_{ri+1}" if ri + 1 < 6 else "hd_dev_tag"
            bc.jump_if_not(nxt_r)
            bc.op(0x99).local_var(L["V"]).intconstbyte(lo).op(0x16)
            bc.jump_if_not(nxt_r)
            bc.op(0x96).local_var(L["V"]).intconstbyte(hi).op(0x16)
            bc.op(0x0F).local_var(L["Txt"]).strconst(label_txt)
            emit_draw_centered(0.28, rr, gg, bb, 0.95)
            bc.jump("hd_dev_tag")
            if nxt_r != "hd_dev_tag":
                bc.mark(nxt_r)

        # ---- DEV MODE WATERMARK (any CPControlTeam with M == 4 -> 14, 24, 34, 54, 64, 104..154) ----
        bc.mark("hd_dev_tag")
        bc.op(0x0F).local_var(L["V"])
        c_dv = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_dv)
        bc.mark("hd_dt_norm")
        bc.jump_if_not("hd_dt_chk")
        bc.op(0x99).local_var(L["V"]).intconstbyte(20).op(0x16)
        bc.op(0x0F).local_var(L["V"]).op(0x93).local_var(L["V"]).intconstbyte(10).op(0x16)
        bc.jump("hd_dt_norm")
        bc.mark("hd_dt_chk")
        bc.jump_if_not("hd_ret")
        bc.op(0x9A).local_var(L["V"]).intconstbyte(14).op(0x16)
        bc.op(0x0F).local_var(L["Txt"]).strconst("[DEV MODE]")
        emit_draw_centered(0.04, 110, 235, 255, 0.72)

        bc.mark("hd_ret")

    reg_fn(
        36, "DrawHUD", fn_hi_drawhud, 0x00020002, build_hud_drawhud,
        [
            ("GRIH",     "obj",  cls_gri_h,    0),
            ("GPC",      "obj",  cls_gpc,      0),
            ("PCMP",     "obj",  cls_pc_mp,    0),
            ("WPF",      "obj",  cls_wpf,      0),
            ("AC",       "obj",  cls_ammocase, 0),
            ("Flag",     "obj",  cls_fort,     0),
            ("P",        "obj",  cls_pri,      0),
            ("M",        "int",  None,         0),
            ("I",        "int",  None,         0),
            ("J",        "int",  None,         0),
            ("K",        "int",  None,         0),
            ("V",        "int",  None,         0),
            ("Ready",    "int",  None,         0),
            ("Cnt",      "int",  None,         0),
            ("WaveN",    "int",  None,         0),
            ("Cost",     "int",  None,         0),
            ("bNear",    "bool", None,         0),
            ("bVote",    "bool", None,         0),
            ("VoteCode", "int",  None,         0),
            ("XL",       "flt",  None,         0),
            ("YL",       "flt",  None,         0),
            ("DX",       "flt",  None,         0),
            ("DY",       "flt",  None,         0),
            ("Txt",      "str",  None,         0),
        ],
    )

    # 36.3 SignalStartofRoundOrMatch(GearGRI CurGRI)
    #      Precisely gates Queen Myrrah announcer voice (BossWaveSound = Exp 13646 Horde_BossWaveStart_Cue):
    #        - Classic Horde (12): MUTED on ALL 50 waves (+ suppresses Boss banners)
    #        - Horde 2.5 (10):     ONLY Waves 10, 20, 30, 40, 50 (muted on Wave 5/15/25/35/45 Mini-Bosses!)
    #        - Horde Frenzy (11):  ONLY Wave 12 (ExtendedRestartCount==2 && WaveIndex==4; muted on Waves 1-11!)
    #        - Standard Horde (13): Vanilla BossWaveSound
    def build_hud_sigstart(bc, L):
        bc.op(0x0F).local_var(L["GRIH"]).dyn_cast(cls_gri_h).local_var(L["CurGRI"])
        bc.jump_if_not("ss_have_gri")
        bc.op(0x72).local_var(L["GRIH"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["GRIH"]).dyn_cast(cls_gri_h)
        c_wg = bc.begin_context(lambda b: b.inst_var(prop_actor_wi), prop_wi_gri)
        bc.inst_var(prop_wi_gri); bc.end_context(c_wg)

        bc.mark("ss_have_gri")
        bc.jump_if_not("ss_super")
        bc.op(0x77).local_var(L["GRIH"]).op(0x2A).op(0x16)

        bc.op(0x0F).local_var(L["M"])
        c_cm = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_cm)
        # Normalize ALL custom & retail banner codes (20..154) cleanly down to base mode 10..14!
        bc.mark("ss_norm_lp")
        bc.jump_if_not("ss_title")
        bc.op(0x99).local_var(L["M"]).intconstbyte(20).op(0x16)
        bc.op(0x0F).local_var(L["M"]).op(0x93).local_var(L["M"]).intconstbyte(10).op(0x16)
        bc.jump("ss_norm_lp")

        # Set active mode title on deploy/prepare wave banners (HORDE 2.5 / HORDE FRENZY / CLASSIC HORDE / HORDE)!
        bc.mark("ss_title")
        emit_sync_client_defaults(bc, L, lambda b: b.local_var(L["GRIH"]), "M", "sss")
        bc.op(0x0F).inst_var(prop_hi_title).strconst("HORDE")
        bc.jump_if_not("ss_t11")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(10).op(0x16)
        bc.op(0x0F).inst_var(prop_hi_title).strconst("HORDE 2.5")
        bc.jump("ss_cls")
        bc.mark("ss_t11")
        bc.jump_if_not("ss_t12")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(11).op(0x16)
        bc.op(0x0F).inst_var(prop_hi_title).strconst("HORDE FRENZY")
        bc.jump("ss_cls")
        bc.mark("ss_t12")
        bc.jump_if_not("ss_cls")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(12).op(0x16)
        bc.op(0x0F).inst_var(prop_hi_title).strconst("CLASSIC HORDE")

        # Classic Horde (12): mute Myrrah on ALL 50 waves + suppress Boss Wave banner strings!
        bc.mark("ss_cls")
        bc.jump_if_not("ss_h25")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(12).op(0x16)
        bc.op(0x0F).inst_var(prop_hi_bsound).inst_var(prop_hi_stinger)
        bc.op(0x0F).inst_var(prop_hi_bmsg).inst_var(prop_hi_wmsg)
        bc.op(0x0F).inst_var(prop_hi_mbmsg).inst_var(prop_hi_wmsg)
        bc.jump("ss_super")

        # Horde 2.5 (10) & Dev Mode (14): allow Myrrah ONLY on Waves 10, 20, 30, 40, 50 (InvasionCurrentWaveIndex == 10)!
        bc.mark("ss_h25")
        bc.jump_if_not("ss_dev14")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(10).op(0x16)
        bc.jump("ss_chk10")
        bc.mark("ss_dev14")
        bc.jump_if_not("ss_frz")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(14).op(0x16)
        bc.mark("ss_chk10")
        bc.jump_if_not("ss_mute")
        bc.op(0x9A)
        c_w10 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_w10)
        bc.intconstbyte(10).op(0x16)
        bc.jump("ss_allow")

        # Horde Frenzy (11): allow Myrrah ONLY on Wave 12 (ExtendedRestartCount == 2 && WaveIndex == 4)!
        bc.mark("ss_frz")
        bc.jump_if_not("ss_allow")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(11).op(0x16)
        bc.jump_if_not("ss_mute")
        bc.op(0x9A)
        c_fe2 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_fe2)
        bc.intconstbyte(2).op(0x16)
        bc.jump_if_not("ss_mute")
        bc.op(0x9A)
        c_fw4 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_fw4)
        bc.intconstbyte(4).op(0x16)

        bc.mark("ss_allow")
        bc.op(0x0F).inst_var(prop_hi_bsound).obj_const(13646)  # Horde_BossWaveStart_Cue (Myrrah!)
        bc.jump("ss_super")

        bc.mark("ss_mute")
        bc.op(0x0F).inst_var(prop_hi_bsound).inst_var(prop_hi_stinger)

        bc.mark("ss_super")
        bc.final_call(fn_hi_sigstart).local_var(L["CurGRI"]).op(0x16)

    reg_fn(
        36, "SignalStartofRoundOrMatch", fn_hi_sigstart, 0x00020002, build_hud_sigstart,
        [
            ("CurGRI", "obj", cls_gri_base, 0x80),
            ("GRIH",   "obj", cls_gri_h,    0),
            ("M",      "int", None,         0),
        ],
    )

    # =========================================================================
    # EXP 231: UIScene_EndOfRound_HordeContent
    #          Include Team 0 COG bots on Wave Completed scoreboard & Survival Bonus!
    # =========================================================================
    def build_eor_init(bc, L):
        bc.op(0x0F).local_var(L["G"]).virt_call("GetGRI").op(0x16)
        bc.op(0x0F).local_var(L["B0"]).op(0x2A)
        bc.op(0x0F).local_var(L["B1"]).op(0x2A)
        bc.op(0x0F).local_var(L["B2"]).op(0x2A)
        bc.op(0x0F).local_var(L["B3"]).op(0x2A)
        bc.op(0x0F).local_var(L["Cnt"]).op(0x25)

        bc.jump_if_not("eor_super")
        bc.op(0x77).local_var(L["G"]).op(0x2A).op(0x16)

        # Dynamically brand Wave Completed / Fanfare Victory headers by active Horde mode!
        bc.op(0x0F).local_var(L["GRIH"]).dyn_cast(cls_gri_h).local_var(L["G"])
        bc.jump_if_not("eor_bots")
        bc.op(0x77).local_var(L["GRIH"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["M"])
        c_em = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_grimp_team)
        bc.inst_var(prop_grimp_team); bc.end_context(c_em)
        bc.mark("eor_norm")
        bc.jump_if_not("eor_brand")
        bc.op(0x99).local_var(L["M"]).intconstbyte(20).op(0x16)
        bc.op(0x0F).local_var(L["M"]).op(0x93).local_var(L["M"]).intconstbyte(10).op(0x16)
        bc.jump("eor_norm")

        bc.mark("eor_brand")
        emit_sync_client_defaults(bc, L, lambda b: b.local_var(L["GRIH"]), "M", "eors")
        bc.op(0x0F).inst_var(prop_eor_wcomp).strconst("WAVE `NUM` COMPLETED!")
        bc.op(0x0F).inst_var(prop_eor_title).strconst("HORDE")
        bc.op(0x0F).inst_var(prop_eor_ftitle).strconst("HORDE COMPLETE!")
        bc.op(0x0F).inst_var(prop_eor_fopfor).strconst("THE LOCUST HORDE")

        # Horde 2.5 (10): Wave 50 is Queen Myrrah's Final Stand!
        bc.jump_if_not("eor_m11")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(10).op(0x16)
        bc.op(0x0F).inst_var(prop_eor_title).strconst("HORDE 2.5")
        bc.op(0x0F).inst_var(prop_eor_ftitle).strconst("HORDE 2.5 COMPLETE!")
        bc.op(0x0F).inst_var(prop_eor_fopfor).strconst("QUEEN MYRRAH")
        bc.jump("eor_bots")

        # Horde Frenzy (11): Wave 12 (Ext == 2 && WaveIdx == 4) is the final victory wave -> HORDE DEFEATED!
        bc.mark("eor_m11")
        bc.jump_if_not("eor_m12")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(11).op(0x16)
        bc.op(0x0F).inst_var(prop_eor_title).strconst("HORDE FRENZY")
        bc.op(0x0F).inst_var(prop_eor_ftitle).strconst("HORDE FRENZY COMPLETE!")
        bc.op(0x0F).inst_var(prop_eor_fopfor).strconst("THE LOCUST HORDE")
        bc.jump_if_not("eor_bots")
        bc.op(0x9A)
        c_ef2 = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_extcnt)
        bc.inst_var(prop_gri_extcnt); bc.end_context(c_ef2)
        bc.intconstbyte(2).op(0x16)
        bc.jump_if_not("eor_bots")
        bc.op(0x9A)
        c_efw = bc.begin_context(lambda b: b.local_var(L["GRIH"]), prop_gri_widx)
        bc.inst_var(prop_gri_widx); bc.end_context(c_efw)
        bc.intconstbyte(4).op(0x16)
        bc.op(0x0F).inst_var(prop_eor_wcomp).strconst("HORDE DEFEATED!")
        bc.jump("eor_bots")

        # Classic Horde (12)
        bc.mark("eor_m12")
        bc.jump_if_not("eor_bots")
        bc.op(0x9A).local_var(L["M"]).intconstbyte(12).op(0x16)
        bc.op(0x0F).inst_var(prop_eor_title).strconst("CLASSIC HORDE")
        bc.op(0x0F).inst_var(prop_eor_ftitle).strconst("CLASSIC HORDE COMPLETE!")
        bc.op(0x0F).inst_var(prop_eor_fopfor).strconst("THE LOCUST HORDE")

        bc.mark("eor_bots")
        bc.op(0x0F).local_var(L["I"]).op(0x25)
        bc.mark("eor_loop")
        bc.jump_if_not("eor_super")
        bc.op(0x96).local_var(L["I"]).op(0x36)
        c_gl = bc.begin_context(lambda b: b.local_var(L["G"]), prop_gri_pris)
        bc.inst_var(prop_gri_pris); bc.end_context(c_gl)
        bc.op(0x16)

        bc.op(0x0F).local_var(L["P"]).dyn_cast(cls_pri).op(0x10).local_var(L["I"])
        c_ge = bc.begin_context(lambda b: b.local_var(L["G"]), prop_gri_pris)
        bc.inst_var(prop_gri_pris); bc.end_context(c_ge)
        bc.jump_if_not("eor_next")
        bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)
        bc.jump_if_not("eor_next")
        bc.read_bool_ctx(lambda b: b.local_var(L["P"]), prop_pri_bbot)
        bc.jump_if_not("eor_next")
        bc.op(0x77)
        c_tm = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_team)
        bc.inst_var(prop_pri_team); bc.end_context(c_tm)
        bc.op(0x2A).op(0x16)
        bc.jump_if_not("eor_next")
        bc.op(0x9A)
        c_ti = bc.begin_context(
            lambda b: (lambda ctx: (b.inst_var(prop_pri_team), b.end_context(ctx)))(
                b.begin_context(lambda b2: b2.local_var(L["P"]), prop_pri_team)
            ),
            prop_ti_index,
        )
        bc.inst_var(prop_ti_index); bc.end_context(c_ti)
        bc.op(0x25).op(0x16)
        bc.jump_if_not("eor_next")
        bc.op(0xFF)
        c_sq = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_squad)
        bc.inst_var(prop_pri_squad); bc.end_context(c_sq)
        bc.name_const("Fortification").op(0x16)

        # Clamp client-side bot PRI.Score / Income (GS2) / Total (GS3) >= 0 before Super.InitializeWidgetValues()!
        bc.jump_if_not("eor_cl_2")
        bc.op(0xB0)
        c_es0 = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_es0)
        bc.fltconst(0.0).op(0x16)
        bc.op(0x0F)
        c_es1 = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_score)
        bc.inst_var(prop_pri_score); bc.end_context(c_es1)
        bc.fltconst(0.0)
        bc.mark("eor_cl_2")
        bc.jump_if_not("eor_cl_3")
        bc.op(0x96)
        c_eg20 = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2); bc.end_context(c_eg20)
        bc.op(0x25).op(0x16)
        bc.op(0x0F)
        c_eg21 = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_gs2)
        bc.inst_var(prop_pri_gs2); bc.end_context(c_eg21)
        bc.op(0x25)
        bc.mark("eor_cl_3")
        bc.jump_if_not("eor_cl_done")
        bc.op(0x96)
        c_eg30 = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_gs3)
        bc.inst_var(prop_pri_gs3); bc.end_context(c_eg30)
        bc.op(0x25).op(0x16)
        bc.op(0x0F)
        c_eg31 = bc.begin_context(lambda b: b.local_var(L["P"]), prop_pri_gs3)
        bc.inst_var(prop_pri_gs3); bc.end_context(c_eg31)
        bc.op(0x25)
        bc.mark("eor_cl_done")

        # Save into B0..B3 and temporarily flip P.bBot = false (using verified EX_LetBool + 0x2D!)
        for bi, bnm in enumerate(("B0", "B1", "B2", "B3")):
            nxt_b = f"eor_b{bi+1}"
            bc.jump_if_not(nxt_b)
            bc.op(0x9A).local_var(L["Cnt"]).intconstbyte(bi).op(0x16)
            bc.op(0x0F).local_var(L[bnm]).local_var(L["P"])
            bc.let_bool_ctx(lambda b: b.local_var(L["P"]), prop_pri_bbot, False)
            bc.op(0x0F).local_var(L["Cnt"]).op(0x92).local_var(L["Cnt"]).op(0x26).op(0x16)
            bc.jump("eor_next")
            bc.mark(nxt_b)

        bc.mark("eor_next")
        bc.op(0x0F).local_var(L["I"]).op(0x92).local_var(L["I"]).op(0x26).op(0x16)
        bc.jump("eor_loop")

        # Call Super.InitializeWidgetValues() (now includes all friendly COG bots + Survival Bonus!)
        bc.mark("eor_super")
        bc.final_call(fn_eor_init).op(0x16)

        # Immediately restore bBot = true on B0..B3!
        for bi, bnm in enumerate(("B0", "B1", "B2", "B3")):
            nxt_r = f"eor_r{bi+1}"
            bc.jump_if_not(nxt_r)
            bc.op(0x77).local_var(L[bnm]).op(0x2A).op(0x16)
            bc.let_bool_ctx(lambda b, _n=bnm: b.local_var(L[_n]), prop_pri_bbot, True)
            bc.mark(nxt_r)

    reg_fn(
        231, "InitializeWidgetValues", fn_eor_init, 0x00020002, build_eor_init,
        [
            ("G",    "obj", cls_gri_eng, 0),
            ("GRIH", "obj", cls_gri_h,   0),
            ("P",    "obj", cls_pri,     0),
            ("B0",   "obj", cls_pri,     0),
            ("B1",   "obj", cls_pri,     0),
            ("B2",   "obj", cls_pri,     0),
            ("B3",   "obj", cls_pri,     0),
            ("I",    "int", None,        0),
            ("Cnt",  "int", None,        0),
            ("M",    "int", None,        0),
        ],
    )

    # Append new ExportTable entries in strict ExportID order
    for eid in range(ec + 1, cur_ec + 1):
        export_table.extend(pending_entries[eid])

    # Update all 3 UClasses (Exp 17, Exp 36, Exp 231): Children & FuncMap!
    for cls_eid in (17, 36, 231):
        cnm, cest, csoff, cssz = exp_info[cls_eid]
        body = bytearray(d[csoff : csoff + cssz])
        assert struct.unpack_from(">i", body, 0x0C)[0] == 0
        assert struct.unpack_from(">H", body, 0x1C)[0] == 0xFFFF
        assert struct.unpack_from(">I", body, 0x22)[0] == 0
        struct.pack_into(">i", body, 0x0C, class_prev[cls_eid])
        fm_list = list(reversed(class_funcs[cls_eid]))
        struct.pack_into(">I", body, 0x22, len(fm_list))
        fm_blob = b"".join(struct.pack(">IIi", name_idx_map[n], 0, eid) for n, eid in fm_list)
        new_body = bytes(body[:0x26]) + fm_blob + bytes(body[0x26:])
        off = len(d); d.extend(new_body)
        struct.pack_into(">II", export_table, cest + 32, len(new_body), off)
        print(f"  [OK] Updated UClass Exp {cls_eid:3d} ({cnm}): {len(fm_list)} functions")

    # Rebuild header cleanly inside TotalHeaderSize
    summary = bytearray(d[0:no])
    new_name_table = bytes(d[no:io]) + bytes(new_names_blob)
    new_imp_table = bytes(d[io:eo]) + bytes(new_imps_blob)
    new_io = no + len(new_name_table)
    new_eo = new_io + len(new_imp_table)
    tables_end = new_eo + len(export_table)
    assert tables_end <= ths, f"GEARGAMEHORDE_SF header overflow: 0x{tables_end:x} > 0x{ths:x}"

    struct.pack_into(">7I", summary, hdr_counts_off, cur_nc, no, cur_ec, new_eo, cur_ic, new_io, 0)
    if struct.unpack_from(">2I", summary, 0x59) == (ec, nc):
        struct.pack_into(">2I", summary, 0x59, cur_ec, cur_nc)

    new_hdr = bytearray(ths)
    cur = 0
    for chunk in (summary, new_name_table, new_imp_table, export_table):
        new_hdr[cur : cur + len(chunk)] = chunk
        cur += len(chunk)
    d[0:ths] = new_hdr

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, "wb") as f:
        f.write(d)
    print(f"  [OK] Written -> {dst_path}")
    print(f"  [OK] Names {nc}->{cur_nc} (+{cur_nc-nc}), Imports {ic}->{cur_ic} (+{cur_ic-ic}), Exports {ec}->{cur_ec} (+{cur_ec-ec})")
    print(f"  [OK] Header slack: {ths - tables_end:,} bytes")


if __name__ == "__main__":
    apply_horde_core()
