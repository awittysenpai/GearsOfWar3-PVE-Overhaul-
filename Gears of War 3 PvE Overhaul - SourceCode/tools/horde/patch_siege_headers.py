"""
Dynamic BEAST vs BEAST 2.0 Mode Branding Patcher (PvE Overhaul staged GEARGAMESIEGE_SF.xxx ONLY!)
==================================================================================================
NEVER touches published mods\Beast! Runs ONLY on Complete Pack's staged copy of GEARGAMESIEGE_SF.xxx.

Injects 2 tiny, verified UFunctions using replicated GearGRI.PlaylistManagerVer
(2001 = Standard Beast, 2002 / 0 = Beast 2.0):
  1. Exp 57  (GearHUDSiege_Content): SignalStartofRoundOrMatch(GearGRI CurGRI)
     -> Dynamically sets GearHUDInvasion_Base.BeginWaveTitle to "BEAST" or "BEAST 2.0"
  2. Exp 292 (UIScene_EndOfRound_SiegeContent): InitializeWidgetValues()
     -> Dynamically sets UIScene_EndOfRound_Complex.GameTitleString ("BEAST" vs "BEAST 2.0")
        and UIScene_EndOfRound_Wave.FanfareTitle ("BEAST COMPLETED!" vs "BEAST 2.0 COMPLETED!")
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue3_bc import UE3BC, build_export_entry_68, read_fstr


def patch_siege_headers(pkg_path):
    assert os.path.exists(pkg_path), f"Missing package: {pkg_path}"
    print(f"\n=== Patching Dynamic BEAST / BEAST 2.0 Headers -> {os.path.basename(pkg_path)} ===")
    with open(pkg_path, "rb") as f:
        d = bytearray(f.read())

    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pos += 4  # PackageFlags
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", d, pos)
    assert dep_off == 0, f"Expected DependsOff == 0, got 0x{dep_off:x}"

    names = []; name_flags = []; q = no
    for _ in range(nc):
        s, q = read_fstr(d, q)
        nf = struct.unpack_from(">Q", d, q)[0]; q += 8
        names.append(s); name_flags.append(nf)
    assert q == io

    name_idx_map = {s: i for i, s in enumerate(names)}
    std_nf = name_flags[name_idx_map["None"]]
    none_ni = name_idx_map["None"]
    core_ni = name_idx_map["Core"]

    imp_by_key = {}; q = io
    for i in range(ic):
        _, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", d, q); q += 28
        imp_by_key[(names[cn_i], out_i, names[on_i])] = -(i + 1)
    assert q == eo

    core_pkg = imp_by_key[("Package", 0, "Core")]
    eng_pkg  = imp_by_key[("Package", 0, "Engine")]
    gg_pkg   = imp_by_key[("Package", 0, "GearGame")]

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

    for nm in (
        "SignalStartofRoundOrMatch", "InitializeWidgetValues",
        "CurGRI", "G", "GetGRI",
    ):
        ensure_name(nm)

    cls_func     = ensure_import("Class", core_pkg, "Function")
    cls_objprop  = ensure_import("Class", core_pkg, "ObjectProperty")
    cls_actor    = ensure_import("Class", eng_pkg, "Actor")
    cls_wi       = ensure_import("Class", eng_pkg, "WorldInfo")
    prop_act_wi  = ensure_import("ObjectProperty", cls_actor, "WorldInfo")
    prop_wi_gri  = ensure_import("ObjectProperty", cls_wi, "GRI")

    cls_geargri  = ensure_import("Class", gg_pkg, "GearGRI")
    prop_gri_pmv = ensure_import("IntProperty", cls_geargri, "PlaylistManagerVer")

    cls_hud_inv  = ensure_import("Class", gg_pkg, "GearHUDInvasion_Base")
    prop_hi_tit  = ensure_import("StrProperty", cls_hud_inv, "BeginWaveTitle")
    fn_hi_sigst  = ensure_import("Function", cls_hud_inv, "SignalStartofRoundOrMatch")

    cls_eor_cmpx = ensure_import("Class", gg_pkg, "UIScene_EndOfRound_Complex")
    cls_eor_wave = ensure_import("Class", gg_pkg, "UIScene_EndOfRound_Wave")
    prop_eor_tit = ensure_import("StrProperty", cls_eor_cmpx, "GameTitleString")
    prop_eor_ft  = ensure_import("StrProperty", cls_eor_wave, "FanfareTitle")
    fn_eor_init  = ensure_import("Function", cls_eor_wave, "InitializeWidgetValues")

    # Scan ExportTable for Exp 57 (GearHUDSiege_Content) & Exp 292 (UIScene_EndOfRound_SiegeContent)
    q = eo
    exp_info = {}
    for i in range(ec):
        est = q; q += 12
        ni, _ = struct.unpack_from(">II", d, q); q += 20
        ssz, soff = struct.unpack_from(">II", d, q); q += 12
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        if (i + 1) in (57, 292):
            exp_info[i + 1] = (names[ni], est - eo, soff, ssz)
    exp_tbl_end = q
    export_table = bytearray(d[eo:exp_tbl_end])
    assert exp_info[57][0] == "GearHUDSiege_Content"
    assert exp_info[292][0] == "UIScene_EndOfRound_SiegeContent"

    # Preserve existing Children & FuncMap on Exp 57 (DrawHUD) & Exp 292 (empty)
    class_prev = {}
    class_funcs = {}
    for cls_eid in (57, 292):
        _, _, csoff, cssz = exp_info[cls_eid]
        cb = d[csoff : csoff + cssz]
        class_prev[cls_eid] = struct.unpack_from(">i", cb, 0x0C)[0]
        fmc = struct.unpack_from(">I", cb, 0x22)[0]
        existing_fm = []
        for k in range(fmc):
            fni, _, fref = struct.unpack_from(">IIi", cb, 0x26 + k * 12)
            existing_fm.append((names[fni], fref))
        # Idempotency guard: skip cleanly if headers are already injected
        if any(n in ("SignalStartofRoundOrMatch", "InitializeWidgetValues") for n, _ in existing_fm):
            print(f"  [SKIP] Exp {cls_eid} already patched in {os.path.basename(pkg_path)}")
            return
        class_funcs[cls_eid] = existing_fm

    cur_ec = ec
    next_ni = 48000
    pending_entries = {}

    def alloc_exp():
        nonlocal cur_ec, next_ni
        cur_ec += 1; next_ni += 1
        return cur_ec, next_ni - 1

    def reg_fn(out_cls_eid, nm, sup_r, fflags, build_bc_fn, spec_locals):
        fn_eid, fn_ni = alloc_exp()
        loc_ids = {}; loc_meta = []
        for lnm, extra, lflags in spec_locals:
            leid, lni = alloc_exp()
            loc_ids[lnm] = leid
            loc_meta.append((leid, lni, lnm, extra, lflags))

        first_child = loc_meta[0][0] if loc_meta else 0
        for idx, (leid, lni, lnm, extra, lflags) in enumerate(loc_meta):
            nxt_l = loc_meta[idx + 1][0] if idx + 1 < len(loc_meta) else 0
            body = struct.pack(">I II i i Q i", lni, none_ni, 0, nxt_l, 1, lflags, extra)
            off = len(d); d.extend(body)
            pending_entries[leid] = build_export_entry_68(
                cls_objprop, 0, fn_eid, name_idx_map[lnm], 0, 0, 0x00070004, 0, len(body), off
            )

        bc = UE3BC(lambda s: name_idx_map[s])
        build_bc_fn(bc, loc_ids)
        bc_bytes, mem_sz, disk_sz = bc.finalize(return_var=None)
        assert bc_bytes[-3:] == bytes([0x04, 0x0B, 0x53]), f"{nm} bad epilogue!"
        fn_body = (
            struct.pack(">I II iii ii", fn_ni, none_ni, 0, class_prev[out_cls_eid], sup_r, first_child, mem_sz, disk_sz)
            + bc_bytes + struct.pack(">HBI", 0, 0, fflags)
        )
        fn_off = len(d); d.extend(fn_body)
        pending_entries[fn_eid] = build_export_entry_68(
            cls_func, sup_r, out_cls_eid, name_idx_map[nm], 0, 0, 0x00070004, 0, len(fn_body), fn_off
        )
        class_prev[out_cls_eid] = fn_eid
        class_funcs[out_cls_eid].insert(0, (nm, fn_eid))
        print(f"  + [{exp_info[out_cls_eid][0]:31s}] Exp {fn_eid:5d} {nm:25s}: bbsz={mem_sz:4d}, dssz={disk_sz:4d}, locals={len(spec_locals)}")
        return fn_eid

    # 1. GearHUDSiege_Content.SignalStartofRoundOrMatch(GearGRI CurGRI)
    def build_hud_sigstart(bc, L):
        bc.op(0x0F).local_var(L["G"]).local_var(L["CurGRI"])
        bc.jump_if_not("ss_have_g")
        bc.op(0x72).local_var(L["G"]).op(0x2A).op(0x16)
        bc.op(0x0F).local_var(L["G"]).dyn_cast(cls_geargri)
        c_wg = bc.begin_context(lambda b: b.inst_var(prop_act_wi), prop_wi_gri)
        bc.inst_var(prop_wi_gri); bc.end_context(c_wg)

        bc.mark("ss_have_g")
        bc.op(0x0F).inst_var(prop_hi_tit).strconst("BEAST 2.0")
        bc.jump_if_not("ss_super")
        bc.op(0x77).local_var(L["G"]).op(0x2A).op(0x16)
        bc.jump_if_not("ss_super")
        bc.op(0x9A)
        c_pmv = bc.begin_context(lambda b: b.local_var(L["G"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv); bc.end_context(c_pmv)
        bc.intconst(2001).op(0x16)
        bc.op(0x0F).inst_var(prop_hi_tit).strconst("BEAST")

        bc.mark("ss_super")
        bc.final_call(fn_hi_sigst).local_var(L["CurGRI"]).op(0x16)

    reg_fn(
        57, "SignalStartofRoundOrMatch", fn_hi_sigst, 0x00020002, build_hud_sigstart,
        [("CurGRI", cls_geargri, 0x80), ("G", cls_geargri, 0)],
    )

    # 2. UIScene_EndOfRound_SiegeContent.InitializeWidgetValues()
    def build_eor_init(bc, L):
        bc.op(0x0F).local_var(L["G"]).dyn_cast(cls_geargri).virt_call("GetGRI").op(0x16)
        bc.op(0x0F).inst_var(prop_eor_tit).strconst("BEAST 2.0")
        bc.op(0x0F).inst_var(prop_eor_ft).strconst("BEAST 2.0 COMPLETED!")
        bc.jump_if_not("eor_super")
        bc.op(0x77).local_var(L["G"]).op(0x2A).op(0x16)
        bc.jump_if_not("eor_super")
        bc.op(0x9A)
        c_pmv = bc.begin_context(lambda b: b.local_var(L["G"]), prop_gri_pmv)
        bc.inst_var(prop_gri_pmv); bc.end_context(c_pmv)
        bc.intconst(2001).op(0x16)
        bc.op(0x0F).inst_var(prop_eor_tit).strconst("BEAST")
        bc.op(0x0F).inst_var(prop_eor_ft).strconst("BEAST COMPLETED!")

        bc.mark("eor_super")
        bc.final_call(fn_eor_init).op(0x16)

    reg_fn(
        292, "InitializeWidgetValues", fn_eor_init, 0x00020002, build_eor_init,
        [("G", cls_geargri, 0)],
    )

    for eid in range(ec + 1, cur_ec + 1):
        export_table.extend(pending_entries[eid])

    # Update UClasses Exp 57 & Exp 292 (Children + FuncMap)
    for cls_eid in (57, 292):
        cnm, cest, csoff, cssz = exp_info[cls_eid]
        body = bytearray(d[csoff : csoff + cssz])
        old_fmc = struct.unpack_from(">I", body, 0x22)[0]
        tail_off = 0x26 + old_fmc * 12
        struct.pack_into(">i", body, 0x0C, class_prev[cls_eid])
        fm_list = class_funcs[cls_eid]
        struct.pack_into(">I", body, 0x22, len(fm_list))
        fm_blob = b"".join(struct.pack(">IIi", name_idx_map[n], 0, eid) for n, eid in fm_list)
        new_body = bytes(body[:0x26]) + fm_blob + bytes(body[tail_off:])
        off = len(d); d.extend(new_body)
        struct.pack_into(">II", export_table, cest + 32, len(new_body), off)
        print(f"  [OK] Updated UClass Exp {cls_eid:3d} ({cnm}): {len(fm_list)} functions")

    summary = bytearray(d[0:no])
    new_name_table = bytes(d[no:io]) + bytes(new_names_blob)
    new_imp_table = bytes(d[io:eo]) + bytes(new_imps_blob)
    new_io = no + len(new_name_table)
    new_eo = new_io + len(new_imp_table)
    tables_end = new_eo + len(export_table)
    assert tables_end <= ths, f"GEARGAMESIEGE_SF header overflow: 0x{tables_end:x} > 0x{ths:x}"

    struct.pack_into(">7I", summary, hdr_counts_off, cur_nc, no, cur_ec, new_eo, cur_ic, new_io, 0)
    if struct.unpack_from(">2I", summary, 0x59) == (ec, nc):
        struct.pack_into(">2I", summary, 0x59, cur_ec, cur_nc)

    new_hdr = bytearray(ths)
    cur = 0
    for chunk in (summary, new_name_table, new_imp_table, export_table):
        new_hdr[cur : cur + len(chunk)] = chunk
        cur += len(chunk)
    d[0:ths] = new_hdr

    with open(pkg_path, "wb") as f:
        f.write(d)
    print(f"  [OK] Written -> {pkg_path}")
    print(f"  [OK] Names {nc}->{cur_nc} (+{cur_nc-nc}), Imports {ic}->{cur_ic} (+{cur_ic-ic}), Exports {ec}->{cur_ec} (+{cur_ec-ec})")
    print(f"  [OK] Header slack: {ths - tables_end:,} bytes")


if __name__ == "__main__":
    assert len(sys.argv) == 2, "Usage: patch_siege_headers.py <path/to/staged/GEARGAMESIEGE_SF.xxx>"
    patch_siege_headers(sys.argv[1])
