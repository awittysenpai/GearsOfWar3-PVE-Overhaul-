"""
COGBox Horde 2.5 - Native HORDE > PRIVATE Menu & Pregame Lobby Patcher (GearStart.xxx)
======================================================================================
Patches uncompressed seekfree GearStart.xxx (UIScene_FrontEndContent, Exp 15 &
UIScene_PregameLobbyContent, Exp 29) with ZERO edits to startup-hashed GearGame.xxx
and ZERO custom Scaleform .swf authoring!

Fits cleanly inside GearStart.xxx's existing TotalHeaderSize (0x30655) in BOTH:
  --standalone    : Screen 32 (HORDE > PRIVATE) + Pregame Lobby bot roster
  --complete-pack : Screen 32 (HORDE > PRIVATE) + Screen 33 (BEAST > PRIVATE) + Pregame Lobby bot roster!
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue3_bc import UE3BC, build_export_entry_68, read_fstr, self_test_builder

ROOT = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-horde-2.5"
SRC_GEARSTART = os.path.join(ROOT, r"build\uncompressed\GearStart.xxx")
DST_STANDALONE = os.path.join(ROOT, r"mod_src\Horde25\GearGame\CookedXbox360\GearStart.xxx")
DST_COMPLETE = os.path.join(ROOT, r"build\complete_pack\GearStart.xxx")

# 39 selectable COG Bot Allies (Index 0 = Random, Indices 1..38 = full TU6 ECogMPCharacter roster!)
COG_BOT_CHARS = [
    (0,  "Random"),
    (1,  "Marcus"),
    (2,  "Dom"),
    (3,  "Cole"),
    (4,  "Baird"),
    (5,  "Anya"),
    (6,  "Sam"),
    (7,  "Jace"),
    (8,  "Dizzy Wallin"),
    (9,  "C. Carmine"),
    (10, "B. Carmine"),
    (11, "A. Carmine"),
    (12, "Onyx Guard"),
    (13, "Hoffman"),
    (14, "Bernie"),
    (15, "Prescott"),
    (16, "Adam Fenix"),
    (17, "Griffin"),
    (18, "COG Gear"),
    (19, "Golden Gear"),
    (20, "Marcus (G2)"),
    (21, "Dom (G2)"),
    (22, "Cole (G2)"),
    (23, "Baird (G2)"),
    (24, "Commando Dom"),
    (25, "Barrick"),
    (26, "Valera"),
    (27, "Tai"),
    (28, "Minh"),
    (29, "Cole Train"),
    (30, "Mechanic Baird"),
    (31, "Superstar Cole"),
    (32, "Unarmored Marcus"),
    (33, "Civilian Anya"),
    (34, "Big Rig Dizzy"),
    (35, "Cole Train LE"),
    (36, "Mechanic Baird LE"),
    (37, "Commando Dom LE"),
    (38, "Recruit Clayton"),
]

# Squad Preset display names for Pregame Lobby right-hand party panel (Id=9 -> 4 slot labels)
PREGAME_SQUAD_NAMES = {
    0: ("Random COG (BOT)", "Random COG (BOT)", "Random COG (BOT)", "Random COG (BOT)"),
    1: ("Marcus (BOT)", "Dom (BOT)", "Cole (BOT)", "Baird (BOT)"),
    2: ("Marcus (G2) (BOT)", "Dom (G2) (BOT)", "Cole (G2) (BOT)", "Baird (G2) (BOT)"),
    3: ("Anya (BOT)", "Sam (BOT)", "Jace (BOT)", "Dizzy (BOT)"),
    4: ("C. Carmine (BOT)", "B. Carmine (BOT)", "A. Carmine (BOT)", "COG Gear (BOT)"),
    5: ("Onyx Guard (BOT)", "Onyx Guard (BOT)", "Onyx Guard (BOT)", "Onyx Guard (BOT)"),
    6: ("Hoffman (BOT)", "Bernie (BOT)", "Prescott (BOT)", "Adam Fenix (BOT)"),
    7: ("Barrick (BOT)", "Valera (BOT)", "Tai (BOT)", "Minh (BOT)"),
}

# Dynamic Horde tooltips (strictly <= 112 chars so Scaleform never wraps to a 3rd line over [SPACE] START GAME!)
TT_H_MODE = [
    "Horde 2.5: 50 waves, W5 mini-bosses, W10-40 bosses (incl. RAAM), W50 Myrrah's Final Stand, $2,500 start.",
    "Horde Frenzy: Fast 12-wave survival! Major bosses every 4th wave (4, 8, 12), $2,500 start, and intense action.",
    "Classic Horde: Gears 2 throwback! 50 waves of classic Locust, free pickups, NO cash, fortifications, or bosses.",
    "Standard Horde: Original Gears of War 3 50-wave Horde Mode with classic rules, fortifications, and $1,000 start.",
]
TT_H_DIFF = "Select enemy Locust & Lambent combat difficulty and cash/XP payout scaling."
TT_H_WAVE = "Choose the starting wave (1-50 in 50-wave modes; automatically capped to 1-12 in Horde Frenzy)."
TT_H_MAP = "Choose whether the host selects the map or players vote between maps."
TT_H_MUT = "Configure optional Gears of War 3 Mutators for this private Horde match."
TT_H_BFILL = "Fill empty slots with friendly COG bots. Bots fight, revive players, and spend own cash on Red/Yellow repairs."
TT_H_BCNT = "Choose how many friendly COG AI teammates join your squad (capped by open player slots, 5 total max)."
TT_H_BSQ = [
    "Random: Friendly COG AI teammates spawn as random Gears from the COG roster.",
    "Delta Squad: Marcus, Dom, Cole, and Baird join your fight against the Horde.",
    "Classic Delta: Gears of War 2 armored Marcus, Dom, Cole, and Baird.",
    "Delta-Two: Anya, Sam, Jace, and Dizzy deploy as your AI fireteam.",
    "Carmine Squad: Clayton, Benjamin, Anthony Carmine, and a COG Gear.",
    "Onyx Guards: Elite Onyx Guard fireteam deployed for maximum firepower.",
    "Old Guard: Hoffman, Bernie, Prescott, and Adam Fenix hold the line.",
    "Zeta Squad: Barrick, Valera, Tai, and Minh roll out as your AI fireteam.",
    "Custom: Hand-pick each individual COG AI teammate using the Bot 1-4 Ally rows below.",
]
TT_H_BDIFF_GLOB = "Set the combat skill of all friendly COG AI teammates, or choose Per-Bot to tune each bot individually below."
TT_H_BDIFF_PER = "Per-Bot Difficulty active: set each teammate's individual skill (Casual to Insane) using Bot 1-4 Difficulty."
TT_H_BCHAR = "Choose this specific AI teammate's COG character (unlocked when Bot Squad is set to Custom)."
TT_H_BPDIFF = "Choose this specific AI teammate's individual combat difficulty (unlocked when Bot Difficulty is set to Per-Bot)."

# Beast 2.0 tooltips (--complete-pack only)
TT_B_MODE_B20 = "Beast 2.0: Expanded 20-unit roster featuring playable Lambent, General RAAM, custom mutation kits, and upgraded Locust combat."
TT_B_MODE_STD = "Standard Beast: Classic Gears of War 3 Beast Mode. Tear through 12 waves of COG fortifications using the original Locust roster."
TT_B_DIFF = "Select the combat difficulty of enemy Stranded, COG defenders, and Heroes."
TT_B_MAP = "Choose whether the host selects the map or players vote between maps."
TT_B_FILL = "Fill empty squad slots with friendly AI Locust teammates. Supported in both Standard Beast and Beast 2.0."
TT_B_CNT = "Set how many friendly AI teammates join your squad. Automatically capped by open player slots (5 total max)."
TT_B_BDIFF = "Controls the aggression, accuracy, and combat effectiveness of friendly AI teammates."
TT_B_BESC = "Escalation: AI teammates progress naturally through Locust tiers as waves advance, keeping early rounds balanced."
TT_B_BRND = "Random: AI teammates spawn as unpredictable units from the active mode's roster on any wave."


def apply_horde_menu(src_path=SRC_GEARSTART, dst_path=DST_STANDALONE, include_beast=False):
    self_test_builder()
    mode_tag = "COMPLETE PACK (Horde 2.5 + Beast 2.0)" if include_beast else "STANDALONE (Horde 2.5 Only)"
    print(f"\n=== Patching {os.path.basename(src_path)} [{mode_tag}] ===")
    with open(src_path, "rb") as f:
        d = bytearray(f.read())

    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0, "Source GearStart.xxx must be uncompressed!"
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", d, pos)
    assert ths == 0x30655 and dep_off == 0x2eeb5
    assert all(b == 0 for b in d[dep_off:ths])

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
    gfx_pkg  = imp_by_key[("Package", 0, "GFxUI")]
    cls_fe   = imp_by_key[("Class", gg_pkg, "UIScene_FrontEnd")]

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

    # Zero-cost existing FNames in GearStart.xxx reused for all local variables / non-return params!
    for existing_nm in ("A", "Act", "B", "Base", "Box", "Fade", "Game", "MapA", "MapB", "Mask", "Menu", "MP", "Op", "Rate", "SP", "Tag", "Time", "UI"):
        assert existing_nm in name_idx_map, f"Expected existing GearStart name: {existing_nm}"

    needed_names = [
        "PreMainMenuConstruct", "PostWidgetInit",
        "OnCustomGameSettingsChanged", "Callback_OptionStepperChange",
        "GetGameDescription", "ReturnValue",
        # Horde [GameSettingsOptions] short keys (horde_25.ini)
        "HM", "HBF", "HBC", "HBS", "HBD",
        "HC1", "HC2", "HC3", "HC4", "HD1", "HD2", "HD3", "HD4",
        # Stepper display values
        "Horde 2.5", "Horde Frenzy", "Classic Horde", "Standard Horde",
        "Yes", "No", "1", "2", "3", "4",
        "Random", "Delta Squad", "Classic Delta", "Delta-Two",
        "Carmine Squad", "Onyx Guards", "Old Guard", "Zeta Squad", "Custom",
        "Casual", "Normal", "Hardcore", "Insane", "Per-Bot",
        # Virtual call FNames
        "GetStringSettingValue", "SetStringSettingValue", "UpdateListItem",
    ]
    for _, cname in COG_BOT_CHARS:
        needed_names.append(cname)
    if include_beast:
        needed_names.extend([
            "BeastModeVersion", "BeastBotFill", "BeastBotCount", "BeastBotBehavior",
            "Beast 2.0", "Standard Beast", "Escalation",
        ])
    for nm in needed_names:
        ensure_name(nm)

    # Core classes
    cls_func = ensure_import("Class", core_pkg, "Function")
    cls_int  = ensure_import("Class", core_pkg, "IntProperty")
    cls_flt  = ensure_import("Class", core_pkg, "FloatProperty")
    cls_bool = ensure_import("Class", core_pkg, "BoolProperty")
    cls_str  = ensure_import("Class", core_pkg, "StrProperty")
    cls_obj  = ensure_import("Class", core_pkg, "ObjectProperty")

    # Engine.UIRoot / UIDataStore / Settings
    cls_uiroot    = ensure_import("Class", eng_pkg, "UIRoot")
    fn_srd        = ensure_import("Function", cls_uiroot, "StaticResolveDataStore")
    ret_srd       = ensure_import("ObjectProperty", fn_srd, "ReturnValue")
    cls_ds_base   = ensure_import("Class", eng_pkg, "UIDataStore")
    prop_ds_tag   = ensure_import("NameProperty", cls_ds_base, "Tag")
    cls_ds_ogs    = ensure_import("Class", eng_pkg, "UIDataStore_OnlineGameSettings")
    prop_cfg_list = ensure_import("ArrayProperty", cls_ds_ogs, "GameSettingsCfgList")
    st_gs_cfg     = ensure_import("ScriptStruct", cls_ds_ogs, "GameSettingsCfg")
    prop_cfg_gs   = ensure_import("ObjectProperty", st_gs_cfg, "GameSettings")

    cls_settings     = ensure_import("Class", eng_pkg, "Settings")
    prop_ls          = ensure_import("ArrayProperty", cls_settings, "LocalizedSettings")
    st_lss           = ensure_import("ScriptStruct", cls_settings, "LocalizedStringSetting")
    prop_lss_val_id  = ensure_import("IntProperty", st_lss, "Id")
    prop_lss_val_idx = ensure_import("IntProperty", st_lss, "ValueIndex")
    prop_lsm         = ensure_import("ArrayProperty", cls_settings, "LocalizedSettingsMappings")
    st_lssmd         = ensure_import("ScriptStruct", cls_settings, "LocalizedStringSettingMetaData")
    prop_lssmd_id    = ensure_import("IntProperty", st_lssmd, "Id")
    prop_lss_name    = ensure_import("NameProperty", st_lssmd, "Name")
    prop_lss_vals    = ensure_import("ArrayProperty", st_lssmd, "ValueMappings")
    st_id2str        = ensure_import("ScriptStruct", cls_settings, "IdToStringMapping")
    prop_i2s_id      = ensure_import("IntProperty", st_id2str, "Id")
    prop_i2s_name    = ensure_import("NameProperty", st_id2str, "Name")
    fn_gssv          = ensure_import("Function", cls_settings, "GetStringSettingValue")
    ret_gssv         = ensure_import("BoolProperty", fn_gssv, "ReturnValue")

    # GFxUI.GFxObject
    cls_gfxobj      = ensure_import("Class", gfx_pkg, "GFxObject")
    fn_gfx_getelem  = ensure_import("Function", cls_gfxobj, "GetElementObject")
    ret_gfx_getelem = ensure_import("ObjectProperty", fn_gfx_getelem, "ReturnValue")
    fn_gfx_getobj   = ensure_import("Function", cls_gfxobj, "GetObject")
    ret_gfx_getobj  = ensure_import("ObjectProperty", fn_gfx_getobj, "ReturnValue")
    fn_gfx_setobj   = ensure_import("Function", cls_gfxobj, "SetObject")
    fn_gfx_setstr   = ensure_import("Function", cls_gfxobj, "SetString")
    fn_gfx_setbool  = ensure_import("Function", cls_gfxobj, "SetBool")
    fn_gfx_setflt   = ensure_import("Function", cls_gfxobj, "SetFloat")

    # GearGame
    cls_guds      = ensure_import("Class", gg_pkg, "GearUIDataStore_GameSettings")
    cls_mm        = ensure_import("Class", gg_pkg, "UIWidget_MainMenu")
    prop_mm_cgs   = ensure_import("ArrayProperty", cls_mm, "CustomGameSettings")
    st_gsi        = ensure_import("ScriptStruct", cls_mm, "GameSettingInfo")
    prop_gsi_sid  = ensure_import("ArrayProperty", st_gsi, "SettingId")
    prop_mm_mdata = ensure_import("ObjectProperty", cls_mm, "MenuData")
    prop_mm_vm    = ensure_import("ArrayProperty", cls_mm, "VersusMappings")
    st_gsm        = ensure_import("ScriptStruct", cls_mm, "GearSettingsMapping")
    prop_gsm_cur  = ensure_import("IntProperty", st_gsm, "CurrValue")

    prop_fe_mmm = ensure_import("ObjectProperty", cls_fe, "MainMenuMovie")
    fn_fe_pre   = ensure_import("Function", cls_fe, "PreMainMenuConstruct")
    fn_fe_pwi   = ensure_import("Function", cls_fe, "PostWidgetInit")
    fn_fe_ocgsc = ensure_import("Function", cls_fe, "OnCustomGameSettingsChanged")
    fn_fe_cosc  = ensure_import("Function", cls_fe, "Callback_OptionStepperChange")
    fn_fe_coss  = ensure_import("Function", cls_fe, "ChangeOptionStepperSelection")

    cls_pregame = imp_by_key[("Class", gg_pkg, "UIScene_PregameLobby")]
    fn_pg_ggd   = ensure_import("Function", cls_pregame, "GetGameDescription")

    # Locate Exp 15 & Exp 29
    q = eo
    exp15_est = exp15_soff = exp15_ssz = None
    exp29_est = exp29_soff = exp29_ssz = None
    for i in range(ec):
        est = q; q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 20
        ssz, soff = struct.unpack_from(">II", d, q); q += 12
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        if i + 1 == 15:
            assert names[ni] == "UIScene_FrontEndContent"
            exp15_est, exp15_soff, exp15_ssz = est - eo, soff, ssz
        elif i + 1 == 29:
            assert names[ni] == "UIScene_PregameLobbyContent"
            exp29_est, exp29_soff, exp29_ssz = est - eo, soff, ssz
    exp_tbl_end = q
    assert exp_tbl_end == dep_off
    export_table = bytearray(d[eo:exp_tbl_end])

    next_ni = 3200; cur_ec = ec; pending_entries = {}

    def alloc_exp():
        nonlocal cur_ec, next_ni
        cur_ec += 1; next_ni += 1
        return cur_ec, next_ni - 1

    def mk_prop_body(kind, lni, nxt_l, extra, lflags):
        if kind in ("int", "flt", "bool", "str"):
            cls_map = {"int": cls_int, "flt": cls_flt, "bool": cls_bool, "str": cls_str}
            return struct.pack(">I II i i Q", lni, none_ni, 0, nxt_l, 1, lflags), cls_map[kind]
        elif kind == "obj":
            return struct.pack(">I II i i Q i", lni, none_ni, 0, nxt_l, 1, lflags, extra), cls_obj
        raise ValueError(kind)

    def add_func(nm, sup_r, nxt_field, fflags, build_bc_fn, spec_locals, out_r=15, return_var_name=None):
        fn_eid, fn_ni = alloc_exp()
        loc_ids = {}; loc_meta = []
        for lkey, lfname, kind, extra, lflags in spec_locals:
            leid, lni = alloc_exp()
            loc_ids[lkey] = leid
            loc_meta.append((leid, lni, lfname, kind, extra, lflags))

        first_child = loc_meta[0][0] if loc_meta else 0
        for idx, (leid, lni, lfname, kind, extra, lflags) in enumerate(loc_meta):
            nxt_l = loc_meta[idx + 1][0] if idx + 1 < len(loc_meta) else 0
            body, cls_r = mk_prop_body(kind, lni, nxt_l, extra, lflags)
            off = len(d); d.extend(body)
            pending_entries[leid] = build_export_entry_68(
                cls_r, 0, fn_eid, name_idx_map[lfname], 0, 0, 0x00070004, 0, len(body), off
            )

        bc = UE3BC(lambda s: name_idx_map[s])
        build_bc_fn(bc, loc_ids)
        ret_eid = loc_ids[return_var_name] if return_var_name else None
        bc_bytes, mem_sz, disk_sz = bc.finalize(return_var=ret_eid)
        fn_body = (
            struct.pack(">I II iii ii", fn_ni, none_ni, 0, nxt_field, sup_r, first_child, mem_sz, disk_sz)
            + bc_bytes + struct.pack(">HBI", 0, 0, fflags)
        )
        fn_off = len(d); d.extend(fn_body)
        pending_entries[fn_eid] = build_export_entry_68(
            cls_func, sup_r, out_r, name_idx_map[nm], 0, 0, 0x00070004, 0, len(fn_body), fn_off
        )
        print(f"  + UFunction Exp {fn_eid:4d} {nm:28s} (Out={out_r}): bbsz={mem_sz:5d}, dssz={disk_sz:5d}, locals={len(loc_meta)}")
        return fn_eid

    # Inline DS expression (ZERO DS local variable needed anywhere -> saves 204 B!)
    def emit_ds_expr(b):
        b.dyn_cast(cls_ds_ogs)
        b.op(0x12).obj_const(cls_uiroot)
        wskip_pos = len(b.buf)
        b.raw(b"\x00\x00").ref(ret_srd).op(0x00)
        after_srd = b.mem
        b.final_call(fn_srd)
        b.op(0x12).obj_const(cls_guds).raw(b"\x00\x09").ref(prop_ds_tag).op(0x00).op(0x02).ref(prop_ds_tag)
        b.op(0x2A).op(0x16)
        struct.pack_into(">H", b.buf, wskip_pos, b.mem - after_srd)

    def emit_fetch_gs(bc, gs_loc, cfg_idx, skip_lbl):
        bc.jump_if_not(skip_lbl)
        bc.op(0x97).op(0x36)
        c_len = bc.begin_context(emit_ds_expr, prop_cfg_list)
        bc.inst_var(prop_cfg_list); bc.end_context(c_len)
        bc.intconstbyte(cfg_idx).op(0x16)

        bc.op(0x0F).local_var(gs_loc).dyn_cast(cls_settings)
        bc.op(0x35).ref(prop_cfg_gs).ref(st_gs_cfg).raw(b"\x00\x00")
        bc.op(0x10).intconstbyte(cfg_idx)
        c_cfg = bc.begin_context(emit_ds_expr, prop_cfg_list)
        bc.inst_var(prop_cfg_list); bc.end_context(c_cfg)
        bc.jump_if_not(skip_lbl)
        bc.op(0x77).local_var(gs_loc).op(0x2A).op(0x16)

    def emit_patch_lsm(bc, gs_loc, map_idx, opt_name, val_pairs):
        bc.op(0x0F).op(0x35).ref(prop_lss_name).ref(st_lssmd).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(map_idx)
        c_n = bc.begin_context(lambda b: b.local_var(gs_loc), prop_lsm)
        bc.inst_var(prop_lsm); bc.end_context(c_n)
        bc.name_const(opt_name)

        bc.op(0x0F).op(0x36).op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(map_idx)
        c_vl = bc.begin_context(lambda b: b.local_var(gs_loc), prop_lsm)
        bc.inst_var(prop_lsm); bc.end_context(c_vl)
        bc.intconstbyte(len(val_pairs))

        for j, (vid, vname) in enumerate(val_pairs):
            bc.op(0x0F).op(0x35).ref(prop_i2s_id).ref(st_id2str).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(j)
            bc.op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(map_idx)
            c_vi = bc.begin_context(lambda b: b.local_var(gs_loc), prop_lsm)
            bc.inst_var(prop_lsm); bc.end_context(c_vi)
            bc.intconstbyte(vid)

            bc.op(0x0F).op(0x35).ref(prop_i2s_name).ref(st_id2str).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(j)
            bc.op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(map_idx)
            c_vn = bc.begin_context(lambda b: b.local_var(gs_loc), prop_lsm)
            bc.inst_var(prop_lsm); bc.end_context(c_vn)
            bc.name_const(vname)

    exp15_funcs = []
    prev_f = 0

    def reg_f15(nm, sup_r, fflags, build_bc_fn, spec_locals):
        nonlocal prev_f
        eid = add_func(nm, sup_r, prev_f, fflags, build_bc_fn, spec_locals, out_r=15)
        exp15_funcs.append((nm, eid))
        prev_f = eid
        return eid

    # =========================================================================
    # Function 1: SyncMenus(int R) — Compact 5-local engine!
    #   R == 99 : PreMainMenuConstruct (patches CustomGameSettings + LocalizedSettingsMappings!)
    #   R == 0..6 : Syncs Horde Screen 32 (+ Beast Screen 33 in Complete Pack), tooltips & locks!
    # =========================================================================
    def build_sync_menus(bc, L):
        # -------------------- R == 99: PreMainMenuConstruct --------------------
        bc.jump_if_not("sm_normal")
        bc.op(0x9A).local_var(L["R"]).intconstbyte(99).op(0x16)

        bc.jump_if_not("pre_gs")
        bc.op(0x77).inst_var(prop_fe_mmm).op(0x2A).op(0x16)
        bc.jump_if_not("pre_gs")
        bc.op(0x97).op(0x36)
        c_cl = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_cgs)
        bc.inst_var(prop_mm_cgs); bc.end_context(c_cl)
        bc.intconstbyte(7 if include_beast else 2).op(0x16)

        horde_sids = (20, 14, 18, 65, 25, 8, 17, 9, 10, 19, 16, 15, 23, 13, 22, 11, 21)
        bc.op(0x0F).op(0x36).op(0x35).ref(prop_gsi_sid).ref(st_gsi).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(2)
        c_hl = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_cgs)
        bc.inst_var(prop_mm_cgs); bc.end_context(c_hl)
        bc.intconstbyte(len(horde_sids))
        for idx, sid in enumerate(horde_sids):
            bc.op(0x0F).op(0x10).intconstbyte(idx)
            bc.op(0x35).ref(prop_gsi_sid).ref(st_gsi).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(2)
            c_hs = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_cgs)
            bc.inst_var(prop_mm_cgs); bc.end_context(c_hs)
            bc.intconstbyte(sid)

        if include_beast:
            beast_sids = (24, 22, 65, 8, 17, 13, 11)
            bc.op(0x0F).op(0x36).op(0x35).ref(prop_gsi_sid).ref(st_gsi).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(7)
            c_bl = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_cgs)
            bc.inst_var(prop_mm_cgs); bc.end_context(c_bl)
            bc.intconstbyte(len(beast_sids))
            for idx, sid in enumerate(beast_sids):
                bc.op(0x0F).op(0x10).intconstbyte(idx)
                bc.op(0x35).ref(prop_gsi_sid).ref(st_gsi).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(7)
                c_bs = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_cgs)
                bc.inst_var(prop_mm_cgs); bc.end_context(c_bs)
                bc.intconstbyte(sid)

        bc.mark("pre_gs")
        emit_fetch_gs(bc, L["GS"], 2, "pre_b")
        bc.jump_if_not("pre_b")
        bc.op(0x97).op(0x36)
        c_l0 = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
        bc.inst_var(prop_lsm); bc.end_context(c_l0)
        bc.intconstbyte(21).op(0x16)

        extra_ids = [(22, 19), (23, 16), (24, 15), (25, 23), (26, 22), (27, 21)]
        bc.jump_if_not("pre_ls_ok")
        bc.op(0x96).op(0x36)
        c_ll = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_ls)
        bc.inst_var(prop_ls); bc.end_context(c_ll)
        bc.intconstbyte(28).op(0x16)
        bc.op(0x0F).op(0x36)
        c_ls = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_ls)
        bc.inst_var(prop_ls); bc.end_context(c_ls)
        bc.intconstbyte(28)
        for slot_i, sid in extra_ids:
            bc.op(0x0F).op(0x35).ref(prop_lss_val_id).ref(st_lss).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(slot_i)
            ci = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_ls)
            bc.inst_var(prop_ls); bc.end_context(ci)
            bc.intconstbyte(sid)
            bc.op(0x0F).op(0x35).ref(prop_lss_val_idx).ref(st_lss).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(slot_i)
            cv = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_ls)
            bc.inst_var(prop_ls); bc.end_context(cv)
            bc.op(0x25)
        bc.mark("pre_ls_ok")

        bc.jump_if_not("pre_lsm_ok")
        bc.op(0x96).op(0x36)
        c_ml = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
        bc.inst_var(prop_lsm); bc.end_context(c_ml)
        bc.intconstbyte(28).op(0x16)
        bc.op(0x0F).op(0x36)
        c_ms = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
        bc.inst_var(prop_lsm); bc.end_context(c_ms)
        bc.intconstbyte(28)
        for slot_i, sid in extra_ids:
            bc.op(0x0F).op(0x35).ref(prop_lssmd_id).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(slot_i)
            cmi = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
            bc.inst_var(prop_lsm); bc.end_context(cmi)
            bc.intconstbyte(sid)
        bc.mark("pre_lsm_ok")

        diff_pairs = [(0, "Casual"), (1, "Normal"), (2, "Hardcore"), (3, "Insane")]
        for idx, oname, pairs in [
            (12, "HM",  [(0, "Horde 2.5"), (1, "Horde Frenzy"), (2, "Classic Horde"), (3, "Standard Horde")]),
            (8,  "HBF", [(0, "Yes"), (1, "No")]),
            (14, "HBC", [(0, "1"), (1, "2"), (2, "3"), (3, "4")]),
            (9,  "HBS", [(0, "Random"), (1, "Delta Squad"), (2, "Classic Delta"), (3, "Delta-Two"),
                         (4, "Carmine Squad"), (5, "Onyx Guards"), (6, "Old Guard"), (7, "Zeta Squad"), (8, "Custom")]),
            (10, "HBD", [(0, "Casual"), (1, "Normal"), (2, "Hardcore"), (3, "Insane"), (4, "Per-Bot")]),
            (13, "HD1", diff_pairs),
            (26, "HD2", diff_pairs),
            (11, "HD3", diff_pairs),
            (27, "HD4", diff_pairs),
        ]:
            emit_patch_lsm(bc, L["GS"], idx, oname, pairs)

        # Populate HC1..HC4 (indices 22..25) via a loop over C so OptionsMenu stays far under 65,535 B!
        for idx, oname in [(22, "HC1"), (23, "HC2"), (24, "HC3"), (25, "HC4")]:
            bc.op(0x0F).op(0x35).ref(prop_lss_name).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(idx)
            c_n = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
            bc.inst_var(prop_lsm); bc.end_context(c_n)
            bc.name_const(oname)

            bc.op(0x0F).op(0x36).op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(idx)
            c_vl = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
            bc.inst_var(prop_lsm); bc.end_context(c_vl)
            bc.intconstbyte(len(COG_BOT_CHARS))

        bc.op(0x0F).local_var(L["C"]).intconstbyte(22)
        bc.mark("pre_hc_lp")
        bc.jump_if_not("pre_b")
        bc.op(0x96).local_var(L["C"]).intconstbyte(26).op(0x16)
        for j, (vid, vname) in enumerate(COG_BOT_CHARS):
            bc.op(0x0F).op(0x35).ref(prop_i2s_id).ref(st_id2str).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(j)
            bc.op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).local_var(L["C"])
            c_vi = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
            bc.inst_var(prop_lsm); bc.end_context(c_vi)
            bc.intconstbyte(vid)

            bc.op(0x0F).op(0x35).ref(prop_i2s_name).ref(st_id2str).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(j)
            bc.op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).local_var(L["C"])
            c_vn = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
            bc.inst_var(prop_lsm); bc.end_context(c_vn)
            bc.name_const(vname)
        bc.op(0x0F).local_var(L["C"]).op(0x92).local_var(L["C"]).op(0x26).op(0x16)
        bc.jump("pre_hc_lp")

        bc.mark("pre_b")
        if include_beast:
            emit_fetch_gs(bc, L["GS"], 7, "sm_ret")
            bc.jump_if_not("sm_ret")
            bc.op(0x97).op(0x36)
            c_bl0 = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
            bc.inst_var(prop_lsm); bc.end_context(c_bl0)
            bc.intconstbyte(18).op(0x16)
            for idx, oname, pairs in [
                (17, "BeastModeVersion", [(0, "Beast 2.0"), (1, "Standard Beast")]),
                (8,  "BeastBotFill",     [(0, "Yes"), (1, "No")]),
                (14, "BeastBotCount",    [(0, "1"), (1, "2"), (2, "3"), (3, "4")]),
                (11, "BeastBotBehavior", [(0, "Escalation"), (1, "Random")]),
            ]:
                emit_patch_lsm(bc, L["GS"], idx, oname, pairs)
        bc.jump("sm_ret")

        # -------------------- NORMAL SYNC (R != 99) --------------------
        bc.mark("sm_normal")
        bc.jump_if_not("sm_ret")
        bc.op(0x77).inst_var(prop_fe_mmm).op(0x2A).op(0x16)

        def read_and_clamp(sid, var_key, max_val, default_val, vm_idx, tag, write_vm=True):
            bc.op(0x0F).local_var(L[var_key]).intconstbyte(default_val)
            c_g = bc.begin_context(lambda b: b.local_var(L["GS"]), ret_gssv)
            bc.virt_call("GetStringSettingValue").intconstbyte(sid).local_var(L[var_key]).op(0x16)
            bc.end_context(c_g)
            bc.jump_if_not(f"{tag}_hi")
            bc.op(0x96).local_var(L[var_key]).op(0x25).op(0x16)
            bc.jump(f"{tag}_fix")
            bc.mark(f"{tag}_hi")
            bc.jump_if_not(f"{tag}_ok")
            bc.op(0x97).local_var(L[var_key]).intconstbyte(max_val).op(0x16)
            bc.mark(f"{tag}_fix")
            bc.op(0x0F).local_var(L[var_key]).intconstbyte(default_val)
            c_s = bc.begin_context(lambda b: b.local_var(L["GS"]), 0)
            bc.virt_call("SetStringSettingValue").intconstbyte(sid).intconstbyte(default_val).op(0x28).op(0x16)
            bc.end_context(c_s)
            if write_vm:
                bc.op(0x0F).op(0x35).ref(prop_gsm_cur).ref(st_gsm).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(vm_idx)
                c_vm = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_vm)
                bc.inst_var(prop_mm_vm); bc.end_context(c_vm)
                bc.intconstbyte(default_val)
                bc.final_call(fn_fe_coss).intconstbyte(sid).intconstbyte(default_val).op(0x16)
            bc.mark(f"{tag}_ok")

        # Fetches MainMenuMovie.MenuData[screen_id].Options[row_idx] directly into P (ZERO O local!)
        def fetch_opt(screen_id, row_idx, skip_lbl):
            bc.op(0x0F).local_var(L["P"])
            c0 = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_mdata)
            bc.inst_var(prop_mm_mdata); bc.end_context(c0)
            bc.jump_if_not(skip_lbl); bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["P"])
            c1 = bc.begin_context(lambda b: b.local_var(L["P"]), ret_gfx_getelem)
            bc.final_call(fn_gfx_getelem).intconstbyte(screen_id).op(0x4A).op(0x16); bc.end_context(c1)
            bc.jump_if_not(skip_lbl); bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["P"])
            c2 = bc.begin_context(lambda b: b.local_var(L["P"]), ret_gfx_getobj)
            bc.final_call(fn_gfx_getobj).strconst("Options").op(0x4A).op(0x16); bc.end_context(c2)
            bc.jump_if_not(skip_lbl); bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)
            bc.op(0x0F).local_var(L["P"])
            c3 = bc.begin_context(lambda b: b.local_var(L["P"]), ret_gfx_getelem)
            bc.final_call(fn_gfx_getelem).intconstbyte(row_idx).op(0x4A).op(0x16); bc.end_context(c3)
            bc.jump_if_not(skip_lbl); bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)

        def set_str(member, text):
            cs = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
            bc.final_call(fn_gfx_setstr).strconst(member).strconst(text).op(0x4A).op(0x16); bc.end_context(cs)

        def set_idx(var_key):
            cf = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
            bc.final_call(fn_gfx_setflt).strconst("StepperSelectedIndex").raw(bytes([0x38, 0x3F])).local_var(L[var_key]).op(0x16); bc.end_context(cf)

        def set_dis_bool(is_disabled_true):
            cb = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
            bc.final_call(fn_gfx_setbool).strconst("bIsDisabled").op(0x27 if is_disabled_true else 0x28).op(0x16); bc.end_context(cb)

        def emit_row_lock(tag):
            """Lock row cleanly: bIsDisabled=true AND stash/hide StepperDataProvider so Scaleform
            never draws bright values or stale < > arrows on locked rows, and blocks Left/Right edits!"""
            set_dis_bool(True)
            end_l = f"lk_{tag}_e"
            bc.jump_if_not(end_l)
            bc.op(0x77)
            c_g1 = bc.begin_context(lambda b: b.local_var(L["P"]), ret_gfx_getobj)
            bc.final_call(fn_gfx_getobj).strconst("StepperDataProvider").op(0x4A).op(0x16); bc.end_context(c_g1)
            bc.op(0x2A).op(0x16)
            # Stash StepperDataProvider -> _SavedDP, then clear StepperDataProvider = None
            c_s1 = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
            bc.final_call(fn_gfx_setobj).strconst("_SavedDP")
            c_g2 = bc.begin_context(lambda b: b.local_var(L["P"]), ret_gfx_getobj)
            bc.final_call(fn_gfx_getobj).strconst("StepperDataProvider").op(0x4A).op(0x16); bc.end_context(c_g2)
            bc.op(0x16); bc.end_context(c_s1)
            c_s2 = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
            bc.final_call(fn_gfx_setobj).strconst("StepperDataProvider").op(0x2A).op(0x16); bc.end_context(c_s2)
            bc.op(0x0F).local_var(L["R"]).op(0x26)  # Mark dirty -> refresh list ONCE!
            bc.mark(end_l)

        def emit_row_unlock(tag):
            """Unlock row cleanly: bIsDisabled=false AND restore StepperDataProvider from _SavedDP if hidden."""
            set_dis_bool(False)
            end_u = f"ul_{tag}_e"
            bc.jump_if_not(end_u)
            bc.op(0x72)
            c_g1 = bc.begin_context(lambda b: b.local_var(L["P"]), ret_gfx_getobj)
            bc.final_call(fn_gfx_getobj).strconst("StepperDataProvider").op(0x4A).op(0x16); bc.end_context(c_g1)
            bc.op(0x2A).op(0x16)
            bc.jump_if_not(end_u)
            bc.op(0x77)
            c_g2 = bc.begin_context(lambda b: b.local_var(L["P"]), ret_gfx_getobj)
            bc.final_call(fn_gfx_getobj).strconst("_SavedDP").op(0x4A).op(0x16); bc.end_context(c_g2)
            bc.op(0x2A).op(0x16)
            c_s1 = bc.begin_context(lambda b: b.local_var(L["P"]), 0)
            bc.final_call(fn_gfx_setobj).strconst("StepperDataProvider")
            c_g3 = bc.begin_context(lambda b: b.local_var(L["P"]), ret_gfx_getobj)
            bc.final_call(fn_gfx_getobj).strconst("_SavedDP").op(0x4A).op(0x16); bc.end_context(c_g3)
            bc.op(0x16); bc.end_context(c_s1)
            bc.op(0x0F).local_var(L["R"]).op(0x26)  # Mark dirty -> refresh list ONCE!
            bc.mark(end_u)

        def set_dis_c_neg(tag):
            bc.jump_if_not(f"cn_{tag}_u")
            bc.op(0x96).local_var(L["C"]).op(0x25).op(0x16)
            emit_row_lock(tag); bc.jump(f"cn_{tag}_e")
            bc.mark(f"cn_{tag}_u"); emit_row_unlock(tag); bc.mark(f"cn_{tag}_e")

        def emit_switch_str(var_key, member, texts, prefix):
            end_lbl = f"{prefix}_e"
            for idx, txt in enumerate(texts):
                nxt = f"{prefix}_{idx+1}" if idx + 1 < len(texts) else end_lbl
                if idx + 1 < len(texts):
                    bc.jump_if_not(nxt)
                    bc.op(0x9A).local_var(L[var_key]).intconstbyte(idx).op(0x16)
                set_str(member, txt)
                if idx + 1 < len(texts):
                    bc.jump(end_lbl); bc.mark(nxt)
            bc.mark(end_lbl)

        def fetch_live_lbl(skip_lbl):
            for mnm in ("Nav", "lblToolTipBag", "lblToolTip"):
                src = (lambda b: b.inst_var(prop_fe_mmm)) if mnm == "Nav" else (lambda b: b.local_var(L["P"]))
                bc.op(0x0F).local_var(L["P"])
                cn = bc.begin_context(src, ret_gfx_getobj)
                bc.final_call(fn_gfx_getobj).strconst(mnm).op(0x4A).op(0x16); bc.end_context(cn)
                bc.jump_if_not(skip_lbl); bc.op(0x77).local_var(L["P"]).op(0x2A).op(0x16)

        # ==================== PART A: HORDE SCREEN 32 ====================
        emit_fetch_gs(bc, L["GS"], 2, "sm_beast")

        # 1. Game Mode (Id=20 -> Q, 0..3), Row 0 + Frenzy Wave Clamp + Live Tooltip R==2
        read_and_clamp(20, "Q", 3, 0, 5, "hc_m")
        fetch_opt(32, 0, "hr0_e"); set_idx("Q"); set_dis_bool(False); emit_switch_str("Q", "ToolTip", TT_H_MODE, "hr0t"); bc.mark("hr0_e")
        bc.jump_if_not("hc_r2c")
        bc.op(0x9A).local_var(L["R"]).intconstbyte(2).op(0x16)
        fetch_live_lbl("hc_r2c"); emit_switch_str("Q", "text", TT_H_MODE, "shlm")
        bc.mark("hc_r2c")
        # Clamp Starting Wave (18) to 0..11 when Horde Frenzy (Q == 1)
        bc.jump_if_not("hc_wd")
        bc.op(0x9A).local_var(L["Q"]).op(0x26).op(0x16)
        read_and_clamp(18, "Q", 11, 0, 4, "hc_w")
        bc.mark("hc_wd")

        for r_i, tt in [(1, TT_H_DIFF), (2, TT_H_WAVE), (3, TT_H_MAP), (4, TT_H_MUT)]:
            fetch_opt(32, r_i, f"hr{r_i}_e"); set_dis_bool(False); set_str("ToolTip", tt); bc.mark(f"hr{r_i}_e")

        # 2. Bot Fill (Id=8 -> Q) & Bot Count (Id=17 -> C; C = -1 when Bot Fill == No!)
        read_and_clamp(8,  "Q", 1, 0, 10, "hc_f")
        read_and_clamp(17, "C", 3, 3,  7, "hc_c")
        fetch_opt(32, 5, "hr5_e"); set_idx("Q"); set_dis_bool(False); set_str("ToolTip", TT_H_BFILL); bc.mark("hr5_e")
        fetch_opt(32, 6, "hr6_e"); set_idx("C"); set_str("ToolTip", TT_H_BCNT)
        bc.jump_if_not("hc_cn")
        bc.op(0x9A).local_var(L["Q"]).op(0x26).op(0x16)
        bc.op(0x0F).local_var(L["C"]).intconst(-1)
        bc.mark("hc_cn")
        set_dis_c_neg("h6"); bc.mark("hr6_e")

        # Clamp custom slots (reuse Q as scratch)
        max_char = len(COG_BOT_CHARS) - 1
        for sid, vm_idx, mx, df, tag in [
            (19, 0, max_char, 1, "hc1"), (16, 1, max_char, 2, "hc2"), (15, 2, max_char, 3, "hc3"), (23, 15, max_char, 4, "hc4"),
            (13, 8,  3, 1, "hd1"), (22, 13, 3, 1, "hd2"), (11, 12, 3, 1, "hd3"), (21, 14,  3, 1, "hd4"),
        ]:
            read_and_clamp(sid, "Q", mx, df, vm_idx, tag)

        # 3. Bot Squad (Id=9 -> Q): Live Tooltip R==3 FIRST, then Row 7 + Rows 9..12 (hide StepperDataProvider when locked!)
        read_and_clamp(9, "Q", 8, 1, 6, "hc_q")
        bc.jump_if_not("hc_r3d")
        bc.op(0x9A).local_var(L["R"]).intconstbyte(3).op(0x16)
        fetch_live_lbl("hc_r3d"); emit_switch_str("Q", "text", TT_H_BSQ, "shlq")
        bc.mark("hc_r3d")
        fetch_opt(32, 7, "hr7_e"); set_idx("Q"); emit_switch_str("Q", "ToolTip", TT_H_BSQ, "hr7t")
        set_dis_c_neg("h7"); bc.mark("hr7_e")
        for slot_i, row_i in enumerate((9, 10, 11, 12)):
            fetch_opt(32, row_i, f"hrc{slot_i}_e"); set_str("ToolTip", TT_H_BCHAR)
            bc.jump_if_not(f"hrc{slot_i}_dis"); bc.op(0x99).local_var(L["C"]).intconstbyte(slot_i).op(0x16)
            bc.jump_if_not(f"hrc{slot_i}_dis"); bc.op(0x9A).local_var(L["Q"]).intconstbyte(8).op(0x16)
            emit_row_unlock(f"hc{slot_i}"); bc.jump(f"hrc{slot_i}_e")
            bc.mark(f"hrc{slot_i}_dis"); emit_row_lock(f"hc{slot_i}"); bc.mark(f"hrc{slot_i}_e")

        # 4. Bot Difficulty (Id=10 -> Q): Live Tooltip R==4 FIRST, then Row 8 + Rows 13..16 (hide StepperDataProvider when locked!)
        read_and_clamp(10, "Q", 4, 1, 9, "hc_d")
        bc.jump_if_not("hc_r4d")
        bc.op(0x9A).local_var(L["R"]).intconstbyte(4).op(0x16)
        fetch_live_lbl("hc_r4d")
        bc.jump_if_not("sh_r4g"); bc.op(0x9A).local_var(L["Q"]).intconstbyte(4).op(0x16)
        set_str("text", TT_H_BDIFF_PER); bc.jump("hc_r4d")
        bc.mark("sh_r4g"); set_str("text", TT_H_BDIFF_GLOB)
        bc.mark("hc_r4d")
        fetch_opt(32, 8, "hr8_e"); set_idx("Q")
        bc.jump_if_not("hr8g"); bc.op(0x9A).local_var(L["Q"]).intconstbyte(4).op(0x16)
        set_str("ToolTip", TT_H_BDIFF_PER); bc.jump("hr8d")
        bc.mark("hr8g"); set_str("ToolTip", TT_H_BDIFF_GLOB); bc.mark("hr8d")
        set_dis_c_neg("h8"); bc.mark("hr8_e")
        for slot_i, row_i in enumerate((13, 14, 15, 16)):
            fetch_opt(32, row_i, f"hrd{slot_i}_e"); set_str("ToolTip", TT_H_BPDIFF)
            bc.jump_if_not(f"hrd{slot_i}_dis"); bc.op(0x99).local_var(L["C"]).intconstbyte(slot_i).op(0x16)
            bc.jump_if_not(f"hrd{slot_i}_dis"); bc.op(0x9A).local_var(L["Q"]).intconstbyte(4).op(0x16)
            emit_row_unlock(f"hd{slot_i}"); bc.jump(f"hrd{slot_i}_e")
            bc.mark(f"hrd{slot_i}_dis"); emit_row_lock(f"hd{slot_i}"); bc.mark(f"hrd{slot_i}_e")

        # UpdateListItem(32) ONLY on R==1 (initial load, Bot Fill toggle, or any row lock/unlock transition) — zero stepper flicker!
        bc.jump_if_not("sm_beast"); bc.op(0x9A).local_var(L["R"]).op(0x26).op(0x16)
        cu = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), 0)
        bc.virt_call("UpdateListItem").intconstbyte(32).op(0x16); bc.end_context(cu)

        # ==================== PART B: BEAST SCREEN 33 (COMPLETE PACK ONLY) ====================
        bc.mark("sm_beast")
        if include_beast:
            emit_fetch_gs(bc, L["GS"], 7, "sm_ret")
            read_and_clamp(24, "Q", 1, 0, 16, "bc_m", True)
            fetch_opt(33, 0, "br0_e"); set_idx("Q"); set_dis_bool(False)
            bc.jump_if_not("br0m0"); bc.op(0x9A).local_var(L["Q"]).op(0x26).op(0x16)
            set_str("ToolTip", TT_B_MODE_STD); bc.jump("br0_e")
            bc.mark("br0m0"); set_str("ToolTip", TT_B_MODE_B20); bc.mark("br0_e")
            bc.jump_if_not("sb_r5d"); bc.op(0x9A).local_var(L["R"]).intconstbyte(5).op(0x16)
            fetch_live_lbl("sb_r5d")
            bc.jump_if_not("sb5m0"); bc.op(0x9A).local_var(L["Q"]).op(0x26).op(0x16)
            set_str("text", TT_B_MODE_STD); bc.jump("sb_r5d")
            bc.mark("sb5m0"); set_str("text", TT_B_MODE_B20)
            bc.mark("sb_r5d")

            fetch_opt(33, 1, "br1_e"); set_dis_bool(False); set_str("ToolTip", TT_B_DIFF); bc.mark("br1_e")
            fetch_opt(33, 2, "br2_e"); set_dis_bool(False); set_str("ToolTip", TT_B_MAP); bc.mark("br2_e")

            read_and_clamp(8,  "Q", 1, 0, 10, "bc_f", True)
            read_and_clamp(17, "C", 3, 3,  7, "bc_c", True)
            fetch_opt(33, 3, "br3_e"); set_idx("Q"); set_dis_bool(False); set_str("ToolTip", TT_B_FILL); bc.mark("br3_e")
            fetch_opt(33, 4, "br4_e"); set_idx("C"); set_str("ToolTip", TT_B_CNT)
            bc.jump_if_not("bc_cn")
            bc.op(0x9A).local_var(L["Q"]).op(0x26).op(0x16)
            bc.op(0x0F).local_var(L["C"]).intconst(-1)
            bc.mark("bc_cn")
            set_dis_c_neg("b4"); bc.mark("br4_e")
            fetch_opt(33, 5, "br5_e"); set_str("ToolTip", TT_B_BDIFF); set_dis_c_neg("b5"); bc.mark("br5_e")

            read_and_clamp(11, "Q", 1, 0, 12, "bc_b", False)
            bc.jump_if_not("sb_r6d"); bc.op(0x9A).local_var(L["R"]).intconstbyte(6).op(0x16)
            fetch_live_lbl("sb_r6d")
            bc.jump_if_not("sb6q0"); bc.op(0x9A).local_var(L["Q"]).op(0x26).op(0x16)
            set_str("text", TT_B_BRND); bc.jump("sb_r6d")
            bc.mark("sb6q0"); set_str("text", TT_B_BESC)
            bc.mark("sb_r6d")
            fetch_opt(33, 6, "br6_e"); set_idx("Q"); set_dis_c_neg("b6")
            bc.jump_if_not("br6q0"); bc.op(0x9A).local_var(L["Q"]).op(0x26).op(0x16)
            set_str("ToolTip", TT_B_BRND); bc.jump("br6_e")
            bc.mark("br6q0"); set_str("ToolTip", TT_B_BESC); bc.mark("br6_e")

            bc.jump_if_not("sm_ret"); bc.op(0x9A).local_var(L["R"]).op(0x26).op(0x16)
            cub = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), 0)
            bc.virt_call("UpdateListItem").intconstbyte(33).op(0x16); bc.end_context(cub)

        bc.mark("sm_ret")

    sync_eid = reg_f15(
        "OptionsMenu", 0, 0x00020002, build_sync_menus,
        [
            ("R",  "A",    "int", None,         0x80),
            ("GS", "Game", "obj", cls_settings, 0),
            ("P",  "UI",   "obj", cls_gfxobj,   0),
            ("C",  "Op",   "int", None,         0),
            ("Q",  "Act",  "int", None,         0),
        ],
    )

    # --- Function 2: PreMainMenuConstruct() -> delegates to SyncMenus(99) (0 locals -> saves 136 B!) ---
    reg_f15("PreMainMenuConstruct", fn_fe_pre, 0x00020002, lambda bc, L: (
        bc.final_call(sync_eid).intconstbyte(99).op(0x16),
    ), [])

    # --- Function 3: PostWidgetInit() ---
    reg_f15("PostWidgetInit", fn_fe_pwi, 0x00020002, lambda bc, L: (
        bc.final_call(fn_fe_pwi).op(0x16),
        bc.final_call(sync_eid).op(0x26).op(0x16),
    ), [])

    # --- Function 4: OnCustomGameSettingsChanged() ---
    reg_f15("OnCustomGameSettingsChanged", fn_fe_ocgsc, 0x00020102, lambda bc, L: (
        bc.final_call(fn_fe_ocgsc).op(0x16),
        bc.final_call(sync_eid).op(0x26).op(0x16),
    ), [])

    # --- Function 5: Callback_OptionStepperChange(float OptionID, float OptionIndex) ---
    def build_cosc(bc, L):
        bc.final_call(fn_fe_cosc).local_var(L["OptionID"]).local_var(L["OptionIndex"]).op(0x16)

        def route(oid, rcode, nxt_lbl):
            bc.jump_if_not(nxt_lbl)
            bc.op(0x9A).raw(bytes([0x38, 0x44])).local_var(L["OptionID"]).intconstbyte(oid).op(0x16)
            bc.final_call(sync_eid).intconstbyte(rcode).op(0x16)
            bc.jump("c_done")
            bc.mark(nxt_lbl)

        route(8,  1, "c_17")
        route(17, 0, "c_20")
        route(20, 2, "c_9")
        route(9,  3, "c_10")
        route(10, 4, "c_b" if include_beast else "c_o")
        if include_beast:
            route(24, 5, "c_b11")
            route(11, 6, "c_o")
        bc.final_call(sync_eid).op(0x25).op(0x16)
        bc.mark("c_done")

    reg_f15(
        "Callback_OptionStepperChange", fn_fe_cosc, 0x00020002, build_cosc,
        [("OptionID", "A", "flt", None, 0x80), ("OptionIndex", "B", "flt", None, 0x80)],
    )

    # =========================================================================
    # EXP 29: UIScene_PregameLobbyContent (1 clean function!)
    #   GetGameDescription(bool bIG, bool bIM) -> string (4 locals, inlined GS!)
    #   Displays HORDE 2.5 / HORDE FRENZY / CLASSIC HORDE / BEAST 2.0
    # =========================================================================
    def emit_gs_inline(b, cfg_idx):
        b.dyn_cast(cls_settings)
        b.op(0x35).ref(prop_cfg_gs).ref(st_gs_cfg).raw(b"\x00\x00")
        b.op(0x10).intconstbyte(cfg_idx)
        c_cfg = b.begin_context(emit_ds_expr, prop_cfg_list)
        b.inst_var(prop_cfg_list); b.end_context(c_cfg)

    def emit_guard_gs(bc, cfg_idx, skip_lbl):
        bc.jump_if_not(skip_lbl)
        bc.op(0x97).op(0x36)
        c_len = bc.begin_context(emit_ds_expr, prop_cfg_list)
        bc.inst_var(prop_cfg_list); bc.end_context(c_len)
        bc.intconstbyte(cfg_idx).op(0x16)
        bc.jump_if_not(skip_lbl)
        bc.op(0x77); emit_gs_inline(bc, cfg_idx); bc.op(0x2A).op(0x16)

    def build_pregame_ggd(bc, L):
        bc.op(0x0F).local_var(L["ReturnValue"])
        bc.final_call(fn_pg_ggd).op(0x2D).local_var(L["bIG"]).op(0x2D).local_var(L["bIM"]).op(0x16)

        bc.jump_if_not("ggd_b")
        bc.op(0x7A).op(0x80).local_var(L["ReturnValue"]).intconstbyte(5).op(0x16).strconst("HORDE").op(0x16)
        emit_guard_gs(bc, 2, "ggd_done")
        bc.op(0x0F).local_var(L["M"]).op(0x25)
        c_hm = bc.begin_context(lambda b: emit_gs_inline(b, 2), ret_gssv)
        bc.virt_call("GetStringSettingValue").intconstbyte(20).local_var(L["M"]).op(0x16); bc.end_context(c_hm)
        for mv, title in [(0, "HORDE 2.5"), (1, "HORDE FRENZY"), (2, "CLASSIC HORDE")]:
            nxt = f"ggd_h{mv+1}"
            bc.jump_if_not(nxt)
            bc.op(0x9A).local_var(L["M"]).intconstbyte(mv).op(0x16)
            bc.op(0x0F).local_var(L["ReturnValue"])
            bc.op(0x70).strconst(title).op(0x7F).local_var(L["ReturnValue"]).intconstbyte(5).intconst(999).op(0x16).op(0x16)
            bc.jump("ggd_done")
            bc.mark(nxt)
        bc.jump("ggd_done")

        bc.mark("ggd_b")
        if include_beast:
            bc.jump_if_not("ggd_done")
            bc.op(0x7A).op(0x80).local_var(L["ReturnValue"]).intconstbyte(5).op(0x16).strconst("BEAST").op(0x16)
            emit_guard_gs(bc, 7, "ggd_done")
            bc.op(0x0F).local_var(L["M"]).op(0x25)
            c_bm = bc.begin_context(lambda b: emit_gs_inline(b, 7), ret_gssv)
            bc.virt_call("GetStringSettingValue").intconstbyte(24).local_var(L["M"]).op(0x16); bc.end_context(c_bm)
            bc.jump_if_not("ggd_done")
            bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
            bc.op(0x0F).local_var(L["ReturnValue"])
            bc.op(0x70).strconst("BEAST 2.0").op(0x7F).local_var(L["ReturnValue"]).intconstbyte(5).intconst(999).op(0x16).op(0x16)

        bc.mark("ggd_done")
        bc.op(0x04).local_var(L["ReturnValue"])

    ggd_eid = add_func(
        "GetGameDescription", fn_pg_ggd, 0, 0x00020002, build_pregame_ggd,
        [
            ("bIG",         "A",           "bool", None, 0x80),
            ("bIM",         "B",           "bool", None, 0x80),
            ("ReturnValue", "ReturnValue", "str",  None, 0x400580),
            ("M",           "MP",          "int",  None, 0),
        ],
        out_r=29, return_var_name="ReturnValue",
    )

    for eid in range(ec + 1, cur_ec + 1):
        export_table.extend(pending_entries[eid])

    # Update Exp 15 & Exp 29 FuncMaps
    body_15 = bytearray(d[exp15_soff : exp15_soff + exp15_ssz])
    assert struct.unpack_from(">i", body_15, 0x0C)[0] == 0 and struct.unpack_from(">I", body_15, 0x22)[0] == 0
    struct.pack_into(">i", body_15, 0x0C, prev_f)
    fm_list = list(reversed(exp15_funcs))
    struct.pack_into(">I", body_15, 0x22, len(fm_list))
    fm_blob = b"".join(struct.pack(">IIi", name_idx_map[n], 0, eid) for n, eid in fm_list)
    new_body_15 = bytes(body_15[:0x26]) + fm_blob + bytes(body_15[0x26:])
    off_15 = len(d); d.extend(new_body_15)
    struct.pack_into(">II", export_table, exp15_est + 32, len(new_body_15), off_15)

    body_29 = bytearray(d[exp29_soff : exp29_soff + exp29_ssz])
    assert struct.unpack_from(">i", body_29, 0x0C)[0] == 0 and struct.unpack_from(">I", body_29, 0x22)[0] == 0
    struct.pack_into(">i", body_29, 0x0C, ggd_eid)
    fm29_list = [("GetGameDescription", ggd_eid)]
    struct.pack_into(">I", body_29, 0x22, len(fm29_list))
    fm29_blob = b"".join(struct.pack(">IIi", name_idx_map[n], 0, eid) for n, eid in fm29_list)
    new_body_29 = bytes(body_29[:0x26]) + fm29_blob + bytes(body_29[0x26:])
    off_29 = len(d); d.extend(new_body_29)
    struct.pack_into(">II", export_table, exp29_est + 32, len(new_body_29), off_29)

    summary = bytearray(d[0:no])
    new_name_table = bytes(d[no:io]) + bytes(new_names_blob)
    new_imp_table = bytes(d[io:eo]) + bytes(new_imps_blob)
    new_io = no + len(new_name_table)
    new_eo = new_io + len(new_imp_table)
    tables_end = new_eo + len(export_table)
    print(f"  Header growth: names=+{len(new_names_blob)} B, imps=+{len(new_imps_blob)} B, exps=+{(cur_ec-ec)*68} B (total=+{len(new_names_blob)+len(new_imps_blob)+(cur_ec-ec)*68} B / {ths-dep_off} B slack)")
    assert tables_end <= ths, f"GearStart tables overflow TotalHeaderSize: 0x{tables_end:x} > 0x{ths:x} (+{tables_end-ths} B)"

    struct.pack_into(">7I", summary, hdr_counts_off, cur_nc, no, cur_ec, new_eo, cur_ic, new_io, 0)
    assert struct.unpack_from(">2I", summary, 0x59) == (ec, nc)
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
    print(f"  [OK] Exp 15 FuncMap: {len(fm_list)} functions | Exp 29 FuncMap: {len(fm29_list)} functions | Header slack: {ths - tables_end:,} bytes")
    return [n for n, _ in fm_list], [n for n, _ in fm29_list]


def self_validate(dst_path, expected_f15, expected_f29):
    print(f"\n=== INDEPENDENT BINARY VALIDATION: {os.path.basename(dst_path)} ===")
    with open(dst_path, "rb") as f:
        d = f.read()
    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12; _, pos = read_fstr(d, pos); pos += 4
    nc, no, ec, eo, ic, io, dep = struct.unpack_from(">7I", d, pos)
    assert ths == 0x30655 and dep == 0 and struct.unpack_from(">2I", d, 0x59) == (ec, nc)
    names = []; q = no
    for _ in range(nc):
        s, q = read_fstr(d, q); q += 8; names.append(s)
    assert q == io
    q = io + ic * 28
    assert q == eo
    exps = {}; q = eo
    for i in range(ec):
        cls_i, sup_i, out_i = struct.unpack_from(">iii", d, q); q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 20
        ssz, soff = struct.unpack_from(">II", d, q); q += 12
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        exps[i + 1] = (names[ni], cls_i, sup_i, out_i, ssz, soff)
    assert q <= ths

    fms = {}
    for cls_eid, exp_list, pfx in [(15, expected_f15, ""), (29, expected_f29, "Pregame.")]:
        b = d[exps[cls_eid][5] : exps[cls_eid][5] + exps[cls_eid][4]]
        ch = struct.unpack_from(">i", b, 0x0C)[0]
        fm_cnt = struct.unpack_from(">I", b, 0x22)[0]
        assert fm_cnt == len(exp_list)
        for k in range(fm_cnt):
            fni, _, fref = struct.unpack_from(">IIi", b, 0x26 + k * 12)
            fms[pfx + names[fni]] = fref
        seen = []; cur = ch
        while cur != 0:
            seen.append(exps[cur][0])
            cb = d[exps[cur][5] : exps[cur][5] + exps[cur][4]]
            cur = struct.unpack_from(">i", cb, 0x0C)[0]
        assert seen == exp_list, f"Exp {cls_eid} chain mismatch: {seen} != {exp_list}"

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
        print(f"  [OK] {fnm:28s} (Exp {fid:4d}): bbsz={bbsz:5d}, dssz={dssz:5d}, locals={lcnt:2d}, ends 0x53")
    print(f"  [OK] PASS! TotalHeaderSize slack = {ths - q:,} bytes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--complete-pack", action="store_true")
    ap.add_argument("--both", action="store_true")
    args = ap.parse_args()
    if args.both:
        f15, f29 = apply_horde_menu(SRC_GEARSTART, DST_STANDALONE, include_beast=False)
        self_validate(DST_STANDALONE, f15, f29)
        f15c, f29c = apply_horde_menu(SRC_GEARSTART, DST_COMPLETE, include_beast=True)
        self_validate(DST_COMPLETE, f15c, f29c)
    elif args.complete_pack:
        f15c, f29c = apply_horde_menu(SRC_GEARSTART, DST_COMPLETE, include_beast=True)
        self_validate(DST_COMPLETE, f15c, f29c)
    else:
        f15, f29 = apply_horde_menu(SRC_GEARSTART, DST_STANDALONE, include_beast=False)
        self_validate(DST_STANDALONE, f15, f29)
