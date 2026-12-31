"""
Beast 2.0 - Native BEAST > PRIVATE Menu Patcher (GearStart.xxx)
===============================================================
Patches uncompressed seekfree GearStart.xxx (UIScene_FrontEndContent, Exp 15)
with ZERO edits to startup-hashed GearGame.xxx and ZERO custom .swf authoring!

Expands BEAST > PRIVATE (Screen 33 / CustomGameSettings[7]) to 7 native rows:
  Row 0: GAME MODE       (Id=24: Beast 2.0 / Standard Beast)  [dynamic tooltip]
  Row 1: DIFFICULTY      (Id=22: Casual / Normal / Hardcore / Insane)
  Row 2: MAP SELECTION   (Id=65: Vote / Host Chooses)
  Row 3: BOT FILL        (Id= 8: Yes / No)                    [locks Rows 4-6 when No]
  Row 4: BOT COUNT       (Id=17: 1 / 2 / 3 / 4)
  Row 5: BOT DIFFICULTY  (Id=13: Casual / Normal / Hardcore / Insane)
  Row 6: BOT BEHAVIOR    (Id=11: Escalation / Random)         [dynamic tooltip]

All label/value edits apply ONLY to GearSiegeSettings (GameSettingsCfgList[7]),
leaving Versus & Horde menus 100% untouched!
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patch_beast_bots import UE3BC, build_export_entry_68, read_fstr, self_test_builder

SRC_GEARSTART = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\uncompressed\GearStart.xxx"
DST_GEARSTART = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite\GearGame\CookedXbox360\GearStart.xxx"

TT_MODE_B20 = (
    "Beast 2.0: Expanded 20-unit roster featuring playable Lambent, General RAAM, "
    "custom mutation kits, and upgraded Locust combat."
)
TT_MODE_STD = (
    "Standard Beast: Classic Gears of War 3 Beast Mode. Tear through 12 waves of COG "
    "fortifications using the original Locust roster."
)
TT_DIFF = "Select the combat difficulty of enemy Stranded, COG defenders, and Heroes."
TT_MAP = "Choose whether the host selects the map or players vote between maps."
TT_BOT_FILL = (
    "Fill empty squad slots with friendly AI Locust teammates. "
    "Supported in both Standard Beast and Beast 2.0."
)
TT_BOT_COUNT = (
    "Set how many friendly AI teammates join your squad. "
    "Automatically capped by open player slots (5 total max)."
)
TT_BOT_DIFF = (
    "Controls the aggression, accuracy, and combat effectiveness of "
    "friendly AI teammates."
)
TT_BEHAV_ESC = (
    "Escalation: AI teammates progress naturally through Locust tiers as waves advance, "
    "keeping early rounds balanced."
)
TT_BEHAV_RND = (
    "Random: AI teammates spawn as unpredictable units from the active mode's "
    "roster on any wave."
)


def apply_gearstart_menu(src_path=SRC_GEARSTART, dst_path=DST_GEARSTART):
    self_test_builder()
    print(f"\n=== Patching {os.path.basename(src_path)} for Native Beast 2.0 Private Menu ===")
    with open(src_path, "rb") as f:
        d = bytearray(f.read())

    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0, "Source GearStart.xxx must be uncompressed!"
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", d, pos)
    assert ths == 0x30655, f"Unexpected GearStart TotalHeaderSize: 0x{ths:x}"
    assert dep_off == 0x2eeb5, f"Unexpected GearStart DependsOff: 0x{dep_off:x}"
    assert all(b == 0 for b in d[dep_off:ths]), "GearStart DependsMap unexpectedly non-empty!"

    # Parse NameTable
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
    std_nf = name_flags[name_idx_map["None"]]
    none_ni = name_idx_map["None"]

    # Parse ImportTable
    imp_by_key = {}
    q = io
    for i in range(ic):
        _, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", d, q); q += 28
        imp_by_key[(names[cn_i], out_i, names[on_i])] = -(i + 1)
    assert q == eo

    core_pkg = imp_by_key[("Package", 0, "Core")]
    eng_pkg = imp_by_key[("Package", 0, "Engine")]
    gg_pkg = imp_by_key[("Package", 0, "GearGame")]
    gfx_pkg = imp_by_key[("Package", 0, "GFxUI")]
    cls_fe = imp_by_key[("Class", gg_pkg, "UIScene_FrontEnd")]
    assert (core_pkg, eng_pkg, gg_pkg, gfx_pkg, cls_fe) == (-117, -118, -121, -122, -87)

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

    # Ensure all FName literals & symbols needed for Beast 2.0 menu
    for nm in (
        # Our 6 UFunctions on UIScene_FrontEndContent + 1 on UIScene_PregameLobbyContent
        "PatchOneSiegeSettings", "SyncBeastMenuUI",
        "PreMainMenuConstruct", "PostWidgetInit",
        "OnCustomGameSettingsChanged", "Callback_OptionStepperChange",
        "GetGameDescription", "bIncludeGametype", "bIncludeMapname", "ReturnValue",
        # Option keys (GearGame.int [GameSettingsOptions])
        "BeastModeVersion", "BeastBotFill", "BeastBotCount", "BeastBotBehavior",
        # Option value display FNames (shown directly inside native steppers!)
        "Beast 2.0", "Standard Beast",
        "Yes", "No",
        "1", "2", "3", "4",
        "Escalation", "Random",
        # Function calls / locals
        "GetStringSettingValue", "SetStringSettingValue", "UpdateListItem",
        "GS", "DS", "Opts", "Opt", "V", "F", "M", "B", "RM", "OptionID", "OptionIndex",
    ):
        ensure_name(nm)

    # Core property & function classes
    cls_func = ensure_import("Class", core_pkg, "Function")
    cls_int = ensure_import("Class", core_pkg, "IntProperty")
    cls_flt = ensure_import("Class", core_pkg, "FloatProperty")
    cls_bool = ensure_import("Class", core_pkg, "BoolProperty")
    cls_str = ensure_import("Class", core_pkg, "StrProperty")
    cls_obj = ensure_import("Class", core_pkg, "ObjectProperty")

    # Engine.UIRoot / UIDataStore / Settings imports
    cls_uiroot = ensure_import("Class", eng_pkg, "UIRoot")
    fn_srd = ensure_import("Function", cls_uiroot, "StaticResolveDataStore")
    ret_srd = ensure_import("ObjectProperty", fn_srd, "ReturnValue")
    cls_ds_base = ensure_import("Class", eng_pkg, "UIDataStore")
    prop_ds_tag = ensure_import("NameProperty", cls_ds_base, "Tag")
    cls_ds_ogs = ensure_import("Class", eng_pkg, "UIDataStore_OnlineGameSettings")
    prop_cfg_list = ensure_import("ArrayProperty", cls_ds_ogs, "GameSettingsCfgList")
    st_gs_cfg = ensure_import("ScriptStruct", cls_ds_ogs, "GameSettingsCfg")
    prop_cfg_gs = ensure_import("ObjectProperty", st_gs_cfg, "GameSettings")

    cls_settings = ensure_import("Class", eng_pkg, "Settings")
    prop_lsm = ensure_import("ArrayProperty", cls_settings, "LocalizedSettingsMappings")
    st_lssmd = ensure_import("ScriptStruct", cls_settings, "LocalizedStringSettingMetaData")
    prop_lss_name = ensure_import("NameProperty", st_lssmd, "Name")
    prop_lss_vals = ensure_import("ArrayProperty", st_lssmd, "ValueMappings")
    st_id2str = ensure_import("ScriptStruct", cls_settings, "IdToStringMapping")
    prop_i2s_id = ensure_import("IntProperty", st_id2str, "Id")
    prop_i2s_name = ensure_import("NameProperty", st_id2str, "Name")
    fn_gssv = ensure_import("Function", cls_settings, "GetStringSettingValue")
    ret_gssv = ensure_import("BoolProperty", fn_gssv, "ReturnValue")

    # GFxUI.GFxObject imports
    cls_gfxobj = ensure_import("Class", gfx_pkg, "GFxObject")
    fn_gfx_getelem = ensure_import("Function", cls_gfxobj, "GetElementObject")
    ret_gfx_getelem = ensure_import("ObjectProperty", fn_gfx_getelem, "ReturnValue")
    fn_gfx_getobj = ensure_import("Function", cls_gfxobj, "GetObject")
    ret_gfx_getobj = ensure_import("ObjectProperty", fn_gfx_getobj, "ReturnValue")
    fn_gfx_setstr = ensure_import("Function", cls_gfxobj, "SetString")
    fn_gfx_setbool = ensure_import("Function", cls_gfxobj, "SetBool")
    fn_gfx_setflt = ensure_import("Function", cls_gfxobj, "SetFloat")

    # GearGame classes & members
    cls_guds = ensure_import("Class", gg_pkg, "GearUIDataStore_GameSettings")
    cls_siege_gs = ensure_import("Class", gg_pkg, "GearSiegeSettings")
    cls_mm = ensure_import("Class", gg_pkg, "UIWidget_MainMenu")
    prop_mm_cgs = ensure_import("ArrayProperty", cls_mm, "CustomGameSettings")
    st_gsi = ensure_import("ScriptStruct", cls_mm, "GameSettingInfo")
    prop_gsi_sid = ensure_import("ArrayProperty", st_gsi, "SettingId")
    prop_mm_mdata = ensure_import("ObjectProperty", cls_mm, "MenuData")
    prop_mm_vm = ensure_import("ArrayProperty", cls_mm, "VersusMappings")
    st_gsm = ensure_import("ScriptStruct", cls_mm, "GearSettingsMapping")
    prop_gsm_cur = ensure_import("IntProperty", st_gsm, "CurrValue")

    prop_fe_mmm = ensure_import("ObjectProperty", cls_fe, "MainMenuMovie")
    fn_fe_pwi = ensure_import("Function", cls_fe, "PostWidgetInit")
    fn_fe_ocgsc = ensure_import("Function", cls_fe, "OnCustomGameSettingsChanged")
    fn_fe_cosc = ensure_import("Function", cls_fe, "Callback_OptionStepperChange")
    fn_fe_coss = ensure_import("Function", cls_fe, "ChangeOptionStepperSelection")

    cls_pregame = imp_by_key[("Class", gg_pkg, "UIScene_PregameLobby")]
    fn_pg_ggd = ensure_import("Function", cls_pregame, "GetGameDescription")

    # Locate Export 15 (UClass UIScene_FrontEndContent) and Export 29 (UClass UIScene_PregameLobbyContent)
    q = eo
    exp15_est = exp15_soff = exp15_ssz = None
    exp29_est = exp29_soff = exp29_ssz = None
    for i in range(ec):
        est = q
        q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", d, q); q += 8 + 4
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        if i + 1 == 15:
            assert names[ni] == "UIScene_FrontEndContent"
            exp15_est = est - eo
            exp15_soff, exp15_ssz = soff, ssz
        elif i + 1 == 29:
            assert names[ni] == "UIScene_PregameLobbyContent"
            exp29_est = est - eo
            exp29_soff, exp29_ssz = soff, ssz
    exp_tbl_end = q
    assert exp_tbl_end == dep_off
    export_table = bytearray(d[eo:exp_tbl_end])
    assert exp15_est is not None and exp15_ssz == 74
    assert exp29_est is not None and exp29_ssz == 74

    # Monotonic NetIndex above existing max (3052)
    next_ni = 3200
    cur_ec = ec
    pending_entries = {}

    def alloc_exp():
        nonlocal cur_ec, next_ni
        cur_ec += 1
        next_ni += 1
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
        loc_ids = {}
        loc_meta = []
        for lnm, kind, extra, lflags in spec_locals:
            leid, lni = alloc_exp()
            loc_ids[lnm] = leid
            loc_meta.append((leid, lni, lnm, kind, extra, lflags))

        first_child = loc_meta[0][0] if loc_meta else 0
        for idx, (leid, lni, lnm, kind, extra, lflags) in enumerate(loc_meta):
            nxt_l = loc_meta[idx + 1][0] if idx + 1 < len(loc_meta) else 0
            body, cls_r = mk_prop_body(kind, lni, nxt_l, extra, lflags)
            off = len(d)
            d.extend(body)
            pending_entries[leid] = build_export_entry_68(
                cls_r, 0, fn_eid, name_idx_map[lnm], 0, 0, 0x00070004, 0, len(body), off
            )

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
        pending_entries[fn_eid] = build_export_entry_68(
            cls_func, sup_r, out_r, name_idx_map[nm], 0, 0, 0x00070004, 0, len(fn_body), fn_off
        )
        print(f"  + UFunction Exp {fn_eid} {nm:28s} (Out={out_r}): bbsz={mem_sz:4d}, dssz={disk_sz:4d}, locals={len(loc_meta)}")
        return fn_eid

    # Helper to emit: DS = UIDataStore_OnlineGameSettings(class'UIRoot'.static.StaticResolveDataStore(class'GearUIDataStore_GameSettings'.default.Tag, None));
    #                 if (DS != None && DS.GameSettingsCfgList.Length > 7) GS = GearSiegeSettings(DS.GameSettingsCfgList[7].GameSettings);
    def emit_resolve_siege_gs(bc, L, skip_lbl):
        # DS = UIDataStore_OnlineGameSettings(class'UIRoot'.static.StaticResolveDataStore(class'GearUIDataStore_GameSettings'.default.Tag, None));
        bc.op(0x0F).local_var(L["DS"]).dyn_cast(cls_ds_ogs)
        # EX_ClassContext on UIRoot
        bc.op(0x12).obj_const(cls_uiroot)
        wskip_pos = len(bc.buf)
        bc.raw(b"\x00\x00").ref(ret_srd).op(0x00)
        after_srd = bc.mem
        bc.final_call(fn_srd)
        # arg0: class'GearUIDataStore_GameSettings'.default.Tag
        bc.op(0x12).obj_const(cls_guds).raw(b"\x00\x09").ref(prop_ds_tag).op(0x00).op(0x02).ref(prop_ds_tag)
        # arg1: None
        bc.op(0x2A).op(0x16)
        struct.pack_into(">H", bc.buf, wskip_pos, bc.mem - after_srd)

        # if (DS == None) goto skip_lbl
        bc.jump_if_not(skip_lbl)
        bc.op(0x77).local_var(L["DS"]).op(0x2A).op(0x16)
        # if (DS.GameSettingsCfgList.Length <= 7) goto skip_lbl  [0x97 = >]
        bc.jump_if_not(skip_lbl)
        bc.op(0x97).op(0x36)
        c_len = bc.begin_context(lambda b: b.local_var(L["DS"]), prop_cfg_list)
        bc.inst_var(prop_cfg_list)
        bc.end_context(c_len)
        bc.intconstbyte(7).op(0x16)

        # GS = GearSiegeSettings(DS.GameSettingsCfgList[7].GameSettings);
        bc.op(0x0F).local_var(L["GS"]).dyn_cast(cls_siege_gs)
        bc.op(0x35).ref(prop_cfg_gs).ref(st_gs_cfg).raw(b"\x00\x00")
        bc.op(0x10).intconstbyte(7)
        c_cfg = bc.begin_context(lambda b: b.local_var(L["DS"]), prop_cfg_list)
        bc.inst_var(prop_cfg_list)
        bc.end_context(c_cfg)
        # if (GS == None) goto skip_lbl
        bc.jump_if_not(skip_lbl)
        bc.op(0x77).local_var(L["GS"]).op(0x2A).op(0x16)

    # --- Function 1: PatchOneSiegeSettings(GearSiegeSettings GS) ---
    # Rewrites ONLY GearSiegeSettings.LocalizedSettingsMappings slots 17, 8, 14, 11!
    def build_patch_gs(bc, L):
        bc.jump_if_not("pgs_ret")
        bc.op(0x77).local_var(L["GS"]).op(0x2A).op(0x16)
        bc.jump_if_not("pgs_ret")
        bc.op(0x97).op(0x36)
        c_l0 = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
        bc.inst_var(prop_lsm)
        bc.end_context(c_l0)
        bc.intconstbyte(18).op(0x16)

        def patch_slot(map_idx, opt_name, val_pairs):
            # GS.LocalizedSettingsMappings[map_idx].Name = opt_name;
            bc.op(0x0F).op(0x35).ref(prop_lss_name).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(map_idx)
            c_n = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
            bc.inst_var(prop_lsm)
            bc.end_context(c_n)
            bc.name_const(opt_name)

            # GS.LocalizedSettingsMappings[map_idx].ValueMappings.Length = len(val_pairs);
            bc.op(0x0F).op(0x36).op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(map_idx)
            c_vl = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
            bc.inst_var(prop_lsm)
            bc.end_context(c_vl)
            bc.intconstbyte(len(val_pairs))

            for j, (vid, vname) in enumerate(val_pairs):
                # ...ValueMappings[j].Id = vid;
                bc.op(0x0F).op(0x35).ref(prop_i2s_id).ref(st_id2str).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(j)
                bc.op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(map_idx)
                c_vi = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
                bc.inst_var(prop_lsm)
                bc.end_context(c_vi)
                bc.intconstbyte(vid)

                # ...ValueMappings[j].Name = vname;
                bc.op(0x0F).op(0x35).ref(prop_i2s_name).ref(st_id2str).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(j)
                bc.op(0x35).ref(prop_lss_vals).ref(st_lssmd).raw(b"\x00\x01")
                bc.op(0x10).intconstbyte(map_idx)
                c_vn = bc.begin_context(lambda b: b.local_var(L["GS"]), prop_lsm)
                bc.inst_var(prop_lsm)
                bc.end_context(c_vn)
                bc.name_const(vname)

        # [17] Id=24: GAME MODE
        patch_slot(17, "BeastModeVersion", [(0, "Beast 2.0"), (1, "Standard Beast")])
        # [8]  Id= 8: BOT FILL
        patch_slot(8, "BeastBotFill", [(0, "Yes"), (1, "No")])
        # [14] Id=17: BOT COUNT
        patch_slot(14, "BeastBotCount", [(0, "1"), (1, "2"), (2, "3"), (3, "4")])
        # [11] Id=11: BOT BEHAVIOR
        patch_slot(11, "BeastBotBehavior", [(0, "Escalation"), (1, "Random")])
        bc.mark("pgs_ret")

    patch_gs_eid = add_func(
        "PatchOneSiegeSettings", 0, 0, 0x00020002, build_patch_gs,
        [("GS", "obj", cls_siege_gs, 0x80)],
    )

    # --- Function 2: SyncBeastMenuUI() ---
    # Clamps legacy profile values, assigns all 7 on-select tooltips (dynamic for Game Mode & Bot Behavior),
    # greys out & disables Bot Count / Bot Difficulty / Bot Behavior when Bot Fill == No, and refreshes Screen 33!
    def build_sync_ui(bc, L):
        bc.jump_if_not("sync_ret")
        bc.op(0x77).inst_var(prop_fe_mmm).op(0x2A).op(0x16)

        emit_resolve_siege_gs(bc, L, "sync_ret")
        # Ensure GearSiegeSettings mappings are always patched
        bc.final_call(patch_gs_eid).local_var(L["GS"]).op(0x16)

        def read_and_clamp(sid, var_key, max_val, default_val, vm_idx, tag):
            # V = default_val; GS.GetStringSettingValue(sid, V);
            bc.op(0x0F).local_var(L[var_key]).intconstbyte(default_val)
            c_g = bc.begin_context(lambda b: b.local_var(L["GS"]), ret_gssv)
            bc.virt_call("GetStringSettingValue").intconstbyte(sid).local_var(L[var_key]).op(0x16)
            bc.end_context(c_g)
            # if (V < 0 || V > max_val) { V = default_val; GS.SetStringSettingValue(sid, default_val, false);
            #   MainMenuMovie.VersusMappings[vm_idx].CurrValue = default_val;
            #   ChangeOptionStepperSelection(sid, default_val); }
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
            bc.op(0x0F).op(0x35).ref(prop_gsm_cur).ref(st_gsm).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(vm_idx)
            c_vm = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_vm)
            bc.inst_var(prop_mm_vm)
            bc.end_context(c_vm)
            bc.intconstbyte(default_val)
            bc.final_call(fn_fe_coss).intconstbyte(sid).intconstbyte(default_val).op(0x16)
            bc.mark(f"{tag}_ok")

        # Read & clamp: M=GameMode(24), F=BotFill(8), V=BotCount(17), B=BotBehavior(11)
        read_and_clamp(24, "M", 1, 0, 16, "cl_m")
        read_and_clamp(8,  "F", 1, 0, 10, "cl_f")
        read_and_clamp(17, "V", 3, 3,  7, "cl_c")
        read_and_clamp(11, "B", 1, 0, 12, "cl_b")

        # Opts = MainMenuMovie.MenuData.GetElementObject(33, None).GetObject("Options", None);
        bc.op(0x0F).local_var(L["Opts"])
        c_o0 = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_mdata)
        bc.inst_var(prop_mm_mdata)
        bc.end_context(c_o0)
        bc.jump_if_not("sync_ret")
        bc.op(0x77).local_var(L["Opts"]).op(0x2A).op(0x16)

        bc.op(0x0F).local_var(L["Opts"])
        c_o1 = bc.begin_context(lambda b: b.local_var(L["Opts"]), ret_gfx_getelem)
        bc.final_call(fn_gfx_getelem).intconstbyte(33).op(0x4A).op(0x16)
        bc.end_context(c_o1)
        bc.jump_if_not("sync_ret")
        bc.op(0x77).local_var(L["Opts"]).op(0x2A).op(0x16)

        bc.op(0x0F).local_var(L["Opts"])
        c_o2 = bc.begin_context(lambda b: b.local_var(L["Opts"]), ret_gfx_getobj)
        bc.final_call(fn_gfx_getobj).strconst("Options").op(0x4A).op(0x16)
        bc.end_context(c_o2)
        bc.jump_if_not("sync_ret")
        bc.op(0x77).local_var(L["Opts"]).op(0x2A).op(0x16)

        def fetch_opt(row_idx, skip_lbl):
            bc.op(0x0F).local_var(L["Opt"])
            c_e = bc.begin_context(lambda b: b.local_var(L["Opts"]), ret_gfx_getelem)
            bc.final_call(fn_gfx_getelem).intconstbyte(row_idx).op(0x4A).op(0x16)
            bc.end_context(c_e)
            bc.jump_if_not(skip_lbl)
            bc.op(0x77).local_var(L["Opt"]).op(0x2A).op(0x16)

        def set_opt_str(member, text):
            c_s = bc.begin_context(lambda b: b.local_var(L["Opt"]), 0)
            bc.final_call(fn_gfx_setstr).strconst(member).strconst(text).op(0x4A).op(0x16)
            bc.end_context(c_s)

        def set_opt_idx(var_key):
            c_f = bc.begin_context(lambda b: b.local_var(L["Opt"]), 0)
            bc.final_call(fn_gfx_setflt).strconst("StepperSelectedIndex").raw(bytes([0x38, 0x3F])).local_var(L[var_key]).op(0x16)
            bc.end_context(c_f)

        def set_opt_disabled_from_F(tag):
            # Opt.SetBool("bIsDisabled", F == 1);
            c_b = bc.begin_context(lambda b: b.local_var(L["Opt"]), 0)
            bc.final_call(fn_gfx_setbool).strconst("bIsDisabled")
            bc.op(0x9A).local_var(L["F"]).op(0x26).op(0x16)
            bc.op(0x16)
            bc.end_context(c_b)

        # Row 0: GAME MODE (dynamic tooltip!)
        fetch_opt(0, "r0_end")
        set_opt_idx("M")
        bc.jump_if_not("r0_b20")
        bc.op(0x9A).local_var(L["M"]).op(0x26).op(0x16)
        set_opt_str("ToolTip", TT_MODE_STD)
        bc.jump("r0_end")
        bc.mark("r0_b20")
        set_opt_str("ToolTip", TT_MODE_B20)
        bc.mark("r0_end")

        # Row 1: DIFFICULTY
        fetch_opt(1, "r1_end")
        set_opt_str("ToolTip", TT_DIFF)
        bc.mark("r1_end")

        # Row 2: MAP SELECTION
        fetch_opt(2, "r2_end")
        set_opt_str("ToolTip", TT_MAP)
        bc.mark("r2_end")

        # Row 3: BOT FILL
        fetch_opt(3, "r3_end")
        set_opt_idx("F")
        set_opt_str("ToolTip", TT_BOT_FILL)
        bc.mark("r3_end")

        # Row 4: BOT COUNT (locked when Bot Fill == No)
        fetch_opt(4, "r4_end")
        set_opt_idx("V")
        set_opt_str("ToolTip", TT_BOT_COUNT)
        set_opt_disabled_from_F("r4")
        bc.mark("r4_end")

        # Row 5: BOT DIFFICULTY (locked when Bot Fill == No)
        fetch_opt(5, "r5_end")
        set_opt_str("ToolTip", TT_BOT_DIFF)
        set_opt_disabled_from_F("r5")
        bc.mark("r5_end")

        # Row 6: BOT BEHAVIOR (dynamic tooltip + locked when Bot Fill == No)
        fetch_opt(6, "r6_end")
        set_opt_idx("B")
        set_opt_disabled_from_F("r6")
        bc.jump_if_not("r6_esc")
        bc.op(0x9A).local_var(L["B"]).op(0x26).op(0x16)
        set_opt_str("ToolTip", TT_BEHAV_RND)
        bc.jump("r6_end")
        bc.mark("r6_esc")
        set_opt_str("ToolTip", TT_BEHAV_ESC)
        bc.mark("r6_end")

        # RefreshMode (RM):
        #   1 = Rebuild Screen 33 list (PostWidgetInit / OnCustomGameSettingsChanged / Bot Fill toggled -> grey-out lock!)
        #   2 = Game Mode toggled -> live-update lblToolTip.text ONLY (ZERO UpdateListItem flicker!)
        #   3 = Bot Behavior toggled -> live-update lblToolTip.text ONLY (ZERO UpdateListItem flicker!)
        #   0 = Other stepper toggled -> NO UpdateListItem call (ZERO flicker!)
        bc.jump_if_not("chk_live_tt")
        bc.op(0x9A).local_var(L["RM"]).op(0x26).op(0x16)
        c_up = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), 0)
        bc.virt_call("UpdateListItem").intconstbyte(33).op(0x16)
        bc.end_context(c_up)
        bc.jump("sync_ret")

        bc.mark("chk_live_tt")
        # If RM == 2 (Game Mode) or RM == 3 (Bot Behavior), update MainMenuMovie.Nav.lblToolTipBag.lblToolTip.text live!
        bc.jump_if_not("sync_ret")
        bc.op(0x99).local_var(L["RM"]).intconstbyte(2).op(0x16)
        # Opt = MainMenuMovie.GetObject("Nav", None).GetObject("lblToolTipBag", None).GetObject("lblToolTip", None);
        bc.op(0x0F).local_var(L["Opt"])
        c_n0 = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), ret_gfx_getobj)
        bc.final_call(fn_gfx_getobj).strconst("Nav").op(0x4A).op(0x16)
        bc.end_context(c_n0)
        bc.jump_if_not("sync_ret")
        bc.op(0x77).local_var(L["Opt"]).op(0x2A).op(0x16)

        bc.op(0x0F).local_var(L["Opt"])
        c_n1 = bc.begin_context(lambda b: b.local_var(L["Opt"]), ret_gfx_getobj)
        bc.final_call(fn_gfx_getobj).strconst("lblToolTipBag").op(0x4A).op(0x16)
        bc.end_context(c_n1)
        bc.jump_if_not("sync_ret")
        bc.op(0x77).local_var(L["Opt"]).op(0x2A).op(0x16)

        bc.op(0x0F).local_var(L["Opt"])
        c_n2 = bc.begin_context(lambda b: b.local_var(L["Opt"]), ret_gfx_getobj)
        bc.final_call(fn_gfx_getobj).strconst("lblToolTip").op(0x4A).op(0x16)
        bc.end_context(c_n2)
        bc.jump_if_not("sync_ret")
        bc.op(0x77).local_var(L["Opt"]).op(0x2A).op(0x16)

        # If RM == 2 (Game Mode): set live text for Beast 2.0 vs Standard Beast
        bc.jump_if_not("live_tt_behav")
        bc.op(0x9A).local_var(L["RM"]).intconstbyte(2).op(0x16)
        bc.jump_if_not("live_tt_m0")
        bc.op(0x9A).local_var(L["M"]).op(0x26).op(0x16)
        set_opt_str("text", TT_MODE_STD)
        bc.jump("sync_ret")
        bc.mark("live_tt_m0")
        set_opt_str("text", TT_MODE_B20)
        bc.jump("sync_ret")

        # Else RM == 3 (Bot Behavior): set live text for Escalation vs Random
        bc.mark("live_tt_behav")
        bc.jump_if_not("live_tt_b0")
        bc.op(0x9A).local_var(L["B"]).op(0x26).op(0x16)
        set_opt_str("text", TT_BEHAV_RND)
        bc.jump("sync_ret")
        bc.mark("live_tt_b0")
        set_opt_str("text", TT_BEHAV_ESC)
        bc.mark("sync_ret")

    sync_ui_eid = add_func(
        "SyncBeastMenuUI", 0, patch_gs_eid, 0x00020002, build_sync_ui,
        [
            ("RM",   "int", None,         0x80),
            ("DS",   "obj", cls_ds_ogs,   0),
            ("GS",   "obj", cls_siege_gs, 0),
            ("Opts", "obj", cls_gfxobj,   0),
            ("Opt",  "obj", cls_gfxobj,   0),
            ("M",    "int", None,         0),
            ("F",    "int", None,         0),
            ("V",    "int", None,         0),
            ("B",    "int", None,         0),
        ],
    )

    # --- Function 3: PreMainMenuConstruct() override ---
    # Fires right before MainMenuMovie.SubPostWidgetInit() builds all menu screens!
    def build_pre_construct(bc, L):
        bc.jump_if_not("pre_gs")
        bc.op(0x77).inst_var(prop_fe_mmm).op(0x2A).op(0x16)
        bc.jump_if_not("pre_gs")
        bc.op(0x97).op(0x36)
        c_cl = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_cgs)
        bc.inst_var(prop_mm_cgs)
        bc.end_context(c_cl)
        bc.intconstbyte(7).op(0x16)

        # MainMenuMovie.CustomGameSettings[7].SettingId.Length = 7;
        bc.op(0x0F).op(0x36).op(0x35).ref(prop_gsi_sid).ref(st_gsi).raw(b"\x00\x01")
        bc.op(0x10).intconstbyte(7)
        c_l = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_cgs)
        bc.inst_var(prop_mm_cgs)
        bc.end_context(c_l)
        bc.intconstbyte(7)

        # SettingId = [24, 22, 65, 8, 17, 13, 11]
        for idx, sid in enumerate((24, 22, 65, 8, 17, 13, 11)):
            bc.op(0x0F).op(0x10).intconstbyte(idx)
            bc.op(0x35).ref(prop_gsi_sid).ref(st_gsi).raw(b"\x00\x01")
            bc.op(0x10).intconstbyte(7)
            c_s = bc.begin_context(lambda b: b.inst_var(prop_fe_mmm), prop_mm_cgs)
            bc.inst_var(prop_mm_cgs)
            bc.end_context(c_s)
            bc.intconstbyte(sid)

        bc.mark("pre_gs")
        emit_resolve_siege_gs(bc, L, "pre_ret")
        bc.final_call(patch_gs_eid).local_var(L["GS"]).op(0x16)
        bc.mark("pre_ret")

    fn_fe_pre = ensure_import("Function", cls_fe, "PreMainMenuConstruct")
    pre_eid = add_func(
        "PreMainMenuConstruct", fn_fe_pre, sync_ui_eid, 0x00020002, build_pre_construct,
        [
            ("DS", "obj", cls_ds_ogs,   0),
            ("GS", "obj", cls_siege_gs, 0),
        ],
    )

    # --- Function 4: PostWidgetInit() override ---
    def build_pwi(bc, L):
        bc.final_call(fn_fe_pwi).op(0x16)
        bc.final_call(sync_ui_eid).op(0x26).op(0x16)  # RM=1 (full Screen 33 sync)

    pwi_eid = add_func("PostWidgetInit", fn_fe_pwi, pre_eid, 0x00020002, build_pwi, [])

    # --- Function 5: OnCustomGameSettingsChanged() override ---
    def build_ocgsc(bc, L):
        bc.final_call(fn_fe_ocgsc).op(0x16)
        bc.final_call(sync_ui_eid).op(0x26).op(0x16)  # RM=1 (full Screen 33 sync)

    ocgsc_eid = add_func("OnCustomGameSettingsChanged", fn_fe_ocgsc, pwi_eid, 0x00020102, build_ocgsc, [])

    # --- Function 6: Callback_OptionStepperChange(float OptionID, float OptionIndex) override ---
    # Calls UpdateListItem(33) ONLY when Bot Fill (8) changes (to grey-out/unlock rows 4-6),
    # and updates lblToolTip.text live with ZERO flicker when Game Mode (24) or Bot Behavior (11) changes!
    def build_cosc(bc, L):
        bc.final_call(fn_fe_cosc).local_var(L["OptionID"]).local_var(L["OptionIndex"]).op(0x16)
        # int(OptionID) == 8 (Bot Fill) -> SyncBeastMenuUI(1)
        bc.jump_if_not("cosc_m")
        bc.op(0x9A).raw(bytes([0x38, 0x44])).local_var(L["OptionID"]).intconstbyte(8).op(0x16)
        bc.final_call(sync_ui_eid).op(0x26).op(0x16)
        bc.jump("cosc_done")
        # int(OptionID) == 24 (Game Mode) -> SyncBeastMenuUI(2)
        bc.mark("cosc_m")
        bc.jump_if_not("cosc_b")
        bc.op(0x9A).raw(bytes([0x38, 0x44])).local_var(L["OptionID"]).intconstbyte(24).op(0x16)
        bc.final_call(sync_ui_eid).intconstbyte(2).op(0x16)
        bc.jump("cosc_done")
        # int(OptionID) == 11 (Bot Behavior) -> SyncBeastMenuUI(3)
        bc.mark("cosc_b")
        bc.jump_if_not("cosc_other")
        bc.op(0x9A).raw(bytes([0x38, 0x44])).local_var(L["OptionID"]).intconstbyte(11).op(0x16)
        bc.final_call(sync_ui_eid).intconstbyte(3).op(0x16)
        bc.jump("cosc_done")
        # Other stepper -> SyncBeastMenuUI(0) (no UpdateListItem flicker!)
        bc.mark("cosc_other")
        bc.final_call(sync_ui_eid).op(0x25).op(0x16)
        bc.mark("cosc_done")

    cosc_eid = add_func(
        "Callback_OptionStepperChange", fn_fe_cosc, ocgsc_eid, 0x00020002, build_cosc,
        [
            ("OptionID",    "flt", None, 0x80),
            ("OptionIndex", "flt", None, 0x80),
        ],
    )

    # --- Function 7 (on Exp 29 UIScene_PregameLobbyContent): GetGameDescription override ---
    # Displays "BEAST 2.0" on the Pregame Lobby Map Selection card whenever Beast 2.0 (Id=24 == 0)
    # is selected, while keeping "BEAST" intact for Standard Beast (Id=24 == 1)!
    def build_pregame_ggd(bc, L):
        # ReturnValue = Super.GetGameDescription(bIncludeGametype, bIncludeMapname);
        bc.op(0x0F).local_var(L["ReturnValue"])
        bc.final_call(fn_pg_ggd).op(0x2D).local_var(L["bIncludeGametype"]).op(0x2D).local_var(L["bIncludeMapname"]).op(0x16)
        # if (Left(ReturnValue, 5) == "BEAST")
        bc.jump_if_not("ggd_done")
        bc.op(0x7A).op(0x80).local_var(L["ReturnValue"]).intconstbyte(5).op(0x16).strconst("BEAST").op(0x16)
        emit_resolve_siege_gs(bc, L, "ggd_done")
        # M = 0; GS.GetStringSettingValue(24, M);
        bc.op(0x0F).local_var(L["M"]).op(0x25)
        c_gm = bc.begin_context(lambda b: b.local_var(L["GS"]), ret_gssv)
        bc.virt_call("GetStringSettingValue").intconstbyte(24).local_var(L["M"]).op(0x16)
        bc.end_context(c_gm)
        # if (M == 0) ReturnValue = "BEAST 2.0" $ Mid(ReturnValue, 5, 999);
        bc.jump_if_not("ggd_done")
        bc.op(0x9A).local_var(L["M"]).op(0x25).op(0x16)
        bc.op(0x0F).local_var(L["ReturnValue"])
        bc.op(0x70).strconst("BEAST 2.0").op(0x7F).local_var(L["ReturnValue"]).intconstbyte(5).intconst(999).op(0x16).op(0x16)
        bc.mark("ggd_done")
        # Explicit `return ReturnValue;` (0x04 0x00 <ReturnValue>) — finalize's 0x04 0x3A is EX_ReturnNothing!
        bc.op(0x04).local_var(L["ReturnValue"])

    ggd_eid = add_func(
        "GetGameDescription", fn_pg_ggd, 0, 0x00020002, build_pregame_ggd,
        [
            ("bIncludeGametype", "bool", None,         0x80),
            ("bIncludeMapname",  "bool", None,         0x80),
            ("ReturnValue",      "str",  None,         0x400580),
            ("DS",               "obj",  cls_ds_ogs,   0),
            ("GS",               "obj",  cls_siege_gs, 0),
            ("M",                "int",  None,         0),
        ],
        out_r=29,
        return_var_name="ReturnValue",
    )

    # Append new ExportTable entries in strict ExportID order
    for eid in range(ec + 1, cur_ec + 1):
        export_table.extend(pending_entries[eid])

    # Update Exp 15 (UClass UIScene_FrontEndContent): Children -> cosc_eid & FuncMap (6 functions)
    body_15 = bytearray(d[exp15_soff : exp15_soff + exp15_ssz])
    assert struct.unpack_from(">i", body_15, 0x0C)[0] == 0
    assert struct.unpack_from(">H", body_15, 0x1C)[0] == 0xFFFF
    assert struct.unpack_from(">I", body_15, 0x22)[0] == 0
    struct.pack_into(">i", body_15, 0x0C, cosc_eid)
    fm_list = [
        ("Callback_OptionStepperChange", cosc_eid),
        ("OnCustomGameSettingsChanged", ocgsc_eid),
        ("PostWidgetInit", pwi_eid),
        ("PreMainMenuConstruct", pre_eid),
        ("SyncBeastMenuUI", sync_ui_eid),
        ("PatchOneSiegeSettings", patch_gs_eid),
    ]
    struct.pack_into(">I", body_15, 0x22, len(fm_list))
    fm_blob = b"".join(struct.pack(">IIi", name_idx_map[n], 0, eid) for n, eid in fm_list)
    new_body_15 = bytes(body_15[:0x26]) + fm_blob + bytes(body_15[0x26:])
    off_15 = len(d)
    d.extend(new_body_15)
    struct.pack_into(">II", export_table, exp15_est + 32, len(new_body_15), off_15)

    # Update Exp 29 (UClass UIScene_PregameLobbyContent): Children -> ggd_eid & FuncMap (1 function)
    body_29 = bytearray(d[exp29_soff : exp29_soff + exp29_ssz])
    assert struct.unpack_from(">i", body_29, 0x0C)[0] == 0
    assert struct.unpack_from(">H", body_29, 0x1C)[0] == 0xFFFF
    assert struct.unpack_from(">I", body_29, 0x22)[0] == 0
    struct.pack_into(">i", body_29, 0x0C, ggd_eid)
    struct.pack_into(">I", body_29, 0x22, 1)
    fm_29_blob = struct.pack(">IIi", name_idx_map["GetGameDescription"], 0, ggd_eid)
    new_body_29 = bytes(body_29[:0x26]) + fm_29_blob + bytes(body_29[0x26:])
    off_29 = len(d)
    d.extend(new_body_29)
    struct.pack_into(">II", export_table, exp29_est + 32, len(new_body_29), off_29)

    # Rebuild header inside TotalHeaderSize (stripping empty DependsMap -> 0)
    summary = bytearray(d[0:no])
    new_name_table = bytes(d[no:io]) + bytes(new_names_blob)
    new_imp_table = bytes(d[io:eo]) + bytes(new_imps_blob)
    new_io = no + len(new_name_table)
    new_eo = new_io + len(new_imp_table)
    tables_end = new_eo + len(export_table)
    assert tables_end <= ths, f"GearStart tables overflow TotalHeaderSize: 0x{tables_end:x} > 0x{ths:x}"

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
    print(f"  [OK] Names {nc}->{cur_nc} (+{cur_nc-nc}), Imports {ic}->{cur_ic} (+{cur_ic-ic}), Exports {ec}->{cur_ec} (+{cur_ec-ec})")
    print(f"  [OK] Exp 15 (UIScene_FrontEndContent) @ 0x{off_15:x} -> FuncMap: {len(fm_list)} functions")
    print(f"  [OK] Slack remaining inside TotalHeaderSize: {ths - tables_end:,} bytes")


def self_validate(dst_path=DST_GEARSTART):
    print("\n=== INDEPENDENT GEARSTART.XXX BINARY VALIDATION ===")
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
    q = io
    for _ in range(ic):
        q += 28
    assert q == eo
    exps = {}; q = eo
    for i in range(ec):
        cls_i, sup_i, out_i = struct.unpack_from(">iii", d, q); q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 8 + 12
        ssz, soff = struct.unpack_from(">II", d, q); q += 8 + 4
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        exps[i + 1] = (names[ni], cls_i, sup_i, out_i, ssz, soff)
    assert q <= ths

    # Verify Exp 15 FuncMap & Children chain
    b15 = d[exps[15][5] : exps[15][5] + exps[15][4]]
    ch = struct.unpack_from(">i", b15, 0x0C)[0]
    fm_cnt = struct.unpack_from(">I", b15, 0x22)[0]
    assert fm_cnt == 6
    fms = {}
    for k in range(fm_cnt):
        fni, _, fref = struct.unpack_from(">IIi", b15, 0x26 + k * 12)
        fms[names[fni]] = fref
    expected_chain = [
        "Callback_OptionStepperChange",
        "OnCustomGameSettingsChanged",
        "PostWidgetInit",
        "PreMainMenuConstruct",
        "SyncBeastMenuUI",
        "PatchOneSiegeSettings",
    ]
    assert set(fms.keys()) == set(expected_chain)
    seen = []
    cur = ch
    while cur != 0:
        seen.append((cur, exps[cur][0]))
        cb = d[exps[cur][5] : exps[cur][5] + exps[cur][4]]
        cur = struct.unpack_from(">i", cb, 0x0C)[0]
    assert [nm for _, nm in seen] == expected_chain, f"Bad chain: {seen}"

    # Verify Exp 29 (UIScene_PregameLobbyContent) FuncMap & Children chain
    b29 = d[exps[29][5] : exps[29][5] + exps[29][4]]
    ch29 = struct.unpack_from(">i", b29, 0x0C)[0]
    fm29_cnt = struct.unpack_from(">I", b29, 0x22)[0]
    assert fm29_cnt == 1 and ch29 != 0
    fni29, _, fref29 = struct.unpack_from(">IIi", b29, 0x26)
    assert names[fni29] == "GetGameDescription" and fref29 == ch29
    fms["Pregame.GetGameDescription"] = fref29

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
        print(f"  [OK] {fnm:28s} (Exp {fid}): bbsz={bbsz:4d}, dssz={dssz:4d}, locals={lcnt}, ends 0x53")
    print(f"  [OK] GearStart.xxx TotalHeaderSize (slack={ths - q:,} B) & Exp 15/29 Children chains passed 100%!")


if __name__ == "__main__":
    apply_gearstart_menu()
    self_validate()
